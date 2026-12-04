"""Core engine: planning, 2-level collision resolution, fault-tolerant 2-phase rename, and undo."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from .metadata import extract_file_timestamp
from .models import (
    CollisionStrategy,
    ExecutionResult,
    FailedAction,
    FileTimestamp,
    RenameAction,
    RenamePlan,
    SkippedFile,
    UndoResult,
)
from .transformer import compile_pattern, transform_stem

HISTORY_FILENAME = ".renamer_history.json"
TEMP_PREFIX = "__renamer_tmp_"

IN_PROGRESS_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".crdownload",
        ".part",
        ".download",
        ".tmp",
        ".partial",
        ".!ut",
    }
)


@dataclass(frozen=True)
class _Candidate:
    source: Path
    desired_stem: str
    suffix: str
    timestamp: FileTimestamp
    rescued_from_empty: bool


def _norm_key(filename: str) -> str:
    """Case-insensitive key so collisions are detected reliably on Windows."""
    return filename.lower()


def _resolve_unique_filename(
    desired_stem: str,
    suffix: str,
    timestamp: FileTimestamp,
    occupied_keys: set[str],
) -> tuple[str, CollisionStrategy]:
    """
    Resolve filename collisions in two levels:
    1. Differentiate using file timestamp (`_YYYYMMDD_HHMMSS`).
    2. If still colliding (same second or no timestamp), append incremental ` (1)`, ` (2)`.
    """
    direct_name = f"{desired_stem}{suffix}"
    if _norm_key(direct_name) not in occupied_keys:
        occupied_keys.add(_norm_key(direct_name))
        return direct_name, "none"

    base_for_counter = desired_stem
    if timestamp.dt is not None:
        ts_suffix = timestamp.dt.strftime("%Y%m%d_%H%M%S")
        ts_stem = f"{desired_stem}_{ts_suffix}"
        ts_name = f"{ts_stem}{suffix}"
        if _norm_key(ts_name) not in occupied_keys:
            occupied_keys.add(_norm_key(ts_name))
            return ts_name, "timestamp"
        base_for_counter = ts_stem

    counter = 1
    while True:
        candidate_name = f"{base_for_counter} ({counter}){suffix}"
        if _norm_key(candidate_name) not in occupied_keys:
            occupied_keys.add(_norm_key(candidate_name))
            return candidate_name, "counter"
        counter += 1


def build_plan(
    target_dir: Path,
    pattern: str | None = None,
    replacement: str = "",
    dry_run: bool = False,
    ignore_case: bool = False,
    add_date_prefix: bool = False,
    date_prefix_format: str = "%Y-%m-%d_",
    include_hidden: bool = False,
) -> RenamePlan:
    """
    Scan `target_dir` and build a deterministic RenamePlan without modifying disk.

    Uses two passes:
    - Pass 1: Transform stems and identify which files stay untouched vs. change.
    - Pass 2: Reserve all untouched names first, then assign collision-free final names
      for files that are changing (enabling chain shifts like ep1 -> ep2, ep2 -> ep3).
    """
    if pattern is None and not add_date_prefix:
        raise ValueError("Debes indicar --pattern, --date-prefix o ambos.")

    resolved_dir = target_dir.expanduser().resolve()
    if not resolved_dir.exists():
        raise FileNotFoundError(f"El directorio no existe: {resolved_dir}")
    if not resolved_dir.is_dir():
        raise NotADirectoryError(f"La ruta no es un directorio: {resolved_dir}")

    compiled = (
        compile_pattern(pattern, ignore_case=ignore_case)
        if pattern is not None
        else None
    )

    plan = RenamePlan(
        target_dir=resolved_dir,
        pattern=pattern,
        replacement=replacement,
        dry_run=dry_run,
    )

    entries = sorted(resolved_dir.iterdir(), key=lambda p: p.name.lower())

    occupied_keys: set[str] = set()
    candidates: list[_Candidate] = []

    # Pass 1: Classify entries and run pure stem transformations
    for entry in entries:
        if entry.is_dir():
            occupied_keys.add(_norm_key(entry.name))
            continue

        if entry.name == HISTORY_FILENAME or entry.name.startswith(TEMP_PREFIX):
            occupied_keys.add(_norm_key(entry.name))
            plan.skipped.append(
                SkippedFile(
                    path=entry,
                    reason="archivo interno del renombrador",
                    status="skipped",
                )
            )
            continue

        if not include_hidden and entry.name.startswith("."):
            occupied_keys.add(_norm_key(entry.name))
            plan.skipped.append(
                SkippedFile(
                    path=entry,
                    reason="archivo oculto",
                    status="skipped",
                )
            )
            continue

        if entry.suffix.lower() in IN_PROGRESS_EXTENSIONS:
            occupied_keys.add(_norm_key(entry.name))
            plan.skipped.append(
                SkippedFile(
                    path=entry,
                    reason="descarga en curso / temporal",
                    status="skipped",
                )
            )
            continue

        timestamp = extract_file_timestamp(entry)
        result = transform_stem(
            original_stem=entry.stem,
            compiled_pattern=compiled,
            replacement=replacement,
            timestamp=timestamp,
            add_date_prefix=add_date_prefix,
            date_prefix_format=date_prefix_format,
        )

        if result.is_blocked or result.new_stem is None:
            occupied_keys.add(_norm_key(entry.name))
            plan.skipped.append(
                SkippedFile(
                    path=entry,
                    reason=result.blocked_reason or "nombre inválido",
                    status="blocked",
                )
            )
            continue

        proposed_name = f"{result.new_stem}{entry.suffix}"
        if proposed_name == entry.name:
            occupied_keys.add(_norm_key(entry.name))
            plan.skipped.append(
                SkippedFile(
                    path=entry,
                    reason="sin cambios tras aplicar reglas",
                    status="unchanged",
                )
            )
            continue

        candidates.append(
            _Candidate(
                source=entry,
                desired_stem=result.new_stem,
                suffix=entry.suffix,
                timestamp=timestamp,
                rescued_from_empty=result.rescued_from_empty,
            )
        )

    # Pass 2: Resolve final destination names against untouched files + batch siblings
    for candidate in candidates:
        final_name, collision_strategy = _resolve_unique_filename(
            desired_stem=candidate.desired_stem,
            suffix=candidate.suffix,
            timestamp=candidate.timestamp,
            occupied_keys=occupied_keys,
        )
        plan.actions.append(
            RenameAction(
                source=candidate.source,
                destination=resolved_dir / final_name,
                date_source=candidate.timestamp.source,
                collision_resolved_by=collision_strategy,
                rescued_from_empty=candidate.rescued_from_empty,
            )
        )

    return plan


def _make_temp_path(target_dir: Path, suffix: str) -> Path:
    while True:
        candidate = target_dir / f"{TEMP_PREFIX}{uuid.uuid4().hex[:12]}__{suffix}"
        if not candidate.exists():
            return candidate


def execute_plan(plan: RenamePlan) -> ExecutionResult:
    """
    Execute a RenamePlan using a fault-tolerant 2-phase rename:
    - Phase 1: Rename each file to a unique temporary name. Failures are skipped & recorded.
    - Phase 2: Rename staged temp files to their final destinations. If a destination is
      still occupied (e.g. a sibling failed in Phase 1) or rename fails, only that file
      rolls back to its original name so no temp file is ever left behind.
    """
    result = ExecutionResult(plan=plan)
    if plan.dry_run or not plan.actions:
        return result

    staged: list[tuple[RenameAction, Path]] = []

    # Phase 1: source -> temporary filename
    for action in plan.actions:
        temp_path = _make_temp_path(plan.target_dir, action.source.suffix)
        try:
            action.source.rename(temp_path)
            staged.append((action, temp_path))
        except OSError as exc:
            result.failed.append(
                FailedAction(
                    action=action,
                    phase="phase1_temp",
                    reason=str(exc),
                    rolled_back=False,
                )
            )

    # Phase 2: temporary filename -> final destination
    for action, temp_path in staged:
        # Guard against occupied destination (e.g. a shift sibling failed in Phase 1)
        if action.destination.exists():
            rolled_back = _try_rollback(temp_path, action.source)
            result.failed.append(
                FailedAction(
                    action=action,
                    phase="phase2_final",
                    reason=(
                        f"el destino '{action.destination.name}' sigue ocupado "
                        "(posible archivo bloqueado en Fase 1)"
                    ),
                    rolled_back=rolled_back,
                )
            )
            continue

        try:
            temp_path.rename(action.destination)
            result.succeeded.append(action)
        except OSError as exc:
            rolled_back = _try_rollback(temp_path, action.source)
            result.failed.append(
                FailedAction(
                    action=action,
                    phase="phase2_final",
                    reason=str(exc),
                    rolled_back=rolled_back,
                )
            )

    if result.succeeded:
        _write_history(plan, result.succeeded)

    return result


def _try_rollback(temp_path: Path, original_path: Path) -> bool:
    try:
        if temp_path.exists() and not original_path.exists():
            temp_path.rename(original_path)
            return True
    except OSError:
        return False
    return False


def _write_history(plan: RenamePlan, succeeded: list[RenameAction]) -> None:
    history_path = plan.target_dir / HISTORY_FILENAME
    manifest = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "pattern": plan.pattern,
        "replacement": plan.replacement,
        "total_renamed": len(succeeded),
        "renames": [
            {
                "source": action.source.name,
                "destination": action.destination.name,
            }
            for action in succeeded
        ],
    }
    history_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def undo_last_run(target_dir: Path) -> UndoResult:
    """
    Revert the last bulk rename recorded in `.renamer_history.json` using 2-phase
    temporary renaming so chain shifts (ep1 -> ep2 -> ep3) revert cleanly.
    """
    resolved_dir = target_dir.expanduser().resolve()
    history_path = resolved_dir / HISTORY_FILENAME

    if not history_path.exists():
        raise FileNotFoundError(
            f"No se encontró historial de renombrado en {resolved_dir} ({HISTORY_FILENAME})."
        )

    manifest = json.loads(history_path.read_text(encoding="utf-8"))
    records: list[dict[str, str]] = manifest.get("renames", [])

    result = UndoResult(target_dir=resolved_dir, restored_count=0)
    staged: list[tuple[Path, Path, Path]] = []

    # Phase 1 of undo: current destination -> temporary name
    for record in records:
        original_path = resolved_dir / record["source"]
        current_path = resolved_dir / record["destination"]

        if not current_path.exists():
            result.missing_files.append(current_path)
            continue

        temp_path = _make_temp_path(resolved_dir, current_path.suffix)
        try:
            current_path.rename(temp_path)
            staged.append((original_path, current_path, temp_path))
        except OSError:
            result.skipped_conflicts.append(current_path)

    # Phase 2 of undo: temporary name -> original source name
    for original_path, current_path, temp_path in staged:
        if original_path.exists():
            _try_rollback(temp_path, current_path)
            result.skipped_conflicts.append(original_path)
            continue

        try:
            temp_path.rename(original_path)
            result.restored_count += 1
        except OSError:
            _try_rollback(temp_path, current_path)
            result.skipped_conflicts.append(original_path)

    history_path.unlink(missing_ok=True)
    return result

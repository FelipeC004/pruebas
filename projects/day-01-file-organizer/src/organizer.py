"""Core planning, collision resolution, execution, and undo engine."""

from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

from .models import (
    DateFormatMode,
    ExecutionPlan,
    FileMove,
    OrganizeMode,
    SkippedFile,
    UndoResult,
)
from .strategies import is_in_progress_download, resolve_group_folder

HISTORY_FILENAME = ".organizer_history.json"


def _resolve_unique_destination(
    desired_path: Path,
    reserved_paths: set[Path],
) -> tuple[Path, bool]:
    """
    Compute a non-colliding destination path.

    Checks both the real filesystem and the in-memory `reserved_paths` set
    so that dry-run simulations accurately reflect batch collisions.
    """
    if not desired_path.exists() and desired_path not in reserved_paths:
        reserved_paths.add(desired_path)
        return desired_path, False

    stem = desired_path.stem
    suffix = desired_path.suffix
    parent = desired_path.parent
    counter = 1

    while True:
        candidate = parent / f"{stem} ({counter}){suffix}"
        if not candidate.exists() and candidate not in reserved_paths:
            reserved_paths.add(candidate)
            return candidate, True
        counter += 1


def build_plan(
    target_dir: Path,
    mode: OrganizeMode = "category",
    dry_run: bool = False,
    date_granularity: DateFormatMode = "month",
    include_hidden: bool = False,
) -> ExecutionPlan:
    """
    Inspect `target_dir` and build a deterministic ExecutionPlan without modifying disk.
    """
    resolved_dir = target_dir.expanduser().resolve()
    if not resolved_dir.exists():
        raise FileNotFoundError(f"Target directory does not exist: {resolved_dir}")
    if not resolved_dir.is_dir():
        raise NotADirectoryError(f"Target path is not a directory: {resolved_dir}")

    plan = ExecutionPlan(target_dir=resolved_dir, mode=mode, dry_run=dry_run)
    reserved_paths: set[Path] = set()

    entries = sorted(resolved_dir.iterdir(), key=lambda p: p.name.lower())

    for entry in entries:
        if entry.is_dir():
            continue

        if entry.name == HISTORY_FILENAME:
            plan.skipped.append(
                SkippedFile(path=entry, reason="organizer history manifest")
            )
            continue

        if not include_hidden and entry.name.startswith("."):
            plan.skipped.append(SkippedFile(path=entry, reason="hidden file"))
            continue

        if is_in_progress_download(entry):
            plan.skipped.append(
                SkippedFile(path=entry, reason="active/incomplete download")
            )
            continue

        group_folder = resolve_group_folder(
            entry,
            mode=mode,
            date_granularity=date_granularity,
        )
        desired_destination = resolved_dir / group_folder / entry.name
        final_destination, collided = _resolve_unique_destination(
            desired_destination,
            reserved_paths,
        )

        plan.moves.append(
            FileMove(
                source=entry,
                destination=final_destination,
                group=group_folder,
                renamed_on_collision=collided,
            )
        )

    return plan


def execute_plan(plan: ExecutionPlan) -> ExecutionPlan:
    """
    Execute a planned set of file moves on disk and record an undo manifest.
    If `plan.dry_run` is True, this function is a no-op.
    """
    if plan.dry_run or not plan.moves:
        return plan

    executed_records: list[dict[str, str]] = []

    for move in plan.moves:
        move.destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(move.source), str(move.destination))
        executed_records.append(
            {
                "source": str(move.source.relative_to(plan.target_dir)),
                "destination": str(move.destination.relative_to(plan.target_dir)),
                "group": move.group,
            }
        )

    history_path = plan.target_dir / HISTORY_FILENAME
    manifest = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "mode": plan.mode,
        "total_moved": len(executed_records),
        "moves": executed_records,
    }
    history_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    return plan


def undo_last_run(target_dir: Path) -> UndoResult:
    """
    Revert the last organization run recorded in `.organizer_history.json`
    and remove destination folders that become empty.
    """
    resolved_dir = target_dir.expanduser().resolve()
    history_path = resolved_dir / HISTORY_FILENAME

    if not history_path.exists():
        raise FileNotFoundError(
            f"No organizer history found in {resolved_dir} ({HISTORY_FILENAME} missing)."
        )

    manifest = json.loads(history_path.read_text(encoding="utf-8"))
    moves: list[dict[str, str]] = manifest.get("moves", [])

    result = UndoResult(target_dir=resolved_dir, restored_count=0)
    touched_parents: set[Path] = set()

    for record in reversed(moves):
        original_path = resolved_dir / record["source"]
        current_path = resolved_dir / record["destination"]

        if not current_path.exists():
            result.missing_files.append(current_path)
            continue

        original_path.parent.mkdir(parents=True, exist_ok=True)
        if original_path.exists():
            # Avoid overwriting if a new file with the original name was created afterwards
            safe_restore, _ = _resolve_unique_destination(original_path, set())
            shutil.move(str(current_path), str(safe_restore))
        else:
            shutil.move(str(current_path), str(original_path))

        touched_parents.add(current_path.parent)
        result.restored_count += 1

    # Remove empty group directories created by the organizer
    for folder in sorted(touched_parents, key=lambda p: len(p.parts), reverse=True):
        if folder != resolved_dir and folder.exists() and not any(folder.iterdir()):
            folder.rmdir()
            result.removed_dirs.append(folder)

    history_path.unlink(missing_ok=True)
    return result

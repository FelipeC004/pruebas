"""Data models for Day 02 — Regex Bulk Renamer."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Literal

DateSource = Literal["exif", "mtime", "none"]
SkipStatus = Literal["skipped", "blocked", "unchanged"]
CollisionStrategy = Literal["none", "timestamp", "counter"]
ExecutionPhase = Literal["phase1_temp", "phase2_final"]


@dataclass(frozen=True)
class FileTimestamp:
    """Best available timestamp extracted for a file, plus where it came from."""

    dt: datetime | None
    source: DateSource


@dataclass(frozen=True)
class TransformResult:
    """Output of applying regex and filename validation rules to a single stem."""

    new_stem: str | None
    rescued_from_empty: bool = False
    blocked_reason: str | None = None

    @property
    def is_blocked(self) -> bool:
        return self.new_stem is None or self.blocked_reason is not None


@dataclass(frozen=True)
class RenameAction:
    """Represents a validated rename from source path to final destination path."""

    source: Path
    destination: Path
    date_source: DateSource
    collision_resolved_by: CollisionStrategy = "none"
    rescued_from_empty: bool = False


@dataclass(frozen=True)
class SkippedFile:
    """Represents a file that was ignored, unchanged, or blocked for safety."""

    path: Path
    reason: str
    status: SkipStatus


@dataclass
class RenamePlan:
    """Full plan built before touching the filesystem."""

    target_dir: Path
    pattern: str | None
    replacement: str
    dry_run: bool
    actions: list[RenameAction] = field(default_factory=list)
    skipped: list[SkippedFile] = field(default_factory=list)

    @property
    def total_to_rename(self) -> int:
        return len(self.actions)

    @property
    def total_blocked(self) -> int:
        return sum(1 for item in self.skipped if item.status == "blocked")

    @property
    def total_collisions_resolved(self) -> int:
        return sum(
            1 for action in self.actions if action.collision_resolved_by != "none"
        )


@dataclass(frozen=True)
class FailedAction:
    """Records a rename that failed at runtime during Phase 1 or Phase 2."""

    action: RenameAction
    phase: ExecutionPhase
    reason: str
    rolled_back: bool = False


@dataclass
class ExecutionResult:
    """Runtime outcome of executing a RenamePlan."""

    plan: RenamePlan
    succeeded: list[RenameAction] = field(default_factory=list)
    failed: list[FailedAction] = field(default_factory=list)


@dataclass
class UndoResult:
    """Result of reverting the last bulk rename run."""

    target_dir: Path
    restored_count: int
    missing_files: list[Path] = field(default_factory=list)
    skipped_conflicts: list[Path] = field(default_factory=list)

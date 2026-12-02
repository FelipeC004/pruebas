"""Data models for the file organizer planner and executor."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

OrganizeMode = Literal["category", "extension", "date"]
DateFormatMode = Literal["month", "day"]


@dataclass(frozen=True)
class FileMove:
    """Represents a single planned or executed file move."""

    source: Path
    destination: Path
    group: str
    renamed_on_collision: bool = False


@dataclass(frozen=True)
class SkippedFile:
    """Represents a file ignored by the organizer with a specific reason."""

    path: Path
    reason: str


@dataclass
class ExecutionPlan:
    """Complete plan produced before modifying the filesystem."""

    target_dir: Path
    mode: OrganizeMode
    dry_run: bool
    moves: list[FileMove] = field(default_factory=list)
    skipped: list[SkippedFile] = field(default_factory=list)

    @property
    def total_files_to_move(self) -> int:
        return len(self.moves)

    @property
    def total_collisions_resolved(self) -> int:
        return sum(1 for move in self.moves if move.renamed_on_collision)

    def summary_by_group(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for move in self.moves:
            counts[move.group] = counts.get(move.group, 0) + 1
        return dict(sorted(counts.items(), key=lambda item: (-item[1], item[0])))


@dataclass
class UndoResult:
    """Result of reverting the last organization run."""

    target_dir: Path
    restored_count: int
    missing_files: list[Path] = field(default_factory=list)
    removed_dirs: list[Path] = field(default_factory=list)

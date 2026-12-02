"""Command-line interface for Day 01 — File Organizer."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .models import ExecutionPlan, UndoResult
from .organizer import build_plan, execute_plan, undo_last_run


def _format_plan_report(plan: ExecutionPlan) -> str:
    mode_tag = "[DRY-RUN / SIMULATION]" if plan.dry_run else "[EXECUTED]"
    lines: list[str] = [
        f"=== File Organizer {mode_tag} ===",
        f"Target Directory : {plan.target_dir}",
        f"Organize Mode    : {plan.mode}",
        f"Files to Move    : {plan.total_files_to_move}",
        f"Collisions Fixed : {plan.total_collisions_resolved}",
        f"Files Skipped    : {len(plan.skipped)}",
        "",
    ]

    if plan.moves:
        lines.append("Planned / Executed Moves:")
        for move in plan.moves:
            rel_src = move.source.name
            rel_dst = move.destination.relative_to(plan.target_dir).as_posix()
            collision_note = " [renamed to avoid overwrite]" if move.renamed_on_collision else ""
            lines.append(f"  - {rel_src}  -->  {rel_dst}{collision_note}")
        lines.append("")

        lines.append("Summary by Destination Folder:")
        for group, count in plan.summary_by_group().items():
            lines.append(f"  * {group}/ : {count} file(s)")
        lines.append("")
    else:
        lines.append("No eligible files found to organize.")
        lines.append("")

    if plan.skipped:
        lines.append("Skipped Files:")
        for item in plan.skipped:
            lines.append(f"  - {item.path.name} ({item.reason})")
        lines.append("")

    if plan.dry_run and plan.moves:
        lines.append("Tip: Re-run without --dry-run to apply these changes on disk.")

    return "\n".join(lines)


def _format_undo_report(result: UndoResult) -> str:
    lines: list[str] = [
        "=== File Organizer [UNDO COMPLETED] ===",
        f"Target Directory   : {result.target_dir}",
        f"Files Restored     : {result.restored_count}",
        f"Empty Dirs Removed : {len(result.removed_dirs)}",
    ]
    if result.missing_files:
        lines.append(f"Missing Files      : {len(result.missing_files)}")
        for missing in result.missing_files:
            lines.append(f"  - {missing.relative_to(result.target_dir).as_posix()}")
    return "\n".join(lines)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="file-organizer",
        description=(
            "Organize a directory (e.g. Downloads) by category, extension, or date "
            "with dry-run simulation and undo support."
        ),
    )
    parser.add_argument(
        "directory",
        type=Path,
        help="Path to the target directory to organize.",
    )
    parser.add_argument(
        "-m",
        "--mode",
        choices=["category", "extension", "date"],
        default="category",
        help="Grouping strategy: category (default), extension, or date.",
    )
    parser.add_argument(
        "-n",
        "--dry-run",
        action="store_true",
        help="Simulate the organization and display the plan without moving any files.",
    )
    parser.add_argument(
        "--date-format",
        choices=["month", "day"],
        default="month",
        help="Date grouping granularity when --mode=date: 'month' (YYYY-MM) or 'day' (YYYY-MM-DD).",
    )
    parser.add_argument(
        "--include-hidden",
        action="store_true",
        help="Also organize dotfiles (files starting with '.').",
    )
    parser.add_argument(
        "--undo",
        action="store_true",
        help="Revert the last organization executed in the target directory.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    try:
        if args.undo:
            undo_result = undo_last_run(args.directory)
            print(_format_undo_report(undo_result))
            return 0

        plan = build_plan(
            target_dir=args.directory,
            mode=args.mode,
            dry_run=args.dry_run,
            date_granularity=args.date_format,
            include_hidden=args.include_hidden,
        )
        execute_plan(plan)
        print(_format_plan_report(plan))
        return 0
    except (FileNotFoundError, NotADirectoryError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

"""Automated test suite for Day 01 — File Organizer."""

from __future__ import annotations

import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from src.cli import main
from src.organizer import HISTORY_FILENAME, build_plan, execute_plan, undo_last_run


class FileOrganizerTestCase(unittest.TestCase):
    """Tests covering classification strategies, dry-run safety, collisions, filters, and undo."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _touch(self, relative_path: str, content: str = "sample", mtime: float | None = None) -> Path:
        file_path = self.root / relative_path
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content, encoding="utf-8")
        if mtime is not None:
            os.utime(file_path, (mtime, mtime))
        return file_path

    def test_organize_by_category_executes_moves(self) -> None:
        """RF-01: Files are grouped into semantic category folders."""
        self._touch("photo.JPG")
        self._touch("report.pdf")
        self._touch("song.mp3")
        self._touch("backup.zip")
        self._touch("unknown.xyz")

        plan = build_plan(self.root, mode="category", dry_run=False)
        execute_plan(plan)

        self.assertTrue((self.root / "Images" / "photo.JPG").exists())
        self.assertTrue((self.root / "Documents" / "report.pdf").exists())
        self.assertTrue((self.root / "Audio" / "song.mp3").exists())
        self.assertTrue((self.root / "Archives" / "backup.zip").exists())
        self.assertTrue((self.root / "Others" / "unknown.xyz").exists())
        self.assertTrue((self.root / HISTORY_FILENAME).exists())

    def test_organize_by_extension_normalizes_case_and_no_extension(self) -> None:
        """RF-02: Extension mode normalizes uppercase extensions and handles extensionless files."""
        self._touch("Invoice.PDF")
        self._touch("README")

        plan = build_plan(self.root, mode="extension", dry_run=False)
        execute_plan(plan)

        self.assertTrue((self.root / "pdf" / "Invoice.PDF").exists())
        self.assertTrue((self.root / "no-extension" / "README").exists())

    def test_organize_by_date_month_and_day(self) -> None:
        """RF-03: Date mode groups files by modification timestamp (YYYY-MM or YYYY-MM-DD)."""
        ts_oct = datetime(2026, 10, 15, 12, 0, 0).timestamp()
        ts_nov = datetime(2026, 11, 28, 9, 30, 0).timestamp()

        self._touch("october_notes.txt", mtime=ts_oct)
        self._touch("november_budget.xlsx", mtime=ts_nov)

        plan = build_plan(self.root, mode="date", date_granularity="month", dry_run=False)
        execute_plan(plan)

        self.assertTrue((self.root / "2026-10" / "october_notes.txt").exists())
        self.assertTrue((self.root / "2026-11" / "november_budget.xlsx").exists())

    def test_dry_run_makes_zero_filesystem_changes(self) -> None:
        """RF-04: Dry-run computes exact move plan without creating folders or moving files."""
        self._touch("contract.pdf")
        self._touch("avatar.png")

        plan = build_plan(self.root, mode="category", dry_run=True)
        execute_plan(plan)

        self.assertEqual(plan.total_files_to_move, 2)
        self.assertTrue((self.root / "contract.pdf").exists())
        self.assertTrue((self.root / "avatar.png").exists())
        self.assertFalse((self.root / "Documents").exists())
        self.assertFalse((self.root / "Images").exists())
        self.assertFalse((self.root / HISTORY_FILENAME).exists())

    def test_collision_resolution_never_overwrites_existing_files(self) -> None:
        """RF-05: Colliding filenames are renamed with incremental '(1)', '(2)' suffixes."""
        self._touch("Documents/invoice.pdf", content="existing-v1")
        self._touch("Documents/invoice (1).pdf", content="existing-v2")
        self._touch("invoice.pdf", content="incoming-v3")

        plan = build_plan(self.root, mode="category", dry_run=False)
        self.assertEqual(plan.total_collisions_resolved, 1)
        execute_plan(plan)

        self.assertEqual((self.root / "Documents" / "invoice.pdf").read_text(), "existing-v1")
        self.assertEqual((self.root / "Documents" / "invoice (1).pdf").read_text(), "existing-v2")
        self.assertEqual((self.root / "Documents" / "invoice (2).pdf").read_text(), "incoming-v3")

    def test_skips_hidden_files_and_active_downloads(self) -> None:
        """RF-06: Hidden dotfiles and incomplete downloads (.crdownload, .part, .tmp) are skipped."""
        self._touch(".DS_Store")
        self._touch("ubuntu.iso.crdownload")
        self._touch("video.mp4.part")
        self._touch("clean.pdf")

        plan = build_plan(self.root, mode="category", dry_run=False)
        execute_plan(plan)

        self.assertEqual(plan.total_files_to_move, 1)
        self.assertEqual(len(plan.skipped), 3)
        self.assertTrue((self.root / ".DS_Store").exists())
        self.assertTrue((self.root / "ubuntu.iso.crdownload").exists())
        self.assertTrue((self.root / "video.mp4.part").exists())
        self.assertTrue((self.root / "Documents" / "clean.pdf").exists())

    def test_undo_restores_files_and_cleans_empty_folders(self) -> None:
        """RF-07: Undo restores moved files to original paths and removes empty category folders."""
        self._touch("slides.pptx", content="deck")
        self._touch("diagram.svg", content="vector")

        plan = build_plan(self.root, mode="category", dry_run=False)
        execute_plan(plan)

        self.assertFalse((self.root / "slides.pptx").exists())
        self.assertTrue((self.root / "Documents" / "slides.pptx").exists())

        undo_result = undo_last_run(self.root)

        self.assertEqual(undo_result.restored_count, 2)
        self.assertTrue((self.root / "slides.pptx").exists())
        self.assertTrue((self.root / "diagram.svg").exists())
        self.assertFalse((self.root / "Documents").exists())
        self.assertFalse((self.root / "Images").exists())
        self.assertFalse((self.root / HISTORY_FILENAME).exists())

    def test_cli_entry_point_dry_run_and_error_handling(self) -> None:
        """Verify CLI exit codes for valid dry-run and non-existent directory."""
        self._touch("app.exe")
        exit_ok = main([str(self.root), "--mode", "category", "--dry-run"])
        self.assertEqual(exit_ok, 0)
        self.assertTrue((self.root / "app.exe").exists())

        exit_err = main([str(self.root / "does-not-exist")])
        self.assertEqual(exit_err, 1)


if __name__ == "__main__":
    unittest.main()

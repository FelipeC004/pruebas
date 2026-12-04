"""Automated test suite for Day 02 — Regex Bulk Renamer."""

from __future__ import annotations

import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from src.cli import main
from src.models import FileTimestamp
from src.renamer import (
    HISTORY_FILENAME,
    TEMP_PREFIX,
    build_plan,
    execute_plan,
    undo_last_run,
)
from src.transformer import compile_pattern, transform_stem


class RegexRenamerTestCase(unittest.TestCase):
    """Covers regex transformation, EXIF reading, empty-name rescue/block, collisions, 2-phase rename, fault tolerance, and undo."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _touch(
        self,
        name: str,
        content: str = "data",
        mtime: float | None = None,
    ) -> Path:
        path = self.root / name
        path.write_text(content, encoding="utf-8")
        if mtime is not None:
            os.utime(path, (mtime, mtime))
        return path

    def _create_jpg_with_exif(
        self,
        name: str,
        exif_date: str,
        mtime: float | None = None,
    ) -> Path:
        """Create a real JPEG file with EXIF DateTimeOriginal (tag 36867)."""
        path = self.root / name
        img = Image.new("RGB", (16, 16), color=(120, 180, 200))
        exif = img.getexif()
        exif[36867] = exif_date
        img.save(path, format="JPEG", exif=exif.tobytes())
        if mtime is not None:
            os.utime(path, (mtime, mtime))
        return path

    def test_regex_with_capture_groups_preserves_extension(self) -> None:
        """RF-01: Clean anime/series filenames using capture groups while preserving .mkv."""
        self._touch("[Fansub]_One_Piece_042_[1080p].mkv")

        plan = build_plan(
            self.root,
            pattern=r"^\[.*?\]_(.+?)_(\d+)_\[.*?\]$",
            replacement=r"\1 - E\2",
            dry_run=False,
        )
        result = execute_plan(plan)

        self.assertEqual(len(result.succeeded), 1)
        self.assertTrue((self.root / "One_Piece - E042.mkv").exists())

    def test_exif_date_prefix_and_mtime_fallback(self) -> None:
        """RF-02: Photos use EXIF DateTimeOriginal even if mtime differs; non-images fall back to mtime."""
        mtime_2026 = datetime(2026, 12, 1, 10, 0, 0).timestamp()
        self._create_jpg_with_exif(
            "IMG_001.jpg",
            exif_date="2024:07:19 18:45:10",
            mtime=mtime_2026,
        )
        self._touch("clip.mkv", mtime=mtime_2026)

        plan = build_plan(self.root, add_date_prefix=True, dry_run=False)
        result = execute_plan(plan)

        self.assertEqual(len(result.succeeded), 2)
        self.assertTrue((self.root / "2024-07-19_IMG_001.jpg").exists())
        self.assertTrue((self.root / "2026-12-01_clip.mkv").exists())

        sources = {action.source.name: action.date_source for action in result.succeeded}
        self.assertEqual(sources["IMG_001.jpg"], "exif")
        self.assertEqual(sources["clip.mkv"], "mtime")

    def test_empty_name_rescued_with_metadata_without_duplicating_prefix(self) -> None:
        """RF-03a: When regex erases the full stem, rescue with EXIF/mtime date once."""
        self._create_jpg_with_exif("TEMP_123.jpg", exif_date="2025:03:08 09:15:30")

        plan = build_plan(
            self.root,
            pattern=r".+",
            replacement="",
            add_date_prefix=True,
            dry_run=False,
        )
        result = execute_plan(plan)

        self.assertEqual(len(result.succeeded), 1)
        self.assertTrue(result.succeeded[0].rescued_from_empty)
        self.assertTrue((self.root / "2025-03-08_091530.jpg").exists())

    def test_empty_name_without_metadata_and_invalid_chars_are_blocked(self) -> None:
        """RF-03b/c: Empty stem with no timestamp or forbidden OS chars are blocked safely."""
        pattern_all = compile_pattern(r".+")
        no_ts = FileTimestamp(dt=None, source="none")

        blocked_empty = transform_stem("archivo", pattern_all, "", no_ts)
        self.assertTrue(blocked_empty.is_blocked)

        blocked_chars = transform_stem("archivo", pattern_all, "bad:name*", no_ts)
        self.assertTrue(blocked_chars.is_blocked)

        blocked_reserved = transform_stem("archivo", pattern_all, "CON", no_ts)
        self.assertTrue(blocked_reserved.is_blocked)

    def test_collision_resolution_level1_timestamp_and_level2_counter(self) -> None:
        """RF-04: Colliding files differentiate by timestamp first, then by (1) if same second."""
        ts_a = datetime(2026, 11, 10, 12, 0, 1).timestamp()
        ts_b = datetime(2026, 11, 10, 12, 0, 2).timestamp()

        self._touch("[SubA]_Cap01.mkv", content="A", mtime=ts_a)
        self._touch("[SubB]_Cap01.mkv", content="B", mtime=ts_b)
        self._touch("[SubC]_Cap01.mkv", content="C", mtime=ts_b)  # same second as SubB

        plan = build_plan(self.root, pattern=r"^\[.*?\]_", replacement="", dry_run=False)
        result = execute_plan(plan)

        self.assertEqual(len(result.succeeded), 3)
        self.assertEqual((self.root / "Cap01.mkv").read_text(), "A")
        self.assertEqual((self.root / "Cap01_20261110_120002.mkv").read_text(), "B")
        self.assertEqual((self.root / "Cap01_20261110_120002 (1).mkv").read_text(), "C")

        strategies = [a.collision_resolved_by for a in plan.actions]
        self.assertEqual(strategies, ["none", "timestamp", "counter"])

    def test_two_phase_shift_rename_and_undo(self) -> None:
        """RF-05 & RF-06: Chain shift ep1 -> ep2 and ep2 -> ep3 works and reverts cleanly."""
        self._touch("ep1.mkv", content="episode-one")
        self._touch("ep2.mkv", content="episode-two")

        # Shift ep1 -> ep2, ep2 -> ep3 by replacing digit with next using a helper plan
        self._touch("a.txt", content="from-a")
        self._touch("b.txt", content="from-b")
        # Swap a.txt <-> b.txt using regex on a single-char filename? Even simpler: shift 1->2, 2->3?
        # Let's test a real chain shift with regex: strip leading '0' from 01 -> 1 while 1 -> 1x isn't needed;
        # Using pattern `^ep1$` doesn't shift both, so test `^0` removal: `00ep.mkv -> 0ep.mkv` and `0ep.mkv -> ep.mkv`!
        (self.root / "ep1.mkv").unlink()
        (self.root / "ep2.mkv").unlink()
        (self.root / "a.txt").unlink()
        (self.root / "b.txt").unlink()

        self._touch("00ep.mkv", content="first")
        self._touch("0ep.mkv", content="second")

        plan = build_plan(self.root, pattern=r"^0", replacement="", dry_run=False)
        result = execute_plan(plan)

        self.assertEqual(len(result.succeeded), 2)
        self.assertEqual(len(result.failed), 0)
        self.assertEqual((self.root / "0ep.mkv").read_text(), "first")
        self.assertEqual((self.root / "ep.mkv").read_text(), "second")
        self.assertTrue((self.root / HISTORY_FILENAME).exists())

        undo = undo_last_run(self.root)
        self.assertEqual(undo.restored_count, 2)
        self.assertEqual((self.root / "00ep.mkv").read_text(), "first")
        self.assertEqual((self.root / "0ep.mkv").read_text(), "second")
        self.assertFalse((self.root / HISTORY_FILENAME).exists())

    def test_fault_tolerance_when_one_file_is_locked_in_phase1(self) -> None:
        """Phase 1 lock skips only the locked file; dependent Phase 2 file rolls back so no temp files remain."""
        # Chain: 00ep.mkv -> 0ep.mkv, 0ep.mkv -> ep.mkv, plus independent [Tag]_ok.txt -> ok.txt
        self._touch("00ep.mkv", content="first")
        self._touch("0ep.mkv", content="locked-in-vlc")
        self._touch("0ok.txt", content="independent")

        plan = build_plan(self.root, pattern=r"^0", replacement="", dry_run=False)
        self.assertEqual(plan.total_to_rename, 3)

        original_rename = Path.rename

        def flaky_rename(self_path: Path, target: Path) -> Path:
            if self_path.name == "0ep.mkv":
                raise PermissionError("Simulated VLC file lock")
            return original_rename(self_path, target)

        with patch.object(Path, "rename", flaky_rename):
            result = execute_plan(plan)

        # Independent file succeeded; locked file failed in Phase 1; dependent file rolled back in Phase 2
        self.assertEqual([a.destination.name for a in result.succeeded], ["ok.txt"])
        self.assertEqual(len(result.failed), 2)

        phases = {f.action.source.name: (f.phase, f.rolled_back) for f in result.failed}
        self.assertEqual(phases["0ep.mkv"], ("phase1_temp", False))
        self.assertEqual(phases["00ep.mkv"], ("phase2_final", True))

        # Crucial invariant: zero temporary files left behind and original contents intact
        leftover_temps = [p for p in self.root.iterdir() if p.name.startswith(TEMP_PREFIX)]
        self.assertEqual(leftover_temps, [])
        self.assertEqual((self.root / "00ep.mkv").read_text(), "first")
        self.assertEqual((self.root / "0ep.mkv").read_text(), "locked-in-vlc")
        self.assertEqual((self.root / "ok.txt").read_text(), "independent")

    def test_dry_run_and_cli_exit_codes(self) -> None:
        """RF-06: Dry-run touches nothing; invalid regex returns exit code 1."""
        self._touch("[Raw]_video.mp4")

        exit_ok = main(
            [str(self.root), "-p", r"^\[.*?\]_", "-r", "", "--dry-run"]
        )
        self.assertEqual(exit_ok, 0)
        self.assertTrue((self.root / "[Raw]_video.mp4").exists())
        self.assertFalse((self.root / "video.mp4").exists())

        exit_bad_regex = main([str(self.root), "-p", "[unclosed", "--dry-run"])
        self.assertEqual(exit_bad_regex, 1)


if __name__ == "__main__":
    unittest.main()

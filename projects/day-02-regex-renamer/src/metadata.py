"""Timestamp extraction from image EXIF metadata with filesystem mtime fallback."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from .models import FileTimestamp

# Standard EXIF tag IDs for photo capture timestamps
EXIF_SUB_IFD_TAG = 0x8769
EXIF_DATETIME_ORIGINAL = 36867
EXIF_DATETIME_DIGITIZED = 36868
EXIF_DATETIME = 306

# Extensions worth attempting to open with Pillow for EXIF reading
EXIF_CANDIDATE_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".jpg",
        ".jpeg",
        ".tif",
        ".tiff",
        ".webp",
        ".png",
    }
)


def _parse_exif_datetime(raw_value: object) -> datetime | None:
    """Parse standard EXIF date strings such as '2025:06:10 14:32:05'."""
    if not isinstance(raw_value, str):
        return None
    cleaned = raw_value.strip().strip("\x00")
    if not cleaned:
        return None

    for fmt in ("%Y:%m:%d %H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y:%m:%d"):
        try:
            return datetime.strptime(cleaned, fmt)
        except ValueError:
            continue
    return None


def _read_exif_timestamp(file_path: Path) -> datetime | None:
    """
    Attempt to extract capture datetime from an image's EXIF tags via Pillow.
    Returns None gracefully if Pillow is unavailable or the file has no valid EXIF.
    """
    if file_path.suffix.lower() not in EXIF_CANDIDATE_EXTENSIONS:
        return None

    try:
        from PIL import Image
    except ImportError:
        return None

    try:
        with Image.open(file_path) as img:
            exif = img.getexif()
            if not exif:
                return None

            # Modern Pillow stores DateTimeOriginal inside the Exif sub-IFD (0x8769)
            exif_sub_ifd = exif.get_ifd(EXIF_SUB_IFD_TAG) or {}

            candidate_values = (
                exif_sub_ifd.get(EXIF_DATETIME_ORIGINAL),
                exif_sub_ifd.get(EXIF_DATETIME_DIGITIZED),
                exif.get(EXIF_DATETIME_ORIGINAL),
                exif.get(EXIF_DATETIME),
            )

            for raw in candidate_values:
                parsed = _parse_exif_datetime(raw)
                if parsed is not None:
                    return parsed
    except Exception:
        # Corrupt images, non-image files with .jpg extension, or unreadable headers
        return None

    return None


def extract_file_timestamp(file_path: Path) -> FileTimestamp:
    """
    Return the best available timestamp for `file_path`:
    1. Image EXIF capture date (source='exif')
    2. Filesystem last modification time (source='mtime')
    3. No timestamp available (source='none')
    """
    exif_dt = _read_exif_timestamp(file_path)
    if exif_dt is not None:
        return FileTimestamp(dt=exif_dt, source="exif")

    try:
        mtime = file_path.stat().st_mtime
        return FileTimestamp(dt=datetime.fromtimestamp(mtime), source="mtime")
    except OSError:
        return FileTimestamp(dt=None, source="none")

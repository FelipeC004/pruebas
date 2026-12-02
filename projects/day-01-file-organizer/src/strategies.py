"""Classification strategies for grouping files by category, extension, or date."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from .models import DateFormatMode, OrganizeMode

# Extensions associated with incomplete/active browser or torrent downloads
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

# Semantic categories for common file extensions in a Downloads folder
CATEGORY_MAP: dict[str, frozenset[str]] = {
    "Images": frozenset(
        {
            ".jpg",
            ".jpeg",
            ".png",
            ".gif",
            ".webp",
            ".svg",
            ".bmp",
            ".ico",
            ".tiff",
            ".heic",
            ".avif",
        }
    ),
    "Documents": frozenset(
        {
            ".pdf",
            ".doc",
            ".docx",
            ".txt",
            ".rtf",
            ".odt",
            ".xls",
            ".xlsx",
            ".ppt",
            ".pptx",
            ".md",
            ".epub",
        }
    ),
    "Archives": frozenset(
        {
            ".zip",
            ".rar",
            ".7z",
            ".tar",
            ".gz",
            ".bz2",
            ".xz",
            ".tgz",
            ".iso",
        }
    ),
    "Audio": frozenset(
        {
            ".mp3",
            ".wav",
            ".flac",
            ".aac",
            ".ogg",
            ".m4a",
            ".wma",
        }
    ),
    "Video": frozenset(
        {
            ".mp4",
            ".mkv",
            ".avi",
            ".mov",
            ".wmv",
            ".webm",
            ".flv",
            ".m4v",
        }
    ),
    "Code": frozenset(
        {
            ".py",
            ".js",
            ".ts",
            ".tsx",
            ".jsx",
            ".html",
            ".css",
            ".java",
            ".c",
            ".cpp",
            ".cs",
            ".go",
            ".rs",
            ".php",
            ".rb",
            ".sh",
            ".ps1",
            ".bat",
        }
    ),
    "Data": frozenset(
        {
            ".json",
            ".csv",
            ".xml",
            ".yaml",
            ".yml",
            ".sql",
            ".sqlite",
            ".db",
            ".parquet",
            ".toml",
            ".ini",
        }
    ),
    "Executables": frozenset(
        {
            ".exe",
            ".msi",
            ".dmg",
            ".pkg",
            ".deb",
            ".rpm",
            ".apk",
            ".appimage",
        }
    ),
    "Fonts": frozenset(
        {
            ".ttf",
            ".otf",
            ".woff",
            ".woff2",
        }
    ),
}

# Precomputed reverse lookup: extension -> category name
EXTENSION_TO_CATEGORY: dict[str, str] = {
    ext: category
    for category, extensions in CATEGORY_MAP.items()
    for ext in extensions
}

DEFAULT_CATEGORY = "Others"
NO_EXTENSION_FOLDER = "no-extension"


def is_in_progress_download(file_path: Path) -> bool:
    """Return True if the file extension indicates an active/incomplete download."""
    return file_path.suffix.lower() in IN_PROGRESS_EXTENSIONS


def classify_by_category(file_path: Path) -> str:
    """Return the semantic category folder for a file based on its extension."""
    ext = file_path.suffix.lower()
    if not ext:
        return DEFAULT_CATEGORY
    return EXTENSION_TO_CATEGORY.get(ext, DEFAULT_CATEGORY)


def classify_by_extension(file_path: Path) -> str:
    """Return a normalized lowercase extension folder name (or 'no-extension')."""
    ext = file_path.suffix.lower().lstrip(".")
    return ext if ext else NO_EXTENSION_FOLDER


def classify_by_date(
    file_path: Path,
    date_granularity: DateFormatMode = "month",
) -> str:
    """Return a date folder ('YYYY-MM' or 'YYYY-MM-DD') based on file modification time."""
    mtime = file_path.stat().st_mtime
    dt = datetime.fromtimestamp(mtime)
    if date_granularity == "day":
        return dt.strftime("%Y-%m-%d")
    return dt.strftime("%Y-%m")


def resolve_group_folder(
    file_path: Path,
    mode: OrganizeMode,
    date_granularity: DateFormatMode = "month",
) -> str:
    """Dispatch file classification according to the selected organization mode."""
    if mode == "category":
        return classify_by_category(file_path)
    if mode == "extension":
        return classify_by_extension(file_path)
    if mode == "date":
        return classify_by_date(file_path, date_granularity=date_granularity)
    raise ValueError(f"Unsupported organization mode: {mode}")

"""Pure filename transformation logic: regex substitution, date prefix, rescue, and validation."""

from __future__ import annotations

import re

from .models import FileTimestamp, TransformResult

# Characters forbidden in Windows filenames (plus ASCII control chars 0x00-0x1F)
INVALID_FILENAME_CHARS_RE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')

# Reserved device names in Windows that cannot be used as file stems
WINDOWS_RESERVED_NAMES: frozenset[str] = frozenset(
    {
        "CON",
        "PRN",
        "AUX",
        "NUL",
        *(f"COM{i}" for i in range(1, 10)),
        *(f"LPT{i}" for i in range(1, 10)),
    }
)


def compile_pattern(pattern: str, ignore_case: bool = False) -> re.Pattern[str]:
    """Compile a user-provided regex pattern with a clear error if syntax is invalid."""
    flags = re.IGNORECASE if ignore_case else 0
    try:
        return re.compile(pattern, flags=flags)
    except re.error as exc:
        raise ValueError(f"Expresión regular inválida '{pattern}': {exc}") from exc


def validate_stem(stem: str) -> str | None:
    """
    Validate that a filename stem is safe for the OS filesystem.
    Returns an error reason string if invalid, or None if valid.
    """
    if not stem or not stem.strip() or stem.strip(".") == "":
        return "el nombre resultante está vacío o contiene solo puntos"

    if INVALID_FILENAME_CHARS_RE.search(stem):
        return 'el nombre contiene caracteres prohibidos (< > : " / \\ | ? *)'

    if stem.endswith(" ") or stem.endswith("."):
        return "en Windows un nombre de archivo no puede terminar en espacio o punto"

    if stem.upper() in WINDOWS_RESERVED_NAMES:
        return f"'{stem}' es un nombre reservado del sistema en Windows"

    return None


def transform_stem(
    original_stem: str,
    compiled_pattern: re.Pattern[str] | None,
    replacement: str,
    timestamp: FileTimestamp,
    add_date_prefix: bool = False,
    date_prefix_format: str = "%Y-%m-%d_",
) -> TransformResult:
    """
    Compute the transformed filename stem without touching the filesystem.

    Rules:
    1. Apply regex substitution (if a pattern was given) and trim surrounding spaces.
    2. If the resulting stem is empty, try to rescue it using `timestamp.dt`.
       If no timestamp is available, block the rename safely.
    3. If `add_date_prefix` is True (and not already rescued with timestamp), prepend date.
    4. Validate OS filename safety; block if invalid characters or reserved names appear.
    """
    candidate = original_stem
    if compiled_pattern is not None:
        try:
            candidate = compiled_pattern.sub(replacement, candidate)
        except re.error as exc:
            return TransformResult(
                new_stem=None,
                blocked_reason=f"error en el patrón de reemplazo '{replacement}': {exc}",
            )

    candidate = candidate.strip()
    rescued = False

    if not candidate or candidate.strip(".") == "":
        if timestamp.dt is not None:
            candidate = timestamp.dt.strftime("%Y-%m-%d_%H%M%S")
            rescued = True
        else:
            return TransformResult(
                new_stem=None,
                blocked_reason="nombre vacío tras aplicar regex y sin metadatos de fecha disponibles",
            )

    if add_date_prefix and not rescued and timestamp.dt is not None:
        prefix = timestamp.dt.strftime(date_prefix_format)
        if not candidate.startswith(prefix):
            candidate = f"{prefix}{candidate}"

    validation_error = validate_stem(candidate)
    if validation_error is not None:
        return TransformResult(
            new_stem=None,
            rescued_from_empty=rescued,
            blocked_reason=validation_error,
        )

    return TransformResult(new_stem=candidate, rescued_from_empty=rescued)

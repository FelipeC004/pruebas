"""Command-line interface for Day 02 — Regex Bulk Renamer."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .models import ExecutionResult, RenameAction, UndoResult
from .renamer import build_plan, execute_plan, undo_last_run


def _format_action_tags(action: RenameAction) -> str:
    tags: list[str] = []
    if action.date_source == "exif":
        tags.append("EXIF")
    if action.rescued_from_empty:
        tags.append(f"rescatado con fecha:{action.date_source}")
    if action.collision_resolved_by == "timestamp":
        tags.append("colisión -> fecha")
    elif action.collision_resolved_by == "counter":
        tags.append("colisión -> contador")
    return f" [{' | '.join(tags)}]" if tags else ""


def _format_execution_report(result: ExecutionResult) -> str:
    plan = result.plan
    mode_tag = "[DRY-RUN / SIMULACIÓN]" if plan.dry_run else "[EJECUTADO]"

    lines: list[str] = [
        f"=== Regex Bulk Renamer {mode_tag} ===",
        f"Directorio           : {plan.target_dir}",
        f"Patrón Regex         : {plan.pattern or '(ninguno)'}",
        f"Reemplazo            : {plan.replacement!r}",
        f"Archivos a renombrar : {plan.total_to_rename}",
        f"Colisiones resueltas : {plan.total_collisions_resolved}",
        f"Bloqueados           : {plan.total_blocked}",
        f"Omitidos / Sin cambio: {len(plan.skipped) - plan.total_blocked}",
        "",
    ]

    if plan.dry_run:
        if plan.actions:
            lines.append("Renombrados planeados:")
            for action in plan.actions:
                tags = _format_action_tags(action)
                lines.append(
                    f"  - {action.source.name}  -->  {action.destination.name}{tags}"
                )
            lines.append("")
        else:
            lines.append("No hay archivos elegibles para renombrar.")
            lines.append("")
    else:
        if result.succeeded:
            lines.append(f"Renombrados completados ({len(result.succeeded)}):")
            for action in result.succeeded:
                tags = _format_action_tags(action)
                lines.append(
                    f"  - {action.source.name}  -->  {action.destination.name}{tags}"
                )
            lines.append("")
        elif not result.failed:
            lines.append("No se realizaron cambios en disco.")
            lines.append("")

        if result.failed:
            lines.append(f"Errores durante la ejecución ({len(result.failed)}):")
            for err in result.failed:
                rb = " [revertido a original]" if err.rolled_back else ""
                lines.append(
                    f"  ! {err.action.source.name} ({err.phase}): {err.reason}{rb}"
                )
            lines.append("")

    blocked = [item for item in plan.skipped if item.status == "blocked"]
    if blocked:
        lines.append("Archivos bloqueados (no modificados):")
        for item in blocked:
            lines.append(f"  ! {item.path.name} -> {item.reason}")
        lines.append("")

    other_skipped = [item for item in plan.skipped if item.status != "blocked"]
    if other_skipped:
        lines.append("Archivos omitidos / sin cambios:")
        for item in other_skipped:
            lines.append(f"  - {item.path.name} ({item.reason})")
        lines.append("")

    if plan.dry_run and plan.actions:
        lines.append("Tip: Quitá --dry-run para aplicar estos cambios en disco.")

    return "\n".join(lines)


def _format_undo_report(result: UndoResult) -> str:
    lines: list[str] = [
        "=== Regex Bulk Renamer [UNDO COMPLETADO] ===",
        f"Directorio          : {result.target_dir}",
        f"Archivos restaurados: {result.restored_count}",
    ]
    if result.missing_files:
        lines.append(f"Archivos faltantes  : {len(result.missing_files)}")
        for missing in result.missing_files:
            lines.append(f"  - {missing.name}")
    if result.skipped_conflicts:
        lines.append(f"Conflictos al revertir: {len(result.skipped_conflicts)}")
        for conflict in result.skipped_conflicts:
            lines.append(f"  ! {conflict.name}")
    return "\n".join(lines)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="regex-renamer",
        description=(
            "Renombrador masivo de archivos con Regex, prefijos de fecha EXIF/mtime, "
            "simulación --dry-run, tolerancia a fallos en 2 fases y --undo."
        ),
    )
    parser.add_argument(
        "directory",
        type=Path,
        help="Ruta a la carpeta cuyos archivos se quieren renombrar.",
    )
    parser.add_argument(
        "-p",
        "--pattern",
        default=None,
        help="Patrón Regex aplicado al nombre base (sin tocar la extensión).",
    )
    parser.add_argument(
        "-r",
        "--replace",
        default="",
        help="Texto de reemplazo (soporta grupos como \\1, \\2). Por defecto borra la coincidencia.",
    )
    parser.add_argument(
        "-i",
        "--ignore-case",
        action="store_true",
        help="Ignorar mayúsculas/minúsculas al evaluar la Regex.",
    )
    parser.add_argument(
        "--date-prefix",
        action="store_true",
        help="Agregar prefijo de fecha usando metadatos EXIF (o mtime como respaldo).",
    )
    parser.add_argument(
        "--date-format",
        default="%Y-%m-%d_",
        help="Formato strftime para --date-prefix (por defecto: '%%Y-%%m-%%d_').",
    )
    parser.add_argument(
        "--include-hidden",
        action="store_true",
        help="Incluir archivos ocultos (que empiezan con '.').",
    )
    parser.add_argument(
        "-n",
        "--dry-run",
        action="store_true",
        help="Simular renombrados sin modificar ningún archivo en disco.",
    )
    parser.add_argument(
        "--undo",
        action="store_true",
        help="Revertir el último lote de renombrados ejecutado en esa carpeta.",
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
            pattern=args.pattern,
            replacement=args.replace,
            dry_run=args.dry_run,
            ignore_case=args.ignore_case,
            add_date_prefix=args.date_prefix,
            date_prefix_format=args.date_format,
            include_hidden=args.include_hidden,
        )
        exec_result = execute_plan(plan)
        print(_format_execution_report(exec_result))
        return 0
    except (FileNotFoundError, NotADirectoryError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

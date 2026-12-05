/** Command-line interface for Day 03 — Duplicate File Finder. */

import { parseArgs } from "node:util";
import {
  analyzeDuplicates,
  moveDuplicatesToQuarantine,
  undoQuarantine,
} from "./quarantine.ts";
import { QUARANTINE_DIR_NAME } from "./scanner.ts";
import type {
  DuplicateAnalysis,
  HashAlgorithm,
  KeepPolicy,
  QuarantineExecutionResult,
  UndoQuarantineResult,
} from "./types.ts";

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  const units = ["KB", "MB", "GB", "TB"];
  let value = bytes / 1024;
  let unitIndex = 0;
  while (value >= 1024 && unitIndex < units.length - 1) {
    value /= 1024;
    unitIndex += 1;
  }
  return `${value.toFixed(2)} ${units[unitIndex]}`;
}

function formatAnalysisReport(
  analysis: DuplicateAnalysis,
  quarantineResult?: QuarantineExecutionResult,
): string {
  const { stats, scanResult } = analysis;
  const modeTag = quarantineResult ? "[CUARENTENA APLICADA]" : "[SOLO REPORTE]";

  const lines: string[] = [
    `=== Duplicate File Finder ${modeTag} ===`,
    `Directorio              : ${analysis.rootDir}`,
    `Algoritmo               : ${analysis.algorithm.toUpperCase()}`,
    `Política de retención   : ${analysis.keepPolicy} (desempate: alfabético)`,
    `Archivos escaneados     : ${stats.totalFilesScanned}`,
    `  - Candidatos tamaño   : ${stats.candidatesAfterSizeFilter}`,
    `  - Candidatos 8 KB     : ${stats.candidatesAfterPartialHash}`,
    `  - Hashes completos    : ${stats.fullHashesComputed}`,
    `  - Datos leídos (I/O)  : ${formatBytes(stats.bytesReadForHashing)}`,
    `Omitidos (0B/symlinks)  : ${scanResult.skippedEmpty} vacíos, ${scanResult.skippedSymlinks} symlinks, ${scanResult.skippedDirectories} carpetas excluidas`,
    `Grupos duplicados       : ${analysis.groups.length}`,
    `Espacio recuperable     : ${formatBytes(analysis.reclaimableBytes)}`,
    "",
  ];

  if (analysis.groups.length === 0) {
    lines.push("No se encontraron archivos duplicados.");
  } else {
    analysis.groups.forEach((group, idx) => {
      const shortHash = group.hash.slice(0, 12);
      const groupWaste = formatBytes(group.size * group.duplicates.length);
      lines.push(
        `Grupo #${idx + 1} [${shortHash}...] (${formatBytes(group.size)} c/u — recuperable: ${groupWaste})`,
      );
      lines.push(`  [KEEP] ${group.keep.relativePath}`);
      for (const dup of group.duplicates) {
        lines.push(`  [DUP ] ${dup.relativePath}`);
      }
      lines.push("");
    });
  }

  if (quarantineResult) {
    lines.push(
      `Cuarentena (${QUARANTINE_DIR_NAME}/): ${quarantineResult.movedCount} archivo(s) movido(s) (${formatBytes(quarantineResult.reclaimedBytes)}).`,
    );
    if (quarantineResult.failed.length > 0) {
      lines.push(`Errores al mover (${quarantineResult.failed.length}):`);
      for (const err of quarantineResult.failed) {
        lines.push(`  ! ${err.path}: ${err.reason}`);
      }
    }
    lines.push("Tip: Usá --undo para restaurar los archivos desde la cuarentena.");
  } else if (analysis.groups.length > 0) {
    lines.push(
      "Tip: Ningún archivo fue modificado. Agregá --quarantine para mover los duplicados de forma segura.",
    );
  }

  const allErrors = [...scanResult.errors, ...analysis.hashErrors];
  if (allErrors.length > 0) {
    lines.push("");
    lines.push(`Advertencias de lectura (${allErrors.length}):`);
    for (const err of allErrors) {
      lines.push(`  ! ${err.path}: ${err.reason}`);
    }
  }

  return lines.join("\n");
}

function formatUndoReport(result: UndoQuarantineResult): string {
  const lines: string[] = [
    "=== Duplicate File Finder [UNDO COMPLETADO] ===",
    `Directorio           : ${result.rootDir}`,
    `Archivos restaurados : ${result.restoredCount}`,
  ];
  if (result.missingFiles.length > 0) {
    lines.push(`Faltantes en cuarentena: ${result.missingFiles.length}`);
    for (const file of result.missingFiles) {
      lines.push(`  - ${file}`);
    }
  }
  if (result.conflicts.length > 0) {
    lines.push(
      `Conflictos (se conservaron en cuarentena): ${result.conflicts.length}`,
    );
    for (const file of result.conflicts) {
      lines.push(`  ! ${file}`);
    }
  }
  return lines.join("\n");
}

const HELP_TEXT = `Uso: node src/cli.ts <directorio> [opciones]

Opciones:
  -a, --algorithm <sha256|md5>          Algoritmo de hash (por defecto: sha256)
  -k, --keep <shortest|oldest|newest>   Qué copia conservar (por defecto: shortest)
      --min-size <bytes>                Tamaño mínimo a analizar (por defecto: 1)
      --quarantine                      Mover duplicados a .duplicates_quarantine/ (acumulativo)
      --undo                            Restaurar archivos desde .duplicates_quarantine/
  -h, --help                            Mostrar esta ayuda`;

export async function runCli(argv: string[]): Promise<number> {
  let parsed;
  try {
    parsed = parseArgs({
      args: argv,
      allowPositionals: true,
      options: {
        algorithm: { type: "string", short: "a", default: "sha256" },
        keep: { type: "string", short: "k", default: "shortest" },
        "min-size": { type: "string", default: "1" },
        quarantine: { type: "boolean", default: false },
        undo: { type: "boolean", default: false },
        help: { type: "boolean", short: "h", default: false },
      },
    });
  } catch (err) {
    console.error(`Error de argumentos: ${err instanceof Error ? err.message : String(err)}`);
    console.error(HELP_TEXT);
    return 1;
  }

  if (parsed.values.help) {
    console.log(HELP_TEXT);
    return 0;
  }

  const targetDir = parsed.positionals[0];
  if (!targetDir) {
    console.error("Error: Debes indicar la ruta del directorio a escanear.\n");
    console.error(HELP_TEXT);
    return 1;
  }

  try {
    if (parsed.values.undo) {
      const undoResult = await undoQuarantine(targetDir);
      console.log(formatUndoReport(undoResult));
      return 0;
    }

    const algorithm = parsed.values.algorithm as HashAlgorithm;
    if (algorithm !== "sha256" && algorithm !== "md5") {
      throw new Error(`Algoritmo no soportado: '${algorithm}'. Usá 'sha256' o 'md5'.`);
    }

    const keepPolicy = parsed.values.keep as KeepPolicy;
    if (
      keepPolicy !== "shortest" &&
      keepPolicy !== "oldest" &&
      keepPolicy !== "newest"
    ) {
      throw new Error(
        `Política --keep no soportada: '${keepPolicy}'. Usá 'shortest', 'oldest' o 'newest'.`,
      );
    }

    const minSizeBytes = Number(parsed.values["min-size"]);
    if (!Number.isInteger(minSizeBytes) || minSizeBytes < 0) {
      throw new Error(`--min-size debe ser un entero >= 0 (recibido: '${parsed.values["min-size"]}').`);
    }

    const analysis = await analyzeDuplicates(targetDir, {
      algorithm,
      keepPolicy,
      minSizeBytes,
    });

    if (parsed.values.quarantine) {
      const qResult = await moveDuplicatesToQuarantine(analysis);
      console.log(formatAnalysisReport(analysis, qResult));
      return 0;
    }

    console.log(formatAnalysisReport(analysis));
    return 0;
  } catch (err) {
    console.error(`Error: ${err instanceof Error ? err.message : String(err)}`);
    return 1;
  }
}

// Execute only when invoked directly from the command line
const isMainModule =
  process.argv[1] !== undefined &&
  import.meta.url.endsWith(
    process.argv[1].replace(/\\/g, "/").split("/").pop() ?? "",
  );

if (isMainModule) {
  const code = await runCli(process.argv.slice(2));
  process.exit(code);
}

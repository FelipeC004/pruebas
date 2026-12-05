/** Retention selection, accumulative quarantine, and safe undo restoration. */

import {
  copyFile,
  lstat,
  mkdir,
  readdir,
  readFile,
  rename,
  rmdir,
  unlink,
  writeFile,
} from "node:fs/promises";
import path from "node:path";
import { findDuplicateClusters } from "./hasher.ts";
import { QUARANTINE_DIR_NAME, scanDirectory, type ScanOptions } from "./scanner.ts";
import type {
  DuplicateAnalysis,
  DuplicateGroup,
  FileEntry,
  HashAlgorithm,
  KeepPolicy,
  QuarantineExecutionResult,
  QuarantineManifest,
  QuarantineRecord,
  ScanError,
  UndoQuarantineResult,
} from "./types.ts";

export const MANIFEST_FILENAME = "manifest.json";

export interface AnalyzeOptions extends ScanOptions {
  algorithm?: HashAlgorithm;
  keepPolicy?: KeepPolicy;
}

/**
 * Deterministic comparator:
 * - "shortest": shorter relative path first, then alphabetical (lexicographical)
 * - "oldest": earlier mtimeMs first, then shortest path, then alphabetical
 * - "newest": later mtimeMs first, then shortest path, then alphabetical
 */
export function compareByKeepPolicy(
  a: FileEntry,
  b: FileEntry,
  policy: KeepPolicy,
): number {
  if (policy === "oldest" && a.mtimeMs !== b.mtimeMs) {
    return a.mtimeMs - b.mtimeMs;
  }
  if (policy === "newest" && a.mtimeMs !== b.mtimeMs) {
    return b.mtimeMs - a.mtimeMs;
  }

  if (a.relativePath.length !== b.relativePath.length) {
    return a.relativePath.length - b.relativePath.length;
  }

  if (a.relativePath < b.relativePath) return -1;
  if (a.relativePath > b.relativePath) return 1;
  return 0;
}

/** Run the full scan + 3-stage hash pipeline and pick which copy to keep per group. */
export async function analyzeDuplicates(
  targetDir: string,
  options: AnalyzeOptions = {},
): Promise<DuplicateAnalysis> {
  const algorithm: HashAlgorithm = options.algorithm ?? "sha256";
  const keepPolicy: KeepPolicy = options.keepPolicy ?? "shortest";

  const scanResult = await scanDirectory(targetDir, options);
  const hashOutput = await findDuplicateClusters(scanResult.files, algorithm);

  const groups: DuplicateGroup[] = hashOutput.clusters.map((cluster) => {
    const sorted = [...cluster.files].sort((a, b) =>
      compareByKeepPolicy(a, b, keepPolicy),
    );
    return {
      hash: cluster.hash,
      algorithm,
      size: cluster.size,
      keep: sorted[0],
      duplicates: sorted.slice(1),
    };
  });

  // Sort groups by highest reclaimable space first, then hash for deterministic display
  groups.sort((a, b) => {
    const wasteA = a.size * a.duplicates.length;
    const wasteB = b.size * b.duplicates.length;
    if (wasteA !== wasteB) return wasteB - wasteA;
    return a.hash < b.hash ? -1 : a.hash > b.hash ? 1 : 0;
  });

  const reclaimableBytes = groups.reduce(
    (sum, g) => sum + g.size * g.duplicates.length,
    0,
  );

  return {
    rootDir: scanResult.rootDir,
    algorithm,
    keepPolicy,
    groups,
    stats: hashOutput.stats,
    scanResult,
    hashErrors: hashOutput.errors,
    reclaimableBytes,
  };
}

async function pathExists(filePath: string): Promise<boolean> {
  try {
    await lstat(filePath);
    return true;
  } catch {
    return false;
  }
}

async function moveFileSafe(src: string, dst: string): Promise<void> {
  await mkdir(path.dirname(dst), { recursive: true });
  try {
    await rename(src, dst);
  } catch (err) {
    const code = (err as NodeJS.ErrnoException).code;
    if (code === "EXDEV") {
      await copyFile(src, dst);
      await unlink(src);
      return;
    }
    throw err;
  }
}

async function resolveQuarantineRelativePath(
  quarantineDir: string,
  desiredRelPosix: string,
): Promise<{ absPath: string; relPosix: string }> {
  const normalizedParts = desiredRelPosix.split("/");
  const desiredAbs = path.join(quarantineDir, ...normalizedParts);

  if (!(await pathExists(desiredAbs))) {
    return { absPath: desiredAbs, relPosix: desiredRelPosix };
  }

  const parsed = path.posix.parse(desiredRelPosix);
  let counter = 1;
  while (true) {
    const candidateName = `${parsed.name} (${counter})${parsed.ext}`;
    const candidateRel = parsed.dir
      ? `${parsed.dir}/${candidateName}`
      : candidateName;
    const candidateAbs = path.join(quarantineDir, ...candidateRel.split("/"));
    if (!(await pathExists(candidateAbs))) {
      return { absPath: candidateAbs, relPosix: candidateRel };
    }
    counter += 1;
  }
}

async function readExistingManifest(
  manifestPath: string,
): Promise<QuarantineManifest | null> {
  if (!(await pathExists(manifestPath))) {
    return null;
  }
  const raw = await readFile(manifestPath, "utf-8");
  return JSON.parse(raw) as QuarantineManifest;
}

/**
 * Move all detected duplicates into `.duplicates_quarantine/` preserving their relative
 * folder structure. Accumulates into any existing `manifest.json` so earlier batches are
 * never lost.
 */
export async function moveDuplicatesToQuarantine(
  analysis: DuplicateAnalysis,
): Promise<QuarantineExecutionResult> {
  const quarantineDir = path.join(analysis.rootDir, QUARANTINE_DIR_NAME);
  const manifestPath = path.join(quarantineDir, MANIFEST_FILENAME);

  const failed: ScanError[] = [];
  const newRecords: QuarantineRecord[] = [];
  let movedCount = 0;
  let reclaimedBytes = 0;

  if (analysis.groups.length === 0) {
    return { quarantineDir, movedCount: 0, reclaimedBytes: 0, failed };
  }

  await mkdir(quarantineDir, { recursive: true });
  const existingManifest = await readExistingManifest(manifestPath);

  for (const group of analysis.groups) {
    for (const dup of group.duplicates) {
      try {
        const { absPath, relPosix } = await resolveQuarantineRelativePath(
          quarantineDir,
          dup.relativePath,
        );
        await moveFileSafe(dup.absolutePath, absPath);
        newRecords.push({
          originalRelativePath: dup.relativePath,
          quarantinedRelativePath: relPosix,
          hash: group.hash,
          size: dup.size,
        });
        movedCount += 1;
        reclaimedBytes += dup.size;
      } catch (err) {
        failed.push({
          path: dup.absolutePath,
          reason: err instanceof Error ? err.message : String(err),
        });
      }
    }
  }

  if (newRecords.length > 0) {
    const accumulatedRecords = [
      ...(existingManifest?.records ?? []),
      ...newRecords,
    ];
    const accumulatedBytes = accumulatedRecords.reduce(
      (sum, rec) => sum + rec.size,
      0,
    );

    const updatedManifest: QuarantineManifest = {
      timestamp: new Date().toISOString(),
      algorithm: analysis.algorithm,
      keepPolicy: analysis.keepPolicy,
      totalMoved: accumulatedRecords.length,
      reclaimedBytes: accumulatedBytes,
      records: accumulatedRecords,
    };

    await writeFile(
      manifestPath,
      JSON.stringify(updatedManifest, null, 2),
      "utf-8",
    );
  }

  return { quarantineDir, movedCount, reclaimedBytes, failed };
}

async function pruneEmptyDirs(dir: string, stopAt: string): Promise<void> {
  let current = path.resolve(dir);
  const boundary = path.resolve(stopAt);

  while (current !== boundary && current.startsWith(boundary)) {
    try {
      const items = await readdir(current);
      if (items.length > 0) break;
      await rmdir(current);
      current = path.dirname(current);
    } catch {
      break;
    }
  }
}

/**
 * Restore all quarantined files recorded in `.duplicates_quarantine/manifest.json`
 * back to their original paths. Leaves conflicting files safely in quarantine.
 */
export async function undoQuarantine(
  targetDir: string,
): Promise<UndoQuarantineResult> {
  const rootDir = path.resolve(targetDir);
  const quarantineDir = path.join(rootDir, QUARANTINE_DIR_NAME);
  const manifestPath = path.join(quarantineDir, MANIFEST_FILENAME);

  const manifest = await readExistingManifest(manifestPath);
  if (!manifest) {
    throw new Error(
      `No se encontró historial de cuarentena en ${quarantineDir} (${MANIFEST_FILENAME}).`,
    );
  }

  let restoredCount = 0;
  const missingFiles: string[] = [];
  const conflicts: string[] = [];
  const remainingRecords: QuarantineRecord[] = [];

  // Process in reverse order so most recently quarantined copies restore first
  for (const record of [...manifest.records].reverse()) {
    const quarantinedAbs = path.join(
      quarantineDir,
      ...record.quarantinedRelativePath.split("/"),
    );
    const originalAbs = path.join(
      rootDir,
      ...record.originalRelativePath.split("/"),
    );

    if (!(await pathExists(quarantinedAbs))) {
      missingFiles.push(record.quarantinedRelativePath);
      continue;
    }

    if (await pathExists(originalAbs)) {
      conflicts.push(record.originalRelativePath);
      remainingRecords.push(record);
      continue;
    }

    await moveFileSafe(quarantinedAbs, originalAbs);
    await pruneEmptyDirs(path.dirname(quarantinedAbs), quarantineDir);
    restoredCount += 1;
  }

  if (remainingRecords.length === 0) {
    await unlink(manifestPath).catch(() => undefined);
    // Remove quarantine root folder if now completely empty
    const leftover = await readdir(quarantineDir).catch(() => []);
    if (leftover.length === 0) {
      await rmdir(quarantineDir).catch(() => undefined);
    }
  } else {
    const preserved = remainingRecords.reverse();
    const updatedManifest: QuarantineManifest = {
      ...manifest,
      timestamp: new Date().toISOString(),
      totalMoved: preserved.length,
      reclaimedBytes: preserved.reduce((sum, rec) => sum + rec.size, 0),
      records: preserved,
    };
    await writeFile(
      manifestPath,
      JSON.stringify(updatedManifest, null, 2),
      "utf-8",
    );
  }

  return {
    rootDir,
    restoredCount,
    missingFiles,
    conflicts,
  };
}

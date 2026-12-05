/** Safe iterative recursive directory scanner. */

import { lstat, readdir } from "node:fs/promises";
import path from "node:path";
import type { FileEntry, ScanError, ScanResult } from "./types.ts";

export const QUARANTINE_DIR_NAME = ".duplicates_quarantine";

export const DEFAULT_EXCLUDED_DIRS: ReadonlySet<string> = new Set([
  ".git",
  "node_modules",
  ".venv",
  "venv",
  "__pycache__",
  QUARANTINE_DIR_NAME,
]);

export interface ScanOptions {
  /** Minimum file size in bytes (default: 1, which skips empty 0-byte files). */
  minSizeBytes?: number;
  /** Additional directory names to ignore during recursive traversal. */
  excludedDirs?: ReadonlySet<string>;
}

function toPosixRelative(rootDir: string, absolutePath: string): string {
  return path.relative(rootDir, absolutePath).split(path.sep).join("/");
}

/**
 * Recursively scan `targetDir` using an explicit stack (no recursion-depth limits).
 * Skips symlinks, technical directories, and files smaller than `minSizeBytes`.
 */
export async function scanDirectory(
  targetDir: string,
  options: ScanOptions = {},
): Promise<ScanResult> {
  const rootDir = path.resolve(targetDir);
  const rootStats = await lstat(rootDir).catch(() => null);

  if (!rootStats) {
    throw new Error(`El directorio no existe: ${rootDir}`);
  }
  if (!rootStats.isDirectory()) {
    throw new Error(`La ruta no es un directorio: ${rootDir}`);
  }

  const minSizeBytes = options.minSizeBytes ?? 1;
  const excludedDirs = options.excludedDirs ?? DEFAULT_EXCLUDED_DIRS;

  const files: FileEntry[] = [];
  const errors: ScanError[] = [];
  let skippedEmpty = 0;
  let skippedSymlinks = 0;
  let skippedDirectories = 0;

  // Iterative DFS stack avoids stack overflow on deeply nested directories
  const stack: string[] = [rootDir];

  while (stack.length > 0) {
    const currentDir = stack.pop()!;

    let entries;
    try {
      entries = await readdir(currentDir, { withFileTypes: true });
    } catch (err) {
      errors.push({
        path: currentDir,
        reason: err instanceof Error ? err.message : String(err),
      });
      continue;
    }

    for (const dirent of entries) {
      const fullPath = path.join(currentDir, dirent.name);

      if (dirent.isSymbolicLink()) {
        skippedSymlinks += 1;
        continue;
      }

      if (dirent.isDirectory()) {
        if (excludedDirs.has(dirent.name)) {
          skippedDirectories += 1;
          continue;
        }
        stack.push(fullPath);
        continue;
      }

      if (!dirent.isFile()) {
        continue;
      }

      let fileStats;
      try {
        fileStats = await lstat(fullPath);
      } catch (err) {
        errors.push({
          path: fullPath,
          reason: err instanceof Error ? err.message : String(err),
        });
        continue;
      }

      // Double-check symlink/file in case filesystem changed between readdir and lstat
      if (fileStats.isSymbolicLink() || !fileStats.isFile()) {
        skippedSymlinks += 1;
        continue;
      }

      if (fileStats.size < minSizeBytes) {
        if (fileStats.size === 0) {
          skippedEmpty += 1;
        }
        continue;
      }

      files.push({
        absolutePath: fullPath,
        relativePath: toPosixRelative(rootDir, fullPath),
        size: fileStats.size,
        mtimeMs: fileStats.mtimeMs,
      });
    }
  }

  return {
    rootDir,
    files,
    skippedEmpty,
    skippedSymlinks,
    skippedDirectories,
    errors,
  };
}

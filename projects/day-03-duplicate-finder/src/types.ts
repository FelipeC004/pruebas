/** Shared TypeScript interfaces and types for Day 03 — Duplicate File Finder. */

export type HashAlgorithm = "sha256" | "md5";

export type KeepPolicy = "shortest" | "oldest" | "newest";

export interface FileEntry {
  /** Absolute path on disk. */
  absolutePath: string;
  /** POSIX-normalized relative path from the scan root (used for deterministic sorting). */
  relativePath: string;
  /** File size in bytes. */
  size: number;
  /** Last modification timestamp in milliseconds. */
  mtimeMs: number;
}

export interface ScanError {
  path: string;
  reason: string;
}

export interface ScanResult {
  rootDir: string;
  files: FileEntry[];
  skippedEmpty: number;
  skippedSymlinks: number;
  skippedDirectories: number;
  errors: ScanError[];
}

export interface DuplicateGroup {
  hash: string;
  algorithm: HashAlgorithm;
  size: number;
  /** Original file selected to remain untouched. */
  keep: FileEntry;
  /** Exact copies marked as duplicates. */
  duplicates: FileEntry[];
}

export interface PipelineStats {
  totalFilesScanned: number;
  candidatesAfterSizeFilter: number;
  candidatesAfterPartialHash: number;
  fullHashesComputed: number;
  bytesReadForHashing: number;
}

export interface DuplicateAnalysis {
  rootDir: string;
  algorithm: HashAlgorithm;
  keepPolicy: KeepPolicy;
  groups: DuplicateGroup[];
  stats: PipelineStats;
  scanResult: ScanResult;
  hashErrors: ScanError[];
  reclaimableBytes: number;
}

export interface QuarantineRecord {
  /** Original relative path inside rootDir. */
  originalRelativePath: string;
  /** Relative path inside .duplicates_quarantine/. */
  quarantinedRelativePath: string;
  /** Hash of the duplicate group for traceability. */
  hash: string;
  size: number;
}

export interface QuarantineManifest {
  timestamp: string;
  algorithm: HashAlgorithm;
  keepPolicy: KeepPolicy;
  totalMoved: number;
  reclaimedBytes: number;
  records: QuarantineRecord[];
}

export interface QuarantineExecutionResult {
  quarantineDir: string;
  movedCount: number;
  reclaimedBytes: number;
  failed: ScanError[];
}

export interface UndoQuarantineResult {
  rootDir: string;
  restoredCount: number;
  missingFiles: string[];
  conflicts: string[];
}

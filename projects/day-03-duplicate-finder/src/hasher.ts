/** 3-stage duplicate detection funnel: Size -> Partial Hash (8 KB) -> Full Streaming Hash (64 KB). */

import { createHash } from "node:crypto";
import { createReadStream } from "node:fs";
import { open } from "node:fs/promises";
import type {
  FileEntry,
  HashAlgorithm,
  PipelineStats,
  ScanError,
} from "./types.ts";

export const PARTIAL_HASH_BYTES = 8 * 1024; // 8 KB
export const STREAM_CHUNK_BYTES = 64 * 1024; // 64 KB

export interface RawDuplicateCluster {
  hash: string;
  size: number;
  files: FileEntry[];
}

export interface HashPipelineOutput {
  clusters: RawDuplicateCluster[];
  stats: PipelineStats;
  errors: ScanError[];
}

/** Read only the first `maxBytes` of a file and compute a fast partial hash. */
export async function computePartialHash(
  filePath: string,
  algorithm: HashAlgorithm,
  maxBytes: number = PARTIAL_HASH_BYTES,
): Promise<{ hash: string; bytesRead: number }> {
  const handle = await open(filePath, "r");
  try {
    const buffer = Buffer.allocUnsafe(maxBytes);
    const { bytesRead } = await handle.read(buffer, 0, maxBytes, 0);
    const slice = buffer.subarray(0, bytesRead);
    const hash = createHash(algorithm).update(slice).digest("hex");
    return { hash, bytesRead };
  } finally {
    await handle.close();
  }
}

/** Stream the entire file in 64 KB chunks so large files never fill RAM. */
export async function computeFullHash(
  filePath: string,
  algorithm: HashAlgorithm,
): Promise<{ hash: string; bytesRead: number }> {
  const hash = createHash(algorithm);
  const stream = createReadStream(filePath, {
    highWaterMark: STREAM_CHUNK_BYTES,
  });

  let bytesRead = 0;
  for await (const chunk of stream) {
    const buf = chunk as Buffer;
    bytesRead += buf.length;
    hash.update(buf);
  }

  return { hash: hash.digest("hex"), bytesRead };
}

/**
 * Run the 3-stage filtering funnel over scanned files:
 * 1. Group by exact file size (0 bytes read).
 * 2. Among size matches, group by hash of the first 8 KB.
 * 3. Among partial-hash matches, compute full streaming hash (or reuse partial hash if file <= 8 KB).
 */
export async function findDuplicateClusters(
  files: FileEntry[],
  algorithm: HashAlgorithm = "sha256",
): Promise<HashPipelineOutput> {
  const errors: ScanError[] = [];
  let bytesReadForHashing = 0;
  let fullHashesComputed = 0;

  // Stage 1: Group by exact byte size
  const bySize = new Map<number, FileEntry[]>();
  for (const file of files) {
    const bucket = bySize.get(file.size);
    if (bucket) {
      bucket.push(file);
    } else {
      bySize.set(file.size, [file]);
    }
  }

  const sizeCandidates: FileEntry[] = [];
  for (const bucket of bySize.values()) {
    if (bucket.length > 1) {
      sizeCandidates.push(...bucket);
    }
  }

  // Stage 2: Group size candidates by partial hash (first 8 KB)
  const byPartial = new Map<string, { partialHash: string; files: FileEntry[] }>();
  for (const file of sizeCandidates) {
    try {
      const { hash, bytesRead } = await computePartialHash(
        file.absolutePath,
        algorithm,
      );
      bytesReadForHashing += bytesRead;
      const key = `${file.size}:${hash}`;
      const existing = byPartial.get(key);
      if (existing) {
        existing.files.push(file);
      } else {
        byPartial.set(key, { partialHash: hash, files: [file] });
      }
    } catch (err) {
      errors.push({
        path: file.absolutePath,
        reason: err instanceof Error ? err.message : String(err),
      });
    }
  }

  let candidatesAfterPartialHash = 0;
  const clusters: RawDuplicateCluster[] = [];

  // Stage 3: Compute full streaming hash only for partial-hash collisions
  for (const { partialHash, files: bucket } of byPartial.values()) {
    if (bucket.length < 2) {
      continue;
    }

    candidatesAfterPartialHash += bucket.length;
    const fileSize = bucket[0].size;

    // Optimization: if the entire file is <= 8 KB, the partial hash IS already the full hash!
    if (fileSize <= PARTIAL_HASH_BYTES) {
      clusters.push({
        hash: partialHash,
        size: fileSize,
        files: bucket,
      });
      continue;
    }

    const byFullHash = new Map<string, FileEntry[]>();
    for (const file of bucket) {
      try {
        const { hash, bytesRead } = await computeFullHash(
          file.absolutePath,
          algorithm,
        );
        fullHashesComputed += 1;
        bytesReadForHashing += bytesRead;

        const matchBucket = byFullHash.get(hash);
        if (matchBucket) {
          matchBucket.push(file);
        } else {
          byFullHash.set(hash, [file]);
        }
      } catch (err) {
        errors.push({
          path: file.absolutePath,
          reason: err instanceof Error ? err.message : String(err),
        });
      }
    }

    for (const [fullHash, matchedFiles] of byFullHash.entries()) {
      if (matchedFiles.length > 1) {
        clusters.push({
          hash: fullHash,
          size: fileSize,
          files: matchedFiles,
        });
      }
    }
  }

  return {
    clusters,
    stats: {
      totalFilesScanned: files.length,
      candidatesAfterSizeFilter: sizeCandidates.length,
      candidatesAfterPartialHash,
      fullHashesComputed,
      bytesReadForHashing,
    },
    errors,
  };
}

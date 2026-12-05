/** Automated test suite for Day 03 — Duplicate File Finder (Node built-in test runner). */

import assert from "node:assert/strict";
import { mkdtemp, mkdir, readFile, rm, stat, writeFile } from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { afterEach, beforeEach, describe, it } from "node:test";
import { runCli } from "../src/cli.ts";
import {
  MANIFEST_FILENAME,
  analyzeDuplicates,
  moveDuplicatesToQuarantine,
  undoQuarantine,
} from "../src/quarantine.ts";
import { QUARANTINE_DIR_NAME } from "../src/scanner.ts";

async function writeRelative(
  rootDir: string,
  relPath: string,
  content: string | Buffer,
): Promise<string> {
  const fullPath = path.join(rootDir, ...relPath.split("/"));
  await mkdir(path.dirname(fullPath), { recursive: true });
  await writeFile(fullPath, content);
  return fullPath;
}

async function exists(filePath: string): Promise<boolean> {
  try {
    await stat(filePath);
    return true;
  } catch {
    return false;
  }
}

describe("Day 03 — Duplicate File Finder", () => {
  let root: string;

  beforeEach(async () => {
    root = await mkdtemp(path.join(os.tmpdir(), "day03-dup-test-"));
  });

  afterEach(async () => {
    await rm(root, { recursive: true, force: true });
  });

  it("RF-01: detects exact duplicates with different names across nested folders", async () => {
    await writeRelative(root, "original.txt", "contenido identico para prueba");
    await writeRelative(
      root,
      "sub/deep/otro_nombre.txt",
      "contenido identico para prueba",
    );
    await writeRelative(root, "distinto.txt", "contenido diferente");

    const analysis = await analyzeDuplicates(root);

    assert.equal(analysis.groups.length, 1);
    assert.equal(analysis.groups[0].keep.relativePath, "original.txt");
    assert.deepEqual(
      analysis.groups[0].duplicates.map((d) => d.relativePath),
      ["sub/deep/otro_nombre.txt"],
    );
  });

  it("RF-02: 3-stage funnel avoids reading unique sizes and avoids full hash when first 8KB differ", async () => {
    // 1. Unique size (25 KB) -> eliminated in Stage 1 (0 bytes hashed)
    await writeRelative(root, "unique.bin", Buffer.alloc(25 * 1024, 0x11));

    // 2. Same size (20 KB), differ in first 8 KB -> eliminated in Stage 2 (no full hash)
    const size20k = 20 * 1024;
    const diffEarlyA = Buffer.alloc(size20k, 0x22);
    const diffEarlyB = Buffer.alloc(size20k, 0x33);
    await writeRelative(root, "early_a.bin", diffEarlyA);
    await writeRelative(root, "early_b.bin", diffEarlyB);

    // 3. Same size (20 KB), identical first 8 KB, differ at byte 15,000 -> caught in Stage 3 (NOT duplicates)
    const lateDiffA = Buffer.alloc(size20k, 0x44);
    const lateDiffB = Buffer.alloc(size20k, 0x44);
    lateDiffB[15_000] = 0x99;
    await writeRelative(root, "late_a.bin", lateDiffA);
    await writeRelative(root, "late_b.bin", lateDiffB);

    // 4. True 20 KB duplicates -> survive all 3 stages
    const dupPayload = Buffer.alloc(size20k, 0x55);
    await writeRelative(root, "dup_1.bin", dupPayload);
    await writeRelative(root, "nested/dup_2.bin", dupPayload);

    const analysis = await analyzeDuplicates(root, { algorithm: "sha256" });

    assert.equal(analysis.stats.totalFilesScanned, 7);
    // unique.bin dropped in Stage 1 -> 6 files enter Stage 2
    assert.equal(analysis.stats.candidatesAfterSizeFilter, 6);
    // early_a & early_b dropped in Stage 2 -> 4 files (late_a, late_b, dup_1, dup_2) enter Stage 3
    assert.equal(analysis.stats.candidatesAfterPartialHash, 4);
    assert.equal(analysis.stats.fullHashesComputed, 4);

    // Only dup_1 and nested/dup_2 are real duplicates
    assert.equal(analysis.groups.length, 1);
    assert.equal(analysis.groups[0].keep.relativePath, "dup_1.bin");
    assert.deepEqual(
      analysis.groups[0].duplicates.map((d) => d.relativePath),
      ["nested/dup_2.bin"],
    );
    assert.equal(analysis.reclaimableBytes, size20k);
  });

  it("RF-03: skips 0-byte files and excluded technical directories (.git, node_modules)", async () => {
    await writeRelative(root, "a/.gitkeep", "");
    await writeRelative(root, "b/.gitkeep", "");
    await writeRelative(root, "keep.txt", "same-body");
    await writeRelative(root, ".git/objects/copy.txt", "same-body");
    await writeRelative(root, "node_modules/pkg/copy.txt", "same-body");

    const analysis = await analyzeDuplicates(root);

    assert.equal(analysis.groups.length, 0);
    assert.equal(analysis.scanResult.skippedEmpty, 2);
    assert.equal(analysis.scanResult.skippedDirectories, 2);
  });

  it("RF-04: keeps shortest relative path and breaks ties alphabetically", async () => {
    const body = "exact duplicate payload";
    await writeRelative(root, "z/deep/copy.bin", body);
    await writeRelative(root, "c.bin", body);
    await writeRelative(root, "a.bin", body);
    await writeRelative(root, "b.bin", body);

    const analysis = await analyzeDuplicates(root, { keepPolicy: "shortest" });

    assert.equal(analysis.groups.length, 1);
    assert.equal(analysis.groups[0].keep.relativePath, "a.bin");
    assert.deepEqual(
      analysis.groups[0].duplicates.map((d) => d.relativePath),
      ["b.bin", "c.bin", "z/deep/copy.bin"],
    );
  });

  it("RF-05a: quarantine preserves relative paths and --undo restores everything cleanly", async () => {
    await writeRelative(root, "doc.txt", "same-doc-content");
    await writeRelative(root, "backup/2026/doc.txt", "same-doc-content");

    const analysis = await analyzeDuplicates(root);
    const qResult = await moveDuplicatesToQuarantine(analysis);

    assert.equal(qResult.movedCount, 1);
    assert.equal(await exists(path.join(root, "doc.txt")), true);
    assert.equal(await exists(path.join(root, "backup", "2026", "doc.txt")), false);
    assert.equal(
      await exists(
        path.join(root, QUARANTINE_DIR_NAME, "backup", "2026", "doc.txt"),
      ),
      true,
    );

    const undo = await undoQuarantine(root);

    assert.equal(undo.restoredCount, 1);
    assert.equal(undo.conflicts.length, 0);
    assert.equal(await exists(path.join(root, "backup", "2026", "doc.txt")), true);
    assert.equal(await exists(path.join(root, QUARANTINE_DIR_NAME)), false);
  });

  it("RF-05b: accumulative quarantine preserves earlier batches without overwriting manifest or files", async () => {
    // Batch 1
    await writeRelative(root, "keep.txt", "payload-1");
    await writeRelative(root, "copies/dup.txt", "payload-1");

    const batch1 = await moveDuplicatesToQuarantine(await analyzeDuplicates(root));
    assert.equal(batch1.movedCount, 1);

    // Batch 2: a brand new duplicate lands at the exact same relative path `copies/dup.txt`
    await writeRelative(root, "copies/dup.txt", "payload-1");
    await writeRelative(root, "copies/extra.txt", "payload-1");

    const batch2 = await moveDuplicatesToQuarantine(await analyzeDuplicates(root));
    assert.equal(batch2.movedCount, 2);

    const manifestPath = path.join(root, QUARANTINE_DIR_NAME, MANIFEST_FILENAME);
    const manifest = JSON.parse(await readFile(manifestPath, "utf-8"));
    assert.equal(manifest.totalMoved, 3);
    assert.equal(manifest.records.length, 3);

    // Undo restores `copies/dup.txt` (most recent) and `copies/extra.txt`; older colliding `copies/dup.txt` stays safely in quarantine
    const undo = await undoQuarantine(root);
    assert.equal(undo.restoredCount, 2);
    assert.deepEqual(undo.conflicts, ["copies/dup.txt"]);
    assert.equal(await exists(path.join(root, "copies", "dup.txt")), true);
    assert.equal(await exists(path.join(root, "copies", "extra.txt")), true);
    // Remaining conflict is still safely tracked in manifest.json
    const remainingManifest = JSON.parse(await readFile(manifestPath, "utf-8"));
    assert.equal(remainingManifest.totalMoved, 1);
  });

  it("CLI scan-only mode leaves files untouched and rejects invalid flags", async () => {
    await writeRelative(root, "a.txt", "hello-cli");
    await writeRelative(root, "b.txt", "hello-cli");

    const okCode = await runCli([root]);
    assert.equal(okCode, 0);
    assert.equal(await exists(path.join(root, "b.txt")), true);
    assert.equal(await exists(path.join(root, QUARANTINE_DIR_NAME)), false);

    const badAlgCode = await runCli([root, "--algorithm", "sha999"]);
    assert.equal(badAlgCode, 1);
  });
});

import { copyFileSync, existsSync, mkdirSync, readFileSync, statSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { probeImage } from './image-probe.ts';

const WIDTH = 1024;
const HEIGHT = 1024;
const MAX_BYTES = 1_048_576;
const ASSET_NAME = 'one-egg-breakfast.jpg';

export type Delivery = {
  outputPath: string;
  format: 'png' | 'jpeg';
  width: number;
  height: number;
  bytes: number;
};

function repositoryRoot(): string {
  return path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
}

function outputDirectory(): string {
  const requested = process.env.MAKEFUN_OUTPUT_DIR;
  return requested && requested.trim() ? path.resolve(requested) : '/output';
}

export function deliverEntry(): Delivery {
  const assetPath = path.join(repositoryRoot(), 'assets', ASSET_NAME);
  if (!existsSync(assetPath)) throw new Error(`missing baked breakfast asset: ${assetPath}`);

  const directory = outputDirectory();
  if (!existsSync(directory)) mkdirSync(directory, { recursive: true });

  const outputPath = path.join(directory, 'entry.png');
  copyFileSync(assetPath, outputPath);

  const bytes = readFileSync(outputPath);
  const facts = probeImage(bytes);
  const byteCount = statSync(outputPath).size;

  if (facts.width !== WIDTH || facts.height !== HEIGHT) {
    throw new Error(`artifact is ${facts.width}x${facts.height}; required ${WIDTH}x${HEIGHT}`);
  }
  if (byteCount > MAX_BYTES) {
    throw new Error(`artifact is ${byteCount} bytes; gate allows ${MAX_BYTES}`);
  }

  return {
    outputPath,
    format: facts.format,
    width: facts.width,
    height: facts.height,
    bytes: byteCount,
  };
}

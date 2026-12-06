#!/usr/bin/env node
import { deliverEntry } from './src/deliver.ts';

try {
  const result = deliverEntry();
  console.log(JSON.stringify({
    status: 'ok',
    output: result.outputPath,
    format: result.format,
    width: result.width,
    height: result.height,
    bytes: result.bytes,
  }));
} catch (error) {
  const message = error instanceof Error ? error.message : String(error);
  console.error(`one-egg-breakfast: ${message}`);
  process.exitCode = 1;
}

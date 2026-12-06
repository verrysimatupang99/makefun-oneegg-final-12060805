export type ImageFacts = {
  format: 'png' | 'jpeg';
  width: number;
  height: number;
};

const PNG_SIGNATURE = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];

function hasPrefix(bytes: Uint8Array, signature: number[]): boolean {
  return signature.every((value, index) => bytes[index] === value);
}

function probePng(bytes: Uint8Array): ImageFacts {
  if (!hasPrefix(bytes, PNG_SIGNATURE)) throw new Error('not a PNG stream');
  if (bytes.length < 33) throw new Error('truncated PNG header');
  const ihdrLength = bytes.readUInt32BE(8);
  const ihdrType = bytes.toString('ascii', 12, 16);
  if (ihdrLength !== 13 || ihdrType !== 'IHDR') throw new Error('PNG does not begin with IHDR');
  return {
    format: 'png',
    width: bytes.readUInt32BE(16),
    height: bytes.readUInt32BE(20),
  };
}

function isStartOfFrame(marker: number): boolean {
  return [0xc0, 0xc1, 0xc2, 0xc3, 0xc5, 0xc6, 0xc7, 0xc9, 0xca, 0xcb, 0xcd, 0xce, 0xcf].includes(marker);
}

function probeJpeg(bytes: Uint8Array): ImageFacts {
  if (bytes[0] !== 0xff || bytes[1] !== 0xd8) throw new Error('not a JPEG stream');
  let offset = 2;
  while (offset + 4 <= bytes.length) {
    if (bytes[offset] !== 0xff) {
      offset += 1;
      continue;
    }
    while (offset < bytes.length && bytes[offset] === 0xff) offset += 1;
    if (offset >= bytes.length) break;
    const marker = bytes[offset];
    offset += 1;
    if (marker === 0xd8 || marker === 0x01 || (marker >= 0xd0 && marker <= 0xd7)) continue;
    if (offset + 2 > bytes.length) break;
    const segmentLength = bytes.readUInt16BE(offset);
    if (segmentLength < 2 || offset + segmentLength > bytes.length) throw new Error('truncated JPEG segment');
    if (isStartOfFrame(marker)) {
      if (segmentLength < 7) throw new Error('truncated JPEG frame header');
      return {
        format: 'jpeg',
        height: bytes.readUInt16BE(offset + 3),
        width: bytes.readUInt16BE(offset + 5),
      };
    }
    offset += segmentLength;
  }
  throw new Error('JPEG frame header not found');
}

export function probeImage(bytes: Uint8Array): ImageFacts {
  if (hasPrefix(bytes, PNG_SIGNATURE)) return probePng(bytes);
  if (bytes[0] === 0xff && bytes[1] === 0xd8) return probeJpeg(bytes);
  throw new Error('artifact is neither PNG nor JPEG');
}

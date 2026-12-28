// Only the observed 512x512 BC1 layout with ten mip levels is supported.
// Writes new files only. The original PCT provides the container metadata.
import { readFileSync, writeFileSync } from 'node:fs';

const [mode, template, output, replacement] = process.argv.slice(2);
if (!template || !output || !['export', 'pack'].includes(mode) ||
    (mode === 'pack') !== Boolean(replacement)) {
  throw Error('Expected export source.pct new.dds OR pack source.pct new.pct edited.dds');
}

const pct = readFileSync(template);
const expected = new Map([[240,10],[241,24],[242,34],[249,44],[250,54],[251,64],[244,174894]]);
let cursor = 0;
for (const [tag, end] of expected) {
  if (pct.readUInt16LE(cursor) !== tag || pct.readUInt32LE(cursor + 2) !== end)
    throw Error('Unsupported PCT section layout');
  cursor = end;
}
if (pct.length !== cursor || pct.toString('latin1',6,10) !== 'TCIP' ||
    pct.readUInt32LE(16) !== 512 || pct.readUInt32LE(20) !== 512 ||
    pct.readUInt32LE(30) !== 12 || pct.readUInt32LE(40) !== 10)
  throw Error('Expected 512x512 format 12 with ten mips');

let offset = 48;
for (let i = 0; i < 10; i++) {
  if (pct.readUInt32LE(70 + 4*i) !== offset) throw Error('Invalid mip offset');
  offset += 8 * Math.max(1, 128 >> i) ** 2;
}
if (offset + 70 !== pct.length) throw Error('Invalid payload length');

const header = Buffer.alloc(128);
header.write('DDS ');
header.writeUInt32LE(124, 4);
header.writeUInt32LE(0xa1007, 8); // linear size, mip count, dimensions, caps, pixel format
header.writeUInt32LE(512, 12);
header.writeUInt32LE(512, 16);
header.writeUInt32LE(131072, 20);
header.writeUInt32LE(10, 28);
header.writeUInt32LE(32, 76);
header.writeUInt32LE(4, 80);
header.write('DXT1', 84);
header.writeUInt32LE(0x401008, 108); // texture, complex, mipmap

let result;
if (mode === 'export') {
  result = Buffer.concat([header, pct.subarray(118)]);
} else {
  const dds = readFileSync(replacement);
  if (dds.length !== 128 + pct.length - 118 || !dds.subarray(0,128).equals(header))
    throw Error('Use the exact exported DDS header and a complete BC1 mip chain');
  result = Buffer.concat([pct.subarray(0,118), dds.subarray(128)]);
}
writeFileSync(output, result, {flag:'wx'});

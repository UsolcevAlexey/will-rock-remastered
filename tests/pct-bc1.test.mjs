import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync, writeFileSync, unlinkSync, rmdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';

test('round trip synthetic BC1 data and reject unsafe outputs', t => {
  const dir = mkdtempSync(join(tmpdir(), 'pct-test-'));
  const [pct, dds, packed] = ['test.pct', 'test.dds', 'out.pct'].map(f => join(dir, f));
  t.after(() => {
    for (const f of [pct, dds, packed]) {
      try { unlinkSync(f); } catch (e) { if (e.code !== 'ENOENT') throw e; }
    }
    rmdirSync(dir);
  });
  const tool = fileURLToPath(new URL('../tools/pct-bc1.mjs', import.meta.url));
  const run = (...args) => spawnSync(process.execPath, [tool, ...args]).status;
  const data = Buffer.alloc(174894);
  let pos = 0;
  for (const [tag, end] of [[240,10],[241,24],[242,34],[249,44],[250,54],[251,64],[244,174894]]) {
    data.writeUInt16LE(tag, pos);
    data.writeUInt32LE(end, pos+2);
    pos = end;
  }
  data.write('TCIP', 6);
  [16,20,30,40].forEach((at,i) => data.writeUInt32LE([512,512,12,10][i],at));
  [48,131120,163888,172080,174128,174640,174768,174800,174808,174816]
    .forEach((offset,i) => data.writeUInt32LE(offset,70+i*4));
  for (let i=118; i<data.length; i++) data[i] = i % 251;
  writeFileSync(pct, data);
  assert.equal(run('export',pct,dds),0);
  assert.equal(run('pack',pct,packed,dds),0);
  assert.deepEqual(readFileSync(packed),data);
  assert.equal(run('pack',pct,pct,dds),1);
  assert.deepEqual(readFileSync(pct),data);
  unlinkSync(packed);
  const invalid = readFileSync(dds);
  invalid.write('DXT5',84);
  writeFileSync(dds,invalid);
  assert.equal(run('pack',pct,packed,dds),1);
  data[70]++;
  writeFileSync(pct,data);
  assert.equal(run('export',pct,packed),1);
});

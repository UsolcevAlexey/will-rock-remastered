import { test } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const game = process.env.WR_TEST_COPY;
test('sidearm conversion reproduces the tested pair and rollback', {skip: !game}, t => {
  const temp = mkdtempSync(join(tmpdir(), 'sidearm-'));
  t.after(() => rmSync(temp, {recursive:true, force:true}));
  const run = mode => execFileSync(process.execPath,
    ['tools/sidearm.mjs', game, join(temp, mode), mode], {stdio:'pipe'});
  run('roundtrip');
  run('aegis');
  assert.throws(() => run('aegis'), /EEXIST/);
  for (const [dir, file, expected] of [
    ['database', 'pwp_clt.tpl', '94e1e4588a946de1244d9d53dbbfbd0d68856eb313fc000e88018817f0a9ff05'],
    ['textures/weapons', 'new_gun1.pct', '34db4fd748df7ee0382bdf117019873ee68c3952ec04d62308878411405032c2']
  ]) {
    assert.deepEqual(readFileSync(join(temp,'roundtrip',file)), readFileSync(join(game,dir,file)));
    const data = readFileSync(join(temp,'aegis',file));
    assert.equal(createHash('sha256').update(data).digest('hex'), expected);
  }
});

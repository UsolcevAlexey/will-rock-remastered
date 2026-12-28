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
    ['database', 'pwp_clt.tpl', 'cb0df30f8096b5baa77ee7ce4f81a0f75b4f49db2f1bf4042294109529f10de0'],
    ['textures/weapons', 'new_gun1.pct', '34db4fd748df7ee0382bdf117019873ee68c3952ec04d62308878411405032c2']
  ]) {
    assert.deepEqual(readFileSync(join(temp,'roundtrip',file)), readFileSync(join(game,dir,file)));
    const data = readFileSync(join(temp,'aegis',file));
    assert.equal(createHash('sha256').update(data).digest('hex'), expected);
  }
});

test('game fit leaves room for the fingers and retains the slide width', async () => {
  const {fit} = await import('../tools/sidearm-fit.mjs');
  const width = (x,y,z) => fit([x,y,z])[0] - fit([x,y,-z])[0];
  // Compare the lower relief and slide with the measured stock widths.
  assert.ok(Math.abs(width(.656,-.36,.249) - 4.52) < .1);
  assert.ok(Math.abs(width(0,.45,.181) - 4.83) < .15);
});

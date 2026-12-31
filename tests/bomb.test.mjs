import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';

const dir=process.env.WR_BOMB_DIR;
test('local Bomb77 asset action and visibility contract',{skip:!dir},()=>{
  const {bones,clips}=JSON.parse(readFileSync(join(dir,'arms.json'),'utf8'));
  const {parts}=JSON.parse(readFileSync(join(dir,'bomb.json'),'utf8'));
  assert.deepEqual(parts.map(p=>p.name),['bomb_down','bomb_up']);
  assert.equal(parts.reduce((n,p)=>n+p.faces.length,0),282);
  assert.deepEqual(clips.map(c=>c.name),[
    'IDLE','RUN','SHOOT','TAKE_OFF','PUT_ON','RECHARGE','TAKE_OFF_EMPTY']);
  assert.deepEqual(clips.map(c=>c.ms),[2000,1000,1800,1230,1233,1230,500]);
  const clip=name=>clips.find(c=>c.name===name);
  assert.equal(clip('PUT_ON').start,clip('TAKE_OFF').stop);
  assert.equal(clip('PUT_ON').stop,clip('TAKE_OFF').start);
  assert.deepEqual([clip('RECHARGE').start,clip('RECHARGE').stop],
    [clip('PUT_ON').start,clip('PUT_ON').stop]);
  for(const name of ['bomb_down','bomb_up']){
    const visibility=bones.find(b=>b.name===name).visible;
    assert.equal(visibility.length,228);
    const values=visibility.slice(clip('SHOOT').start,clip('SHOOT').stop+1)
      .map(value=>value[0]);
    assert.deepEqual(values.slice(0,59),Array(59).fill(1));
    assert.deepEqual(values.slice(59),Array(9).fill(0));
  }
});

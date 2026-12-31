import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';

const dir=process.env.WR_MINIGUN_DIR;
test('local Minigun78 visual asset and animation contract',{skip:!dir},()=>{
  const {bones,arms,limbs,clips}=JSON.parse(readFileSync(join(dir,'arms.json'),'utf8'));
  const {parts}=JSON.parse(readFileSync(join(dir,'minigun.json'),'utf8'));
  const pickup=JSON.parse(readFileSync(join(dir,'pickup.json'),'utf8'));
  assert.equal(parts.length,8);
  assert.equal(pickup.length,4);
  assert.deepEqual(clips.map(c=>c.name),['IDLE','RUN','START_SHOOT','SHOOT',
    'STOP_SHOOT','RECHARGE','TAKE_OFF','PUT_ON','SHELLS_FINISHED','FORCE_RECHARGE']);
  assert.deepEqual(clips.map(c=>c.ms),[1996,1000,500,100,833,2833,966,966,160,2860]);
  assert(!clips.some(c=>c.name==='UNUSED'));
  const clip=name=>clips.find(c=>c.name===name);
  assert.equal(clip('PUT_ON').start,clip('TAKE_OFF').stop);
  assert.equal(clip('PUT_ON').stop,clip('TAKE_OFF').start);
  for(const mesh of [...arms,...limbs]){
    for(const weights of mesh.vertices){
      assert(Math.abs(weights.reduce((s,x)=>s+x[1],0)-1)<.001);
      assert(weights.every(([id,w,p])=>bones.some(b=>b.id===id)
        && Number.isFinite(w)&&p.every(Number.isFinite)));
    }
  }
  const visibility=bones.find(b=>b.name==='cube2_nospec').visible;
  assert.equal(visibility.length,410);
  assert(visibility.some(v=>v[0]===0)&&visibility.some(v=>v[0]===1));
});

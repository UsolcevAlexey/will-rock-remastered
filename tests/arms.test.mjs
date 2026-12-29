import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';

const dir=process.env.WR_ARMS_DIR;
test('local arm weights, source keys and preview timings agree',{skip:!dir},()=>{
  const {arms,bones,clips}=JSON.parse(readFileSync(join(dir,'arms.json'),'utf8'));
  const code=readFileSync('engine/WillRock/Source/WillRock/WRTestGameMode.cpp','utf8');
  assert.deepEqual(arms.map(a=>a.vertices.length),[440,440]);
  assert.deepEqual(arms.map(a=>a.faces.length),[865,864]);
  assert.equal(bones.filter(b=>b.rot).length,60);
  assert.equal(clips.length,8);
  for(const clip of clips){
    assert(clip.start>=0 && clip.stop<=306 && clip.start<clip.stop);
    assert(code.includes('TEXT("'+clip.name+'"), '+clip.ms+','));
  }
  for(const arm of arms)for(const vertex of arm.vertices){
    assert(Math.abs(vertex.reduce((s,v)=>s+v[1],0)-1)<.001);
    for(const [id,w,point] of vertex){
      assert(bones.some(b=>b.id===id));
      // The source contains one rounding residual of -7.63e-8, dropped at rig creation.
      assert(w>=-1e-7 && point.length===3 && point.every(Number.isFinite));
    }
  }
  const left=bones.find(b=>b.name==='null92_1_3').visible;
  assert.deepEqual([0,170,195,280,306].map(i=>left[i][0]),[0,1,0,1,0]);
});

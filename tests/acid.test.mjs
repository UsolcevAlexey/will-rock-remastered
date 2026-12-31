import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';

const dir=process.env.WR_ACID_DIR;
const load=name=>JSON.parse(readFileSync(join(dir,name+'.json'),'utf8'));
test('local Acid80 source clips, flexible tube and independent visibility',{skip:!dir},()=>{
  const {bones,clips,arms,limbs}=load('arms');
  assert.deepEqual(clips.map(c=>[c.name,c.start,c.stop,c.ms]),[
    ['IDLE',0,60,2000],['RUN',60,120,1000],['SHOOT',120,137,560],
    ['RECHARGE',138,218,2660],['FORCE_RECHARGE',219,299,2660],
    ['TAKE_OFF',299,327,930],['PUT_ON',327,299,930],['TAKE_OFF_EMPTY',328,356,930]]);
  assert.equal(arms.length,2);
  assert.equal(limbs.length,1);
  assert.equal(limbs[0].name,'pCylinder19_&trb_163');
  const ids=new Set(bones.map(b=>b.id));
  for(const part of [...arms,...limbs]){
    for(const weights of part.vertices){
      assert(Math.abs(weights.reduce((s,x)=>s+x[1],0)-1)<.001);
      assert(weights.every(([id,w,p])=>ids.has(id)&&Number.isFinite(w)&&p.every(Number.isFinite)));
    }
  }
  const transitions=name=>{
    const keys=bones.find(b=>b.name===name).visible;
    assert.equal(keys.length,357);
    return keys.flatMap(([v],i)=>keys[i-1]?.[0]===v?[]:[[i,v]]);
  };
  assert.deepEqual(transitions('RUKA_PR_&nospec'),[[0,0],[173,1],[272,0]]);
  assert.deepEqual(transitions('clip'),[[0,1],[153,0],[175,1],[234,0],[256,1]]);
});

test('local Acid80 material regions and moving bubble surfaces',{skip:!dir},()=>{
  const {fp,pickup,ammo}=load('model');
  assert.equal(fp.length,37);
  assert.deepEqual([fp,pickup,ammo].map(arr=>arr.reduce((s,p)=>s+p.faces.length,0)),[1070,792,96]);
  const planes=fp.filter(p=>p.name.startsWith('bubbles_plane'));
  assert.deepEqual(planes.map(p=>p.name.split('_').at(-1)).sort(),['-0.43','-0.89']);
  assert(planes.every(p=>p.faces.every(f=>f.tex==='pwp_acd_bubbles')));
  for(const part of [...fp,...ammo,...pickup]){
    for(const {corners} of part.faces){
      assert(corners.every(([i,j])=>part.positions[i].every(Number.isFinite)
             &&part.uv[j].every(Number.isFinite)));
    }
  }
  for(const map of ['Game','Game_N','Game_ORM']){
    const b=readFileSync(join(dir,map+'.tga'));
    assert.equal(b.length,18+3*4096*4096);
    assert.equal(b.readUInt16LE(12),4096);
    assert.equal(b.readUInt16LE(14),4096);
    if(map==='Game_N'){
      for(let i=18;i<b.length;i+=3*509){
        assert(b[i]>127);
        assert(Math.abs(Math.hypot(b[i]-127.5,b[i+1]-127.5,b[i+2]-127.5)-127.5)<1);
      }
    }
    if(map==='Game_ORM'){
      const channel=(x,k)=>b[18+3*(3300*4096+x)+k];
      assert(channel(100,0)<channel(1700,0));
      assert(channel(100,1)>channel(1700,1));
    }
  }
});

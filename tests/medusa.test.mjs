import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';

const dir=process.env.WR_MEDUSA_DIR;
const load=name=>JSON.parse(readFileSync(join(dir,name+'.json'),'utf8'));
test('local Medusa81 source timing, hand weights and visibility',{skip:!dir},()=>{
  const {bones,clips,arms}=load('arms');
  assert.deepEqual(clips.map(c=>[c.name,c.start,c.stop,c.ms]),[
    ['RUN',60,120,1000],['TAKE_OFF',231,253,500],['PUT_ON',253,231,500],
    ['IDLE',0,60,2000],['RECHARGE',149,231,2400],['SHOOT',120,148,1600],
    ['IDLE_1',254,314,1700]]);
  assert.equal(arms.length,2);
  const ids=new Set(bones.map(b=>b.id));
  for(const part of arms){
    for(const weights of part.vertices){
      assert(Math.abs(weights.reduce((s,x)=>s+x[1],0)-1)<.001);
      assert(weights.every(([id,w,p])=>ids.has(id)&&Number.isFinite(w)&&p.every(Number.isFinite)));
    }
  }
  const transitions=name=>{
    const keys=bones.find(b=>b.name===name).visible;
    assert.equal(keys.length,315);
    return keys.flatMap(([v],i)=>keys[i-1]?.[0]===v?[]:[[i,v]]);
  };
  assert.deepEqual(transitions('RUKA_PR_nospec'),[[0,0],[154,1],[215,0]]);
  assert.deepEqual(transitions('ballon'),[[0,1],[181,0],[190,1]]);
});

test('local Medusa81 artwork, model variants and PBR sets',{skip:!dir},()=>{
  const {fp,pickup,ammo,clip}=load('model');
  assert.equal(fp.length,7);
  assert.deepEqual([fp,pickup,ammo,clip].map(arr=>arr.reduce((s,p)=>s+p.faces.length,0)),[1073,599,565,157]);
  assert.deepEqual(new Set(fp.flatMap(p=>p.faces.map(f=>f.tex))),new Set(['meduza01','meduza02','meduza03']));
  for(const part of [...fp,...ammo,...pickup,...clip]){
    for(const {corners} of part.faces){
      assert(corners.every(([i,j])=>part.positions[i].every(Number.isFinite)
             &&part.uv[j].every(Number.isFinite)));
    }
  }
  for(const sheet of ['Game','Tank','Control','World'])for(const suffix of ['','_N','_ORM']){
    const map=sheet+suffix;
    const b=readFileSync(join(dir,map+'.tga'));
    assert.equal(b.length,18+3*4096*4096);
    assert.equal(b.readUInt16LE(12),4096);
    assert.equal(b.readUInt16LE(14),4096);
    if(suffix==='_N'){
      for(let i=18;i<b.length;i+=3*509){
        assert(b[i]>127);
        assert(Math.abs(Math.hypot(b[i]-127.5,b[i+1]-127.5,b[i+2]-127.5)-127.5)<1);
      }
    }
    if(suffix==='_ORM'){
      const at=(i,channel)=>b[18+3*((70+800*i)*4096+4030)+channel];
      assert(at(2,0)>at(0,0)); // Bright metal vs dark paint (TGA BGR).
      assert(at(2,1)<at(0,1));
    }
  }
});

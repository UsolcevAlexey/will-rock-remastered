import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';

const dir=process.env.WR_ATOMIC_DIR;
const load=name=>JSON.parse(readFileSync(join(dir,name+'.json'),'utf8'));
test('local Atomic82 source timing, hand weights and visibility',{skip:!dir},()=>{
  const {bones,clips,arms}=load('arms');
  assert.deepEqual(clips.map(c=>[c.name,c.start,c.stop,c.ms]),[
    ['IDLE',0,60,2000],['RUN',60,130,1100],['SHOOT',471,501,1000],
    ['RECHARGE',277,391,3800],['FORCE_RECHARGE',162,276,3800],
    ['LOAD_ROCKET',131,161,1000],['TAKE_OFF',391,421,800],['TAKE_OFF_EMPTY',422,452,800],
    ['PUT_ON',421,391,800],['PREPARE_TO_SHOOT',453,467,460],['WAITING_TO_SHOOT',467,470,100]]);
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
    assert.equal(keys.length,502);
    return keys.flatMap(([v],i)=>keys[i-1]?.[0]===v?[]:[[i,v]]);
  };
  assert.deepEqual(transitions('RUKA_PR_&nospec'),[[0,0]]);
  const chamber=[[0,1],[131,0],[141,1],[277,0],[371,1],[422,0],[453,1],[475,0]];
  const pair=[[0,1],[162,0],[200,1],[277,0],[301,1],[422,0],[453,1]];
  const third=[[0,1],[141,0],[198,1],[277,0],[301,1],[414,0],[453,1]];
  const fourth=[[0,0],[301,1],[371,0]];
  for(const name of ['pCylinder67','pCylinderShape51','pCube11','pCube12']){
    assert.deepEqual(transitions(name),chamber);
  }
  for(const [i,n] of [2,1,4,3].entries()){
    for(const name of ['rocket0'+n,'pCylinderShape'+(80+i),'pCube11_'+(12+i),'pCube12_'+(12+i)]){
      assert.deepEqual(transitions(name),[pair,pair,fourth,third][i]);
    }
  }
  const pos=bones.find(b=>b.name==='pCylinder32').pos;
  assert(pos[467][2]-pos[453][2]>3.6);
  assert(Math.abs(pos[471][2]-pos[467][2])<.01);
  assert(Math.abs(pos[501][2]-pos[453][2])<.01);
});

test('local Atomic82 artwork, model variants and PBR sets',{skip:!dir},()=>{
  const {fp,pickup,ammo,clip,projectile}=load('model');
  assert.equal(fp.length,48);
  const variants=[fp,pickup,ammo,clip,projectile];
  assert.deepEqual(variants.map(arr=>arr.reduce((s,p)=>s+p.faces.length,0)),[1409,689,644,124,126]);
  assert.deepEqual(new Set(variants.flat(1).flatMap(p=>p.faces.map(f=>f.tex))),
                   new Set(['atomicgun','atomicgun_ammo','atomicgun_item']));
  for(const part of variants.flat()){
    for(const {corners} of part.faces){
      assert(corners.every(([i,j])=>part.positions[i].every(Number.isFinite)
             &&part.uv[j].every(Number.isFinite)));
    }
  }
  for(const sheet of ['Game','Ammo','World'])for(const suffix of ['','_N','_ORM']){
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

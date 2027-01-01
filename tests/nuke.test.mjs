import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';

const dir=process.env.WR_NUKE_DIR;
const load=name=>JSON.parse(readFileSync(join(dir,name+'.json'),'utf8'));
test('local Nuke83 source timing, hand weights and visibility',{skip:!dir},()=>{
  const {bones,clips,arms}=load('arms');
  assert.deepEqual(clips.map(c=>[c.name,c.start,c.stop,c.ms]),[
    ['RUN',60,120,1000],['TAKE_OFF',251,273,500],['PUT_ON',273,251,500],
    ['IDLE',0,60,2000],['RECHARGE',169,251,2400],['SHOOT',120,169,1600],
    ['IDLE_1',274,334,1700]]);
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
    assert.equal(keys.length,335);
    return keys.flatMap(([v],i)=>keys[i-1]?.[0]===v?[]:[[i,v]]);
  };
  assert.deepEqual(transitions('ballon'),[[0,1],[201,0],[210,1]]);
  const crank=bones.find(b=>b.name==='obj8');
  assert.equal(crank.parent,'flame_txt');
  assert.equal(bones.find(b=>b.name==='obj4').parent,'obj8');
  assert.equal(crank.rot.length,335);
  assert(crank.rot[120][0]>.999 && crank.rot[144][0]<.98);
});

test('local Nuke83 is a separate legacy MDG study',{skip:!dir},()=>{
  const audit=load('audit');
  assert.deepEqual(audit.ids,['pwp_mdg','pwp_nuke']);
  assert.deepEqual(audit.itemIds,['pwp_mdg_item','item']);
  assert(audit.ammoMatchesProjectile);
  for(const scope of [audit.levels,audit.scenes]){
    assert(scope.files>0 && scope.medusa.length>0);
    assert.deepEqual(scope.templates,[]);
  }
  assert(audit.levels.effects.length>0);
  assert(!audit.sounds.some(n=>/nuke/i.test(n)));
  assert(audit.sounds.includes('wpn_medusa_gun_shoot.wav'));
  assert(audit.sounds.includes('wpn_medusa_gun_recharge.wav'));
});

test('local Nuke83 legacy triangles, UV layers and 4K PBR sets',{skip:!dir},()=>{
  const {fp,pickup,ammo}=load('model');
  assert.deepEqual(fp.map(p=>p.name),['flame_txt','obj8','obj4','ballon','obj2']);
  assert.deepEqual([fp,pickup,ammo].map(arr=>arr.reduce((s,p)=>s+p.faces.length,0)),[860,860,132]);
  assert.deepEqual(new Set(fp.flatMap(p=>p.faces.map(f=>f.tex))),new Set(['meduza01','meduza02']));
  assert.deepEqual(fp.map(p=>p.positions),pickup.map(p=>p.positions));
  assert.deepEqual(fp[3].positions,ammo[0].positions);
  for(const part of [...fp,...ammo,...pickup]){
    for(const {corners} of part.faces){
      assert(corners.every(([i,j])=>part.positions[i].every(Number.isFinite)
             &&part.uv[j].every(Number.isFinite)));
    }
  }
  for(const sheet of ['Game','Tank','Hands'])for(const suffix of ['','_N','_ORM']){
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
      if(sheet==='Hands'){
        for(let i=18;i<b.length;i+=3*509)assert.equal(b[i],0);
        continue;
      }
      const at=(i,channel)=>b[18+3*((70+800*i)*4096+4030)+channel];
      assert(at(2,0)>at(0,0)); // Bright metal vs dark paint (TGA BGR).
      assert(at(2,1)<at(0,1));
    }
  }
});

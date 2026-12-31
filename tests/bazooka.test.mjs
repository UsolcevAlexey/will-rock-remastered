import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {readTracks} from '../tools/skin-tracks.mjs';

test('a constant hidden mesh stays hidden throughout the track',()=>{
  const records=new Map();
  const entry=(bytes=Buffer.alloc(0),children=[])=>({bytes,children});
  const key=Buffer.alloc(16);
  key.writeUInt32LE(1,4);
  const track={id:745};
  const root={},mesh={};
  records.set(root,{744:entry(undefined,[track]),742:entry(),750:entry()});
  records.set(mesh,{246:entry(Buffer.alloc(2)),250:entry(Buffer.alloc(4)),249:entry(Buffer.alloc(64))});
  records.set(track,{749:entry(key),762:entry(Buffer.alloc(12)),
    763:entry(Buffer.alloc(16)),764:entry(Buffer.alloc(12))});
  const tpl={tree:root,nodes:new Map([['arm',{n:mesh}]]),child:(n,id)=>records.get(n)[id]};
  assert.deepEqual(readTracks(tpl,3,[]).bones[0].visible,[[0],[0],[0]]);
});

const dir=process.env.WR_BAZOOKA_DIR;
test('local Bazooka79 source actions, grip and material regions',{skip:!dir},()=>{
  const load=name=>JSON.parse(readFileSync(join(dir,name+'.json'),'utf8'));
  const {bones,arms,clips}=load('arms');
  assert.deepEqual(clips.map(c=>[c.name,c.start,c.stop,c.ms]),[
    ['RUN',60,120,1000],['TAKE_OFF',149,164,500],['PUT_ON',165,182,560],
    ['IDLE',0,60,2000],['SHOOT',120,149,600]]);
  const bone=name=>bones.find(b=>b.name===name);
  assert.equal(arms.length,2);
  assert.equal(bone('Arm_Left01_nospec').visible.length,183);
  assert(bone('Arm_Left01_nospec').visible.every(([v])=>v===0));
  assert.equal(bone('kurok_nospec').rot.length,183);
  for(const arm of arms)for(const weights of arm.vertices){
    assert(Math.abs(weights.reduce((s,x)=>s+x[1],0)-1)<.001);
    assert(weights.every(([id,w,p])=>bones.some(b=>b.id===id)&&Number.isFinite(w)&&p.every(Number.isFinite)));
  }
  const {fp,pickup,projectile,ammo}=load('model');
  assert.deepEqual(fp.map(p=>p.name),['obj6','obj5','rocket','kurok_nospec']);
  assert.deepEqual([fp,pickup,projectile,ammo].map(g=>g.reduce((n,p)=>n+p.faces.length,0)),[879,437,68,336]);
  const regions=p=>[...new Set(p.flatMap(x=>x.faces.map(f=>f.tex)))].sort();
  assert.deepEqual(regions(fp),['w_gran2','w_gran_t']);
  assert.deepEqual(regions(pickup),['lr_baz_1','lr_baz_2']);
  assert.deepEqual(regions(projectile),['w_gran2']);
  assert.deepEqual(regions(ammo),['g_rok01']);
});

test('local Bazooka79 4K atlas format, normals and material separation',{skip:!dir},()=>{
  for(const map of ['Game','Game_N','Game_ORM']){
    const data=readFileSync(join(dir,map+'.tga'));
    assert.equal(data.length,18+3*4096*4096);
    assert.equal(data.readUInt16LE(12),4096);
    assert.equal(data.readUInt16LE(14),4096);
    assert.equal(data[16],24);
    const channels=[new Set(),new Set(),new Set()];
    for(let i=18;i<data.length;i+=3*509){
      if(map==='Game_N'){
        const len=Math.hypot(...[0,1,2].map(k=>data[i+k]/127.5-1));
        assert(Math.abs(len-1)<.008);
        assert(data[i]>127);
      }
      channels.forEach((s,k)=>s.add(data[i+k]));
    }
    // TGA stores BGR. Gentle relief has a nearly constant positive Z.
    if(map==='Game_N'){
      for(const axis of channels.slice(1)){
        assert(Math.min(...axis)<128 && Math.max(...axis)>128);
      }
    }else{
      assert(channels.every(s=>s.size>8),map);
    }
  }
});

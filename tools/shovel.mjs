import {readTracks} from './skin-tracks.mjs';
import {readTemplate} from './weapon-template.mjs';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {decode} from './texture-bc1.mjs';
import assert from 'node:assert/strict';

const dir='build/shovel73',game='build/wrtest/dg';
mkdirSync(dir,{recursive:true});
const tpl=readTemplate(readFileSync(game+'/database/pwp_svl.tpl'),73);
const {nodes,child,count}=tpl;
const tracks=readTracks(tpl,155,[0]);
writeFileSync(dir+'/arms.json',JSON.stringify(tracks));
function world(name,v){
  if(name==='revol11_nospec_1') return v;
  const {n,parent}=nodes.get(name);
  const a=i=>child(n,249).bytes.readFloatLE(i*4);
  return world(parent,v.map((_,i)=>a(12+i)+v.reduce((s,x,j)=>s+x*a(4*j+i),0)));
}
function vectors(record,size){
  assert.equal(record.bytes.length,4+count(record)*4*size);
  return Array.from({length:count(record)},(_,i)=>
    Array.from({length:size},(_,j)=>record.bytes.readFloatLE(4*(1+i*size+j))));
}
const parts=['revol11_nospec_1','obj1_nospec_1','obj2_2'].map(name=>{
  const n=nodes.get(name).n,record=child(n,262);
  const positions=vectors(child(n,241),3).map(p=>world(name,p));
  const uv=vectors(child(child(child(n,263),243),259),2);
  assert.equal(record.children.length,count(record)*3);
  const faces=Array.from({length:count(record)},(_,i)=>{
    const entries=record.children.slice(i*3,i*3+3);
    assert.deepEqual(entries.map(c=>c.id),[255,256,1]);
    return [0,1,2].map(j=>{
      const v=entries[0].bytes.readUInt16LE(2*j),t=entries[1].bytes.readUInt16LE(4+2*j);
      assert(v<positions.length && t<uv.length);
      return [v,t];
    });
  });
  return {name,positions,uv,faces};
});
assert.equal(parts.reduce((s,p)=>s+p.faces.length,0),264);
writeFileSync(dir+'/shovel.json',JSON.stringify({parts}));
writeFileSync(dir+'/blade.bmp',decode(readFileSync(game+'/textures/weapons/lopata_02.pct')));

import {readTracks} from './skin-tracks.mjs';
import {readTemplate} from './weapon-template.mjs';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {decode} from './texture-bc1.mjs';
import assert from 'node:assert/strict';

const dir='build/shotgun74',game='build/wrtest/dg';
mkdirSync(dir,{recursive:true});
const tpl=readTemplate(readFileSync(game+'/database/pwp_stg.tpl'),75);
const {nodes,child,count}=tpl;
const tracks=readTracks(tpl,250,[0,3]);
writeFileSync(dir+'/arms.json',JSON.stringify(tracks));
function world(name,v){
  if(name==='shotgun_fin_1') return v;
  const {n,parent}=nodes.get(name);
  const a=i=>child(n,249).bytes.readFloatLE(i*4);
  return world(parent,v.map((_,i)=>a(12+i)+v.reduce((s,x,j)=>s+x*a(4*j+i),0)));
}
function vectors(record,size){
  assert.equal(record.bytes.length,4+count(record)*4*size);
  return Array.from({length:count(record)},(_,i)=>
    Array.from({length:size},(_,j)=>record.bytes.readFloatLE(4*(1+i*size+j))));
}
const parts=[...nodes.keys()].filter(name=>name.startsWith('shotgun_')).map(name=>{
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
assert.equal(parts.reduce((s,p)=>s+p.faces.length,0),784);
writeFileSync(dir+'/shotgun.json',JSON.stringify({parts}));
writeFileSync(dir+'/stock.bmp',decode(readFileSync(game+'/textures/weapons/shotgun01.pct')));

// Verify the separate world templates without substituting them for the view model.
for(const [suffix,expected,texture] of [['item',12,'shotgun01'],['ammo',6,'patroni_shot']]){
  const other=readTemplate(readFileSync(game+'/database/pwp_stg_'+suffix+'.tpl'),expected);
  assert.equal(child(other.tree,341).children[4].bytes.toString('ascii').split('\0')[0],texture);
}

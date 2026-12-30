import {readTracks} from './skin-tracks.mjs';
import {readTemplate} from './weapon-template.mjs';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {decode} from './texture-bc1.mjs';
import assert from 'node:assert/strict';

const dir='build/crossbow76',game='build/wrtest/dg';
mkdirSync(dir,{recursive:true});
const tpl=readTemplate(readFileSync(game+'/database/pwp_crb.tpl'),179);
const {nodes,child,count}=tpl;
const tracks=readTracks(tpl,397,[6,9,0,3]);
tracks.limbs=tracks.arms.splice(2);
writeFileSync(dir+'/arms.json',JSON.stringify(tracks));
function vectors(record,size){
  assert.equal(record.bytes.length,4+count(record)*4*size);
  return Array.from({length:count(record)},(_,i)=>
    Array.from({length:size},(_,j)=>record.bytes.readFloatLE(4*(1+i*size+j))));
}
const parts=[...nodes.keys()].filter(name=>{
  const f=child(nodes.get(name).n,262);
  return f && count(f) && !name.startsWith('RUKA_');
}).map(name=>{
  const n=nodes.get(name).n,record=child(n,262);
  const positions=vectors(child(n,241),3);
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
  const texture=count(child(child(child(child(n,263),260),267),266));
  assert([4,5].includes(texture));
  return {name,positions,uv,faces,texture};
});
assert.equal(parts.length,59);
writeFileSync(dir+'/crossbow.json',JSON.stringify({parts}));
for(const name of ['crossbow','crossbow_ammo'])
  writeFileSync(dir+'/'+name+'.bmp',decode(readFileSync(game+'/textures/weapons/'+name+'.pct')));

for(const [suffix,expected] of [['item',7],['ammo',9],['clip',4],['pjl',9],['pjl_expl',4]]){
  const other=readTemplate(readFileSync(game+'/database/pwp_crb_'+suffix+'.tpl'),expected);
  const textures=child(other.tree,341).children.map(c=>c.bytes.toString('ascii').split('\0')[0]);
  if(suffix!=='pjl_expl')assert(textures.includes('crossbow_ammo'));
  if(suffix==='item')assert(textures.includes('crossbow_item'));
}

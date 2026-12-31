import {readTracks} from './skin-tracks.mjs';
import {readTemplate} from './weapon-template.mjs';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {decode} from './texture-bc1.mjs';
import assert from 'node:assert/strict';

const dir='build/bomb77',game='build/wrtest/dg';
mkdirSync(dir,{recursive:true});
const tpl=readTemplate(readFileSync(game+'/database/pwp_bmb.tpl'),65);
const {nodes,child,count}=tpl;
const tracks=readTracks(tpl,228,[0,3]);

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
  assert.equal(texture,4);
  return {name,positions,uv,faces,texture};
});
assert.deepEqual(parts.map(p=>p.name),['bomb_down','bomb_up']);
assert.equal(parts.reduce((n,p)=>n+p.faces.length,0),282);
writeFileSync(dir+'/bomb.json',JSON.stringify({parts}));
writeFileSync(dir+'/stock.bmp',decode(readFileSync(game+'/textures/weapons/bomb.pct')));

for(const [suffix,expected] of [['item',5],['ammo',7],['pjl',5],['pjl_expl',9]]){
  const other=readTemplate(readFileSync(game+'/database/pwp_bmb_'+suffix+'.tpl'),expected);
  const textures=child(other.tree,341).children.map(c=>c.bytes.toString('ascii').split('\0')[0]);
  if(suffix==='pjl_expl')assert(textures.includes('pwp_bmb_pjl_expl_spr'));
  else assert(textures.includes('bomb'));
}

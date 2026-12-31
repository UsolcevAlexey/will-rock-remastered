import {readTracks} from './skin-tracks.mjs';
import {readTemplate} from './weapon-template.mjs';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {decode} from './texture-bc1.mjs';
import assert from 'node:assert/strict';

const dir='build/minigun78', game='build/wrtest/dg';
mkdirSync(dir,{recursive:true});
const tpl=readTemplate(readFileSync(game+'/database/pwp_mng.tpl'),105);
const {nodes,child,count}=tpl;
const tracks=readTracks(tpl,410,[3,6,0]);
tracks.limbs=tracks.arms.splice(2);
tracks.clips=tracks.clips.filter(c=>c.name!=='UNUSED');
assert.equal(tracks.clips.length,10);
writeFileSync(dir+'/arms.json',JSON.stringify(tracks));

function vectors(record,size){
  assert.equal(record.bytes.length,4+count(record)*4*size);
  return Array.from({length:count(record)},(_,i)=>
    Array.from({length:size},(_,j)=>record.bytes.readFloatLE(4*(1+i*size+j))));
}
function visualParts(template,exclude){
  const {nodes,child,count}=template;
  return [...nodes.keys()].filter(name=>{
    const f=child(nodes.get(name).n,262);
    return f && count(f) && !exclude(name);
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
}
const parts=visualParts(tpl,name=>name.startsWith('RUKA_')||name==='smoke_source');
assert.equal(parts.length,8);
writeFileSync(dir+'/minigun.json',JSON.stringify({parts}));
for(const name of ['minigun','minigun_ammo'])
  writeFileSync(dir+'/'+name+'.bmp',decode(readFileSync(game+'/textures/weapons/'+name+'.pct')));
for(const suffix of ['item','ammo']){
  const other=readTemplate(readFileSync(game+'/database/pwp_mng_'+suffix+'.tpl'),0);
  console.log(suffix,[...other.nodes.keys()].length,'nodes');
  if(suffix==='item'){
    function world(name,v){
      if(name==='item')return v;
      const {n,parent}=other.nodes.get(name);
      const a=i=>other.child(n,249).bytes.readFloatLE(i*4);
      return world(parent,v.map((_,i)=>a(12+i)+v.reduce((sum,x,j)=>sum+x*a(4*j+i),0)));
    }
    const pickup=visualParts(other,()=>false).map(p=>({...p,positions:p.positions.map(v=>world(p.name,v))}));
    writeFileSync(dir+'/pickup.json',JSON.stringify(pickup));
    writeFileSync(dir+'/minigun_item.bmp',decode(readFileSync(game+'/textures/weapons/minigun_item.pct')));
  }
}

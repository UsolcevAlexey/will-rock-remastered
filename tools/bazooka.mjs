import {readTracks} from './skin-tracks.mjs';
import {readTemplate} from './weapon-template.mjs';
import {readFileSync,writeFileSync,mkdirSync,copyFileSync} from 'node:fs';
import {decode} from './texture-bc1.mjs';
import assert from 'node:assert/strict';

const dir='build/bazooka79', game='build/wrtest/dg';
mkdirSync(dir,{recursive:true});
const template=(name,n)=>readTemplate(readFileSync(game+'/database/'+name+'.tpl'),n);
const fp=template('pwp_bsk',76);
const tracks=readTracks(fp,183,[0,3]);
assert.equal(tracks.clips.length,5);
writeFileSync(dir+'/arms.json',JSON.stringify(tracks));
copyFileSync('build/pistol53/Arm.dds',dir+'/Arm.dds');

function parts({tree,nodes,child,count},names,world=false){
  const textures=child(tree,341).children.map(c=>c.bytes.toString('latin1').split('\0')[0].toLowerCase());
  function vectors(record,size){
    assert.equal(record.bytes.length,4+count(record)*4*size);
    return Array.from({length:count(record)},(_,i)=>
      Array.from({length:size},(_,j)=>record.bytes.readFloatLE(4*(1+i*size+j))));
  }
  function transform(name,v){
    if(!name||name==='item'||name==='ammo')return v;
    const {n,parent}=nodes.get(name);
    const a=i=>child(n,249).bytes.readFloatLE(i*4);
    return transform(parent,v.map((_,i)=>a(12+i)+v.reduce((sum,x,j)=>sum+x*a(4*j+i),0)));
  }
  return names.map(name=>{
    const {n}=nodes.get(name),record=child(n,262),mapping=child(n,263);
    const positions=vectors(child(n,241),3).map(v=>world?transform(name,v):v);
    const uv=vectors(child(mapping,243).children.find(c=>c.id===259),2);
    const materials=child(mapping,260).children;
    const faces=[];
    for(let i=0;i<materials.length;i+=3){
      const range=materials[i].bytes;
      assert.equal(range.readUInt32LE(0),faces.length);
      const tex=textures[count(child(materials[i+1],266))];
      for(let j=0;j<range.readUInt32LE(4);j++){
        const k=faces.length*3;
        const [p,t,end]=record.children.slice(k,k+3);
        assert.deepEqual([p.id,t.id,end.id],[255,256,1]);
        const corners=[0,1,2].map(a=>{
          const vi=p.bytes.readUInt16LE(a*2),ti=t.bytes.readUInt16LE(4+a*2);
          assert(vi<positions.length && ti<uv.length);
          return [vi,ti];
        });
        faces.push({tex,corners});
      }
    }
    assert.equal(faces.length,count(record));
    return {name,positions,uv,faces};
  });
}
const assets={
  fp:parts(fp,['obj6','obj5','rocket','kurok_nospec']),
  pickup:parts(template('pwp_bsk_item',7),['item1&lod'],true),
  ammo:parts(template('pwp_bsk_ammo',11),['ammo1&lod','leaf1&lod'],true),
  projectile:parts(template('sfx_bsk_bullet',8),['BULLET'])
};
for(const name of new Set(Object.values(assets).flat().flatMap(p=>p.faces.map(f=>f.tex)))){
  const src=name==='g_rok01'?'items/':'weapons/';
  assert(['w_gran_t','w_gran2','lr_baz_1','lr_baz_2','g_rok01'].includes(name),name);
  writeFileSync(dir+'/'+name+'.bmp',decode(readFileSync(game+'/textures/'+src+name+'.pct')));
}
writeFileSync(dir+'/model.json',JSON.stringify(assets));

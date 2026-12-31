import {parts} from './weapon-parts.mjs';
import {readTracks} from './skin-tracks.mjs';
import {readTemplate} from './weapon-template.mjs';
import {readFileSync,writeFileSync,mkdirSync,copyFileSync} from 'node:fs';
import {decode} from './texture-bc1.mjs';
import assert from 'node:assert/strict';

const dir='build/acid80', game='build/wrtest/dg';
mkdirSync(dir,{recursive:true});
const template=(name,n)=>readTemplate(readFileSync(game+'/database/'+name+'.tpl'),n);

const fp=template('pwp_acd',112);
const tracks=readTracks(fp,357,[3,6,0]);
tracks.limbs=tracks.arms.splice(2);
assert.equal(tracks.clips.length,8);
const names=[...fp.nodes].filter(([name,{n}])=>{
  const f=fp.child(n,262);
  return f && fp.count(f) && name!=='drops_source' && !tracks.arms.some(a=>a.name===name);
}).map(([name])=>name);
const assets={
  fp:parts(fp,names),
  pickup:parts(template('pwp_acd_item',10),['obj58&ds&lod','obj61&lod'],true),
  ammo:parts(template('pwp_acd_ammo',7),['tank1&lod'],true)
};
for(const name of new Set(Object.values(assets).flat().flatMap(p=>p.faces.map(f=>f.tex)))){
  assert(['acid_rifle1','acid_ammo','pwp_acd_bubbles'].includes(name));
  const src=name==='pwp_acd_bubbles'?'sfx/':'weapons/';
  writeFileSync(dir+'/'+name+'.bmp',decode(readFileSync(game+'/textures/'+src+name+'.pct')));
}
writeFileSync(dir+'/arms.json',JSON.stringify(tracks));
writeFileSync(dir+'/model.json',JSON.stringify(assets));
copyFileSync('build/pistol53/Arm.dds',dir+'/Arm.dds');

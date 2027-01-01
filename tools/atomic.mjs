import {parts} from './weapon-parts.mjs';
import {readTracks} from './skin-tracks.mjs';
import {readTemplate} from './weapon-template.mjs';
import {readFileSync,writeFileSync,mkdirSync,copyFileSync} from 'node:fs';
import {decode} from './texture-bc1.mjs';
import assert from 'node:assert/strict';

const dir='build/atomic82', game='build/wrtest/dg';
mkdirSync(dir,{recursive:true});
const template=(suffix,n)=>readTemplate(readFileSync(game+'/database/pwp_amg'+suffix+'.tpl'),n);
const fp=template('',114);
const tracks=readTracks(fp,502,[0,3]);
assert.equal(tracks.clips.length,11);
// The flame source is an FX marker. The arms have separate skin records.
const names=[...fp.nodes].filter(([name,{n}])=>fp.child(n,262)
    && name!=='flame_source' && !name.startsWith('RUKA')).map(([name])=>name);
const assets={
  fp:parts(fp,names),
  pickup:parts(template('_item',7),['Atomicgun_item&lod'],true),
  ammo:parts(template('_ammo',11),['amm1&lod','ammo1&lod'],true),
  clip:parts(template('_clip',4),['pCube27'],true),
  projectile:parts(template('_pjl',10),['head','body','pCube11_12','pCube12_12'],true)
};
for(const name of new Set(Object.values(assets).flat().flatMap(p=>p.faces.map(f=>f.tex)))){
  assert(['atomicgun','atomicgun_ammo','atomicgun_item'].includes(name));
  const src=readFileSync(game+'/textures/weapons/'+name+'.pct');
  assert.equal(src.readUInt32LE(30),12);
  writeFileSync(dir+'/'+name+'.bmp',decode(src));
}
writeFileSync(dir+'/arms.json',JSON.stringify(tracks));
writeFileSync(dir+'/model.json',JSON.stringify(assets));
copyFileSync('build/pistol53/Arm.dds',dir+'/Arm.dds');

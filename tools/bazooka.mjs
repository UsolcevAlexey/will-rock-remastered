import {parts} from './weapon-parts.mjs';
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

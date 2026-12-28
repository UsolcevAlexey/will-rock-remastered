import {readFileSync, writeFileSync, mkdirSync} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {fit} from './sidearm-fit.mjs';
import {join} from 'node:path';

const [game, out, mode='aegis'] = process.argv.slice(2);
assert(game && out && ['roundtrip','probe','aegis'].includes(mode),
  'Usage: node tools/sidearm.mjs <clean game copy> <new output directory> [roundtrip|probe|aegis]');
const tpl = readFileSync(join(game,'database/pwp_clt.tpl'));
const pct = readFileSync(join(game,'textures/weapons/new_gun1.pct'));
const sha = data => createHash('sha256').update(data).digest('hex');
assert.equal(sha(tpl),'f3370c3c4cfb2e731218befdf234fe0f28cb183f9e0f097676d5bd8d474b4ea6');
assert.equal(sha(pct),'b723251fc65f175aaa38dab757172a028f421e746fd00495122d9254102ec793');

// A section points to its absolute end in the file, including animation
// records after the model. Containers may have a four-byte count prefix.
const prefix = new Map([
  ...[740,240,263,753].map(id=>[id,0]),
  ...[341,262,243,265,260,267,750,744,745,742,761].map(id=>[id,4])
]);
function parse(b,start=0,limit=b.length) {
  const id=b.readUInt16LE(start), end=b.readUInt32LE(start+2);
  assert(end<=limit && end>=start+6);
  const children=[];
  let p=start+6;
  if(prefix.has(id)) {
    p+=prefix.get(id);
    for(let i=p;i<end;) {
      const c=parse(b,i,end);
      children.push(c);
      i=c.end;
    }
  } else p=end;
  return {id,end,bytes:Buffer.from(b.subarray(start+6,p)),children};
}
const child=(n,id)=>n.children.find(c=>c.id===id);
const count=n=>n.bytes.readUInt32LE(0);
const tree=parse(tpl);
const nodes=new Map();
function collect(n,parent) {
  const name=child(n,244).bytes.toString('latin1').split('\0')[0];
  nodes.set(name,{n,parent});
  for(const c of n.children) if(c.id===240) collect(c,name);
}
collect(child(tree,240));
assert.equal(nodes.size,88);
function serialize(root) {
  const pieces=[];
  let cursor=0;
  function emit({id,bytes,children}) {
    const header=Buffer.alloc(6);
    header.writeUInt16LE(id);
    pieces.push(header,bytes);
    cursor+=6+bytes.length;
    children.forEach(emit);
    header.writeUInt32LE(cursor,2);
  }
  emit(root);
  return Buffer.concat(pieces);
}
assert.deepEqual(serialize(tree),tpl);

// Transform from null97 space to each original local mesh. The linear
// columns in this particular template are orthogonal with uniform scale.
function local(name,point) {
  if(name==='null97') return point;
  const {n,parent}=nodes.get(name);
  const m=child(n,249).bytes;
  const a=i=>m.readFloatLE(i*4);
  const v=local(parent,point).map((x,i)=>x-a(12+i));
  return [0,4,8].map(row=>v.reduce((sum,x,i)=>sum+x*a(row+i),0)/
    v.reduce((sum,_,i)=>sum+a(row+i)**2,0));
}

function installMesh(name,triangles) {
  const {n}=nodes.get(name);
  const pos=child(n,241), faces=child(n,262), material=child(n,263);
  const uv=child(child(material,243),259);
  const range=child(child(material,260),261);
  const indices=new Map(), points=[], coords=[];
  const data=Buffer.alloc(4);
  const original=faces.children.slice(0,3);
  assert.deepEqual(original.map(c=>c.id),[255,256,1]);
  faces.children=[];
  for(const [color,...verts] of triangles) {
    const [vi,ti,end]=original.map(c=>({...c,bytes:Buffer.from(c.bytes)}));
    for(let i=0;i<3;i++) {
      const key=verts[i].map(q=>Math.round(q*100000)).join(',');
      if(!indices.has(key)) {
        indices.set(key,indices.size);
        points.push(local(name,fit(verts[i])));
      }
      vi.bytes.writeUInt16LE(indices.get(key),2*i);
      ti.bytes.writeUInt16LE(color*3+i,4+2*i);
    }
    faces.children.push(vi,ti,end);
  }
  assert(points.length>0 && points.length<32768 && triangles.length<32768);
  data.writeUInt32LE(triangles.length);
  faces.bytes=data;
  range.bytes.writeUInt32LE(triangles.length,4);
  for(let i=0;i<palette.length;i++)
    for(const [u,v] of [[.25,.25],[.75,.25],[.5,.75]]) coords.push([(i+u)/16,v]);
  function vectorTable(rows) {
    const buf=Buffer.alloc(4+rows.length*rows[0].length*4);
    buf.writeUInt32LE(rows.length);
    let at=4;
    for(const row of rows) for(const value of row) {
      assert(Number.isFinite(value));
      buf.writeFloatLE(value,at);
      at+=4;
    }
    return buf;
  }
  pos.bytes=vectorTable(points);
  uv.bytes=vectorTable(coords);
  console.log(name,points.length,'vertices',count(faces),'triangles');
}

const palette=[0x495567,0x8995a2,0x11151c,0xc38b44,0x394765,0x723824,0xa65730,0xf6cb77,0xafffe9];
function convert() {
  // Compare against the native markers in their own spaces. Each reference
  // moves with its marker's parent even as the slide recoils.
  for(const [marker,parent,reference] of [
    ['tip','obj19',[-1.23,.477,0]],       // muzzle face center
    ['shell_source','obj15',[.14,.669,0]] // top of the port
  ]) {
    assert.equal(nodes.get(marker).parent,parent);
    const offset=local(marker,fit(reference));
    // Regression bounds in each marker's own units for this template.
    assert(Math.hypot(...offset) < (marker==='tip' ? .001 : .075), marker+' fit drift');
  }
  const b=readFileSync(new URL('../build/legacy.glb',import.meta.url));
  // Only accept the tested non-indexed, transform-baked export.
  assert.equal(sha(b),'a530dacfc64d030d283edd15e12feb115b8c792b02cd6c540258052cf2263006');
  const end=20+b.readUInt32LE(12);
  const gltf=JSON.parse(b.toString('utf8',20,end));
  const meshes={obj15:[],obj19:[],obj20_nospec:[],clip:[],obj_47:[]};
  const colors=['Black oxide','Brushed flats','Recess','Aged bronze','Blued steel',
    'Walnut','Walnut relief','Polished inlay','Sight enamel'];
  for(const node of gltf.nodes.filter(n=>n.mesh!==undefined)) {
    const primitive=gltf.meshes[node.mesh].primitives[0];
    const color=colors.indexOf(gltf.materials[primitive.material].name);
    const target=node.name.startsWith('Slide')?'obj15':node.name.startsWith('Magazine')?
      (color===3?'obj_47':'clip'):[3,5,6,7].includes(color)?'obj20_nospec':'obj19';
    const a=gltf.accessors[primitive.attributes.POSITION], v=gltf.bufferViews[a.bufferView];
    assert(color>=0 && a.componentType===5126 && v.byteStride===12 && primitive.indices===undefined);
    let p=end+8+(v.byteOffset||0)+(a.byteOffset||0);
    for(let i=0;i<a.count;i+=3) {
      const tri=[color];
      for(let j=0;j<3;j++,p+=12) tri.push([0,4,8].map(k=>b.readFloatLE(p+k)));
      meshes[target].push(tri);
    }
  }
  for(const [name,tris] of Object.entries(meshes)) installMesh(name,tris);
  // BC1 swatches in the same one-level container. Use the first endpoint.
  pct.fill(0,86);
  for(let i=0;i<128*128;i++) {
    const c=palette[(i%128)>>3]||0;
    pct.writeUInt16LE(((c>>8)&0xf800)|((c>>5)&0x7e0)|((c>>3)&31),86+8*i);
  }
}
if(mode==='aegis') convert();
if(mode==='probe') {
  const p=child(nodes.get('obj15').n,241).bytes;
  for(let i=8;i<p.length;i+=12) p.writeFloatLE(p.readFloatLE(i)+2,i);
}
const result=serialize(tree);
assert.deepEqual(serialize(parse(result)),result);
mkdirSync(out);
writeFileSync(join(out,'pwp_clt.tpl'),result,{flag:'wx'});
writeFileSync(join(out,'new_gun1.pct'),pct,{flag:'wx'});
console.log(mode,result.length,sha(result));

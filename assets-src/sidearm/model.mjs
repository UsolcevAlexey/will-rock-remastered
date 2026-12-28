import * as T from '../../build/deps/node_modules/three/build/three.module.js';
import { RoundedBoxGeometry } from '../../build/deps/node_modules/three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { GLTFExporter } from '../../build/deps/node_modules/three/examples/jsm/exporters/GLTFExporter.js';
import { mergeGeometries } from '../../build/deps/node_modules/three/examples/jsm/utils/BufferGeometryUtils.js';
import { writeFile } from 'node:fs/promises';

// Visual study in arbitrary scene units. Positive Y up, negative X forward.
const legacy = process.argv.includes('--legacy');
const root = new T.Group();
root.name = 'Aegis';
function group(name, parent=root, x=0, y=0, z=0) {
  const part = new T.Group();
  part.name = name;
  part.position.set(x,y,z);
  parent.add(part);
  return part;
}
const frame = group('Frame'), slide = group('Slide'), mag = group('Magazine');
group('tip',frame,-1.23,.46);
group('shell_source',slide,.14,.56,-.18);
const mat = (name,color,metalness,roughness) => new T.MeshStandardMaterial({name,color,metalness,roughness});
const blue=mat('Blued steel',0x303a49,.83,.31);
const satin=mat('Brushed flats',0x596370,.85,.30);
const dark=mat('Black oxide',0x171d24,.68,.39);
const voidMat=mat('Recess',0x080a0c,.1,.79);
const brass=mat('Aged bronze',0xb47c37,.84,.34);
const gold=mat('Polished inlay',0xf3bd66,.86,.24);
const panel=mat('Walnut',0x56291b,.06,.52);
const ridge=mat('Walnut relief',0x884a2e,.09,.43);
const lume=mat('Sight enamel',0x9fe5ce,.05,.22);
lume.emissive.setHex(0x398476);
const parts=new Map();
function put(parent, geo, material, x=0,y=0,z=0,rx=0,ry=0,rz=0){
  if(geo.index) geo=geo.toNonIndexed();
  geo.rotateX(rx).rotateY(ry).rotateZ(rz).translate(x,y,z);
  const key=parent.name+' / '+material.name;
  if(!parts.has(key)) parts.set(key,{parent,material,geos:[]});
  parts.get(key).geos.push(geo);
}
function box(g,m,x,y,z,w,h,d,r=.005,a=0){
  const geom=r && (!legacy || w>1.5) ? new RoundedBoxGeometry(w,h,d,1,r) : new T.BoxGeometry(w,h,d);
  put(g,geom,m,x,y,z,0,0,a);
}
function shape(points){
  const path=new T.Shape(points.map(([x,y])=>new T.Vector2(x,y)));
  path.closePath();
  return path;
}
function plate(g,m,pts,depth,z=0,bevel=.004,hole){
  const s=shape(pts);
  if(hole) s.holes.push(shape(hole));
  const geo=new T.ExtrudeGeometry(s,{depth,bevelEnabled:bevel>0,bevelSize:bevel,bevelThickness:bevel,bevelSegments:legacy?1:3});
  put(g,geo,m,0,0,z-depth/2);
}
function disc(g,m,x,y,z,r,d,axial=false){
  put(g,new T.CylinderGeometry(r,r,d,legacy?12:40),m,x,y,z,axial?0:Math.PI/2,0,axial?Math.PI/2:0);
}
function torus(g,m,x,y,z,r,t,axial=false){
  put(g,new T.TorusGeometry(r,t,legacy?4:8,legacy?16:48),m,x,y,z,0,axial?Math.PI/2:0);
}
function stroke(g,m,pts,r){
  if(legacy) return;
  const path=new T.CurvePath();
  for(let i=1;i<pts.length;i++)path.add(new T.LineCurve3(new T.Vector3(...pts[i-1]),new T.Vector3(...pts[i])));
  put(g,new T.TubeGeometry(path,pts.length*3,r,6,false),m);
}

// Layered shoulder bevels, inset top rib and sculpted nose.
box(slide,blue,-.083,.45,0,2.18,.386,.362,.063);
box(slide,dark,-.084,.283,0,2.145,.037,.365,.008);
box(slide,satin,-.095,.632,0,2.03,.044,.216,.018);
box(slide,blue,-.62,.655,0,.82,.016,.085);
for(let i=0;i<24;i++)box(slide,dark,-.989+i*.032,.664,0,.009,.005,.075,0);
box(slide,dark,.082,.644,0,.51,.032,.24,.012);
box(slide,satin,.07,.655,0,.45,.026,.214,.011);
box(slide,brass,.268,.669,0,.012,.003,.192,0);
for(const [x,r,m] of [[-1.182,.139,dark],[-1.194,.118,satin],[-1.21,.097,voidMat]]){
  disc(frame,m,x,.477,0,r,.024,true);
}
torus(frame,brass,-1.21,.477,0,.112,.009,true);
torus(frame,blue,-1.222,.477,0,.088,.008,true);
disc(frame,dark,-1.174,.315,0,.050,.036,true);
disc(frame,satin,-1.196,.315,0,.035,.01,true);
box(slide,dark,-.991,.686,0,.126,.058,.053,.008);
box(slide,lume,-.924,.69,0,.008,.036,.026,.003);
box(slide,dark,.818,.666,0,.22,.038,.31,.012);
for(const s of [-1,1]){
  box(slide,blue,.855,.711,s*.099,.146,.069,.102,.008);
  disc(slide,lume,.93,.715,s*.094,.017,.007,true);
}
box(slide,dark,1.004,.473,0,.032,.224,.205,.016);
for(let i=0;i<8;i++)box(slide,blue,1.023,.391+i*.023,0,.008,.009,.17,0);

// Contoured frame and open trigger guard.
plate(frame,dark,[[-1.106,.246],[.97,.246],[1.08,.194],[1.12,.132],[.927,.091],[.859,.017],[.861,-.117],[1.063,-.865],[.466,-.955],[.225,-.16],[.125,-.10],[.095,.078],[-.42,.09],[-.54,.129],[-1.04,.129]],.302,0,.021);
plate(frame,blue,[[-.527,.125],[-.43,.177],[.213,.174],[.254,-.19],[.119,-.237],[-.35,-.237],[-.458,-.194],[-.49,-.103]],.172,0,.012,
[[-.45,.091],[-.401,-.113],[-.335,-.167],[.088,-.167],[.155,-.111],[.13,.089]]);
plate(frame,brass,[[-.09,.122],[.01,.128],[-.055,.019],[-.061,-.053],[-.027,-.121],[-.087,-.098],[-.125,-.025]],.067,0,.008);
plate(mag,dark,[[.448,-.95],[1.071,-.862],[1.105,-.964],[.482,-1.057]],.356,0,.02);
box(mag,brass,.77,-.948,0,.624,.012,.39,.004,.145);
for(let i=0;i<5;i++)box(frame,blue,-.993+i*.108,.12,0,.079,.049,.294,.009);
for(const s of [-1,1]){
  const z=s*.182;
  plate(slide,satin,[[-1.126,.354],[-1.09,.55],[-1.03,.582],[.91,.582],[.95,.524],[.93,.366],[.88,.322],[-1.08,.322]],.005,z,.003);
  box(slide,brass,-.1,.328,s*.188,1.93,.013,.008,.002);
  box(slide,gold,-.274,.558,s*.188,1.235,.006,.004,0);
  for(const [x,count] of [[-.987,5],[.45,8]])for(let i=0;i<count;i++){
    const u=x+i*.060;
    box(slide,dark,u,.446,s*.19,.033,.183,.013,.003,-.265);
    box(slide,blue,u+.013,.446,s*.198,.009,.181,.009,.002,-.265);
  }
  plate(slide,blue,[[-.645,.382],[-.586,.516],[.228,.516],[.158,.382]],.006,s*.189,.003);
  // Long meander inlay with repeating key motif.
  for(let i=0;i<7;i++){
    const x=-.566+i*.096;
    stroke(slide,brass,[[x,.419],[x,.482],[x+.07,.482],[x+.07,.444],[x+.038,.444],[x+.038,.462]].map(([u,v])=>[u,v,s*.195]),.004);
  }
  box(slide,brass,-.245,.418,s*.195,.649,.008,.006,0);
  for(const [x,y,r] of [[.35,.446,.033],[.075,.193,.041],[.771,.155,.05],[.296,.047,.046]]){
    disc(frame,dark,x,y,s*.17,r,.048);
    disc(frame,brass,x,y,s*.196,r*.66,.008);
    box(frame,dark,x,y,s*.201,r*.95,.009,.005,0,.7);
  }
  plate(frame,blue,[[.34,.174],[.694,.174],[.718,.127],[.296,.127]],.029,s*.172,.006);
  for(let i=0;i<8;i++)box(frame,dark,.375+i*.037,.151,s*.196,.012,.033,.011,0,.22);
  const outline=[[.334,-.057],[.413,.027],[.739,.027],[.807,-.086],[1.005,-.807],[.522,-.873]];
  plate(frame,brass,outline,.017,s*.173,.014);
  plate(frame,panel,[[.356,-.061],[.427,.009],[.724,.009],[.788,-.092],[.981,-.793],[.536,-.852]],.024,s*.197,.012);
  // Curved carved lines following the sweep of the walnut panels.
  for(let i=0;i<23;i++){
    const y=-.113-i*.028, x=.415-.255*y;
    const curve=[];
    for(let k=0;k<=8;k++){
      const u=k/8;
      curve.push([x+u*(.29-.065*y), y+.041*Math.sin(u*3.1+i*.086)-u*.025,s*.221]);
    }
    stroke(frame,i%4===0?ridge:dark,curve,.004);
  }
  for(const [x,y] of [[.553,-.059],[.753,-.778]]){
    disc(frame,dark,x,y,s*.219,.033,.018);
    disc(frame,brass,x,y,s*.232,.021,.009);
    box(frame,voidMat,x,y,s*.238,.029,.007,.005,0,-.65);
  }
  disc(frame,dark,.656,-.36,s*.221,.143,.026);
  torus(frame,brass,.656,-.36,s*.238,.131,.011);
  torus(frame,gold,.656,-.36,s*.238,.110,.003);
  for(let i=0;i<12;i++){
    const a=i*Math.PI/6, r=.073;
    box(frame,i%3?brass:gold,.656+r*Math.cos(a),-.36+r*Math.sin(a),s*.238,i%3?.038:.057,.010,.008,.002,a);
  }
  disc(frame,brass,.656,-.36,s*.239,.034,.011);
  disc(frame,gold,.656,-.36,s*.247,.022,.005);
}

for(const [name,{material,geos,parent}] of parts){
  const mesh=new T.Mesh(mergeGeometries(geos),material);
  mesh.name=name;
  parent.add(mesh);
}
// GLTFExporter uses the browser FileReader API even for an untextured GLB.
globalThis.FileReader=class {
  async readAsArrayBuffer(blob){
    this.result=await blob.arrayBuffer();
    this.onloadend();
  }
};
const binary=await new GLTFExporter().parseAsync(root,{binary:true});
await writeFile(new URL(legacy?'../../build/legacy.glb':'./sidearm.glb',import.meta.url),new Uint8Array(binary));
console.log(parts.size,'batches,',binary.byteLength,'bytes');

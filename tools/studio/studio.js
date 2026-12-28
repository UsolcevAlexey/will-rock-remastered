import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const el = selector => document.querySelector(selector);
const viewport = el('#viewport');
const modes = [...document.querySelectorAll('[data-view]')];
const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.08;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.domElement.tabIndex = 0;
renderer.domElement.setAttribute('aria-label', 'Sidearm. Drag to orbit, scroll to zoom, R to reset.');
viewport.append(renderer.domElement);

const camera = new THREE.PerspectiveCamera(32, 1, 0.015, 50);
const scene = new THREE.Scene();
const controls = new OrbitControls(camera, renderer.domElement);
controls.enablePan = false;
controls.minDistance = 0.45;
controls.maxPolarAngle = Math.PI * 0.92;

const room = new RoomEnvironment();
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(room, 0.04).texture;
scene.environmentIntensity = 0.75;
room.dispose();
pmrem.dispose();

function light(position, intensity) {
  const lamp = new THREE.DirectionalLight(0xffffff, intensity);
  lamp.position.set(...position);
  scene.add(lamp);
  return lamp;
}
const key = light([-2.5, 5, 3.8], 2.5);
const rim = light([2, 2.7, -4.2], 4.2);
const fill = light([2.6, 0.4, 3], 0.85);
key.castShadow = true;
key.shadow.mapSize.set(2048, 2048);
Object.assign(key.shadow.camera, { left: -3, right: 3, top: 3, bottom: -3, near: 1, far: 14 });
key.shadow.normalBias = 0.003;
key.shadow.bias = -0.00015;
const floor = new THREE.Mesh(
  new THREE.PlaneGeometry(20, 20),
  new THREE.ShadowMaterial({ opacity: 0.21, transparent: true })
);
floor.rotation.x = -Math.PI / 2;
floor.receiveShadow = true;
scene.add(floor);

const { scene: model } = await new GLTFLoader().loadAsync(
  new URL('../../assets-src/sidearm/sidearm.glb', import.meta.url).href
);
// Generate seamless surface detail in model space for the review renderer.
// Use an object-space varying so the grain stays fixed during orbit.
function finish(material) {
  const wood = material.name.startsWith('Walnut');
  if (!wood && material.metalness < .5) return;
  material.customProgramCacheKey = () => wood ? 'walnut' : 'brushed';
  material.onBeforeCompile = shader => {
    shader.vertexShader = 'varying vec3 surfacePoint;\n' + shader.vertexShader.replace(
      '#include <begin_vertex>', '#include <begin_vertex>\nsurfacePoint = position;');
    const noise = `
      varying vec3 surfacePoint;
      float dust(vec2 p) {
        vec3 h = fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));
        h += dot(h,h.yzx+33.33);
        return fract((h.x+h.y)*h.z);
      }
      float grain(vec2 p) {
        vec2 i=floor(p), t=fract(p);
        t=t*t*(3.-2.*t);
        return mix(mix(dust(i),dust(i+vec2(1,0)),t.x),
                   mix(dust(i+vec2(0,1)),dust(i+vec2(1)),t.x),t.y);
      }`;
    const walnut = `
      vec2 p = vec2(surfacePoint.x + surfacePoint.y*.25, surfacePoint.y);
      p.x += grain(p*vec2(6.,4.))*.045 + grain(p*vec2(24.,12.))*.009;
      float rings = sin(p.x*250. + 2.0*grain(p*vec2(31.,3.)));
      float fleck = grain(p*vec2(280.,26.));
      float relief = .5*rings + fleck - .5;
      diffuseColor.rgb *= vec3(.79,.69,.59) + vec3(.38,.47,.49)*relief;`;
    const steel = `
      vec2 p = surfacePoint.xy + vec2(.37,.73)*surfacePoint.z;
      float satin = grain(p*vec2(14.,390.))-.5;
      float patina = grain(p*12.)-.5;
      float relief = satin + patina*.45 + (grain(p*245.)-.5)*.8;
      diffuseColor.rgb *= .91 + .32*relief;`;
    shader.fragmentShader = noise + '\n' + shader.fragmentShader
      .replace('#include <color_fragment>', '#include <color_fragment>\n' + (wood ? walnut : steel))
      .replace('#include <roughnessmap_fragment>',
        '#include <roughnessmap_fragment>\nroughnessFactor = clamp(roughnessFactor + relief*.105,.16,.85);');
  };
}

let triangles = 0;
model.traverse(obj => {
  if (!obj.isMesh) return;
  finish(obj.material);
  obj.castShadow = obj.receiveShadow = true;
  triangles += (obj.geometry.index ?? obj.geometry.attributes.position).count / 3;
});
if (!triangles) throw Error('Model contains no triangles.');
scene.add(model);
const bounds = new THREE.Box3().setFromObject(model, true);
const center = bounds.getCenter(new THREE.Vector3());
const size = bounds.getSize(new THREE.Vector3());
floor.position.y = bounds.min.y - 0.04;
el('#triangles').textContent = triangles.toLocaleString('en-US');
el('#stats').hidden = false;
el('#status').hidden = true;
for (const button of document.querySelectorAll('button')) button.disabled = false;

let mode = ['first','profile'].includes(location.hash.slice(1)) ? location.hash.slice(1) : 'studio';
let framing;
function render() {
  renderer.render(scene, camera);
}
function changeLighting(cool) {
  document.body.dataset.light = cool ? 'cool' : 'bronze';
  el('#light span').textContent = cool ? 'Daylight' : 'Bronze';
  key.color.setHex(cool ? 0xe4f2ff : 0xffdfbb);
  fill.color.setHex(cool ? 0xe5f2ff : 0xc7d9ff);
  rim.color.setHex(cool ? 0xadd8ff : 0xffb767);
  render();
}

function view(next) {
  mode = next;
  const first = mode === 'first';
  floor.visible = !first;
  el('main').classList.toggle('inspecting', first);
  modes.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.view === mode)));
  camera.fov = first ? 55 : 32;
  camera.updateProjectionMatrix();
  controls.target.copy(center);
  if (first) {
    // Review the sight line from above the rear of the slide, looking along -X.
    const offset = Math.min(0.93, camera.aspect * 0.46);
    camera.position.set(bounds.max.x + 1.39, 1.21, offset);
    controls.target.set(center.x, 1.06, offset);
  } else {
    const direction = mode === 'studio'
      ? new THREE.Vector3(-0.59, 0.30, 1).normalize()
      : new THREE.Vector3(0, 0, 1);
    // Fit the model's projected bounds without relying on a specific screen size.
    camera.position.copy(center).add(direction);
    camera.lookAt(center);
    const inverse = camera.quaternion.clone().invert();
    const half = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
    let distance = 0;
    for (const x of [-1, 1]) for (const y of [-1, 1]) for (const z of [-1, 1]) {
      const corner = new THREE.Vector3(x, y, z).multiply(size).multiplyScalar(0.5).applyQuaternion(inverse);
      distance = Math.max(distance, corner.z + Math.max(
        Math.abs(corner.x) / (camera.aspect * 0.89), Math.abs(corner.y) / 0.92
      ) / half);
    }
    camera.position.copy(center).addScaledVector(direction, distance);
  }
  framing = camera.position.distanceTo(controls.target);
  controls.maxDistance = Math.max(12, framing * 2.4);
  controls.update();
  render();
}

function resize() {
  const { clientWidth: width, clientHeight: height } = viewport;
  if (!width || !height) return;
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.setSize(width, height);
  camera.aspect = width / height;
  view(mode);
}
controls.addEventListener('change', () => {
  el('main').classList.toggle('inspecting', mode === 'first' || controls.getDistance() < framing * 0.86);
  render();
});
modes.forEach(button => button.onclick = () => view(button.dataset.view));
el('#light').onclick = () => changeLighting(document.body.dataset.light !== 'cool');
el('#reset').onclick = () => view(mode);
if (document.fullscreenEnabled) {
  const expand = el('#expand');
  expand.hidden = false;
  expand.onclick = async () => {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await document.documentElement.requestFullscreen();
  };
  document.addEventListener('fullscreenchange', () => {
    expand.setAttribute('aria-label', document.fullscreenElement ? 'Exit fullscreen' : 'Enter fullscreen');
  });
}
document.addEventListener('keydown', event => {
  if (event.ctrlKey || event.altKey || event.metaKey || event.repeat) return;
  if (event.code === 'KeyR') view(mode);
  if (event.code === 'KeyL') el('#light').click();
  if (/^Digit[1-3]$/.test(event.code)) modes[Number(event.key) - 1]?.click();
});
resize();
changeLighting(false);
new ResizeObserver(resize).observe(viewport);

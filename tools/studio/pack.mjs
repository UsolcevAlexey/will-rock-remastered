import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';

const read = file => readFileSync(new URL(file, import.meta.url));
const three = '../../build/deps/node_modules/three/';
const js = source => 'data:text/javascript;base64,' + Buffer.from(source).toString('base64');
const imports = { three: js(read(three + 'build/three.module.min.js')) };
for (const name of ['environments/RoomEnvironment', 'controls/OrbitControls', 'utils/BufferGeometryUtils', 'loaders/GLTFLoader']) {
  const src = read(three + 'examples/jsm/' + name + '.js').toString()
    .replaceAll('../utils/BufferGeometryUtils.js', 'three/addons/utils/BufferGeometryUtils.js');
  imports['three/addons/' + name + '.js'] = js(src);
}
const model = read('../../assets-src/sidearm/sidearm.glb');
const source = read('studio.js').toString()
  .replace("new URL('../../assets-src/sidearm/sidearm.glb', import.meta.url).href",
    "'data:model/gltf-binary;base64," + model.toString('base64') + "'");
if (!source.includes('data:model/gltf-binary;')) throw Error('Missing model reference');
const html = read('index.html').toString()
  .replace(/<script type="importmap">[^]*?<\/script>/, () =>
    '<script type="importmap">' + JSON.stringify({imports}) + '</script>')
  .replace('<link rel="stylesheet" href="studio.css">', () => '<style>' + read('studio.css') + '</style>')
  .replace("import('./studio.js')", () => 'import(' + JSON.stringify(js(source)) + ')')
  .replace('</head>', () => '<!-- Three.js\n' + read(three + 'LICENSE') + '-->\n</head>');
mkdirSync(new URL('../../build/', import.meta.url), {recursive:true});
writeFileSync(new URL('../../build/Sidearm.html', import.meta.url), html);

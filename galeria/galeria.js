import {
  ACESFilmicToneMapping, AnimationMixer, Box3, CanvasTexture, DirectionalLight,
  Group, HemisphereLight, LoopOnce, Mesh, MeshBasicMaterial, PerspectiveCamera,
  Plane, PlaneGeometry, PMREMGenerator, Raycaster, Scene, Spherical, Vector2, Vector3, WebGLRenderer,
} from 'three';
import { OrbitControls } from './vendor/three/examples/jsm/controls/OrbitControls.js';
import { RoomEnvironment } from './vendor/three/examples/jsm/environments/RoomEnvironment.js';
import { GLTFLoader } from './vendor/three/examples/jsm/loaders/GLTFLoader.js';
import { createSeverinoMotion } from './severino-motion.js';

const models = {
  victor: {
    name: 'Victor Viana',
    category: 'personagens',
    description: 'Retrato 3D de corpo inteiro, com cabelo raspado, camiseta preta e jeans escuro.',
  },
  severino: {
    name: 'Severino',
    category: 'personagens',
    description: 'Assistente virtual com visor animado e crachá Unimed.',
  },
  'sala-ti': {
    name: 'Sala de TI',
    category: 'cenarios',
    room: true,
    description: 'Reconstituição da sala a partir do vídeo e das fotos, com três estações e corte automático das paredes.',
  },
};
const directions = {
  front: new Vector3(0, 0.04, 1),
  side: new Vector3(1, 0.04, 0),
  back: new Vector3(0, 0.04, -1),
  initial: new Vector3(0.25, 0.09, 1),
};
const roomDirections = {
  front: new Vector3(0, .19, 1),
  side: new Vector3(.09, .92, 1),
  back: new Vector3(0, 1, .02),
  initial: new Vector3(.09, .92, 1),
};
const viewNames = {
  character: { front: 'Frente', side: 'Lado', back: 'Costas' },
  room: { front: 'Entrada', side: 'Isométrica', back: 'Superior' },
};
const stage = document.querySelector('#stage');
const status = document.querySelector('#status');
const preview = document.querySelector('#preview');
const viewerType = document.querySelector('#viewer-type');
const waveButton = document.querySelector('#wave');
const motionPanel = document.querySelector('#motion-panel');
const motionSelect = document.querySelector('#motion-select');
const motionAuto = document.querySelector('#motion-auto');
const castPanel = document.querySelector('#scene-cast');
const castSelect = document.querySelector('#scene-character');
const castList = document.querySelector('#scene-cast-list');
const castStatus = document.querySelector('#scene-cast-status');
const addCast = document.querySelector('#add-scene-character');
const resetButton = document.querySelector('#reset');
const viewButtons = document.querySelectorAll('[data-view]');
const picker = document.querySelector('#picker');
const categoryButtons = document.querySelectorAll('[data-category]');
const insertDialog = document.querySelector('#insert-dialog');
const insertForm = document.querySelector('#insert-form');
const insertCategory = document.querySelector('#insert-category');
const insertFile = document.querySelector('#insert-file');
const insertError = document.querySelector('#insert-error');
const confirmInsert = document.querySelector('#confirm-insert');
const loader = new GLTFLoader();
const assets = new Map();
const actorAssets = new Map();
const sceneCasts = new Map();
const liveActors = new Map();
const embedded = JSON.parse(document.querySelector('#arquivos-3d').textContent);
const downloadUrls = new Map();

let display;
let activeModel;
let selection;
let category = 'personagens';
let nextImport = 0;
let height = 2.3;
let width = 1.4;
let depth = 1;
let mixer;
let wave;
let motion;
let roomWalls;
let cutWall;
let sceneFloor = 0;
let unitScale = 1;
let placement;

function makeDisplay() {
  const scene = new Scene();
  const camera = new PerspectiveCamera(36, 1, 0.05, 50);
  camera.position.set(1, 1.5, 4.5);
  const renderer = new WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.toneMapping = ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.2;
  renderer.domElement.tabIndex = 0;
  renderer.domElement.setAttribute('aria-label', 'Modelo 3D. Use as setas para girar e as teclas mais e menos para aproximar ou afastar.');
  renderer.domElement.setAttribute('aria-describedby', 'viewer-help');

  const pmrem = new PMREMGenerator(renderer);
  const room = new RoomEnvironment();
  scene.environment = pmrem.fromScene(room, 0.04).texture;
  scene.environmentIntensity = 0.64;
  room.dispose();
  pmrem.dispose();
  scene.add(new HemisphereLight(0xdaf0ff, 0x777461, 1.45));
  const key = new DirectionalLight(0xffebd7, 2.25);
  key.position.set(4, 5, 6);
  const rim = new DirectionalLight(0xb1ddff, 1.6);
  rim.position.set(-2, 4, -3);
  scene.add(key, rim);

  const shadowCanvas = document.createElement('canvas');
  shadowCanvas.width = shadowCanvas.height = 128;
  const context = shadowCanvas.getContext('2d');
  const gradient = context.createRadialGradient(64, 64, 6, 64, 64, 63);
  gradient.addColorStop(0, 'rgba(0, 0, 0, 0.62)');
  gradient.addColorStop(0.55, 'rgba(0, 0, 0, 0.38)');
  gradient.addColorStop(1, 'rgba(0, 0, 0, 0)');
  context.fillStyle = gradient;
  context.fillRect(0, 0, 128, 128);
  const shadow = new Mesh(new PlaneGeometry(1.6, 1.03), new MeshBasicMaterial({
    map: new CanvasTexture(shadowCanvas), transparent: true, depthWrite: false,
  }));
  shadow.rotation.x = -Math.PI / 2;
  scene.add(shadow);

  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.enablePan = false;
  controls.minDistance = 1.05;
  controls.maxDistance = 10;
  controls.minPolarAngle = Math.PI / 8;
  controls.maxPolarAngle = Math.PI * 0.53;
  controls.target.set(0, height / 2, 0);
  controls.update();
  stage.insertBefore(renderer.domElement, status);

  let needsRender = true;
  const invalidate = () => { needsRender = true; };
  controls.addEventListener('change', invalidate);
  const resize = () => {
    camera.aspect = stage.clientWidth / Math.max(1, stage.clientHeight);
    camera.updateProjectionMatrix();
    renderer.setSize(stage.clientWidth, stage.clientHeight, false);
    invalidate();
  };
  new ResizeObserver(resize).observe(stage);
  resize();
  let previous = performance.now();
  renderer.setAnimationLoop(time => {
    const delta = Math.max(0, Math.min(0.08, (time - previous) / 1000));
    const animating = motion || wave?.isRunning();
    if (motion) motion.update(delta);
    else if (animating) mixer.update(delta);
    let actorsMoving = false;
    for (const actor of liveActors.values()) {
      if (actor.motion) {
        actor.motion.update(delta);
        actorsMoving = true;
      }
    }
    previous = time;
    controls.update();
    if (!needsRender && !animating && !actorsMoving) return;
    needsRender = false;
    if (roomWalls) updateRoomCut(camera.position, controls.target);
    renderer.render(scene, camera);
  });
  let pointerStart;
  renderer.domElement.addEventListener('pointerdown', event => {
    pointerStart = placement && event.button === 0 ? [event.clientX, event.clientY] : undefined;
  });
  renderer.domElement.addEventListener('pointerup', event => {
    if (pointerStart && Math.hypot(event.clientX - pointerStart[0], event.clientY - pointerStart[1]) < 6) {
      placeActor(event, renderer.domElement, camera);
    }
    pointerStart = undefined;
  });
  renderer.domElement.addEventListener('keydown', event => {
    const orbit = new Spherical().setFromVector3(camera.position.clone().sub(controls.target));
    switch (event.key) {
      case 'ArrowLeft': orbit.theta -= 0.16; break;
      case 'ArrowRight': orbit.theta += 0.16; break;
      case 'ArrowUp': orbit.phi -= 0.12; break;
      case 'ArrowDown': orbit.phi += 0.12; break;
      case '+': case '=': orbit.radius *= 0.88; break;
      case '-': orbit.radius /= 0.88; break;
      default: return;
    }
    event.preventDefault();
    camera.position.setFromSpherical(orbit.makeSafe()).add(controls.target);
    controls.update();
  });
  return { camera, scene, controls, renderer, shadow, invalidate };
}

function roomDistance(direction, tangent, aspect) {
  const right = new Vector3(direction.z, 0, -direction.x).normalize();
  const up = new Vector3().crossVectors(direction, right);
  let distance = 0;
  for (const x of [-width/2, width/2]) {
    for (const y of [-height/2, height/2]) {
      for (const z of [-depth/2, depth/2]) {
        const corner = new Vector3(x, y, z);
        const projection = Math.max(Math.abs(corner.dot(right)) / aspect, Math.abs(corner.dot(up)));
        distance = Math.max(distance, corner.dot(direction) + projection * 1.12 / tangent);
      }
    }
  }
  return distance;
}

function updateRoomCut(camera, target) {
  const x = camera.x - target.x;
  const y = camera.y - target.y;
  const z = camera.z - target.z;
  const top = Math.hypot(x, z) < Math.abs(y) * .18;
  const scores = { east: x / width, west: -x / width, south: z / depth, north: -z / depth };
  let next = top ? undefined : Object.keys(scores).reduce((best, side) =>
    scores[side] > scores[best] ? side : best);
  if (next && cutWall && next !== cutWall && scores[next] < scores[cutWall] * 1.07) {
    next = cutWall;
  }
  if (next === cutWall) return;
  for (const [side, wall] of Object.entries(roomWalls)) wall.visible = side !== next;
  cutWall = next;
  stage.dataset.cutWall = next ?? '';
}

function setView(view) {
  if (!activeModel) return;
  const { camera, controls } = display;
  const tangent = Math.tan(camera.getEffectiveFOV() * Math.PI / 360);
  const room = models[selection].room;
  const direction = (room ? roomDirections : directions)[view].clone().normalize();
  const horizontal = view === 'side' ? depth : Math.max(width, depth);
  const distance = room
    ? roomDistance(direction, tangent, camera.aspect)
    : Math.max(height * 0.565, horizontal * 0.63 / camera.aspect) / tangent + depth * 0.12;
  controls.target.set(0, height / 2, 0);
  camera.position.copy(direction).multiplyScalar(distance).add(controls.target);
  controls.update();
  display.invalidate();
}

function showStatus(message) {
  status.textContent = message;
  status.hidden = !message;
}

function setControls(enabled) {
  resetButton.disabled = !enabled;
  viewButtons.forEach(button => { button.disabled = !enabled; });
  waveButton.hidden = !enabled || !wave || Boolean(motion);
  motionPanel.hidden = !enabled || !motion;
  castPanel.hidden = !enabled || models[selection]?.category !== 'cenarios';
}

function readBytes(id, extension) {
  return Uint8Array.from(atob(embedded[id][extension].data), character => character.charCodeAt(0));
}

function previewUrl(id) {
  return `data:image/png;base64,${embedded[id].png.data}`;
}

function setDownload(id, extension, mime) {
  const link = document.querySelector(`#${extension}-link`);
  const file = extension === 'glb' ? models[id].file : undefined;
  const filename = file?.name ?? embedded[id]?.[extension]?.name;
  link.hidden = !filename;
  if (!filename) {
    link.removeAttribute('href');
    return;
  }
  const key = `${id}:${extension}`;
  if (!downloadUrls.has(key)) {
    const blob = file ?? new Blob([readBytes(id, extension)], { type: mime });
    downloadUrls.set(key, URL.createObjectURL(blob));
  }
  link.href = downloadUrls.get(key);
  link.download = filename;
}

function loadAsset(id) {
  if (!assets.has(id)) {
    assets.set(id, loader.parseAsync(readBytes(id, 'glb').buffer, '').catch(error => {
      assets.delete(id);
      throw error;
    }));
  }
  return assets.get(id);
}

function reportCast(message = '') {
  castStatus.textContent = message;
  castStatus.hidden = !message;
}

function clearPlacement() {
  placement = undefined;
  delete stage.dataset.placement;
  reportCast();
}

function removeLiveActor(id) {
  const actor = liveActors.get(id);
  if (actor) {
    actor.motion?.dispose();
    actor.mount.removeFromParent();
    liveActors.delete(id);
    display.invalidate();
  }
}

function placeActor(event, canvas, camera) {
  const actor = liveActors.get(placement);
  if (!actor) return;
  const rect = canvas.getBoundingClientRect();
  const pointer = new Vector2((event.clientX - rect.left) / rect.width * 2 - 1,
    1 - (event.clientY - rect.top) / rect.height * 2);
  const ray = new Raycaster();
  ray.setFromCamera(pointer, camera);
  const point = ray.ray.intersectPlane(new Plane(new Vector3(0, 1, 0), -sceneFloor), new Vector3());
  if (!point || Math.abs(point.x) > width * .48 || Math.abs(point.z) > depth * .48) {
    reportCast('Clique em um ponto do piso dentro do cenário.');
    return;
  }
  const position = sceneCasts.get(selection).get(placement);
  position.copy(point);
  actor.mount.position.copy(point);
  display.invalidate();
  clearPlacement();
}

function refreshCast() {
  const cast = sceneCasts.get(selection);
  const previous = castSelect.value;
  const available = Object.entries(models).filter(([id, model]) =>
    model.category === 'personagens' && !cast.has(id));
  castSelect.replaceChildren(...available.map(([id, model]) => new Option(model.name, id)));
  if (available.some(([id]) => id === previous)) castSelect.value = previous;
  castSelect.disabled = addCast.disabled = available.length === 0;
  castList.replaceChildren();
  castList.hidden = cast.size === 0;
  for (const id of cast.keys()) {
    const item = document.createElement('li');
    const name = document.createElement('span');
    name.textContent = models[id].name;
    const position = document.createElement('button');
    position.type = 'button';
    position.textContent = 'Posicionar';
    position.setAttribute('aria-label', `Posicionar ${models[id].name}`);
    position.disabled = !liveActors.has(id);
    position.addEventListener('click', () => {
      placement = id;
      stage.dataset.placement = '';
      reportCast(`Clique no piso para posicionar ${models[id].name}.`);
    });
    const remove = document.createElement('button');
    remove.type = 'button';
    remove.textContent = 'Remover';
    remove.setAttribute('aria-label', `Remover ${models[id].name}`);
    remove.addEventListener('click', () => {
      if (placement === id) clearPlacement();
      cast.delete(id);
      removeLiveActor(id);
      refreshCast();
    });
    item.append(name, position, remove);
    castList.append(item);
  }
}

async function mountActor(sceneId, id, position) {
  const roomMount = activeModel;
  const cast = sceneCasts.get(sceneId);
  try {
    if (!actorAssets.has(id)) {
      const buffer = models[id].file?.arrayBuffer() ?? Promise.resolve(readBytes(id, 'glb').buffer);
      actorAssets.set(id, buffer.then(data => loader.parseAsync(data, '')).catch(error => {
        actorAssets.delete(id);
        throw error;
      }));
    }
    const gltf = await actorAssets.get(id);
    if (selection !== sceneId || activeModel !== roomMount || cast.get(id) !== position) return;
    const bounds = new Box3().setFromObject(gltf.scene);
    const center = bounds.getCenter(new Vector3());
    const size = bounds.getSize(new Vector3());
    const desiredHeight = id === 'severino' ? 1.12 : 1.74;
    const scale = models[sceneId].room
      ? unitScale * desiredHeight / size.y
      : width * (id === 'severino' ? .24 : .37) / Math.max(size.y, size.x, size.z);
    if (!Number.isFinite(scale)) throw new Error('Personagem sem altura útil.');
    const mount = new Group();
    const offset = new Group();
    offset.scale.setScalar(scale);
    offset.position.set(-center.x * scale, -bounds.min.y * scale, -center.z * scale);
    offset.add(gltf.scene);
    mount.add(offset);
    mount.position.copy(position);
    const actorMotion = id === 'severino' ? createSeverinoMotion(gltf.scene, gltf.animations) : undefined;
    display.scene.add(mount);
    liveActors.set(id, { mount, motion: actorMotion });
    display.invalidate();
    refreshCast();
  } catch (error) {
    if (selection !== sceneId || activeModel !== roomMount || cast.get(id) !== position) return;
    cast.delete(id);
    refreshCast();
    reportCast(`Não foi possível adicionar ${models[id].name}.`);
    console.error(error);
  }
}

addCast.addEventListener('click', () => {
  const id = castSelect.value;
  const cast = sceneCasts.get(selection);
  if (!id || !cast || cast.has(id)) return;
  const index = cast.size;
  const x = id === 'severino' ? -.17 : id === 'victor' ? .17 : ((index % 3) - 1) * .24;
  const z = id === 'severino' || id === 'victor' ? .12 : -.05 + (Math.floor(index / 3) % 3) * .18;
  const position = new Vector3(width * x, sceneFloor, depth * z);
  cast.set(id, position);
  clearPlacement();
  refreshCast();
  mountActor(selection, id, position);
});

async function selectModel(id) {
  if (selection === id && activeModel) return;
  selection = id;
  const { name, description, room } = models[id];
  stage.dataset.character = id;
  document.querySelector('#model-name').textContent = name;
  document.querySelector('#model-description').textContent = description;
  setDownload(id, 'glb', 'model/gltf-binary');
  setDownload(id, 'blend', 'application/octet-stream');
  picker.querySelectorAll('[data-character]').forEach(button =>
    button.setAttribute('aria-pressed', String(button.dataset.character === id)));
  if (embedded[id]) preview.src = previewUrl(id);
  else preview.removeAttribute('src');
  preview.alt = `Prévia de ${name}`;
  preview.hidden = !embedded[id];
  setControls(false);
  viewButtons.forEach(button => {
    button.textContent = viewNames[room ? 'room' : 'character'][button.dataset.view];
  });

  if (!display) {
    viewerType.textContent = 'Prévia renderizada';
    showStatus('O navegador não disponibilizou WebGL para a visualização 3D.');
    return;
  }
  display.renderer.toneMappingExposure = id === 'severino' ? 0.92 : 1.2;
  display.controls.minPolarAngle = room ? .02 : Math.PI / 8;
  display.controls.minDistance = room ? .65 : 1.05;
  display.shadow.visible = !room;
  if (activeModel) {
    clearPlacement();
    for (const actorId of liveActors.keys()) removeLiveActor(actorId);
    motion?.dispose();
    mixer?.stopAllAction();
    display.scene.remove(activeModel);
    activeModel = mixer = wave = motion = undefined;
    if (roomWalls) {
      Object.values(roomWalls).forEach(wall => { wall.visible = true; });
      roomWalls = cutWall = undefined;
      delete stage.dataset.cutWall;
    }
    display.invalidate();
  }
  showStatus('Carregando modelo 3D…');
  try {
    const gltf = await loadAsset(id);
    if (selection !== id || activeModel) return;
    // Ajuste no contêiner para preservar as escalas e posições animadas do arquivo.
    const bounds = new Box3().setFromObject(gltf.scene);
    const center = bounds.getCenter(new Vector3());
    const mount = new Group();
    mount.add(gltf.scene);
    const dimensions = bounds.getSize(new Vector3());
    const scale = 2.26 / Math.max(dimensions.x, dimensions.y, dimensions.z);
    unitScale = scale;
    sceneFloor = room ? (.022 - bounds.min.y) * scale : 0;
    mount.scale.setScalar(scale);
    mount.position.set(-center.x * scale, -bounds.min.y * scale, -center.z * scale);
    activeModel = mount;
    display.scene.add(activeModel);
    height = dimensions.y * scale;
    width = dimensions.x * scale;
    depth = dimensions.z * scale;
    if (room) {
      roomWalls = Object.fromEntries(['north','east','south','west'].map(side =>
        [side, gltf.scene.getObjectByName(`Cutaway_${side}`)]));
    }
    mixer = new AnimationMixer(gltf.scene);
    const gesture = gltf.animations.find(clip => /^(?:\d+_)?aceno$/i.test(clip.name));
    wave = gesture ? mixer.clipAction(gesture) : undefined;
    wave?.setLoop(LoopOnce, 1);
    if (id === 'severino') {
      motion = createSeverinoMotion(gltf.scene, gltf.animations);
      motion?.setAutomatic(motionAuto.checked);
    }
    setView('initial');
    setControls(true);
    if (models[id].category === 'cenarios') {
      if (!sceneCasts.has(id)) sceneCasts.set(id, new Map());
      refreshCast();
      for (const [actorId, position] of sceneCasts.get(id)) mountActor(id, actorId, position);
    }
    viewerType.textContent = room ? 'Corte automático' : 'Vista interativa';
    preview.hidden = true;
    showStatus('');
  } catch (error) {
    if (selection !== id) return;
    console.error(error);
    viewerType.textContent = 'Prévia renderizada';
    showStatus('Não foi possível carregar o modelo 3D. Selecione o item para tentar de novo.');
  }
}

try {
  display = makeDisplay();
} catch (error) {
  console.error(error);
}
picker.querySelectorAll('[data-character]').forEach(button => {
  button.querySelector('img').src = previewUrl(button.dataset.character);
});
picker.addEventListener('click', event => {
  const button = event.target.closest('[data-character]');
  if (button) selectModel(button.dataset.character);
});

function showCategory(value) {
  category = value;
  categoryButtons.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.category === value)));
  let count = 0;
  picker.querySelectorAll('[data-character]').forEach(button => {
    button.hidden = models[button.dataset.character].category !== value;
    if (!button.hidden) count += 1;
  });
  document.querySelector('#empty-category').hidden = count !== 0;
}

categoryButtons.forEach(button => button.addEventListener('click', () => showCategory(button.dataset.category)));
document.querySelector('#insert').addEventListener('click', () => {
  insertForm.reset();
  insertCategory.value = category;
  insertError.hidden = true;
  insertDialog.showModal();
});
document.querySelector('#cancel-insert').addEventListener('click', () => insertDialog.close());

async function parseLocalModel(file) {
  const buffer = await file.arrayBuffer();
  const header = new DataView(buffer);
  if (buffer.byteLength < 20 || header.getUint32(0, true) !== 0x46546c67 ||
      header.getUint32(4, true) !== 2 || header.getUint32(8, true) !== buffer.byteLength ||
      header.getUint32(16, true) !== 0x4e4f534a) throw new Error('GLB inválido.');
  const json = new Uint8Array(buffer, 20, header.getUint32(12, true));
  const documentData = JSON.parse(new TextDecoder().decode(json));
  const resources = [...(documentData.images ?? []), ...(documentData.buffers ?? [])];
  if (resources.some(resource => resource.uri && !resource.uri.startsWith('data:'))) {
    throw new Error('O GLB depende de recursos externos.');
  }
  const gltf = await loader.parseAsync(buffer, '');
  const size = new Box3().setFromObject(gltf.scene).getSize(new Vector3()).length();
  if (!Number.isFinite(size) || size === 0) throw new Error('GLB sem geometria visível.');
  return gltf;
}

insertForm.addEventListener('submit', async event => {
  event.preventDefault();
  if (confirmInsert.disabled) return;
  const file = insertFile.files[0];
  if (!file) return;
  const targetCategory = insertCategory.value;
  insertError.hidden = true;
  confirmInsert.disabled = true;
  try {
    const gltf = await parseLocalModel(file);
    if (!insertDialog.open) return;
    const id = `local-${++nextImport}`;
    const name = file.name.replace(/\.glb$/i, '');
    models[id] = { name, file, category: targetCategory, description: 'Arquivo GLB local.' };
    assets.set(id, Promise.resolve(gltf));
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'character imported';
    button.dataset.character = id;
    const label = document.createElement('strong');
    label.textContent = name;
    button.append(label);
    picker.append(button);
    showCategory(targetCategory);
    insertDialog.close();
    selectModel(id);
  } catch (error) {
    insertError.textContent = 'Use um GLB 2.0 válido com a geometria e as texturas no mesmo arquivo.';
    insertError.hidden = false;
  } finally {
    confirmInsert.disabled = false;
  }
});
viewButtons.forEach(button => button.addEventListener('click', () => setView(button.dataset.view)));
resetButton.addEventListener('click', () => setView('initial'));
waveButton.addEventListener('click', () => wave?.reset().play());
document.querySelector('#play-motion').addEventListener('click', () => motion?.play(motionSelect.value));
motionAuto.addEventListener('change', () => motion?.setAutomatic(motionAuto.checked));
document.addEventListener('pointerdown', () => delete document.documentElement.dataset.keyboard);
document.addEventListener('keydown', event => {
  if (event.key === 'Tab') document.documentElement.dataset.keyboard = '';
  if (event.key === 'Escape' && placement) clearPlacement();
});
selectModel('severino');

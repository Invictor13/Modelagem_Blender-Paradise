import { AnimationMixer, LoopOnce, Mesh, RingGeometry } from 'three';

const TAU = Math.PI * 2;
const smooth = value => {
  const t = Math.min(1, Math.max(0, value));
  return t * t * (3 - 2 * t);
};
const clipNames = {
  wave: '02_Aceno',
  thinking: '03_Pensando',
  celebrate: '04_Comemoracao',
};
const proceduralDurations = { walk: 3.4, jump: 1.55, happy: 2.5, surprise: 2.4 };
const randomModes = ['wave', 'thinking', 'celebrate', ...Object.keys(proceduralDurations)];

export function createSeverinoMotion(scene, clips) {
  const find = name => scene.getObjectByName(name);
  const root = find('severino_root');
  const torso = find('s_torso');
  const head = find('s_headGroup');
  if (!root || !torso || !head) return undefined;
  const shoulders = ['L', 'R'].map(side => find(`s_arm${side}_pivot`));
  const elbows = ['L', 'R'].map(side => find(`s_arm${side}_elbow`));
  const legs = ['L', 'R'].map(side => find(`s_leg${side}_pivot`));
  const knees = ['L', 'R'].map(side => find(`s_leg${side}_knee`));
  const eyes = ['L', 'R'].map(side => find(`OLED_Eye_${side}`));
  const brows = ['L', 'R'].map(side => find(`OLED_Brow_${side}`));
  const fans = ['L', 'R'].map(side => find(`earFan_${side}`));
  const mouth = find('OLED_Mouth');
  const mouthFill = find('OLED_SmileFill');
  const oShape = new Mesh(new RingGeometry(.66, 1, 40), mouthFill.material);
  oShape.name = 'OLED_Surprise';
  oShape.position.copy(mouth.position);
  oShape.position.z += .06;
  oShape.visible = false;
  head.add(oShape);

  const mixer = new AnimationMixer(scene);
  const actions = new Map(Object.entries(clipNames).flatMap(([mode, name]) => {
    const clip = clips.find(candidate => candidate.name === name);
    return clip ? [[mode, mixer.clipAction(clip).setLoop(LoopOnce, 1)]] : [];
  }));
  const animatedParts = [root, torso, head, mouth, ...shoulders, ...elbows, ...legs, ...knees, ...eyes, ...brows, ...fans];
  const layers = animatedParts.map(node => ({
    node, position: node.position.clone(), orientation: node.quaternion.clone(), scale: node.scale.clone(),
  }));

  let time = 0;
  let elapsed = 0;
  let duration = 0;
  let action;
  let mode = 'idle';
  let requestedMode;
  let automatic = false;
  let nextMotion = 0;
  let nextBlink = 1.45;
  let lastRandom;

  function start(next) {
    action?.stop();
    action = actions.get(next);
    action?.reset().fadeIn(.19).play();
    mode = next;
    elapsed = 0;
    duration = action?.getClip().duration ?? proceduralDurations[next] ?? 0;
    if (next === 'idle') nextMotion = time + 3.2 + Math.random() * 3.5;
  }

  function restoreTransforms() {
    for (const { node, position, orientation, scale } of layers) {
      node.position.copy(position);
      node.quaternion.copy(orientation);
      node.scale.copy(scale);
    }
  }

  function update(delta) {
    time += delta;
    restoreTransforms();
    if (requestedMode) {
      start(requestedMode);
      requestedMode = undefined;
    }
    elapsed += delta;
    if (mode !== 'idle' && elapsed >= duration) start('idle');
    if (mode === 'idle' && automatic && time >= nextMotion) {
      const choices = randomModes.filter(candidate => candidate !== lastRandom);
      lastRandom = choices[Math.floor(Math.random() * choices.length)];
      start(lastRandom);
    }
    if (action) mixer.update(delta);
    for (const { node, position, orientation, scale } of layers) {
      position.copy(node.position);
      orientation.copy(node.quaternion);
      scale.copy(node.scale);
    }

    const breathing = Math.sin(time * TAU / 3.65);
    const envelope = smooth(elapsed / .25) * smooth((duration - elapsed) / .30);
    torso.scale.multiplyScalar(1 + breathing * .009);
    torso.scale.y *= 1 + breathing * .009;
    head.rotateY(Math.sin(time * 1.10) * .043);
    head.rotateZ(Math.sin(time * .86) * .024);

    if (time > nextBlink + .19) nextBlink = time + 2.1 + Math.random() * 2.8;
    const blinkTime = (time - nextBlink) / .19;
    const blinking = blinkTime > 0 && blinkTime < 1 ? Math.sin(Math.PI * blinkTime)**2 : 0;
    const happy = mode === 'happy' ? envelope : 0;
    const surprise = mode === 'surprise' ? envelope : 0;
    const walking = mode === 'walk' ? envelope : 0;
    const step = elapsed * TAU * 1.48;
    const landing = mode === 'jump' ? smooth((elapsed - .87) / .13) * (1 - smooth((elapsed - 1.02) / .38)) : 0;
    const crouch = mode === 'jump' ? smooth(elapsed / .32) * (1 - smooth((elapsed - .3) / .14)) : 0;
    const leap = mode === 'jump' && elapsed > .34 && elapsed < .94
      ? Math.sin(Math.PI * (elapsed - .34) / .6) : 0;
    root.position.y += leap * 1.22 - (crouch + landing) * .13 + Math.abs(Math.sin(step)) * walking * .12;
    root.position.z += Math.sin(Math.PI * Math.min(1, elapsed / 3.4)) * walking * .77;
    torso.rotateZ(Math.sin(step) * walking * .045);
    torso.rotateX((crouch + landing) * .12);
    head.rotateZ(happy * .075 - surprise * .042);
    head.rotateX(-surprise * .065 + walking * .035 * Math.sin(step * 2));

    for (let i = 0; i < 2; i += 1) {
      const sign = i === 0 ? 1 : -1;
      const stride = Math.sin(step + i * Math.PI) * walking;
      shoulders[i].rotateZ(sign * (.175 + breathing * .021 + leap * .37));
      shoulders[i].rotateX(-stride * .39 - leap * .41);
      elbows[i].rotateX(-.11 - breathing * .018 - leap * .30 - Math.max(0, -stride) * .17);
      legs[i].rotateX(stride * .42 + (crouch + landing) * .26 - leap * .18);
      knees[i].rotateX(Math.max(0, -stride) * .47 - (crouch + landing) * .50 + leap * .19);
      fans[i].rotateX(sign * ((time * TAU * 1.75) % TAU));

      eyes[i].scale.y *= Math.max(.055, (1 - blinking * .96) * (1 + surprise * .16 - happy * .29));
      eyes[i].scale.x *= 1 + surprise * .07;
      eyes[i].position.x += Math.sin(time * .93) * .040;
      eyes[i].position.z += .055 + surprise * .032;
      brows[i].position.y += .025 * breathing + surprise * .18 + happy * .08;
      brows[i].position.z += .05 + surprise * .038;
      brows[i].rotateZ(sign * (happy * .105 - surprise * .11));
    }
    mouth.visible = surprise < .32;
    mouth.scale.x *= 1 + happy * .17;
    mouth.scale.y *= 1 + happy * .21;
    mouth.position.z += .045;
    oShape.visible = !mouth.visible;
    oShape.scale.set(.20 + surprise * .12, .22 + surprise * .22, 1);
  }

  return {
    update,
    play(next) { requestedMode = next; },
    setAutomatic(enabled) {
      automatic = enabled;
      nextMotion = time + .4;
    },
    dispose() {
      restoreTransforms();
      mixer.stopAllAction();
      mixer.uncacheRoot(scene);
      mouth.visible = true;
      oShape.removeFromParent();
      oShape.geometry.dispose();
    },
  };
}

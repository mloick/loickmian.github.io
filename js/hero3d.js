/* The 3D guide: Loick's astronaut, modelled and animated in Blender (tools/blender-astronaut.py),
   loaded as a meshopt-compressed GLB. One small transparent canvas that follows a placeholder box:
   the big hero spot on the welcome screen, then the corner guide once you're aboard. */
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";

export async function createHero(canvas, { reduce = false, onClick, onReady } = {}) {
  const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true, powerPreference: "high-performance" });
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
  const scene = new THREE.Scene();
  const pm = new THREE.PMREMGenerator(renderer);
  scene.environment = pm.fromScene(new RoomEnvironment(), .04).texture;
  scene.environmentIntensity = .9;

  const camera = new THREE.PerspectiveCamera(30, 1, .1, 50);
  camera.position.set(0, 1.25, 7.2); camera.lookAt(0, 1.05, 0);

  // light: cool key, cyan and violet rims (the Deep space palette)
  const key = new THREE.DirectionalLight(0xf1f5ff, 2.2); key.position.set(-3, 5, 4); scene.add(key);
  const rimC = new THREE.PointLight(0x67e8f9, 22, 12, 1.6); rimC.position.set(2.6, 2.2, -1.5); scene.add(rimC);
  const rimV = new THREE.PointLight(0xa78bfa, 16, 12, 1.6); rimV.position.set(-2.8, .6, -1.2); scene.add(rimV);
  scene.add(new THREE.HemisphereLight(0x9fb7ff, 0x0a1430, .5));

  const stage = new THREE.Group(); scene.add(stage);

  // a soft shadow under his feet
  const sh = document.createElement("canvas"); sh.width = sh.height = 128;
  { const g = sh.getContext("2d"), r = g.createRadialGradient(64, 64, 0, 64, 64, 64); r.addColorStop(0, "rgba(0,0,0,.55)"); r.addColorStop(1, "rgba(0,0,0,0)"); g.fillStyle = r; g.fillRect(0, 0, 128, 128); }
  const shadow = new THREE.Mesh(new THREE.PlaneGeometry(1.8, 1.8), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(sh), transparent: true, depthWrite: false }));
  shadow.rotation.x = -Math.PI / 2; shadow.position.y = -.17; stage.add(shadow);

  // Y2K chrome: an iridescent ring orbiting him and a few glossy bubbles
  const chrome = new THREE.MeshPhysicalMaterial({ color: 0xdfe7ff, metalness: 1, roughness: .12, iridescence: 1, iridescenceIOR: 1.5, iridescenceThicknessRange: [180, 520], clearcoat: 1 });
  const ring = new THREE.Mesh(new THREE.TorusGeometry(1.45, .035, 24, 160), chrome);
  ring.position.y = 1.05; ring.rotation.set(Math.PI / 2.35, .25, 0); stage.add(ring);
  const bubbleMat = new THREE.MeshPhysicalMaterial({ color: 0xc8d4ff, metalness: .1, roughness: .05, opacity: .55, transparent: true, iridescence: 1, iridescenceIOR: 1.35, iridescenceThicknessRange: [220, 680], clearcoat: 1, depthWrite: false });
  const bubbles = [[-1.25, 2.15, .2, .16], [1.3, .55, .5, .11], [1.05, 2.4, -.4, .08], [-1.05, .35, -.3, .09], [-.2, 2.75, -.6, .06]].map(([x, y, z, r], i) => {
    const m = new THREE.Mesh(new THREE.SphereGeometry(r, 32, 16), i % 2 ? chrome : bubbleMat); m.position.set(x, y, z); m.userData = { y, s: .6 + i * .17, p: i * 1.3 }; stage.add(m); return m;
  });

  // the astronaut
  const loader = new GLTFLoader(); loader.setMeshoptDecoder(MeshoptDecoder);
  const gltf = await loader.loadAsync(new URL("../assets/3d/astronaut.glb", import.meta.url).href);
  const astro = gltf.scene; stage.add(astro);
  astro.traverse(o => {
    if (!o.isMesh) return;
    const m = o.material;
    if (m.name === "Visor") { o.material = new THREE.MeshPhysicalMaterial({ color: 0x1a2a5e, metalness: .7, roughness: .06, clearcoat: 1, iridescence: 1, iridescenceIOR: 2.1, iridescenceThicknessRange: [320, 900], envMapIntensity: 2.4 }); }
    else if (m.name === "Suit") { m.roughness = .32; m.envMapIntensity = 1.1; }
    else if (m.name === "Glow") { m.emissiveIntensity = 3; }
  });
  const mixer = new THREE.AnimationMixer(astro);
  const clip = n => gltf.animations.find(a => a.name === n);
  const idle = mixer.clipAction(clip("Idle")); idle.play();
  const once = n => { const a = mixer.clipAction(clip(n)); a.setLoop(THREE.LoopOnce, 1); a.clampWhenFinished = false; return a; };
  const wave = once("Wave"), hello = once("Hello");
  let busy = false;
  function play(a) {
    if (busy || reduce) return; busy = true;
    a.reset().setEffectiveWeight(1).fadeIn(.25).play(); idle.fadeOut(.25);
    const done = e => { if (e.action !== a) return; mixer.removeEventListener("finished", done); idle.reset().fadeIn(.35).play(); a.fadeOut(.35); busy = false; };
    mixer.addEventListener("finished", done);
  }
  const head = astro.getObjectByName("head"), root = astro.getObjectByName("root");

  // pointer: he looks at you; a click on him waves
  const look = { x: 0, y: 0, tx: 0, ty: 0 };
  addEventListener("pointermove", e => { look.tx = e.clientX / innerWidth * 2 - 1; look.ty = e.clientY / innerHeight * 2 - 1; }, { passive: true });
  const ray = new THREE.Raycaster(), v2 = new THREE.Vector2();
  function hit(e) { const r = canvas.getBoundingClientRect(); v2.set((e.clientX - r.left) / r.width * 2 - 1, -(e.clientY - r.top) / r.height * 2 + 1); ray.setFromCamera(v2, camera); return ray.intersectObject(astro, true).length > 0; }
  canvas.addEventListener("pointermove", e => { canvas.style.cursor = hit(e) ? "pointer" : ""; });
  canvas.addEventListener("click", e => { if (hit(e)) { play(wave); onClick && onClick(); } });

  // size follows the CSS box of the canvas
  let w = 0, h = 0;
  function fit() { const r = canvas.getBoundingClientRect(); if (r.width === w && r.height === h) return; w = r.width; h = r.height; if (!w || !h) return; renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); }
  new ResizeObserver(fit).observe(canvas); fit();

  const clock = new THREE.Clock(); let paused = false, spin = 0;
  const q = new THREE.Quaternion(), e3 = new THREE.Euler();
  function tick() {
    requestAnimationFrame(tick);
    const dt = Math.min(.05, clock.getDelta()); if (paused || !w) return;
    const T = clock.elapsedTime;
    mixer.update(reduce ? 0 : dt);
    look.x += (look.tx - look.x) * Math.min(1, dt * 4); look.y += (look.ty - look.y) * Math.min(1, dt * 4);
    if (head) { e3.set(look.y * .28, look.x * .55, 0); q.setFromEuler(e3); head.quaternion.multiply(q); }
    stage.rotation.y = look.x * .35 + spin;
    spin *= .94;
    if (!reduce) {
      ring.rotation.z = T * .35; ring.position.y = 1.05 + Math.sin(T * .9) * .05;
      bubbles.forEach(b => { b.position.y = b.userData.y + Math.sin(T * b.userData.s + b.userData.p) * .12; });
      stage.position.y = Math.sin(T * .8) * .04;
    }
    renderer.render(scene, camera);
  }
  tick();
  onReady && onReady();
  return {
    wave: () => play(wave),
    hello: () => { play(hello); },
    spin: () => { if (!reduce) spin = Math.PI * 2; },
    setPaused: v => { paused = v; if (!v) clock.getDelta(); },
    fit
  };
}

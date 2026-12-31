import * as THREE from './vendor/three.module.min.js';
import { OrbitControls } from './vendor/OrbitControls.js';
import { STLLoader } from './vendor/STLLoader.js';

export function createViewer(container) {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x111c2b);
  const renderer = new THREE.WebGLRenderer({ antialias: true });

  renderer.domElement.setAttribute('aria-label', 'STL 三维模型，可拖动旋转和滚轮缩放');
  renderer.domElement.tabIndex = 0;
  container.prepend(renderer.domElement);
  const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 1500);
  camera.up.set(0, 0, 1);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.minDistance = 5;
  controls.maxDistance = 600;
  scene.add(new THREE.HemisphereLight(0xe1f4ff, 0x36486a, 2.4));
  const light = new THREE.DirectionalLight(0xffffff, 2.6);
  light.position.set(-50, -85, 120);
  scene.add(light);
  const grid = new THREE.GridHelper(150, 15, 0x506985, 0x283a51);
  grid.rotation.x = Math.PI / 2;
  grid.position.z = -0.12;
  scene.add(grid);
  const axes = new THREE.AxesHelper(16);
  axes.position.set(-75, -75, 0);
  scene.add(axes);
  const material = new THREE.MeshStandardMaterial({ color: 0x75d7c8, roughness: 0.56, metalness: 0.05 });
  const loader = new STLLoader();
  let mesh, loadId = 0, height = 0, distance = 168;
  const draw = () => renderer.render(scene, camera);
  function reset() {
    const target = new THREE.Vector3(0, 0, height * 0.42);
    controls.target.copy(target);
    camera.position.copy(target).add(new THREE.Vector3(0.88, -1, 0.77).normalize().multiplyScalar(distance));
    controls.update();
    draw();
  }
  controls.addEventListener('change', draw);
  const resize = () => {
    const { width, height: viewHeight } = container.getBoundingClientRect();
    if (!width || !viewHeight) return;
    camera.aspect = width / viewHeight;
    camera.updateProjectionMatrix();
    // A monitor transition can change DPR without changing CSS dimensions.
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    if (renderer.getPixelRatio() !== ratio) renderer.setPixelRatio(ratio);
    renderer.setSize(width, viewHeight, false);
    draw();
  };
  new ResizeObserver(resize).observe(container);
  const trackResolution = () => {
    const media = window.matchMedia('(resolution: ' + window.devicePixelRatio + 'dppx)');
    media.addEventListener('change', () => {
      if (container.isConnected) { resize(); trackResolution(); }
    }, { once: true });
  };
  trackResolution();
  reset();
  return {
    reset,
    async show(url) {
      const request = ++loadId;
      let input = url;
      if (!(input instanceof ArrayBuffer)) {
        const response = await fetch(url);
        if (!response.ok) throw new Error('无法读取 STL。');
        input = await response.arrayBuffer();
      }
      const geometry = loader.parse(input);
      if (request !== loadId) { geometry.dispose(); return; }
      geometry.computeBoundingBox();
      const bounds = geometry.boundingBox;
      const size = bounds.getSize(new THREE.Vector3());
      const center = bounds.getCenter(new THREE.Vector3());
      geometry.translate(-center.x, -center.y, -bounds.min.z);
      if (mesh) { scene.remove(mesh); mesh.geometry.dispose(); }
      mesh = new THREE.Mesh(geometry, material);
      scene.add(mesh);
      height = size.z;
      const diameter = size.length();
      distance = Math.max(22, diameter * (camera.aspect < 1 ? 1.75 / camera.aspect : 1.75));
      reset();
    },
  };
}

// Escenario propio: AZOTEA DE UN HOTEL EN UNA CIUDAD LEJANA, 3 A. M., BAJO LA LLUVIA.
// Él de pie en una mesa alta de bar; detrás, el pretil, guirnaldas de luz, la ciudad con una torre de reloj y una noria.
// Modelado en código, sin marcas ni lugares reales concretos. Estructura basada en lowpoly-reel (MIT).
import * as THREE from 'three';
import { mat, luzMat, box, cyl, cone, rng, ceu, texJanelas, planta } from './base.js';

export default function montar({ scene }) {
  const r = rng(77);
  const MY = 1.05;
  scene.background = new THREE.Color('#060812');
  scene.fog = new THREE.FogExp2('#18203a', 0.022);
  const g = new THREE.Group(); scene.add(g);
  // suelo mojado (refleja algo de luz)
  box(9, 0.05, 9, mat('#1a1d26', { roughness: 0.22, metalness: 0.35 }), 0, -0.025, 0, g);
  for (let i = -4; i <= 4; i++) box(0.02, 0.052, 9, mat('#101218'), i * 0.9, -0.02, 0, g);
  // mesa alta de bar
  box(1.3, 0.06, 0.72, mat('#3a2a22', { roughness: 0.4 }), 0, MY - 0.03, 0, g);
  cyl(0.05, 0.05, MY - 0.06, 8, mat('#111317', { metalness: 0.7, roughness: 0.3 }), 0, (MY - 0.06) / 2, 0, g);
  cyl(0.3, 0.3, 0.03, 12, mat('#111317', { metalness: 0.7, roughness: 0.3 }), 0, 0.015, 0, g);
  // vaso con hielo del lado izquierdo
  cyl(0.04, 0.035, 0.11, 10, new THREE.MeshStandardMaterial({ color: '#cfe4ff', transparent: true, opacity: 0.45, roughness: 0.1 }), -0.45, MY + 0.055, -0.05, g);
  cyl(0.034, 0.03, 0.06, 10, mat('#b9772f', { roughness: 0.2 }), -0.45, MY + 0.03, -0.05, g);
  // pretil y baranda de cristal detrás de él
  const PZ = -1.75;
  box(9, 0.95, 0.22, mat('#2b2f3a'), 0, 0.475, PZ, g);
  box(9, 0.05, 0.26, mat('#3a3f4c'), 0, 0.97, PZ, g);
  const vidrio = new THREE.Mesh(new THREE.PlaneGeometry(9, 0.6), new THREE.MeshStandardMaterial({ color: '#9fb8ff', transparent: true, opacity: 0.12, roughness: 0.05, depthWrite: false }));
  vidrio.position.set(0, 1.3, PZ); g.add(vidrio);
  box(9, 0.03, 0.05, mat('#4a5060', { metalness: 0.6 }), 0, 1.6, PZ, g);
  planta(g, -1.9, -1.35, 1.2, '#22252e', '#28503a', 4);
  planta(g, 1.95, -1.35, 1.0, '#22252e', '#2f5a3c', 9);
  // guirnaldas de bombillas cálidas
  const bombillas = [];
  const bulbM = luzMat('#ffcf8a', 2.0);
  function guirnalda(a, b, caida, n) {
    for (let i = 0; i <= n; i++) {
      const u = i / n, x = a[0] + (b[0] - a[0]) * u, z = a[2] + (b[2] - a[2]) * u;
      const y = a[1] + (b[1] - a[1]) * u - Math.sin(u * Math.PI) * caida;
      const s = new THREE.Mesh(new THREE.SphereGeometry(0.035, 8, 6), bulbM); s.position.set(x, y, z); g.add(s); bombillas.push(s);
    }
  }
  guirnalda([-3, 2.55, PZ + 0.1], [3, 2.55, PZ + 0.1], 0.35, 22);
  guirnalda([-3, 2.6, PZ + 0.1], [-1.2, 2.7, 2.5], 0.3, 14);
  guirnalda([3, 2.6, PZ + 0.1], [1.2, 2.7, 2.5], 0.3, 14);
  for (const x of [-3, 3]) cyl(0.03, 0.03, 2.6, 6, mat('#14161c'), x, 1.3, PZ + 0.1, g);
  // ciudad lejana: edificios con ventanas
  ceu(scene, [[0, '#05060c'], [0.5, '#121a36'], [0.78, '#2a2f55'], [1, '#4a3a5e']]);
  const winTex = [1, 2, 3, 4].map(s => texJanelas(s, 0.3));
  function edificio(x, z, w, d, h, col = '#0e1426') {
    const tex = winTex[Math.floor(r() * 4)].clone(); tex.needsUpdate = true;
    tex.repeat.set(Math.max(1, Math.round(w / 3)), Math.max(1, Math.round(h / 6)));
    const m = new THREE.MeshStandardMaterial({ color: col, emissive: '#ffffff', emissiveMap: tex, emissiveIntensity: 0.5, flatShading: true, roughness: 0.9 });
    const e = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); e.position.set(x, h / 2 - 22, z); scene.add(e);
  }
  for (let i = 0; i < 46; i++) { const z = -14 - r() * 60; edificio((r() - 0.5) * 110, z, 4 + r() * 8, 4 + r() * 8, 10 + r() * 30 + (z < -45 ? 12 : 0)); }
  // torre del reloj
  const torreM = mat('#2a2a36');
  box(3, 34, 3, torreM, 7, -5, -26, scene);
  box(3.4, 3.4, 3.4, mat('#3a3848'), 7, 13.5, -26, scene);
  const reloj = new THREE.Mesh(new THREE.CircleGeometry(1.25, 24), luzMat('#ffe7b0', 1.4)); reloj.position.set(7, 13.5, -24.25); scene.add(reloj);
  const aguja1 = box(0.08, 0.9, 0.05, mat('#20160e'), 7, 13.5 + 0.4, -24.2, scene);
  const aguja2 = box(0.08, 0.6, 0.05, mat('#20160e'), 7 + 0.25, 13.5 - 0.1, -24.2, scene); aguja2.rotation.z = -1.1;
  cone(2.4, 5, 4, mat('#1e1e28'), 7, 17.7, -26, scene).rotation.y = Math.PI / 4;
  // noria iluminada
  const noria = new THREE.Group(); noria.position.set(-13, 6, -42); scene.add(noria);
  const aro = new THREE.Mesh(new THREE.TorusGeometry(9, 0.18, 6, 48), luzMat('#9fd0ff', 1.3)); noria.add(aro);
  for (let i = 0; i < 16; i++) {
    const a = i / 16 * Math.PI * 2;
    const rad = box(0.08, 9, 0.08, luzMat('#6fa8ff', 0.6), Math.cos(a) * 4.5, Math.sin(a) * 4.5, 0, noria); rad.rotation.z = a + Math.PI / 2;
    const cab = new THREE.Mesh(new THREE.SphereGeometry(0.35, 8, 6), luzMat(i % 2 ? '#ff8ab0' : '#ffd58a', 1.6)); cab.position.set(Math.cos(a) * 9, Math.sin(a) * 9, 0); noria.add(cab);
  }
  box(0.5, 16, 0.5, mat('#1a1c28'), -13 - 3, -2, -42, scene).rotation.z = 0.25;
  box(0.5, 16, 0.5, mat('#1a1c28'), -13 + 3, -2, -42, scene).rotation.z = -0.25;
  // letrero de neón genérico en un edificio cercano
  const cv = document.createElement('canvas'); cv.width = 512; cv.height = 128; const cx = cv.getContext('2d');
  cx.fillStyle = '#ff4f7a'; cx.font = '700 92px Georgia'; cx.textAlign = 'center'; cx.textBaseline = 'middle'; cx.fillText('HOTEL', 256, 68);
  const nt = new THREE.CanvasTexture(cv); nt.colorSpace = THREE.SRGBColorSpace;
  const neon = new THREE.Mesh(new THREE.PlaneGeometry(3.2, 0.8), new THREE.MeshBasicMaterial({ map: nt, transparent: true, toneMapped: false }));
  neon.position.set(-5.6, 1.5, -9); scene.add(neon);
  box(4, 14, 3, mat('#141826'), -5.6, -5.2, -10.6, scene);
  // lluvia
  const dropGeo = new THREE.PlaneGeometry(1, 1);
  const lluvia = new THREE.InstancedMesh(dropGeo, new THREE.MeshBasicMaterial({ color: '#a9bce8', transparent: true, opacity: 0.28, depthWrite: false, toneMapped: false }), 2200);
  const gotas = []; const ar = rng(11);
  for (let i = 0; i < 2200; i++) gotas.push({ x: (ar() - 0.5) * 10, z: 1.5 - ar() * 9, y0: ar() * 6, sp: 6 + ar() * 3 });
  scene.add(lluvia);
  const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), S = new THREE.Vector3(), P = new THREE.Vector3();
  // luces
  const hemi = new THREE.HemisphereLight('#5a6aa8', '#1a1218', 0.85); scene.add(hemi);
  const luna = new THREE.DirectionalLight('#9ab0ff', 1.3); luna.position.set(-3, 5, -6); luna.target.position.set(0, 1, -0.5);
  luna.castShadow = true; luna.shadow.mapSize.set(2048, 2048); Object.assign(luna.shadow.camera, { left: -3, right: 3, top: 3, bottom: -1, near: 1, far: 14 });
  luna.shadow.bias = -0.0005; scene.add(luna, luna.target);
  const calidas = [[-1.2, 2.3, -1.4], [1.3, 2.3, -1.4], [0, 2.5, 1.5]].map(([x, y, z]) => { const l = new THREE.PointLight('#ffb870', 1.1, 4.5, 1.5); l.position.set(x, y, z); scene.add(l); return l; });
  const neonLuz = new THREE.PointLight('#ff4f7a', 0.8, 9, 1.5); neonLuz.position.set(-4.6, 1.2, -6); scene.add(neonLuz);
  const relleno = new THREE.PointLight('#d6dfff', 2.6, 6, 1.2); relleno.position.set(0.4, 1.75, 1.3); scene.add(relleno);
  return {
    nome: 'Azotea 3 a. m.', pose: 'em_pe', mesaY: MY, laptop: false, exposicao: 1.3, vinheta: 0.6, luzTela: 1.0,
    som: 'chuva',
    atualizar(t, { dim }) {
      const n = 2200; lluvia.count = n;
      for (let i = 0; i < n; i++) {
        const d = gotas[i]; const y = 5.5 - ((d.y0 + d.sp * t) % 6);
        P.set(d.x - 0.12 * (5.5 - y), y, d.z); Q.identity(); S.set(0.006, 0.28, 1); M.compose(P, Q, S); lluvia.setMatrixAt(i, M);
      }
      lluvia.instanceMatrix.needsUpdate = true;
      noria.rotation.z = t * 0.05;
      hemi.intensity = 0.85 * (0.5 + 0.5 * dim);
      luna.intensity = 1.3 * (0.55 + 0.45 * dim);
      calidas.forEach((l, i) => { l.intensity = (1.0 + 0.12 * Math.sin(t * 2.3 + i)) * (0.4 + 0.6 * dim); });
      relleno.intensity = 2.6 * (0.5 + 0.5 * dim);
      neon.material.opacity = (Math.sin(t * 9) > -0.92 ? 1 : 0.3);
    },
  };
}

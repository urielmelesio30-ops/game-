// Escenario propio: SALA DE UN CASTILLO DE NOCHE (ambiente de villano: piedra, antorchas verdes, estandartes y tormenta).
// Original, sin personajes, logos ni planos de ninguna película. Basado en la estructura de escritorio.js (lowpoly-reel, MIT).
import * as THREE from 'three';
import { mat, luzMat, box, cyl, cone, rng, ceu, mesa, cadeira } from './base.js';

export default function montar({ scene }) {
  const rand = rng(13);
  scene.background = new THREE.Color('#05090a');
  scene.fog = new THREE.FogExp2('#163026', 0.016);
  const room = new THREE.Group(); scene.add(room);
  const piedra = ['#5e666c', '#545b61', '#687075', '#4b5157'].map(c => mat(c));
  const metal = mat('#5f666b', { roughness: 0.45, metalness: 0.6 });
  // suelo de losas
  for (let i = -5; i <= 5; i++) for (let j = -4; j <= 4; j++)
    box(0.78, 0.05, 0.78, piedra[(i + j + 8) % 4], i * 0.8, -0.025, j * 0.8, room);
  box(10, 0.05, 10, mat('#15181b'), 0, 3.2, 0, room);
  // pared del fondo de bloques con un ventanal en arco (hueco central)
  const BACK = -1.85;
  for (let y = 0; y < 13; y++) for (let x = -7; x <= 7; x++) {
    const cx = x * 0.4 + (y % 2) * 0.2, cy = 0.12 + y * 0.25;
    if (Math.abs(cx) < 0.75 && cy > 1.0 && cy < 2.55) continue;      // hueco del ventanal
    box(0.39, 0.24, 0.16, piedra[Math.floor(rand() * 4)], cx, cy, BACK, room);
  }
  // marco y parteluces del ventanal
  box(1.6, 0.08, 0.2, metal, 0, 0.98, BACK + 0.02, room);
  for (const x of [-0.78, 0, 0.78]) box(0.06, 1.6, 0.14, metal, x, 1.78, BACK + 0.02, room);
  const arco = new THREE.Mesh(new THREE.TorusGeometry(0.78, 0.05, 6, 16, Math.PI), metal);
  arco.position.set(0, 2.55, BACK + 0.02); room.add(arco);
  // paredes laterales
  box(0.16, 3.2, 6, piedra[1], -2.9, 1.6, 1.1, room);
  box(0.16, 3.2, 6, piedra[2], 2.9, 1.6, 1.1, room);
  // estandartes verdes con un círculo de metal (sin emblema reconocible)
  for (const x of [-1.25, 1.25]) {
    box(0.08, 0.06, 0.1, metal, x, 2.5, BACK + 0.12, room);
    box(0.5, 1.3, 0.03, mat('#123d26'), x, 1.83, BACK + 0.12, room);
    const punta = cone(0.25, 0.25, 3, mat('#123d26'), x, 1.06, BACK + 0.12, room); punta.rotation.z = Math.PI;
    const disco = cyl(0.13, 0.13, 0.02, 12, metal, x, 1.95, BACK + 0.14, room); disco.rotation.x = Math.PI / 2;
  }
  // antorchas con fuego verde
  const llamas = [], luces = [];
  for (const x of [-2.0, 2.0]) {
    box(0.06, 0.06, 0.25, metal, x, 1.55, BACK + 0.2, room);
    cyl(0.05, 0.035, 0.3, 6, mat('#2a1f18'), x, 1.65, BACK + 0.3, room);
    const ll = cone(0.07, 0.22, 6, luzMat('#5dff8a', 2.2), x, 1.9, BACK + 0.3, room);
    llamas.push(ll);
    const l = new THREE.PointLight('#4dff7a', 2.4, 5, 1.4); l.position.set(x, 1.95, BACK + 0.45); scene.add(l); luces.push(l);
  }
  // mesa de piedra y sillón alto tipo trono
  mesa(room, 0.745, '#4a5056', '#1b1e21');
  cyl(0.05, 0.04, 0.16, 8, metal, -0.5, 0.825, -0.1, room);                 // cáliz
  cyl(0.09, 0.09, 0.02, 8, metal, -0.5, 0.755, -0.1, room);
  for (let i = 0; i < 3; i++) box(0.24, 0.05, 0.32, mat(['#3a2a1e', '#22301f', '#2c2c38'][i]), -0.3, 0.77 + i * 0.05, 0.12, room);  // libros viejos
  cadeira(room, '#123d26', '#1b1e21');
  box(0.62, 1.25, 0.08, mat('#0f3320'), 0, 1.25, -0.98, room);               // respaldo alto
  for (const x of [-0.33, 0.33]) cone(0.06, 0.22, 4, metal, x, 1.98, -0.98, room);
  // cielo de tormenta
  ceu(scene, [[0, '#0a1512'], [0.45, '#1f3d34'], [0.75, '#3d6b5c'], [1, '#6f9c8a']]);
  const luna3 = new THREE.Mesh(new THREE.CircleGeometry(3, 20), luzMat('#e8fff4', 1.2)); luna3.position.set(-4, 9, -40); scene.add(luna3);
  const rayo = luzMat('#d8fff0', 0);
  const rayoM = new THREE.Mesh(new THREE.PlaneGeometry(0.08, 6), rayo); rayoM.position.set(1.5, 4, -30); rayoM.rotation.z = 0.25; scene.add(rayoM);
  // luces: luna verdosa desde el ventanal, relleno frontal cálido para la cara
  const hemi = new THREE.HemisphereLight('#8fb8aa', '#2a2420', 1.3); scene.add(hemi);
  const luna = new THREE.DirectionalLight('#9fd8c0', 1.4); luna.position.set(-1.5, 4, -6); luna.target.position.set(0, 1, -0.5);
  luna.castShadow = true; luna.shadow.mapSize.set(2048, 2048); Object.assign(luna.shadow.camera, { left: -3, right: 3, top: 3, bottom: -1, near: 1, far: 14 });
  luna.shadow.bias = -0.0005; scene.add(luna, luna.target);
  const relleno = new THREE.PointLight('#ffd2a0', 2.4, 6, 1.2); relleno.position.set(0.4, 1.7, 1.4); scene.add(relleno);
  return {
    nome: 'Castillo de noche', pose: 'sentado', mesaY: 0.745, exposicao: 1.35, luzTela: 1.6, vinheta: 0.6,
    som: 'chuva',
    atualizar(t, { dim }) {
      const f = (t % 5.3 < 0.09) || (t % 5.3 > 0.18 && t % 5.3 < 0.24);        // relámpago doble cada 5 s
      hemi.intensity = 1.3 * (0.45 + 0.55 * dim) + (f ? 1.6 : 0);
      luna.intensity = 1.4 * (0.55 + 0.45 * dim) + (f ? 2.5 : 0);
      rayo.emissiveIntensity = f ? 3 : 0;
      relleno.intensity = 2.4 * (0.5 + 0.5 * dim);
      llamas.forEach((l, i) => { const k = 1 + 0.15 * Math.sin(t * 17 + i * 2) + 0.08 * Math.sin(t * 31 + i); l.scale.set(1, k, 1); });
      luces.forEach((l, i) => { l.intensity = (2.2 + 0.5 * Math.sin(t * 13 + i * 3)) * (0.5 + 0.5 * dim); });
    },
  };
}

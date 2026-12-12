// Shared geometries and materials. Building them once keeps memory and shader
// compilation low on the software renderer, and guarantees the characters look
// identical in every scene (same objects, same colours).
import * as THREE from 'three';

export const SPHERE = new THREE.SphereGeometry(1, 36, 24);
export const SPHERE_LO = new THREE.SphereGeometry(1, 18, 12);
export const BOX = new THREE.BoxGeometry(1, 1, 1);
export const CYL = new THREE.CylinderGeometry(1, 1, 1, 28);
export const CYL_LO = new THREE.CylinderGeometry(1, 1, 1, 12);
export const PLANE = new THREE.PlaneGeometry(1, 1);

const capsules = new Map<string, THREE.CapsuleGeometry>();
/** Capsule along Y, total length `len` (including the rounded ends), radius r. */
export const capsule = (r: number, len: number) => {
  const key = `${r.toFixed(4)}_${len.toFixed(4)}`;
  let g = capsules.get(key);
  if (!g) {
    g = new THREE.CapsuleGeometry(r, Math.max(0.0001, len - 2 * r), 10, 24);
    capsules.set(key, g);
  }
  return g;
};

const rboxes = new Map<string, THREE.BufferGeometry>();
/** Rounded box (w, h, d) with corner radius r. */
export const roundBox = (w: number, h: number, d: number, r: number, seg = 4) => {
  const key = [w, h, d, r, seg].map((v) => v.toFixed(4)).join('_');
  let g = rboxes.get(key);
  if (!g) {
    const shape = new THREE.Shape();
    const x = -w / 2 + r;
    const y = -h / 2 + r;
    shape.moveTo(x, -h / 2);
    shape.lineTo(w / 2 - r, -h / 2);
    shape.quadraticCurveTo(w / 2, -h / 2, w / 2, y);
    shape.lineTo(w / 2, h / 2 - r);
    shape.quadraticCurveTo(w / 2, h / 2, w / 2 - r, h / 2);
    shape.lineTo(x, h / 2);
    shape.quadraticCurveTo(-w / 2, h / 2, -w / 2, h / 2 - r);
    shape.lineTo(-w / 2, y);
    shape.quadraticCurveTo(-w / 2, -h / 2, x, -h / 2);
    const geo = new THREE.ExtrudeGeometry(shape, {
      depth: Math.max(0.0001, d - 2 * r),
      bevelEnabled: true,
      bevelThickness: r,
      bevelSize: r * 0.98,
      bevelSegments: seg,
      curveSegments: seg,
    });
    geo.translate(0, 0, -(d - 2 * r) / 2);
    geo.computeVertexNormals();
    g = geo;
    rboxes.set(key, g);
  }
  return g;
};

const tori = new Map<string, THREE.TorusGeometry>();
export const torus = (R: number, r: number, arc = Math.PI * 2, seg = 48) => {
  const key = [R, r, arc, seg].map((v) => v.toFixed(4)).join('_');
  let g = tori.get(key);
  if (!g) {
    g = new THREE.TorusGeometry(R, r, 12, seg, arc);
    tori.set(key, g);
  }
  return g;
};

type MatOpts = {
  rough?: number;
  metal?: number;
  emissive?: string;
  emissiveIntensity?: number;
  clearcoat?: number;
  transparent?: boolean;
  opacity?: number;
  side?: THREE.Side;
};
const mats = new Map<string, THREE.Material>();
export const mat = (color: string, o: MatOpts = {}) => {
  const key = color + JSON.stringify(o);
  let m = mats.get(key);
  if (!m) {
    const params = {
      color: new THREE.Color(color),
      roughness: o.rough ?? 0.55,
      metalness: o.metal ?? 0,
      emissive: new THREE.Color(o.emissive ?? '#000000'),
      emissiveIntensity: o.emissiveIntensity ?? 1,
      transparent: o.transparent ?? false,
      opacity: o.opacity ?? 1,
      side: o.side ?? THREE.FrontSide,
    };
    m = o.clearcoat
      ? new THREE.MeshPhysicalMaterial({...params, clearcoat: o.clearcoat, clearcoatRoughness: 0.15})
      : new THREE.MeshStandardMaterial(params);
    mats.set(key, m);
  }
  return m;
};

/** Pure glowing material (unaffected by lights). */
const glows = new Map<string, THREE.MeshBasicMaterial>();
export const glow = (color: string, opacity = 1) => {
  const key = color + opacity;
  let m = glows.get(key);
  if (!m) {
    m = new THREE.MeshBasicMaterial({color: new THREE.Color(color), transparent: opacity < 1, opacity, toneMapped: false});
    glows.set(key, m);
  }
  return m;
};

/** Emissive "light" material for bloom: colour scaled above 1.0 glows; additive for holograms. */
const hdrs = new Map<string, THREE.MeshBasicMaterial>();
export const hdr = (color: string, intensity = 2, opacity = 1, additive = false, side: THREE.Side = THREE.FrontSide) => {
  const key = `${color}|${intensity}|${opacity}|${additive}|${side}`;
  let m = hdrs.get(key);
  if (!m) {
    m = new THREE.MeshBasicMaterial({
      color: new THREE.Color(color).multiplyScalar(intensity),
      transparent: additive || opacity < 1,
      opacity,
      blending: additive ? THREE.AdditiveBlending : THREE.NormalBlending,
      depthWrite: !additive,
      side,
      toneMapped: true,
    });
    hdrs.set(key, m);
  }
  return m;
};

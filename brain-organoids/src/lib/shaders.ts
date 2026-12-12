// Custom materials for the microscopic world and the holograms.
//  - organic(): translucent living tissue (cells, organoids). Fresnel rim, soft interior,
//    optional cell-texture (3D Worley noise), colour drift between up to three hues and a
//    slow organic wobble. Works on meshes and instanced meshes.
//  - neurite(): neuron branches that grow (attribute aGrow 0..1 along the branch) with a
//    glowing growth cone and electrical pulses travelling outwards.
//  - holo(): additive hologram shell (brain) with fold lines, scan bands and a reveal.
import * as THREE from 'three';

export const NOISE_GLSL = /* glsl */ `
vec3 mod289(vec3 x){return x - floor(x*(1.0/289.0))*289.0;}
vec4 mod289(vec4 x){return x - floor(x*(1.0/289.0))*289.0;}
vec4 permute(vec4 x){return mod289(((x*34.0)+1.0)*x);}
vec4 taylorInvSqrt(vec4 r){return 1.79284291400159 - 0.85373472095314*r;}
float snoise(vec3 v){
  const vec2 C = vec2(1.0/6.0, 1.0/3.0);
  const vec4 D = vec4(0.0, 0.5, 1.0, 2.0);
  vec3 i = floor(v + dot(v, C.yyy));
  vec3 x0 = v - i + dot(i, C.xxx);
  vec3 g = step(x0.yzx, x0.xyz);
  vec3 l = 1.0 - g;
  vec3 i1 = min(g.xyz, l.zxy);
  vec3 i2 = max(g.xyz, l.zxy);
  vec3 x1 = x0 - i1 + C.xxx;
  vec3 x2 = x0 - i2 + C.yyy;
  vec3 x3 = x0 - D.yyy;
  i = mod289(i);
  vec4 p = permute(permute(permute(i.z + vec4(0.0, i1.z, i2.z, 1.0)) + i.y + vec4(0.0, i1.y, i2.y, 1.0)) + i.x + vec4(0.0, i1.x, i2.x, 1.0));
  float n_ = 0.142857142857;
  vec3 ns = n_ * D.wyz - D.xzx;
  vec4 j = p - 49.0 * floor(p * ns.z * ns.z);
  vec4 x_ = floor(j * ns.z);
  vec4 y_ = floor(j - 7.0 * x_);
  vec4 x = x_ * ns.x + ns.yyyy;
  vec4 y = y_ * ns.x + ns.yyyy;
  vec4 h = 1.0 - abs(x) - abs(y);
  vec4 b0 = vec4(x.xy, y.xy);
  vec4 b1 = vec4(x.zw, y.zw);
  vec4 s0 = floor(b0)*2.0 + 1.0;
  vec4 s1 = floor(b1)*2.0 + 1.0;
  vec4 sh = -step(h, vec4(0.0));
  vec4 a0 = b0.xzyw + s0.xzyw*sh.xxyy;
  vec4 a1 = b1.xzyw + s1.xzyw*sh.zzww;
  vec3 p0 = vec3(a0.xy, h.x);
  vec3 p1 = vec3(a0.zw, h.y);
  vec3 p2 = vec3(a1.xy, h.z);
  vec3 p3 = vec3(a1.zw, h.w);
  vec4 norm = taylorInvSqrt(vec4(dot(p0,p0), dot(p1,p1), dot(p2,p2), dot(p3,p3)));
  p0 *= norm.x; p1 *= norm.y; p2 *= norm.z; p3 *= norm.w;
  vec4 m = max(0.6 - vec4(dot(x0,x0), dot(x1,x1), dot(x2,x2), dot(x3,x3)), 0.0);
  m = m * m;
  return 42.0 * dot(m*m, vec4(dot(p0,x0), dot(p1,x1), dot(p2,x2), dot(p3,x3)));
}
vec3 hash3(vec3 p){
  p = vec3(dot(p,vec3(127.1,311.7,74.7)), dot(p,vec3(269.5,183.3,246.1)), dot(p,vec3(113.5,271.9,124.6)));
  return fract(sin(p)*43758.5453123);
}
// distance to the nearest and second-nearest feature point (cell centres)
vec2 worley(vec3 p){
  vec3 i = floor(p); vec3 f = fract(p);
  float d1 = 8.0; float d2 = 8.0;
  for (int z=-1; z<=1; z++) for (int y=-1; y<=1; y++) for (int x=-1; x<=1; x++) {
    vec3 b = vec3(float(x), float(y), float(z));
    vec3 r = b + hash3(i + b) - f;
    float d = dot(r, r);
    if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) { d2 = d; }
  }
  return vec2(sqrt(d1), sqrt(d2));
}
`;

const col = (c: string, k = 1) => new THREE.Color(c).multiplyScalar(k);

// ------------------------------------------------------------------ organic tissue
export type OrganicOpts = {
  color: string; // interior colour
  colorB?: string; // second / third hue the surface drifts between
  colorC?: string;
  rim: string; // fresnel rim colour
  rimI?: number; // rim intensity (HDR, blooms above ~1)
  rimPow?: number;
  opacity?: number; // interior opacity (rim is always more opaque)
  wobble?: number; // vertex wobble amplitude (object units)
  wobbleScale?: number;
  cells?: number; // 0..1 strength of the cell texture on the surface
  cellScale?: number;
  mixScale?: number; // scale of the colour drift noise
  glow?: number; // flat emissive boost of the interior colour
  additive?: boolean;
  side?: THREE.Side;
  depthWrite?: boolean;
};

const ORGANIC_VS = /* glsl */ `
uniform float uTime;
uniform float uWobble;
uniform float uWobbleScale;
varying vec3 vN;
varying vec3 vV;
varying vec3 vP;
varying vec3 vSeed;
#ifdef USE_INSTANCING_COLOR
varying vec3 vIColor;
#endif
${NOISE_GLSL}
void main(){
  vec3 seed = vec3(0.0);
  #ifdef USE_INSTANCING
    seed = instanceMatrix[3].xyz * 3.7;
  #endif
  vec3 p = position;
  float w = snoise(p * uWobbleScale + seed + vec3(uTime * 0.35, uTime * 0.21, -uTime * 0.27));
  p += normal * w * uWobble;
  #ifdef USE_INSTANCING
    vec4 wp = modelMatrix * instanceMatrix * vec4(p, 1.0);
    vec3 wn = normalize(mat3(modelMatrix) * mat3(instanceMatrix) * normal);
  #else
    vec4 wp = modelMatrix * vec4(p, 1.0);
    vec3 wn = normalize(mat3(modelMatrix) * normal);
  #endif
  vP = position;
  vSeed = seed;
  vN = wn;
  vV = cameraPosition - wp.xyz;
  #ifdef USE_INSTANCING_COLOR
    vIColor = instanceColor;
  #endif
  gl_Position = projectionMatrix * viewMatrix * wp;
}
`;

const ORGANIC_FS = /* glsl */ `
uniform vec3 uColor;
uniform vec3 uColorB;
uniform vec3 uColorC;
uniform vec3 uRim;
uniform float uRimPow;
uniform float uOpacity;
uniform float uCells;
uniform float uCellScale;
uniform float uMixScale;
uniform float uGlow;
uniform float uFade;
uniform vec3 uLight;
varying vec3 vN;
varying vec3 vV;
varying vec3 vP;
varying vec3 vSeed;
#ifdef USE_INSTANCING_COLOR
varying vec3 vIColor;
#endif
${NOISE_GLSL}
void main(){
  vec3 n = normalize(vN);
  vec3 v = normalize(vV);
  if (!gl_FrontFacing) n = -n;
  float ndv = clamp(dot(n, v), 0.0, 1.0);
  float fr = pow(1.0 - ndv, uRimPow);
  // colour drift between the three hues
  float m1 = snoise(vP * uMixScale + vSeed) * 0.5 + 0.5;
  float m2 = snoise(vP * uMixScale * 1.7 + vSeed + 11.0) * 0.5 + 0.5;
  vec3 base = mix(mix(uColor, uColorB, smoothstep(0.3, 0.7, m1)), uColorC, smoothstep(0.45, 0.8, m2) * 0.85);
  #ifdef USE_INSTANCING_COLOR
    base *= vIColor;
  #endif
  vec3 L = normalize(uLight);
  float lit = 0.4 + 0.6 * clamp(dot(n, L), 0.0, 1.0);
  vec3 c = base * lit * (0.55 + 0.45 * ndv) * (1.0 + uGlow);
  float spec = pow(clamp(dot(reflect(-L, n), v), 0.0, 1.0), 28.0);
  float membrane = 0.0;
  float domeA = 0.0;
  if (uCells > 0.001) {
    vec2 w = worley(vP * uCellScale + vSeed);
    membrane = 1.0 - smoothstep(0.015, 0.11, w.y - w.x); // cell borders
    float nucleus = 1.0 - smoothstep(0.0, 0.3, w.x); // nuclei
    float grain = snoise(vP * uCellScale * 3.1 + vSeed) * 0.5 + 0.5;
    float dome = 1.0 - smoothstep(0.05, 0.75, w.x);
    float crevice = 1.0 - smoothstep(0.0, 0.24, w.y - w.x);
    c *= mix(1.0, 0.55 + 0.7 * dome + 0.18 * grain - 0.2 * nucleus - 0.32 * crevice, uCells);
    spec *= 0.3 + 1.2 * dome;
    domeA = (0.2 * dome + 0.22 * crevice) * uCells;
  }
  c += uRim * fr;
  c += vec3(1.0, 0.95, 1.0) * spec * 0.35;
  float a = clamp(uOpacity * (0.45 + 0.55 * fr) + 0.5 * fr + domeA, 0.0, 1.0) * uFade;
  gl_FragColor = vec4(c, a);
}
`;

export const organic = (o: OrganicOpts) =>
  new THREE.ShaderMaterial({
    uniforms: {
      uTime: {value: 0},
      uWobble: {value: o.wobble ?? 0.02},
      uWobbleScale: {value: o.wobbleScale ?? 2.2},
      uColor: {value: col(o.color)},
      uColorB: {value: col(o.colorB ?? o.color)},
      uColorC: {value: col(o.colorC ?? o.colorB ?? o.color)},
      uRim: {value: col(o.rim, o.rimI ?? 1.4)},
      uRimPow: {value: o.rimPow ?? 2.2},
      uOpacity: {value: o.opacity ?? 0.55},
      uCells: {value: o.cells ?? 0},
      uCellScale: {value: o.cellScale ?? 6},
      uMixScale: {value: o.mixScale ?? 1.5},
      uGlow: {value: o.glow ?? 0},
      uFade: {value: 1},
      uLight: {value: new THREE.Vector3(-0.4, 0.8, 0.45)},
    },
    vertexShader: ORGANIC_VS,
    fragmentShader: ORGANIC_FS,
    transparent: true,
    depthWrite: o.depthWrite ?? false,
    side: o.side ?? THREE.FrontSide,
    blending: o.additive ? THREE.AdditiveBlending : THREE.NormalBlending,
  });

// ------------------------------------------------------------------ growing neurites
const NEURITE_VS = /* glsl */ `
attribute float aGrow;
varying float vGrow;
varying vec3 vN;
varying vec3 vV;
void main(){
  vec4 wp = modelMatrix * vec4(position, 1.0);
  vGrow = aGrow;
  vN = normalize(mat3(modelMatrix) * normal);
  vV = cameraPosition - wp.xyz;
  gl_Position = projectionMatrix * viewMatrix * wp;
}
`;
const NEURITE_FS = /* glsl */ `
uniform float uGrow;
uniform vec3 uColor;
uniform vec3 uTip;
uniform float uOpacity;
uniform float uTime;
uniform float uPulse;
uniform float uPulseFreq;
uniform float uPulseSpeed;
varying float vGrow;
varying vec3 vN;
varying vec3 vV;
void main(){
  if (vGrow > uGrow) discard;
  vec3 n = normalize(vN);
  vec3 v = normalize(vV);
  float rim = 1.0 - abs(dot(n, v));
  float tip = (1.0 - smoothstep(0.0, 0.07, uGrow - vGrow)) * (1.0 - step(0.999, uGrow));
  float ph = fract(vGrow * uPulseFreq - uTime * uPulseSpeed);
  float pulse = uPulse * pow(smoothstep(0.0, 0.9, ph) * (1.0 - smoothstep(0.9, 1.0, ph)), 6.0);
  vec3 c = uColor * (0.45 + 0.9 * rim) + uTip * (2.5 * tip + 2.2 * pulse);
  gl_FragColor = vec4(c, uOpacity);
}
`;

export type NeuriteOpts = {color: string; colorI?: number; tip?: string; tipI?: number; opacity?: number; additive?: boolean; pulseFreq?: number; pulseSpeed?: number};
export const neurite = (o: NeuriteOpts) =>
  new THREE.ShaderMaterial({
    uniforms: {
      uGrow: {value: 1},
      uColor: {value: col(o.color, o.colorI ?? 1)},
      uTip: {value: col(o.tip ?? '#bff4ff', o.tipI ?? 1.5)},
      uOpacity: {value: o.opacity ?? 1},
      uTime: {value: 0},
      uPulse: {value: 0},
      uPulseFreq: {value: o.pulseFreq ?? 3},
      uPulseSpeed: {value: o.pulseSpeed ?? 0.8},
    },
    vertexShader: NEURITE_VS,
    fragmentShader: NEURITE_FS,
    transparent: (o.opacity ?? 1) < 1 || !!o.additive,
    depthWrite: !o.additive,
    blending: o.additive ? THREE.AdditiveBlending : THREE.NormalBlending,
  });

// ------------------------------------------------------------------ hologram shell
const HOLO_VS = /* glsl */ `
attribute float aFold;
varying float vFold;
varying vec3 vN;
varying vec3 vV;
varying vec3 vW;
varying vec3 vO;
void main(){
  vec4 wp = modelMatrix * vec4(position, 1.0);
  vFold = aFold;
  vN = normalize(mat3(modelMatrix) * normal);
  vV = cameraPosition - wp.xyz;
  vW = wp.xyz;
  vO = position;
  gl_Position = projectionMatrix * viewMatrix * wp;
}
`;
const HOLO_FS = /* glsl */ `
uniform vec3 uColor;
uniform vec3 uLine;
uniform float uIntensity;
uniform float uTime;
uniform float uReveal;
uniform float uFolds;
uniform float uFill;
varying float vFold;
varying vec3 vN;
varying vec3 vV;
varying vec3 vW;
varying vec3 vO;
void main(){
  float h = vO.y * 0.5 + 0.5;
  if (h > uReveal + 0.002) discard;
  vec3 n = normalize(vN);
  vec3 v = normalize(vV);
  float ndv = abs(dot(n, v));
  float fr = pow(1.0 - ndv, 2.0);
  float crest = smoothstep(0.62, 0.9, vFold);
  float groove = 1.0 - smoothstep(0.08, 0.3, vFold);
  float band = pow(0.5 + 0.5 * sin(vW.y * 34.0 - uTime * 2.4), 16.0);
  float sweep = exp(-pow((h - fract(uTime * 0.18)) * 14.0, 2.0));
  float edge = exp(-pow((h - uReveal) * 60.0, 2.0)) * step(uReveal, 0.999);
  float k = uFill + 0.55 * fr + uFolds * (0.5 * groove + 0.06 * crest) + 0.06 * band + 0.2 * sweep;
  vec3 c = uColor * k + uLine * (groove * uFolds * 0.22 + edge * 3.0);
  if (!gl_FrontFacing) c *= 0.22;
  gl_FragColor = vec4(c * uIntensity, 1.0);
}
`;
export const holo = (color = '#56d8ff', line = '#c8f6ff') =>
  new THREE.ShaderMaterial({
    uniforms: {
      uColor: {value: col(color)},
      uLine: {value: col(line)},
      uIntensity: {value: 1},
      uTime: {value: 0},
      uReveal: {value: 1},
      uFolds: {value: 1},
      uFill: {value: 0.015},
    },
    vertexShader: HOLO_VS,
    fragmentShader: HOLO_FS,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
  });

/** Set uniforms that exist on a ShaderMaterial (ignores unknown names). */
export const setU = (m: THREE.ShaderMaterial, u: Record<string, number | THREE.Color | THREE.Vector3>) => {
  for (const k of Object.keys(u)) {
    const slot = m.uniforms[k];
    if (!slot) continue;
    const v = u[k];
    if (typeof v === 'number') slot.value = v;
    else (slot.value as THREE.Color | THREE.Vector3).copy(v as never);
  }
};

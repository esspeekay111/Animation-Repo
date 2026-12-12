// Cinematic post-processing: depth of field (focus follows each shot), HDR bloom for the
// holograms and city lights, ACES filmic tone mapping, vignette and a touch of film grain.
import React, {useEffect, useLayoutEffect, useMemo} from 'react';
import {useFrame, useThree} from '@react-three/fiber';
import * as THREE from 'three';
import {
  BloomEffect,
  DepthOfFieldEffect,
  EffectComposer,
  EffectPass,
  NoiseEffect,
  RenderPass,
  ToneMappingEffect,
  ToneMappingMode,
  VignetteEffect,
  BlendFunction,
} from 'postprocessing';

export type FX = {
  focus: number; // world units from the camera
  focusRange?: number; // depth that stays sharp
  bokeh?: number; // blur strength (0 = off)
  bloom?: number; // bloom intensity
  threshold?: number; // luminance threshold for bloom
  vignette?: number; // 0..1
  exposure?: number; // renderer exposure
  grain?: number; // 0..0.2
};

export const PostFX: React.FC<{fx: FX}> = ({fx}) => {
  const {gl, scene, camera, size} = useThree();
  const p = useMemo(() => {
    gl.toneMapping = THREE.NoToneMapping;
    const composer = new EffectComposer(gl, {frameBufferType: THREE.HalfFloatType, multisampling: 2});
    composer.addPass(new RenderPass(scene, camera));
    const dof = new DepthOfFieldEffect(camera, {worldFocusDistance: 3, worldFocusRange: 1.5, bokehScale: 2, resolutionScale: 0.5});
    const bloom = new BloomEffect({intensity: 1.2, luminanceThreshold: 0.85, luminanceSmoothing: 0.25, mipmapBlur: true, radius: 0.72});
    const tone = new ToneMappingEffect({mode: ToneMappingMode.ACES_FILMIC});
    const vignette = new VignetteEffect({offset: 0.28, darkness: 0.55});
    const noise = new NoiseEffect({blendFunction: BlendFunction.OVERLAY});
    noise.blendMode.opacity.value = 0.06;
    composer.addPass(new EffectPass(camera, dof));
    composer.addPass(new EffectPass(camera, bloom, tone, vignette, noise));
    return {composer, dof, bloom, vignette, noise, tone};
  }, [gl, scene, camera]);

  useLayoutEffect(() => {
    p.composer.setSize(size.width, size.height);
  }, [p, size.width, size.height]);

  // free the render targets when a scene unmounts (otherwise GPU memory piles up)
  useEffect(() => () => p.composer.dispose(), [p]);

  useLayoutEffect(() => {
    const coc = p.dof.cocMaterial;
    coc.worldFocusDistance = fx.focus;
    coc.worldFocusRange = fx.focusRange ?? Math.max(0.6, fx.focus * 0.35);
    p.dof.bokehScale = fx.bokeh ?? 2;
    p.bloom.intensity = fx.bloom ?? 1.2;
    p.bloom.luminanceMaterial.threshold = fx.threshold ?? 0.85;
    p.vignette.darkness = fx.vignette ?? 0.55;
    p.noise.blendMode.opacity.value = fx.grain ?? 0.06;
    gl.toneMappingExposure = fx.exposure ?? 1;
    // ToneMappingEffect reads exposure from the renderer; keep the effect in sync
    (p.tone as unknown as {exposure?: number}).exposure = fx.exposure ?? 1;
  });

  useFrame((_, delta) => {
    p.composer.render(delta);
  }, 1);
  return null;
};

// Camera control inside the R3F scene. CameraRig drives the default camera from a Cam
// each frame; SplitRenderer takes over rendering and draws the scene twice (top and
// bottom halves) with two cameras for the split-screen competition shots.
import React, {useLayoutEffect, useMemo} from 'react';
import {useFrame, useThree} from '@react-three/fiber';
import * as THREE from 'three';
import {getInputProps} from 'remotion';
import {Cam} from '../lib/anim';

// Optional override for inspection stills: --props '{"debugCam":{...}}'
const DEBUG_CAM = (getInputProps() as {debugCam?: Cam}).debugCam;

type CamN = Cam & {near?: number};

const apply = (c: THREE.PerspectiveCamera, cam: CamN, aspect: number) => {
  c.position.set(...cam.pos);
  c.up.set(0, 1, 0);
  c.lookAt(...cam.tgt);
  if (cam.roll) c.rotateZ(cam.roll);
  c.fov = cam.fov;
  c.aspect = aspect;
  c.near = cam.near ?? 0.08;
  c.far = 1000;
  c.updateProjectionMatrix();
  c.updateMatrixWorld();
};

export const CameraRig: React.FC<{cam: Cam}> = ({cam}) => {
  const {camera, size} = useThree();
  useLayoutEffect(() => {
    apply(camera as THREE.PerspectiveCamera, DEBUG_CAM ?? cam, size.width / size.height);
  });
  return null;
};

export const SplitRenderer: React.FC<{top: Cam; bottom: Cam}> = ({top, bottom}) => {
  const {size} = useThree();
  const camA = useMemo(() => new THREE.PerspectiveCamera(), []);
  const camB = useMemo(() => new THREE.PerspectiveCamera(), []);
  useLayoutEffect(() => {
    const aspect = size.width / (size.height / 2);
    apply(camA, top, aspect);
    apply(camB, bottom, aspect);
  });
  useFrame(({gl, scene, size: s}) => {
    const w = s.width;
    const h = s.height;
    gl.setScissorTest(true);
    gl.setViewport(0, h / 2, w, h / 2);
    gl.setScissor(0, h / 2, w, h / 2);
    gl.render(scene, camA);
    gl.setViewport(0, 0, w, h / 2);
    gl.setScissor(0, 0, w, h / 2);
    gl.render(scene, camB);
    gl.setScissorTest(false);
    gl.setViewport(0, 0, w, h);
  }, 1);
  return null;
};

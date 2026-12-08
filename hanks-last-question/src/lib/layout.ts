// Where everything stands in the meeting room (metres, y up). The big screen is on the
// back wall (-z); the front wall (+z) and right wall (+x) are windows onto the city.
import * as THREE from 'three';
import {V3} from './rig';

export type Spot = {pos: V3; rot: number};

// Contestants face the screen (-z), angled slightly toward the centre.
export const HANK_DESK: Spot = {pos: [-1.1, 0, 0.0], rot: Math.PI - 0.3};
export const AI_DESK: Spot = {pos: [1.1, 0, 0.0], rot: -(Math.PI - 0.3)};
export const EXEC_DESK: Spot = {pos: [0.1, 0, -1.2], rot: 0};
export const EXEC_CHAIR_BACK = -0.95;
export const EVAL_SPOT: V3 = [0, 0, -2.3];
export const DESK_TOP = 0.76;
export const SEAT_H = 0.5;
export const SCREEN_POS: V3 = [0, 2.08, -4.48];
export const SCREEN_W = 3.5;
export const SCREEN_H = SCREEN_W * (9 / 16);
export const EXIT_POS: V3 = [-5.94, 0, 0.9];
export const BACK_Z = -4.6;
export const FRONT_Z = 4.4;
export const DESK_W = 1.3;

/** Local desk coordinates -> world (desk faces +z rotated by rot). */
export const deskToWorld = (desk: Spot, local: V3): V3 => {
  const v = new THREE.Vector3(...local).applyAxisAngle(new THREE.Vector3(0, 1, 0), desk.rot);
  return [desk.pos[0] + v.x, desk.pos[1] + v.y, desk.pos[2] + v.z];
};

/** Seat (pelvis) position for whoever sits at a desk. */
export const seatOf = (desk: Spot, back = -0.52): V3 => deskToWorld(desk, [0, 0, back]);

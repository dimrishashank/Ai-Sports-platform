/**
 * Pose detection utility functions for MediaPipe landmarks.
 * Used by both usePoseDetection and useRepCounter hooks.
 */

// MediaPipe Pose landmark indices
export const LANDMARKS = {
  NOSE: 0,
  LEFT_SHOULDER: 11,
  RIGHT_SHOULDER: 12,
  LEFT_ELBOW: 13,
  RIGHT_ELBOW: 14,
  LEFT_WRIST: 15,
  RIGHT_WRIST: 16,
  LEFT_HIP: 23,
  RIGHT_HIP: 24,
  LEFT_KNEE: 25,
  RIGHT_KNEE: 26,
  LEFT_ANKLE: 27,
  RIGHT_ANKLE: 28,
} as const;

export interface Point {
  x: number;
  y: number;
  z?: number;
  visibility?: number;
}

export interface ExerciseConfig {
  leftJoints: readonly [number, number, number];
  rightJoints: readonly [number, number, number];
  joints: readonly [number, number, number];
  bodyLineLeft?: readonly [number, number, number];
  bodyLineRight?: readonly [number, number, number];
  upThreshold: number;
  downThreshold: number;
  label: string;
}

export type FormQuality = 'good' | 'fair' | 'poor';

/**
 * Calculate the angle at point B given three normalized landmarks A, B, C.
 * Uses the actual video frame aspect ratio (width / height) to remove coordinate stretching.
 * Returns angle in degrees (0-180).
 */
export function calculateAngle(a: Point, b: Point, c: Point, aspectRatio = 4 / 3): number {
  const aspect = Number.isFinite(aspectRatio) && aspectRatio > 0 ? aspectRatio : 4 / 3;
  const ba = { x: (a.x - b.x) * aspect, y: a.y - b.y };
  const bc = { x: (c.x - b.x) * aspect, y: c.y - b.y };

  const dot = ba.x * bc.x + ba.y * bc.y;
  const magBA = Math.sqrt(ba.x ** 2 + ba.y ** 2);
  const magBC = Math.sqrt(bc.x ** 2 + bc.y ** 2);

  if (magBA * magBC === 0) return 0;

  const cosAngle = Math.max(-1, Math.min(1, dot / (magBA * magBC)));
  return (Math.acos(cosAngle) * 180) / Math.PI;
}

/**
 * Evaluate biomechanical form quality from landmark visibility, joint symmetry,
 * and optional torso/body-line alignment alongside angle range attainment.
 */
export function assessFormQuality(params: {
  minVisibility: number;
  bilateralDiff?: number;
  bodyLineAngle?: number | null;
  isPushup?: boolean;
}): FormQuality {
  const { minVisibility, bilateralDiff = 0, bodyLineAngle = null, isPushup = false } = params;

  if (minVisibility < 0.35) {
    return 'poor';
  }

  // Flag hip sag / pike during pushups if shoulder-hip-ankle alignment is visible
  if (isPushup && bodyLineAngle !== null && bodyLineAngle < 145) {
    return bodyLineAngle < 130 ? 'poor' : 'fair';
  }

  // Significant left-right asymmetry degrades form rating
  if (bilateralDiff > 30) {
    return 'fair';
  }

  return minVisibility >= 0.65 ? 'good' : 'fair';
}

/**
 * Skeleton connections for drawing lines between landmarks.
 */
export const SKELETON_CONNECTIONS: [number, number][] = [
  // Torso
  [11, 12], [11, 23], [12, 24], [23, 24],
  // Left arm
  [11, 13], [13, 15],
  // Right arm
  [12, 14], [14, 16],
  // Left leg
  [23, 25], [25, 27],
  // Right leg
  [24, 26], [26, 28],
];

/**
 * Draw pose skeleton on a canvas context.
 */
export function drawSkeleton(
  ctx: CanvasRenderingContext2D,
  landmarks: Point[],
  width: number,
  height: number
) {
  ctx.clearRect(0, 0, width, height);

  // Draw connections
  ctx.strokeStyle = 'rgba(0, 200, 83, 0.8)';
  ctx.lineWidth = 3;

  for (const [i, j] of SKELETON_CONNECTIONS) {
    const a = landmarks[i];
    const b = landmarks[j];
    if (!a || !b) continue;
    if ((a.visibility ?? 1) < 0.5 || (b.visibility ?? 1) < 0.5) continue;

    ctx.beginPath();
    ctx.moveTo(a.x * width, a.y * height);
    ctx.lineTo(b.x * width, b.y * height);
    ctx.stroke();
  }

  // Draw landmarks
  for (let i = 0; i < landmarks.length; i++) {
    const lm = landmarks[i];
    if (!lm || (lm.visibility ?? 1) < 0.5) continue;

    ctx.beginPath();
    ctx.arc(lm.x * width, lm.y * height, 5, 0, 2 * Math.PI);
    ctx.fillStyle = 'rgba(255, 64, 80, 0.9)';
    ctx.fill();
    ctx.strokeStyle = 'white';
    ctx.lineWidth = 1.5;
    ctx.stroke();
  }
}

/**
 * Get exercise-specific joint configuration.
 */
export function getExerciseConfig(testType: string): ExerciseConfig {
  const t = testType.toLowerCase();

  if (t.includes('sit')) {
    return {
      leftJoints: [LANDMARKS.LEFT_SHOULDER, LANDMARKS.LEFT_HIP, LANDMARKS.LEFT_KNEE],
      rightJoints: [LANDMARKS.RIGHT_SHOULDER, LANDMARKS.RIGHT_HIP, LANDMARKS.RIGHT_KNEE],
      joints: [LANDMARKS.LEFT_SHOULDER, LANDMARKS.LEFT_HIP, LANDMARKS.LEFT_KNEE],
      upThreshold: 130,
      downThreshold: 90,
      label: 'Hip Angle',
    };
  }
  if (t.includes('pull')) {
    return {
      leftJoints: [LANDMARKS.LEFT_SHOULDER, LANDMARKS.LEFT_ELBOW, LANDMARKS.LEFT_WRIST],
      rightJoints: [LANDMARKS.RIGHT_SHOULDER, LANDMARKS.RIGHT_ELBOW, LANDMARKS.RIGHT_WRIST],
      joints: [LANDMARKS.LEFT_SHOULDER, LANDMARKS.LEFT_ELBOW, LANDMARKS.LEFT_WRIST],
      upThreshold: 145,
      downThreshold: 100,
      label: 'Elbow Angle',
    };
  }
  if (t.includes('jump') || t.includes('vertical')) {
    return {
      leftJoints: [LANDMARKS.LEFT_HIP, LANDMARKS.LEFT_KNEE, LANDMARKS.LEFT_ANKLE],
      rightJoints: [LANDMARKS.RIGHT_HIP, LANDMARKS.RIGHT_KNEE, LANDMARKS.RIGHT_ANKLE],
      joints: [LANDMARKS.LEFT_HIP, LANDMARKS.LEFT_KNEE, LANDMARKS.LEFT_ANKLE],
      upThreshold: 160,
      downThreshold: 100,
      label: 'Knee Angle',
    };
  }
  // Default / Pushups
  return {
    leftJoints: [LANDMARKS.LEFT_SHOULDER, LANDMARKS.LEFT_ELBOW, LANDMARKS.LEFT_WRIST],
    rightJoints: [LANDMARKS.RIGHT_SHOULDER, LANDMARKS.RIGHT_ELBOW, LANDMARKS.RIGHT_WRIST],
    joints: [LANDMARKS.LEFT_SHOULDER, LANDMARKS.LEFT_ELBOW, LANDMARKS.LEFT_WRIST],
    bodyLineLeft: [LANDMARKS.LEFT_SHOULDER, LANDMARKS.LEFT_HIP, LANDMARKS.LEFT_ANKLE],
    bodyLineRight: [LANDMARKS.RIGHT_SHOULDER, LANDMARKS.RIGHT_HIP, LANDMARKS.RIGHT_ANKLE],
    upThreshold: 140,
    downThreshold: 120,
    label: 'Elbow Angle',
  };
}

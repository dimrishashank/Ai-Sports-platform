/**
 * Rep counter hook using pose landmarks and joint angle state machine.
 * Works with MediaPipe landmarks from usePoseDetection.
 */
import { useState, useRef, useCallback, useMemo } from 'react';
import {
  type Point,
  type FormQuality,
  assessFormQuality,
  calculateAngle,
  getExerciseConfig,
} from '@/lib/poseUtils';

type Phase = 'up' | 'down';

interface UseRepCounterOptions {
  testType: string;
  aspectRatio?: number;
}

export function useRepCounter({ testType, aspectRatio = 4 / 3 }: UseRepCounterOptions) {
  const [repCount, setRepCount] = useState(0);
  const [currentPhase, setCurrentPhase] = useState<Phase>('up');
  const [currentAngle, setCurrentAngle] = useState(0);
  const [formQuality, setFormQuality] = useState<FormQuality>('good');

  const phaseRef = useRef<Phase>('up');
  const repRef = useRef(0);
  const config = useMemo(() => getExerciseConfig(testType), [testType]);
  const isPushup = testType.toLowerCase().includes('push');

  const processLandmarks = useCallback(
    (landmarks: Point[], frameAspectRatio?: number) => {
      if (!landmarks || landmarks.length < 29) return;
      const effectiveAspect = frameAspectRatio ?? aspectRatio;

      const getAngle = (joints: readonly number[]) => {
        const [jA, jB, jC] = joints;
        const a = landmarks[jA];
        const b = landmarks[jB];
        const c = landmarks[jC];
        if (!a || !b || !c) return { angle: 0, vis: 0 };
        const vis = Math.min(a.visibility ?? 1, b.visibility ?? 1, c.visibility ?? 1);
        if (vis < 0.3) return { angle: 0, vis: 0 };
        return { angle: calculateAngle(a, b, c, effectiveAspect), vis };
      };

      const left = getAngle(config.leftJoints);
      const right = getAngle(config.rightJoints);

      let finalAngle = 0;
      let minVis = 0;
      let bilateralDiff = 0;

      if (left.vis > 0.3 && right.vis > 0.3) {
        finalAngle = (left.angle + right.angle) / 2;
        minVis = Math.min(left.vis, right.vis);
        bilateralDiff = Math.abs(left.angle - right.angle);
      } else if (left.vis > 0.3) {
        finalAngle = left.angle;
        minVis = left.vis;
      } else if (right.vis > 0.3) {
        finalAngle = right.angle;
        minVis = right.vis;
      } else {
        setFormQuality('poor');
        return;
      }

      setCurrentAngle(Math.round(finalAngle));

      // Compute torso/body-line alignment when configured (e.g., pushups hip sag)
      let bodyLineAngle: number | null = null;
      if (config.bodyLineLeft || config.bodyLineRight) {
        const leftBody = config.bodyLineLeft ? getAngle(config.bodyLineLeft) : { angle: 0, vis: 0 };
        const rightBody = config.bodyLineRight ? getAngle(config.bodyLineRight) : { angle: 0, vis: 0 };
        if (leftBody.vis > 0.3 && rightBody.vis > 0.3) {
          bodyLineAngle = (leftBody.angle + rightBody.angle) / 2;
        } else if (leftBody.vis > 0.3) {
          bodyLineAngle = leftBody.angle;
        } else if (rightBody.vis > 0.3) {
          bodyLineAngle = rightBody.angle;
        }
      }

      setFormQuality(
        assessFormQuality({
          minVisibility: minVis,
          bilateralDiff,
          bodyLineAngle,
          isPushup,
        })
      );

      // State machine: up -> down -> up = 1 rep
      if (phaseRef.current === 'up' && finalAngle < config.downThreshold) {
        phaseRef.current = 'down';
        setCurrentPhase('down');
      } else if (phaseRef.current === 'down' && finalAngle > config.upThreshold) {
        phaseRef.current = 'up';
        setCurrentPhase('up');
        repRef.current += 1;
        setRepCount(repRef.current);
      }
    },
    [aspectRatio, config, isPushup]
  );

  const reset = useCallback(() => {
    setRepCount(0);
    setCurrentPhase('up');
    setCurrentAngle(0);
    setFormQuality('good');
    phaseRef.current = 'up';
    repRef.current = 0;
  }, []);

  return {
    repCount,
    currentPhase,
    currentAngle,
    formQuality,
    angleLabel: config.label,
    processLandmarks,
    reset,
  };
}

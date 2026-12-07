import { describe, it, expect, beforeEach, vi } from "vitest";
import { render, screen, act, renderHook, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import {
  LANDMARKS,
  type Point,
  assessFormQuality,
  calculateAngle,
} from "@/lib/poseUtils";
import { useRepCounter } from "@/hooks/useRepCounter";
import { AuthProvider, useAuth } from "@/contexts/AuthContext";
import RegisterPage from "@/pages/RegisterPage";
import ResultsPage from "@/pages/ResultsPage";
import * as api from "@/lib/api";

function makePoseLandmarks(params: {
  elbowAngleDeg?: number;
  visibility?: number;
  bodyLineStraight?: boolean;
}): Point[] {
  const { elbowAngleDeg = 165, visibility = 0.9, bodyLineStraight = true } = params;
  const pts: Point[] = Array.from({ length: 33 }, () => ({ x: 0.5, y: 0.5, visibility }));

  // Build shoulder -> elbow -> wrist geometry in 4:3 coordinates
  const rad = (elbowAngleDeg * Math.PI) / 180;
  const shoulder = { x: 0.4, y: 0.3, visibility };
  const elbow = { x: 0.4, y: 0.5, visibility };
  // Vector from elbow to shoulder is (0, -0.2); rotate by elbowAngleDeg around elbow
  const dx = Math.sin(rad) * 0.15;
  const dy = -Math.cos(rad) * 0.2;
  const wrist = { x: elbow.x + dx, y: elbow.y + dy, visibility };

  pts[LANDMARKS.LEFT_SHOULDER] = shoulder;
  pts[LANDMARKS.RIGHT_SHOULDER] = shoulder;
  pts[LANDMARKS.LEFT_ELBOW] = elbow;
  pts[LANDMARKS.RIGHT_ELBOW] = elbow;
  pts[LANDMARKS.LEFT_WRIST] = wrist;
  pts[LANDMARKS.RIGHT_WRIST] = wrist;

  // Body line landmarks: shoulder -> hip -> ankle
  const hip = bodyLineStraight
    ? { x: 0.55, y: 0.35, visibility }
    : { x: 0.55, y: 0.65, visibility };
  const ankle = { x: 0.7, y: 0.4, visibility };

  pts[LANDMARKS.LEFT_HIP] = hip;
  pts[LANDMARKS.RIGHT_HIP] = hip;
  pts[LANDMARKS.LEFT_ANKLE] = ankle;
  pts[LANDMARKS.RIGHT_ANKLE] = ankle;

  return pts;
}

describe("Biomechanical pose geometry & form assessment", () => {
  it("computes accurate angles across 16:9 widescreen and 4:3 aspect ratios", () => {
    // True right angle in normalized coords when width/height = 16/9:
    // vector BA along x = 9/16 normalized units == vector BC along y = 1 normalized unit -> 90 deg
    const a: Point = { x: 0.5 + 0.1 * (9 / 16), y: 0.5 };
    const b: Point = { x: 0.5, y: 0.5 };
    const c: Point = { x: 0.5, y: 0.6 };

    const angleWide = calculateAngle(a, b, c, 16 / 9);
    const angleNarrow = calculateAngle(a, b, c, 4 / 3);

    expect(Math.round(angleWide)).toBe(90);
    expect(angleNarrow).toBe(90); // Orthogonal axis vectors remain 90 deg

    // Diagonal 45-deg vector in true 16:9 pixel space yields exact 45 deg only with 16/9 aspect ratio
    const d: Point = { x: 0.5 + 0.2 * (9 / 16), y: 0.5 + 0.2 };
    expect(Math.round(calculateAngle(a, b, d, 16 / 9))).toBe(45);
    expect(Math.round(calculateAngle(a, b, d, 4 / 3))).not.toBe(45);
  });

  it("grades pushup form biomechanically rather than solely on landmark visibility", () => {
    expect(
      assessFormQuality({ minVisibility: 0.92, bilateralDiff: 5, bodyLineAngle: 172, isPushup: true })
    ).toBe("good");

    expect(
      assessFormQuality({ minVisibility: 0.95, bilateralDiff: 5, bodyLineAngle: 138, isPushup: true })
    ).toBe("fair");

    expect(
      assessFormQuality({ minVisibility: 0.95, bilateralDiff: 5, bodyLineAngle: 118, isPushup: true })
    ).toBe("poor");

    expect(
      assessFormQuality({ minVisibility: 0.88, bilateralDiff: 35, bodyLineAngle: 175, isPushup: true })
    ).toBe("fair");
  });

  it("counts pushup reps accurately through up -> down -> up cycles", () => {
    const { result } = renderHook(() => useRepCounter({ testType: "Pushups" }));

    act(() => {
      result.current.processLandmarks(makePoseLandmarks({ elbowAngleDeg: 165 }));
    });
    expect(result.current.repCount).toBe(0);
    expect(result.current.currentPhase).toBe("up");

    // First rep down & up
    act(() => {
      result.current.processLandmarks(makePoseLandmarks({ elbowAngleDeg: 85 }));
    });
    expect(result.current.currentPhase).toBe("down");

    act(() => {
      result.current.processLandmarks(makePoseLandmarks({ elbowAngleDeg: 160 }));
    });
    expect(result.current.repCount).toBe(1);
    expect(result.current.currentPhase).toBe("up");

    // Second rep down & up with hip sag flagged as poor
    act(() => {
      result.current.processLandmarks(
        makePoseLandmarks({ elbowAngleDeg: 90, bodyLineStraight: false })
      );
    });
    expect(result.current.formQuality).toBe("poor");

    act(() => {
      result.current.processLandmarks(makePoseLandmarks({ elbowAngleDeg: 155 }));
    });
    expect(result.current.repCount).toBe(2);

    act(() => {
      result.current.reset();
    });
    expect(result.current.repCount).toBe(0);
    expect(result.current.currentPhase).toBe("up");
  });
});

describe("AuthContext, RegisterPage, and ResultsPage", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it("does not spoof authenticated state from stale sai_user when token is absent", async () => {
    localStorage.setItem(
      "sai_user",
      JSON.stringify({ id: "1", name: "Stale User", email: "stale@example.com", role: "athlete" })
    );

    const { result } = renderHook(() => useAuth(), {
      wrapper: ({ children }) => <AuthProvider>{children}</AuthProvider>,
    });

    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(result.current.authed).toBe(false);
    expect(result.current.user).toBeNull();
    expect(localStorage.getItem("sai_user")).toBeNull();
  });

  it("renders RegisterPage cleanly across loading -> ready transition without hook errors", async () => {
    localStorage.setItem("sai_token", "invalid-or-expired");
    vi.spyOn(api.authApi, "me").mockRejectedValueOnce(new Error("Unauthorized"));

    render(
      <AuthProvider>
        <MemoryRouter initialEntries={["/register"]}>
          <Routes>
            <Route path="/register" element={<RegisterPage />} />
          </Routes>
        </MemoryRouter>
      </AuthProvider>
    );

    expect(await screen.findByRole("heading", { name: /create account/i })).toBeInTheDocument();
  });

  it("displays server-computed percentile and rating on ResultsPage when provided", () => {
    render(
      <MemoryRouter
        initialEntries={[
          {
            pathname: "/results",
            state: {
              results: {
                testType: "Pushups",
                score: 25,
                duration: 60,
                percentile: 72,
                rating: "Very Good",
              },
            },
          },
        ]}
      >
        <AuthProvider>
          <Routes>
            <Route path="/results" element={<ResultsPage />} />
          </Routes>
        </AuthProvider>
      </MemoryRouter>
    );

    expect(screen.getByText("72th percentile")).toBeInTheDocument();
    expect(screen.getByText("Very Good")).toBeInTheDocument();
  });
});

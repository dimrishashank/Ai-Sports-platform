"""
Server-side video analysis using OpenCV + MediaPipe.
Counts reps from uploaded videos and gives a pass/flag verdict.

Reuses shared feature extraction & biomechanical helpers from
``ai_training.trainer`` so training and inference share identical math.
"""
import tempfile
import os
import numpy as np

from ai_training.trainer import (
    HAS_MEDIAPIPE,
    JOINT_CONFIGS,
    LANDMARK_MAP,
    _array_stats,
    _bilateral_angle,
    _count_reps_enhanced,
    _safe_angle,
    calculate_angle,  # noqa: F401 - re-exported for callers/tests
)

try:
    import mediapipe as mp
    mp_pose = mp.solutions.pose
except ImportError:
    mp_pose = None


def _resolve_config_key(test_type: str) -> str:
    """Resolve free-form test type names to a key in JOINT_CONFIGS."""
    t = (test_type or "").lower().replace("-", "").replace(" ", "")
    if "sit" in t:
        return "sit-ups"
    if "pull" in t:
        return "pull-ups"
    if "jump" in t or "vertical" in t or "squat" in t:
        return "vertical-jump"
    return "pushups"


def _get_joint_config(test_type: str) -> dict:
    """Get joint configuration for each test type (bilateral)."""
    key = _resolve_config_key(test_type)
    cfg = JOINT_CONFIGS[key]
    return {
        "left_joints": cfg["primary_left"],
        "right_joints": cfg["primary_right"],
        "secondary_left": cfg["secondary_left"],
        "secondary_right": cfg["secondary_right"],
        "body_line_left": cfg["body_line_left"],
        "body_line_right": cfg["body_line_right"],
        "hip_sag": cfg["hip_sag"],
        "direction": "down_up",
        "down_threshold": cfg["down_threshold"],
        "up_threshold": cfg["up_threshold"],
    }


def _evaluate_against_reference(test_type: str, angles: np.ndarray, avg_form: float, quality_details: dict, flags: list, confidence: float):
    """Compare video metrics against trained MongoDB reference patterns if available."""
    form_score = 1.0
    try:
        from db import get_db
        db = get_db()
        if db is None or len(angles) < 5:
            return form_score, confidence

        ref = db.reference_patterns.find_one({"test_type": {"$regex": test_type, "$options": "i"}})
        if not ref:
            return form_score, confidence

        thresholds = ref.get("thresholds", {})
        benchmarks = ref.get("quality_benchmarks", {})

        min_angle = float(np.min(angles))
        max_angle = float(np.max(angles))
        angle_range = max_angle - min_angle

        angle_min_range = thresholds.get("angle_min_range", [0, 180])
        angle_max_range = thresholds.get("angle_max_range", [0, 180])

        if min_angle < angle_min_range[0] or min_angle > angle_min_range[1]:
            flags.append("unusual_min_angle")
            form_score -= 0.10
        if max_angle < angle_max_range[0] or max_angle > angle_max_range[1]:
            flags.append("incomplete_range_of_motion")
            form_score -= 0.15

        rom_range = thresholds.get("angle_rom_range", [20, 180])
        if angle_range < rom_range[0]:
            flags.append("insufficient_rom")
            form_score -= 0.15

        if avg_form < thresholds.get("min_visibility", 0.5):
            flags.append("form_below_trained_standard")
            form_score -= 0.10

        if quality_details:
            if quality_details.get("smoothness", 1) < benchmarks.get("smoothness_min", 0):
                flags.append("jerky_movement")
                form_score -= 0.10
            if quality_details.get("stability", 0) > benchmarks.get("stability_max", 1.0):
                flags.append("excessive_body_sway")
                form_score -= 0.10
            if quality_details.get("bilateral_score", 1) < benchmarks.get("bilateral_min", 0):
                flags.append("asymmetric_movement")
                form_score -= 0.05

        if form_score >= 0.8 and ref.get("correct_samples", 0) >= 2:
            confidence = min(1.0, confidence * 1.15)

        return max(0.0, form_score), confidence
    except Exception:
        return form_score, confidence


def analyze_video(video_path: str, test_type: str) -> dict:
    """
    Analyze a video file to count reps and check form quality.

    Returns:
        {
            "verified_reps": int,
            "confidence": float (0-1),
            "form_score": float (0-1),
            "flags": [str],
            "verdict": "pass" or "flag",
            "quality_details": {...}
        }
    """
    if not HAS_MEDIAPIPE or mp_pose is None:
        return {
            "verified_reps": -1,
            "confidence": 0.0,
            "flags": ["mediapipe_not_available"],
            "verdict": "flag",
        }

    import cv2

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return {
            "verified_reps": -1,
            "confidence": 0.0,
            "flags": ["video_unreadable"],
            "verdict": "flag",
        }

    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    sample_rate = max(1, int(fps / 12))

    pose = mp_pose.Pose(
        static_image_mode=False,
        model_complexity=1,
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5,
    )

    joint_config = _get_joint_config(test_type)

    angles = []
    secondary_angles = []
    body_line_angles = []
    hip_sag_angles = []
    form_scores = []
    bilateral_diffs = []
    shoulder_positions = []
    timestamps = []
    flags = []

    frame_idx = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        if frame_idx % sample_rate != 0:
            frame_idx += 1
            continue

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = pose.process(rgb)

        if results.pose_landmarks:
            landmarks = results.pose_landmarks.landmark
            angle, bi_diff = _bilateral_angle(
                landmarks,
                joint_config["left_joints"],
                joint_config["right_joints"],
                frame.shape,
            )

            if angle is not None:
                angles.append(angle)
                bilateral_diffs.append(bi_diff if bi_diff is not None else 0.0)
                timestamps.append(frame_idx / fps)

                sa, _ = _bilateral_angle(
                    landmarks, joint_config["secondary_left"], joint_config["secondary_right"], frame.shape
                )
                secondary_angles.append(sa if sa is not None else 0.0)

                bl, _ = _bilateral_angle(
                    landmarks, joint_config["body_line_left"], joint_config["body_line_right"], frame.shape
                )
                body_line_angles.append(bl if bl is not None else 0.0)

                hip = _safe_angle(landmarks, joint_config["hip_sag"], frame.shape)
                hip_sag_angles.append(hip if hip is not None else 0.0)

                left_sh = landmarks[LANDMARK_MAP["LEFT_SHOULDER"]]
                right_sh = landmarks[LANDMARK_MAP["RIGHT_SHOULDER"]]
                shoulder_positions.append((left_sh.y + right_sh.y) / 2.0)

            visible_count = sum(1 for lm in landmarks if lm.visibility > 0.5)
            form_scores.append(visible_count / 33.0)

        frame_idx += 1

    cap.release()
    pose.close()

    avg_form = sum(form_scores) / len(form_scores) if form_scores else 0.0
    confidence = min(1.0, avg_form * 1.1)

    if len(form_scores) < 5:
        flags.append("too_few_frames_detected")
    if avg_form < 0.5:
        flags.append("poor_pose_visibility")
    if total_frames < 30:
        flags.append("video_too_short")

    quality_details = {}
    rep_count = 0
    rep_durations = []
    ang_vel = np.array([0.0])
    mean_abs_accel = 0.0

    if len(angles) >= 5:
        angle_arr = np.array(angles)
        rep_count, _, rep_durations = _count_reps_enhanced(
            angle_arr,
            timestamps,
            joint_config["down_threshold"],
            joint_config["up_threshold"],
        )

        if len(timestamps) > 1:
            dt = np.diff(timestamps)
            da = np.diff(angle_arr)
            ang_vel = da / np.where(dt > 0, dt, 0.001)
            if len(ang_vel) > 1:
                dv = np.diff(ang_vel)
                dt2 = np.diff(timestamps[:-1]) if len(timestamps) > 2 else np.array([1.0])
                accel = dv / np.where(dt2[:len(dv)] > 0, dt2[:len(dv)], 0.001)
                mean_abs_accel = float(np.mean(np.abs(accel)))

        smoothness = 1.0 / (1.0 + mean_abs_accel / 100.0)
        stability = float(np.std(shoulder_positions)) if shoulder_positions else 0.0
        bilateral_score = 1.0 - min(1.0, float(np.mean(bilateral_diffs)) / 30.0) if bilateral_diffs else 1.0

        quality_details = {
            "angle_min": float(np.min(angle_arr)),
            "angle_max": float(np.max(angle_arr)),
            "angle_range": float(np.max(angle_arr) - np.min(angle_arr)),
            "smoothness": round(smoothness, 4),
            "stability": round(stability, 6),
            "bilateral_score": round(bilateral_score, 4),
            "mean_velocity": round(float(np.mean(np.abs(ang_vel))), 2),
        }

    form_score, confidence = _evaluate_against_reference(
        test_type, np.array(angles), avg_form, quality_details, flags, confidence
    )

    ml_prediction = None
    try:
        from ai_training.classifier import calibrate_reps, predict_form

        cadence_reg = float(np.std(rep_durations)) if len(rep_durations) > 1 else 0.0
        rep_duration_stats = {
            "mean": float(np.mean(rep_durations)) if rep_durations else 0.0,
            "std": cadence_reg,
            "min": float(np.min(rep_durations)) if rep_durations else 0.0,
            "max": float(np.max(rep_durations)) if rep_durations else 0.0,
        }

        analysis_pattern = {
            "angle_stats": {
                "primary": _array_stats(angles),
                "secondary": _array_stats(secondary_angles),
                "body_line": _array_stats(body_line_angles),
                "hip_sag": _array_stats(hip_sag_angles),
            },
            "bilateral_symmetry": {
                "mean_diff": float(np.mean(bilateral_diffs)) if bilateral_diffs else 0.0,
                "max_diff": float(np.max(bilateral_diffs)) if bilateral_diffs else 0.0,
            },
            "angular_velocity": {
                "mean": float(np.mean(np.abs(ang_vel))) if len(ang_vel) > 0 else 0.0,
                "max": float(np.max(np.abs(ang_vel))) if len(ang_vel) > 0 else 0.0,
            },
            "angular_acceleration": {
                "mean": mean_abs_accel,
            },
            "quality_scores": {
                "smoothness": quality_details.get("smoothness", 0.0),
                "shoulder_stability": quality_details.get("stability", 0.0),
                "cadence_regularity": cadence_reg,
                "bilateral_score": quality_details.get("bilateral_score", 0.0),
            },
            "visibility": {
                "mean": avg_form,
                "min": min(form_scores) if form_scores else 0.0,
            },
            "rep_duration_stats": rep_duration_stats,
        }

        ml_result = predict_form(analysis_pattern, test_type)
        if ml_result.get("model_available"):
            ml_prediction = ml_result
            if ml_result["confidence"] > 0.7:
                ml_form = ml_result["form_probability"]
                form_score = 0.4 * form_score + 0.6 * ml_form

        rep_count = calibrate_reps(rep_count, test_type)
    except Exception:
        pass

    critical_flags = {"poor_pose_visibility", "too_few_frames_detected", "video_unreadable", "video_too_short"}
    form_flags = {
        "unusual_min_angle", "incomplete_range_of_motion", "form_below_trained_standard",
        "insufficient_rom", "jerky_movement", "excessive_body_sway", "asymmetric_movement",
    }
    has_critical = bool(set(flags) & critical_flags)
    form_flag_count = len(set(flags) & form_flags)

    if has_critical or form_flag_count >= 3 or form_score < 0.5 or (form_flag_count >= 1 and form_score < 0.7):
        verdict = "flag"
    elif confidence >= 0.7:
        verdict = "pass"
    else:
        verdict = "flag"

    return {
        "verified_reps": rep_count,
        "confidence": round(confidence, 2),
        "form_score": round(form_score, 2),
        "flags": flags,
        "verdict": verdict,
        "quality_details": quality_details,
        "ml_prediction": ml_prediction,
    }


def analyze_video_from_bytes(video_bytes: bytes, test_type: str) -> dict:
    """Analyze video from raw bytes by writing to a temp file."""
    with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as f:
        f.write(video_bytes)
        tmp_path = f.name

    try:
        return analyze_video(tmp_path, test_type)
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


def analyze_video_from_stream(file_stream, test_type: str) -> dict:
    """Analyze video from a file stream by writing to a temp file."""
    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as f:
        file_stream.seek(0)
        f.write(file_stream.read())
        tmp_path = f.name

    try:
        return analyze_video(tmp_path, test_type)
    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass

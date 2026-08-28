"""Add the ML Explanation content from previous conversation to End-Term Report."""
import os
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn

REPORT = 'EndTerm_Report_AI_Sports_Platform.docx'

def shade(cell, color):
    tc = cell._element.get_or_add_tcPr()
    s = tc.makeelement(qn('w:shd'), {qn('w:val'):'clear', qn('w:color'):'auto', qn('w:fill'):color})
    tc.append(s)

def add_h(doc, text, level=1):
    h = doc.add_heading(text, level=level)
    for r in h.runs:
        r.font.name = 'Times New Roman'
        r.font.color.rgb = RGBColor(0,0,0)
        r.font.size = Pt(16 if level==1 else 14 if level==2 else 13)

def add_p(doc, text, bold=False, size=12, mono=False):
    p = doc.add_paragraph()
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.15
    r = p.add_run(text)
    r.font.name = 'Courier New' if mono else 'Times New Roman'
    r.font.size = Pt(9 if mono else size)
    r.bold = bold
    return p

def add_table(doc, headers, rows):
    t = doc.add_table(rows=1+len(rows), cols=len(headers))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        cell = t.rows[0].cells[i]
        cell.text = ''
        r = cell.paragraphs[0].add_run(h)
        r.bold = True; r.font.name = 'Times New Roman'; r.font.size = Pt(10)
        shade(cell, 'D9E2F3')
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            cell = t.rows[ri+1].cells[ci]
            cell.text = ''
            r = cell.paragraphs[0].add_run(str(val))
            r.font.name = 'Times New Roman'; r.font.size = Pt(10)
    doc.add_paragraph()

doc = Document(REPORT)

# --- Add "How ML Works" chapter ---
add_h(doc, 'CHAPTER 10B: HOW ML WORKS IN THE AI SPORTS PLATFORM', 1)
add_p(doc, 'This chapter provides a comprehensive, step-by-step explanation of how the machine learning pipeline operates within the AI Sports Platform. The platform uses 3 layers of AI/ML that work together in a self-improving cycle.')

add_h(doc, '10B.1 The Three-Layer AI Architecture', 2)
add_p(doc, 'Layer 1: Real-Time Rep Counting (Browser-Side) -- Rule-based angle detection using MediaPipe in the browser for instant feedback during recording.', bold=True)
add_p(doc, 'Layer 2: Server-Side Video Analysis -- Deep re-analysis of the uploaded video using OpenCV + MediaPipe on the server, producing 30+ quality features.', bold=True)
add_p(doc, 'Layer 3: ML Models -- Three trained machine learning models (Form Classifier, Rep Calibrator, Verdict Learner) that improve over time from labeled data.', bold=True)

add_h(doc, '10B.2 Layer 1: Real-Time Rep Counting (Browser)', 2)
add_p(doc, 'Files: usePoseDetection.ts + useRepCounter.ts (Frontend React hooks)')
add_p(doc, 'How it works:')
add_p(doc, '1. Athlete opens camera -- MediaPipe Pose runs in the browser (JavaScript)')
add_p(doc, '2. It detects 33 body landmarks in real-time (shoulders, elbows, hips, knees, etc.)')
add_p(doc, '3. The system calculates the joint angle at the key point for each exercise:')
add_p(doc, '   - Pushups: Elbow angle (Shoulder -> Elbow -> Wrist)')
add_p(doc, '   - Sit-ups: Hip angle (Shoulder -> Hip -> Knee)')
add_p(doc, '   - Pull-ups: Elbow angle (Shoulder -> Elbow -> Wrist)')
add_p(doc, '4. A state machine counts reps:')
add_p(doc, 'START -> Wait for "UP" position (angle > threshold)\nUP -> angle drops below "DOWN" threshold -> "DOWN"\nDOWN -> angle rises above "UP" threshold -> "UP" = +1 REP', mono=True)
add_p(doc, 'Note: This layer is NOT ML -- it is rule-based angle detection. Fast but not always accurate. The server re-verifies independently.')

add_h(doc, '10B.3 Layer 2: Server-Side Video Analysis', 2)
add_p(doc, 'File: server/services/video_analysis.py')

add_p(doc, 'Step 1: Extract Pose Data', bold=True)
add_p(doc, 'Opens the video file with OpenCV, runs MediaPipe Pose on every ~12th frame (samples at ~12 FPS), tracks bilateral angles (averages left + right side for accuracy).')

add_p(doc, 'Step 2: Count Reps (Same State Machine)', bold=True)
add_p(doc, 'if phase == "up" and angle < down_threshold:\n    phase = "down"\nelif phase == "down" and angle > up_threshold:\n    phase = "up"\n    rep_count += 1', mono=True)

add_p(doc, 'Step 3: Compute 30+ Quality Features', bold=True)
add_table(doc,
    ['Category', 'Features Extracted'],
    [
        ['Angle Stats', 'min, max, mean, std, range, median, IQR of primary joint angle'],
        ['Body Alignment', 'body_line angle, hip_sag angle (detects hip dropping)'],
        ['Bilateral Symmetry', 'left-right difference (mean, max) -- detects imbalanced form'],
        ['Dynamics', 'angular velocity (speed of movement), angular acceleration (jerkiness)'],
        ['Quality Scores', 'smoothness, shoulder stability, cadence regularity'],
        ['Visibility', 'what % of body landmarks are visible (data quality indicator)'],
        ['Rep Timing', 'duration of each rep (mean, std, min, max) -- consistency check'],
    ]
)

add_p(doc, 'Step 4: Compare Against Trained Reference Patterns', bold=True)
add_p(doc, 'If HeadAdmin has uploaded training videos, the server compares the athlete\'s performance against reference patterns stored in the reference_patterns MongoDB collection:')
add_p(doc, '# Check if angle range is within trained acceptable limits\nif min_angle < trained_min_range or min_angle > trained_max_range:\n    flags.append("unusual_min_angle")\n    form_score -= 0.10\n\n# Check range-of-motion completeness\nif angle_range < trained_rom_minimum:\n    flags.append("insufficient_rom")\n    form_score -= 0.15', mono=True)

add_p(doc, 'Step 5: ML Classification (if model exists)', bold=True)
add_p(doc, 'Passes the 28 features through the trained Random Forest Classifier to get a form prediction with confidence probability.')

add_p(doc, 'Step 6: Generate Verdict', bold=True)
add_p(doc, '# Verdict logic:\nif critical_flags:           -> "flag" (video unreadable, too short)\nelif form_flags >= 3:        -> "flag" (too many form issues)\nelif form_score < 0.5:       -> "flag" (terrible form)\nelif confidence >= 0.7:      -> "pass" (looks good!)\nelse:                        -> "flag" (uncertain, let admin review)', mono=True)

add_h(doc, '10B.4 Layer 3: The ML Models (Actual Machine Learning)', 2)

add_p(doc, 'Model A: Form Classifier', bold=True)
add_p(doc, 'File: server/ai_training/classifier.py')
add_p(doc, 'Algorithm: Random Forest (100 trees, max depth 6)')
add_p(doc, 'Purpose: Classify exercise form as "correct" or "foul"')
add_p(doc, 'Training Data Source: HeadAdmin uploads labeled videos')
add_p(doc, 'HeadAdmin uploads video -> Labels it "correct" or "foul"\n-> trainer.py extracts 28 features from the video\n-> Saved to exercise_patterns collection\n-> After >=2 correct AND >=2 foul samples -> Random Forest trains', mono=True)

add_p(doc, '28 Input Features:', bold=True)
add_p(doc, "FEATURE_NAMES = [\n  'primary_angle_min', 'primary_angle_max', 'primary_angle_mean',\n  'primary_angle_std', 'primary_angle_range', 'primary_angle_median',\n  'primary_angle_iqr', 'secondary_angle_mean', 'secondary_angle_std',\n  'body_line_mean', 'body_line_std', 'hip_sag_mean', 'hip_sag_std',\n  'bilateral_diff_mean', 'bilateral_diff_max',\n  'angular_velocity_mean', 'angular_velocity_max', 'angular_accel_mean',\n  'smoothness', 'shoulder_stability', 'cadence_regularity',\n  'bilateral_score', 'visibility_mean', 'visibility_min',\n  'rep_duration_mean', 'rep_duration_std', 'rep_duration_min',\n  'rep_duration_max',\n]", mono=True)
add_p(doc, 'Output: correct (1) or foul (0) + confidence probability')

add_p(doc, 'Model B: Rep Calibrator', bold=True)
add_p(doc, 'File: server/ai_training/classifier.py (line 206)')
add_p(doc, 'Algorithm: Linear Regression')
add_p(doc, 'Purpose: Correct AI rep counting bias')
add_p(doc, 'When HeadAdmin uploads a training video and provides the expected rep count, the system learns the mapping:')
add_p(doc, 'AI counted 8 reps  -> Admin says it\'s actually 10\nAI counted 16 reps -> Admin says it\'s actually 15\n-> Linear model: corrected = 0.95 x ai_reps + 1.2', mono=True)
add_p(doc, 'Needs: >=3 samples with expected_reps to train')

add_p(doc, 'Model C: Verdict Learner', bold=True)
add_p(doc, 'File: server/services/ai_verdict.py')
add_p(doc, 'Algorithm: Random Forest (50 trees, max depth 5)')
add_p(doc, 'Purpose: Learn from admin approve/flag decisions to auto-approve future submissions')
add_p(doc, 'Training Data Source: Admin reviews (approve or flag)')
add_p(doc, 'Admin approves submission -> Save features + "approved" label\nAdmin flags submission    -> Save features + "flagged" label\n-> After 10+ labeled reviews -> Random Forest trains automatically\n-> Every 5 new reviews -> Model retrains', mono=True)

add_p(doc, '12 Input Features:', bold=True)
add_p(doc, '[confidence, verified_reps, form_score, num_flags,\n has_poor_visibility, has_few_frames, has_short_video,\n score, is_pushups, is_situps, is_pullups, score_vs_reps_diff]', mono=True)
add_p(doc, 'Auto-Approve: If model is >=80% confident, the submission is auto-approved (no admin needed!)')

add_h(doc, '10B.5 Complete Submission Flow', 2)
add_p(doc, 'The following sequence describes the complete flow when an athlete submits a test:')
add_p(doc, '1. Athlete records video in browser (camera + MediaPipe real-time counting)')
add_p(doc, '2. Browser sends POST /api/tests/submit with video file + browser-counted score')
add_p(doc, '3. Flask API uploads video to Google Drive, receives file_id')
add_p(doc, '4. Server runs full MediaPipe analysis on video (OpenCV frame extraction)')
add_p(doc, '5. MediaPipe returns: {reps, form_score, flags, quality features}')
add_p(doc, '6. Server loads reference_patterns from MongoDB (if trained)')
add_p(doc, '7. ML models run: predict_form(28 features) + calibrate_reps(ai_count)')
add_p(doc, '8. ML returns: {correct/foul prediction, confidence probability}')
add_p(doc, '9. AI Verdict Learner runs: predict_verdict(12 features)')
add_p(doc, '10. If auto_decision=true and confidence>=80%: submission auto-approved')
add_p(doc, '11. Otherwise: submission set to "pending" for admin manual review')
add_p(doc, '12. Result saved to MongoDB (test_results + submissions collections)')
add_p(doc, '13. Athlete receives result with score, percentile, rating, and AI verdict')

add_h(doc, '10B.6 ML Models Summary Table', 2)
add_table(doc,
    ['Model', 'Algorithm', 'Input', 'Output', 'Trains When'],
    [
        ['Rep Counter', 'Rule-based FSM', 'Joint angles per frame', 'Rep count', 'N/A (rules, not ML)'],
        ['Form Classifier', 'Random Forest (100 trees)', '28 pose features', 'correct/foul + confidence', 'HeadAdmin uploads >=2 correct + >=2 foul'],
        ['Rep Calibrator', 'Linear Regression', 'AI rep count', 'Corrected rep count', 'HeadAdmin provides >=3 expected rep counts'],
        ['Verdict Learner', 'Random Forest (50 trees)', '12 analysis features', 'approve/flag + auto-decision', 'Admin reviews >=10 submissions'],
        ['Reference Patterns', 'Statistical thresholds', 'All correct training videos', 'Angle/quality thresholds', 'Every HeadAdmin training upload'],
    ]
)

doc.save(REPORT)
print(f"Done! ML explanation chapter added to {REPORT}")

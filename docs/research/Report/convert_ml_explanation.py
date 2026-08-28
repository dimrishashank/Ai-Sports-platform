"""Convert the ML Explanation to a Word document."""
import os
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn

IMG_DIR = os.path.dirname(os.path.abspath(__file__))

def shade(cell, color):
    tc = cell._element.get_or_add_tcPr()
    s = tc.makeelement(qn('w:shd'), {qn('w:val'):'clear',qn('w:color'):'auto',qn('w:fill'):color})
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

def add_img(doc, fname, caption):
    path = os.path.join(IMG_DIR, fname)
    if not os.path.exists(path):
        return
    doc.add_picture(path, width=Inches(5.5))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    c = doc.add_paragraph()
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = c.add_run(caption)
    r.font.name = 'Times New Roman'; r.font.size = Pt(11); r.italic = True
    doc.add_paragraph()

def add_table(doc, headers, rows):
    t = doc.add_table(rows=1+len(rows), cols=len(headers))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        cell = t.rows[0].cells[i]; cell.text = ''
        r = cell.paragraphs[0].add_run(h); r.bold=True; r.font.name='Times New Roman'; r.font.size=Pt(10)
        shade(cell, 'D9E2F3')
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            cell = t.rows[ri+1].cells[ci]; cell.text = ''
            r = cell.paragraphs[0].add_run(str(val)); r.font.name='Times New Roman'; r.font.size=Pt(10)
    doc.add_paragraph()

doc = Document()
st = doc.styles['Normal']
st.font.name = 'Times New Roman'; st.font.size = Pt(12)
st.paragraph_format.line_spacing = 1.15
st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

# === TITLE ===
add_h(doc, 'How ML Works in AI Sports Platform', 1)

add_h(doc, 'The Big Picture', 2)
add_p(doc, 'The platform has 3 layers of AI/ML that work together in a self-improving cycle:')
add_p(doc, 'Layer 1 (Browser): Real-time rep counting using MediaPipe in JavaScript -- rule-based, instant feedback.', bold=True)
add_p(doc, 'Layer 2 (Server): Deep video re-analysis using OpenCV + MediaPipe -- extracts 30+ quality features.', bold=True)
add_p(doc, 'Layer 3 (ML Models): Three trained models -- Form Classifier, Rep Calibrator, Verdict Learner -- that improve over time.', bold=True)

add_img(doc, 'ai_pipeline_diagram.png', 'Fig. 1: AI Analysis Pipeline Overview')
add_img(doc, 'ml_training_flow.png', 'Fig. 2: ML Model Training Pipeline')

# === LAYER 1 ===
add_h(doc, 'Layer 1: Real-Time Rep Counting (Browser)', 2)
add_p(doc, 'Files: src/hooks/usePoseDetection.ts + src/hooks/useRepCounter.ts')
add_p(doc, 'How it works:')
add_p(doc, '1. Athlete opens camera -- MediaPipe Pose runs in the browser (JavaScript)')
add_p(doc, '2. It detects 33 body landmarks in real-time (shoulders, elbows, hips, knees, etc.)')
add_p(doc, '3. The system calculates the joint angle at the key point for each exercise:')
add_p(doc, '   - Pushups: Elbow angle (Shoulder -> Elbow -> Wrist)')
add_p(doc, '   - Sit-ups: Hip angle (Shoulder -> Hip -> Knee)')
add_p(doc, '   - Pull-ups: Elbow angle (Shoulder -> Elbow -> Wrist)')
add_p(doc, '4. A state machine counts reps:')
add_p(doc, 'START -> Wait for "UP" position (angle > threshold)\nUP    -> angle drops below "DOWN" threshold -> "DOWN"\nDOWN  -> angle rises above "UP" threshold  -> "UP" = +1 REP', mono=True)
add_p(doc, 'Note: This is NOT ML -- it is rule-based angle detection. Fast but not always accurate. The server re-verifies independently.')

# === LAYER 2 ===
add_h(doc, 'Layer 2: Server-Side Video Analysis', 2)
add_p(doc, 'File: server/services/video_analysis.py')

add_p(doc, 'Step 1: Extract Pose Data', bold=True)
add_p(doc, 'Opens the video file with OpenCV. Runs MediaPipe Pose on every ~12th frame (samples at ~12 FPS). Tracks bilateral angles (averages left + right side for accuracy).')

add_p(doc, 'Step 2: Count Reps (Same State Machine)', bold=True)
add_p(doc, 'if phase == "up" and angle < down_threshold:\n    phase = "down"\nelif phase == "down" and angle > up_threshold:\n    phase = "up"\n    rep_count += 1', mono=True)

add_p(doc, 'Step 3: Compute Quality Features', bold=True)
add_p(doc, 'The server extracts 30+ features from the video:')
add_table(doc,
    ['Category', 'Features'],
    [
        ['Angle Stats', 'min, max, mean, std, range, median, IQR of primary joint angle'],
        ['Body Alignment', 'body_line angle, hip_sag angle'],
        ['Bilateral Symmetry', 'left-right difference (mean, max)'],
        ['Dynamics', 'angular velocity (speed), angular acceleration (jerkiness)'],
        ['Quality Scores', 'smoothness, shoulder stability, cadence regularity'],
        ['Visibility', 'what % of body landmarks are visible'],
        ['Rep Timing', 'duration of each rep (mean, std, min, max)'],
    ]
)

add_img(doc, 'feature_engineering.png', 'Fig. 3: 30 Engineered Features by Category')

add_p(doc, 'Step 4: Compare Against Trained Reference Patterns', bold=True)
add_p(doc, 'If HeadAdmin has uploaded training videos, the server compares against reference patterns:')
add_p(doc, '# Check if angle range is within trained acceptable limits\nif min_angle < trained_min_range or min_angle > trained_max_range:\n    flags.append("unusual_min_angle")\n    form_score -= 0.10\n\n# Check range-of-motion completeness\nif angle_range < trained_rom_minimum:\n    flags.append("insufficient_rom")\n    form_score -= 0.15', mono=True)

add_p(doc, 'Step 5: ML Classification (if model exists)', bold=True)
add_p(doc, 'Passes the 28 features through the trained Random Forest Classifier to get a form prediction.')

add_p(doc, 'Step 6: Generate Verdict', bold=True)
add_p(doc, '# Verdict logic:\nif critical_flags:           -> "flag"  (video unreadable, too short)\nelif form_flags >= 3:        -> "flag"  (too many form issues)\nelif form_score < 0.5:       -> "flag"  (terrible form)\nelif confidence >= 0.7:      -> "pass"  (looks good!)\nelse:                        -> "flag"  (uncertain, let admin review)', mono=True)

# === LAYER 3 ===
add_h(doc, 'Layer 3: ML Models (The Actual Machine Learning)', 2)

add_h(doc, 'Model A: Form Classifier', 3)
add_p(doc, 'File: server/ai_training/classifier.py')
add_p(doc, 'Algorithm: Random Forest (100 trees, max depth 6)')
add_p(doc, 'Purpose: Classify exercise form as "correct" or "foul"')
add_p(doc, 'Training Data Source: HeadAdmin uploads labeled videos')
add_p(doc, 'HeadAdmin uploads video -> Labels it "correct" or "foul"\n-> trainer.py extracts 28 features from the video\n-> Saved to exercise_patterns collection\n-> After >=2 correct AND >=2 foul samples -> Random Forest trains', mono=True)
add_p(doc, '28 Input Features:', bold=True)
add_p(doc, "FEATURE_NAMES = [\n    'primary_angle_min', 'primary_angle_max', 'primary_angle_mean',\n    'primary_angle_std', 'primary_angle_range', 'primary_angle_median',\n    'primary_angle_iqr',\n    'secondary_angle_mean', 'secondary_angle_std',\n    'body_line_mean', 'body_line_std',\n    'hip_sag_mean', 'hip_sag_std',\n    'bilateral_diff_mean', 'bilateral_diff_max',\n    'angular_velocity_mean', 'angular_velocity_max',\n    'angular_accel_mean',\n    'smoothness', 'shoulder_stability', 'cadence_regularity',\n    'bilateral_score',\n    'visibility_mean', 'visibility_min',\n    'rep_duration_mean', 'rep_duration_std',\n    'rep_duration_min', 'rep_duration_max',\n]", mono=True)
add_p(doc, 'Output: correct (1) or foul (0) + confidence probability')

add_h(doc, 'Model B: Rep Calibrator', 3)
add_p(doc, 'File: server/ai_training/classifier.py (line 206)')
add_p(doc, 'Algorithm: Linear Regression')
add_p(doc, 'Purpose: Correct AI rep counting bias')
add_p(doc, 'When HeadAdmin provides expected rep count, the system learns:')
add_p(doc, 'AI counted 8 reps  -> Admin says actually 10\nAI counted 16 reps -> Admin says actually 15\n-> Linear model: corrected = 0.95 x ai_reps + 1.2', mono=True)
add_p(doc, 'Needs: >=3 samples with expected_reps to train')

add_h(doc, 'Model C: Verdict Learner', 3)
add_p(doc, 'File: server/services/ai_verdict.py')
add_p(doc, 'Algorithm: Random Forest (50 trees, max depth 5)')
add_p(doc, 'Purpose: Learn from admin approve/flag decisions to auto-approve future submissions')
add_p(doc, 'Admin approves submission -> Save features + "approved" label\nAdmin flags submission    -> Save features + "flagged" label\n-> After 10+ labeled reviews -> Random Forest trains automatically\n-> Every 5 new reviews -> Model retrains', mono=True)
add_p(doc, '12 Input Features:', bold=True)
add_p(doc, '[confidence, verified_reps, form_score, num_flags,\n has_poor_visibility, has_few_frames, has_short_video,\n score, is_pushups, is_situps, is_pullups,\n score_vs_reps_diff]', mono=True)
add_p(doc, 'Auto-Approve: If model is >=80% confident, the submission is auto-approved without admin review.')

# === COMPLETE FLOW ===
add_h(doc, 'Complete Flow: What Happens When an Athlete Submits a Test', 2)
add_p(doc, '1. Athlete records video in browser (camera + MediaPipe real-time counting)')
add_p(doc, '2. Browser sends POST /api/tests/submit with video file + browser-counted score')
add_p(doc, '3. Flask API uploads video to Google Drive, receives file_id')
add_p(doc, '4. Server runs full MediaPipe analysis on video (OpenCV frame extraction)')
add_p(doc, '5. MediaPipe returns: {reps, form_score, flags, quality features}')
add_p(doc, '6. Server loads reference_patterns from MongoDB (if HeadAdmin has trained)')
add_p(doc, '7. ML models run: predict_form(28 features) + calibrate_reps(ai_count)')
add_p(doc, '8. ML returns: {correct/foul prediction, confidence probability}')
add_p(doc, '9. AI Verdict Learner runs: predict_verdict(12 features)')
add_p(doc, '10. If auto_decision=true and confidence>=80%: submission auto-approved')
add_p(doc, '11. Otherwise: submission set to "pending" for admin manual review')
add_p(doc, '12. Result saved to MongoDB (test_results + submissions collections)')
add_p(doc, '13. Athlete receives result: score, percentile, rating, AI verdict')
add_p(doc, '14. If auto_decision=false: admin reviews, decision feeds back to Verdict Learner')

add_img(doc, 'activity_diagram.png', 'Fig. 4: Complete Video Analysis Activity Flow')

# === SUMMARY TABLE ===
add_h(doc, 'Summary Table', 2)
add_table(doc,
    ['Model', 'Algorithm', 'Input', 'Output', 'Trains When'],
    [
        ['Rep Counter', 'Rule-based FSM', 'Joint angles', 'Rep count', 'N/A (rules)'],
        ['Form Classifier', 'Random Forest (100 trees)', '28 pose features', 'correct/foul + confidence', 'HeadAdmin uploads >=2 correct + >=2 foul'],
        ['Rep Calibrator', 'Linear Regression', 'AI rep count', 'Corrected count', '>=3 samples with expected_reps'],
        ['Verdict Learner', 'Random Forest (50 trees)', '12 analysis features', 'approve/flag + auto', 'Admin reviews >=10 submissions'],
        ['Reference Patterns', 'Statistical thresholds', 'Correct training videos', 'Angle/quality thresholds', 'Every HeadAdmin upload'],
    ]
)

add_img(doc, 'class_diagram.png', 'Fig. 5: Backend Module Architecture')

out = 'ML_Explanation_AI_Sports_Platform.docx'
doc.save(out)
print(f"Saved: {out}")

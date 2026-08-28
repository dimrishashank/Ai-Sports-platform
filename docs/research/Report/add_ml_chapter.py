"""Add detailed ML chapter and ML diagrams to End-Term Report."""
import os
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn

REPORT = 'EndTerm_Report_AI_Sports_Platform.docx'
IMG_DIR = os.path.dirname(os.path.abspath(__file__))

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

def add_p(doc, text, bold=False, size=12):
    p = doc.add_paragraph()
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.15
    r = p.add_run(text)
    r.font.name = 'Times New Roman'
    r.font.size = Pt(size)
    r.bold = bold
    return p

def add_img(doc, fname, caption):
    path = os.path.join(IMG_DIR, fname)
    if not os.path.exists(path):
        print(f"SKIP: {fname}")
        return
    doc.add_picture(path, width=Inches(5.5))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    c = doc.add_paragraph()
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = c.add_run(caption)
    r.font.name = 'Times New Roman'
    r.font.size = Pt(11)
    r.italic = True
    doc.add_paragraph()

def add_table(doc, headers, rows):
    t = doc.add_table(rows=1+len(rows), cols=len(headers))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        cell = t.rows[0].cells[i]
        cell.text = ''
        r = cell.paragraphs[0].add_run(h)
        r.bold = True
        r.font.name = 'Times New Roman'
        r.font.size = Pt(10)
        shade(cell, 'D9E2F3')
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            cell = t.rows[ri+1].cells[ci]
            cell.text = ''
            r = cell.paragraphs[0].add_run(str(val))
            r.font.name = 'Times New Roman'
            r.font.size = Pt(10)
    doc.add_paragraph()

doc = Document(REPORT)

# Add comprehensive ML chapter
add_h(doc, 'CHAPTER 10A: MACHINE LEARNING — DETAILED EXPLANATION', 1)

add_h(doc, '10A.1 Overview of ML Architecture', 2)
add_p(doc, 'The platform employs a three-tier machine learning architecture that works together to analyze athlete exercise videos, classify movement form quality, calibrate repetition counts, and predict submission verdicts. Each tier serves a distinct purpose and improves over time as more labeled data is provided by the Head Administrator.')

add_p(doc, 'The three ML tiers are:')
add_p(doc, '1. Form Classifier (Random Forest) — Distinguishes correct vs. foul exercise form using 28 biomechanical features extracted from pose estimation data.')
add_p(doc, '2. Rep Calibrator (Linear Regression) — Corrects systematic bias in AI repetition counting by learning the mapping between AI-detected reps and ground truth counts.')
add_p(doc, '3. AI Verdict Learner (Adaptive Random Forest) — Learns from administrator approve/flag decisions to automatically approve high-confidence submissions, reducing manual review workload.')

add_img(doc, 'ml_training_flow.png', 'Fig. 7: ML Model Training Pipeline — From HeadAdmin Video Upload to Trained Model')

add_h(doc, '10A.2 Feature Engineering Pipeline', 2)
add_p(doc, 'Feature engineering is the most critical component of the ML pipeline. From each exercise video, the system extracts 30 carefully engineered biomechanical features that capture different aspects of movement quality. These features are computed from the raw joint angle timeseries produced by MediaPipe pose estimation.')

add_img(doc, 'feature_engineering.png', 'Fig. 8: 30 Engineered Features — Organized by Category')

add_h(doc, 'Feature Categories in Detail:', 3)

add_table(doc,
    ['Category', 'Features', 'Count', 'Purpose'],
    [
        ['Primary Angle Stats', 'min, max, mean, std, range, median, IQR', '7', 'Core movement characteristics — how deep, how high, how consistent'],
        ['Secondary Angle', 'mean, std', '2', 'Supporting joint behavior (e.g., shoulder during pushup)'],
        ['Body Line', 'mean, std', '2', 'Body alignment quality (shoulder-hip-ankle straightness)'],
        ['Hip Sag', 'mean, std', '2', 'Detects hip dropping during pushups — common form error'],
        ['Bilateral Symmetry', 'mean_diff, max_diff', '2', 'Left-right imbalance detection'],
        ['Angular Velocity', 'mean, max, std', '3', 'Movement speed and explosiveness'],
        ['Angular Acceleration', 'mean, max', '2', 'Jerkiness detection — smooth vs erratic movement'],
        ['Quality Scores', 'smoothness, stability, cadence, bilateral', '4', 'Derived composite quality metrics'],
        ['Visibility', 'mean, min', '2', 'Pose detection confidence — data quality indicator'],
        ['Rep Duration', 'mean, std, min, max', '4', 'Timing consistency — even reps indicate good form'],
    ]
)

add_h(doc, '10A.3 Form Classifier — Random Forest', 2)
add_p(doc, 'The Form Classifier is a supervised machine learning model that learns to distinguish "correct" exercise form from "foul" (improper) form. It uses the scikit-learn RandomForestClassifier algorithm.')

add_p(doc, 'Algorithm: Random Forest Classifier', bold=True)
add_p(doc, 'Random Forest is an ensemble learning method that constructs multiple decision trees during training and outputs the class that is the mode of the classes predicted by individual trees. It is chosen for this application because:')
add_p(doc, '(a) It handles high-dimensional data well (28 features)')
add_p(doc, '(b) It is robust to overfitting with small datasets')
add_p(doc, '(c) It provides feature importance rankings')
add_p(doc, '(d) It handles class imbalance via balanced class weights')

add_p(doc, 'Hyperparameters:', bold=True)
add_table(doc,
    ['Parameter', 'Value', 'Rationale'],
    [
        ['n_estimators', '100', 'Sufficient trees for stable predictions without excessive computation'],
        ['max_depth', '6', 'Prevents overfitting on small training sets while allowing complex patterns'],
        ['min_samples_leaf', '1', 'Allows fine-grained splits since training data is limited'],
        ['class_weight', 'balanced', 'Automatically adjusts weights inversely proportional to class frequencies'],
        ['random_state', '42', 'Ensures reproducible results across training runs'],
    ]
)

add_p(doc, 'Training Process:', bold=True)
add_p(doc, '1. HeadAdmin uploads labeled video (marked as "correct" or "foul")')
add_p(doc, '2. trainer.py runs MediaPipe on every sampled frame (~15 FPS)')
add_p(doc, '3. 30 features are extracted and saved to exercise_patterns collection in MongoDB')
add_p(doc, '4. When minimum threshold is met (2 correct + 2 foul samples), training is triggered')
add_p(doc, '5. Features are standardized using StandardScaler (zero mean, unit variance)')
add_p(doc, '6. Up to 5-fold cross-validation is performed if enough samples exist (6+)')
add_p(doc, '7. Model is trained on full dataset and saved as .pkl file')
add_p(doc, '8. Feature importances are recorded for interpretability')

add_p(doc, 'Inference Process:', bold=True)
add_p(doc, 'When a new athlete video is uploaded, the same 28 features are extracted. The trained model predicts "correct" or "foul" with a probability score. This probability (form_probability) is blended with the threshold-based score: final_score = 0.4 * threshold_score + 0.6 * ml_score. This blending ensures the system remains functional even when the ML model has limited training data.')

add_h(doc, '10A.4 Rep Calibrator — Linear Regression', 2)
add_p(doc, 'The Rep Calibrator addresses a common issue in automated exercise counting: systematic counting bias. The AI may consistently over-count or under-count repetitions due to camera angle, exercise speed, or individual movement patterns.')

add_p(doc, 'Algorithm: Linear Regression', bold=True)
add_p(doc, 'A simple linear model learns the mapping: corrected_reps = a * ai_reps + b, where a (slope) and b (intercept) are learned from samples where the HeadAdmin provides the ground truth rep count alongside the AI-detected count.')

add_p(doc, 'Example: If the AI consistently counts 12 reps when the actual count is 10, the calibrator learns to apply a correction factor (e.g., corrected = 0.83 * ai_reps + 0.04).')

add_p(doc, 'Minimum training data: 3 samples with expected_reps provided. Exercise-specific models are trained when available, with a general fallback model.')

add_h(doc, '10A.5 AI Verdict Learner — Adaptive System', 2)
add_p(doc, 'The AI Verdict Learner is the most innovative ML component. It creates a feedback loop between administrator decisions and AI predictions, enabling the system to improve over time.')

add_p(doc, 'How It Works:', bold=True)
add_p(doc, '1. FEATURE EXTRACTION: When a video is analyzed, 12 features are extracted: confidence, verified_reps, form_score, number of flags, flag type indicators (poor_visibility, few_frames, short_video), athlete score, test type one-hot encoding (pushups/situps/pullups), and score-vs-reps difference.')
add_p(doc, '2. LABEL COLLECTION: When an admin approves or flags a submission, this decision becomes a training label (1 = approved, 0 = flagged).')
add_p(doc, '3. AUTOMATIC RETRAINING: After every 5 new labeled samples (minimum 10 total), the model automatically retrains using a Random Forest with 50 estimators and max_depth=5.')
add_p(doc, '4. AUTO-APPROVAL: For new submissions, if the model predicts "approved" with >= 80% confidence, the submission is automatically approved without admin intervention.')
add_p(doc, '5. CONTINUOUS IMPROVEMENT: Each admin decision feeds back into the training data, creating a virtuous cycle of increasing accuracy.')

add_p(doc, 'Auto-Approval Threshold: 80%', bold=True)
add_p(doc, 'This conservative threshold ensures that only submissions the AI is very confident about are auto-approved. Borderline cases are always escalated to human review. As the model sees more examples, it becomes more confident and auto-approves a larger fraction of clear-cut submissions.')

add_h(doc, '10A.6 Model Evaluation and Metrics', 2)
add_table(doc,
    ['Metric', 'Form Classifier', 'Rep Calibrator', 'Verdict Learner'],
    [
        ['Algorithm', 'Random Forest (100 trees)', 'Linear Regression', 'Random Forest (50 trees)'],
        ['Input Features', '28 biomechanical', '1 (AI rep count)', '12 analysis features'],
        ['Output', 'correct/foul + probability', 'corrected rep count', 'approve/flag + confidence'],
        ['Min Training Data', '2 correct + 2 foul', '3 samples with expected_reps', '10 labeled decisions'],
        ['Validation', 'Up to 5-fold CV', 'Mean absolute error', 'Cross-validation accuracy'],
        ['Auto-retrain', 'On each new upload', 'On each new upload', 'Every 5 new labels'],
        ['Persistence', '.pkl file in models/', '.pkl file in models/', '.pkl file in services/'],
    ]
)

add_h(doc, '10A.7 Scoring Formula', 2)
add_p(doc, 'The final form score for each submission is computed by blending threshold-based and ML-based assessments:')
add_p(doc, 'Step 1: Threshold-based scoring starts at 1.0 (perfect) and deducts penalties:', bold=True)
add_p(doc, '  - Unusual min angle: -0.10')
add_p(doc, '  - Incomplete range of motion: -0.15')
add_p(doc, '  - Insufficient ROM: -0.15')
add_p(doc, '  - Below trained standard: -0.10')
add_p(doc, '  - Jerky movement: -0.10')
add_p(doc, '  - Excessive body sway: -0.10')
add_p(doc, '  - Asymmetric movement: -0.05')

add_p(doc, 'Step 2: ML blending (when model available):', bold=True)
add_p(doc, '  final_score = 0.4 * threshold_score + 0.6 * ml_form_probability')

add_p(doc, 'Step 3: Verdict determination:', bold=True)
add_p(doc, '  - Critical flags (poor visibility, too few frames, unreadable) -> Always FLAG')
add_p(doc, '  - 3+ form flags OR score < 0.5 -> FLAG')
add_p(doc, '  - 1+ form flags AND score < 0.7 -> FLAG')
add_p(doc, '  - Confidence >= 0.7 and no critical issues -> PASS')

add_h(doc, '10A.8 Percentile Ranking System', 2)
add_p(doc, 'Athlete scores are ranked against SAI NTIDS benchmark data using age-group-specific maximum expected repetitions:')

add_table(doc,
    ['Age Group', 'Pushups Max', 'Sit-ups Max', 'Pull-ups Max'],
    [
        ['10-14', '30', '25', '5'],
        ['14-17', '40', '35', '10'],
        ['17-19', '50', '45', '15'],
        ['19-21', '55', '50', '18'],
        ['21+', '60', '55', '20'],
    ]
)

add_p(doc, 'Formula: percentile = min(99, (score / max_reps_for_age_group) x 100)')
add_p(doc, 'Rating scale: Excellent (>=90th) | Very Good (>=75th) | Good (>=60th) | Average (>=40th) | Below Average (<40th)')

doc.save(REPORT)
print(f"Done! ML chapter + diagrams added to {REPORT}")

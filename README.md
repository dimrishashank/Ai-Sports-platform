# AI-Powered Sports Performance & Analytics Platform

**Author:** Shashank Dimri  
**Project Type:** Solo Full-Stack Computer Vision & Athletic Intelligence System

[![React](https://img.shields.io/badge/React-18.3-blue.svg?logo=react)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.8-blue.svg?logo=typescript)](https://www.typescriptlang.org/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-3.4-38B2AC.svg?logo=tailwind-css)](https://tailwindcss.com/)
[![Flask](https://img.shields.io/badge/Flask-3.1-black.svg?logo=flask)](https://flask.palletsprojects.com/)
[![MongoDB](https://img.shields.io/badge/MongoDB-PyMongo-47A248.svg?logo=mongodb&logoColor=white)](https://www.mongodb.com/)
[![MediaPipe](https://img.shields.io/badge/MediaPipe-Pose_Estimation-orange.svg)](https://developers.google.com/mediapipe)

An end-to-end full-stack computer vision platform for automated athletic fitness assessment, live webcam and pre-recorded video rep counting, biomechanical form grading, age-group benchmarking, and admin/coach review.

---

## Architecture Overview

<p align="center">
  <img src="assets/graphics/architecture-diagram.svg" alt="Real-Time Computer Vision & Biomechanical Analytics Pipeline" width="100%"/>
</p>

## Key Capabilities

- **Browser-Side Live Pose Tracking (`@mediapipe/tasks-vision`):** Tracks 33 body landmarks at interactive camera frame rates, renders live skeleton overlays, computes aspect-ratio-corrected joint angles, and counts repetitions with a deterministic `UP -> DOWN -> UP` state machine (`src/hooks/useRepCounter.ts`, `src/lib/poseUtils.ts`).
- **Biomechanical Form Grading:** Evaluates visibility, bilateral left/right symmetry, and body-line alignment (e.g., pushup hip sag) in real time instead of relying on landmark visibility alone.
- **Server-Side Video Verification & ML Pipeline (`server/`):** Uses OpenCV + MediaPipe (`server/services/video_analysis.py`) to extract 28 kinematic, angular-velocity, symmetry, smoothness, and rep-timing features, scoring submissions via:
  - A leak-free `Pipeline(StandardScaler(), RandomForestClassifier)` form classifier trained with `StratifiedKFold` cross-validation (`server/ai_training/classifier.py`).
  - A `LinearRegression` rep-count bias calibrator calibrated from admin-verified rep counts.
  - An adaptive submission verdict learner (`server/services/ai_verdict.py`).
- **Role-Based Portals & Cloud Media Proxy:**
  - **Athlete Portal:** Live camera recorder (`VideoRecorder.tsx`), pre-recorded file uploader (`VideoUploader.tsx`), age-group percentile results (`ResultsPage.tsx`), history logs, leaderboard filters, and messaging.
  - **Admin / HeadAdmin Portal:** Video review player (`VideoReviewPlayer.tsx`), manual rep verification, broadcast center, athlete management, and HeadAdmin ML training & dataset export console (`AdminTrainingPage.tsx`).
  - **Storage & Database:** MongoDB (`pymongo`, supporting both local `mongodb://` URIs and TLS `mongodb+srv://` Atlas clusters) plus Google Drive OAuth2 video streaming proxy (`/api/videos/stream/<id>`).

---

## Monitored Exercises & Biomechanical Criteria

| Exercise | Tracked Joint Angles | FSM Thresholds | Form & Alignment Checks |
|---|---|---|---|
| **Pushups** | Bilateral shoulder–elbow–wrist + shoulder–hip–ankle body line | Down `< 120°`, Up `> 140°` | Rep ROM, elbow extension, hip sag, bilateral symmetry |
| **Sit-ups** | Bilateral shoulder–hip–knee | Down `< 90°`, Up `> 130°` | Torso flexion depth, extension return, cadence consistency |
| **Pull-ups** | Bilateral shoulder–elbow–wrist | Down `< 100°`, Up `> 145°` | Flexion peak, dead-hang lockout, shoulder stability |
| **Vertical Jump** | Bilateral hip–knee–ankle + manual jump height entry | Down `< 100°`, Up `> 160°` | Take-off/landing knee angle symmetry + video proof |

<div align="center">
  <img src="docs/assets/skeleton_correct_vs_foul.png" width="80%" alt="Biomechanical Skeleton Comparison: Correct Form vs Foul"/>
  <p><em>Biomechanical skeleton landmark extraction: Correct form vs. Foul execution.</em></p>
</div>

---

## Project Structure

```text
ai-sports-platform/
├── assets/
│   └── graphics/architecture-diagram.svg
├── docs/
│   └── assets/                  # Evaluation plots & skeletal comparison figures
├── public/                      # PWA manifest & static icons
├── server/
│   ├── ai_training/
│   │   ├── classifier.py        # Pipeline(StandardScaler + RandomForest) & rep calibrator
│   │   └── trainer.py           # MediaPipe 28-feature extractor & FSM rep counter
│   ├── routes/                  # Modular Flask Blueprints (auth, tests, submissions, training, etc.)
│   ├── services/
│   │   ├── ai_verdict.py        # Adaptive admin-verdict classifier
│   │   └── video_analysis.py    # Server-side video verification
│   ├── tests/
│   │   └── test_api_and_ml.py   # API, RBAC, offline resilience, pose & ML unit tests
│   ├── app.py                   # Flask app factory & error handlers
│   ├── config.py                # Environment configuration
│   ├── db.py                    # MongoDB singleton + TLS auto-detection
│   ├── seed.py                  # Safe initial users/test types/benchmarks seeder
│   ├── storage.py               # Google Drive OAuth2 upload/stream wrapper
│   └── requirements.txt
├── src/
│   ├── components/              # Admin, athlete, video, and UI primitives
│   ├── contexts/AuthContext.tsx # JWT-validated session state
│   ├── hooks/                   # usePoseDetection, useRepCounter
│   ├── lib/                     # Typed API client, pose geometry & error utilities
│   ├── pages/                   # Athlete & Admin application views
│   └── test/platform.test.tsx   # Vitest biomechanical, auth & component suite
├── eslint.config.js
├── package.json
├── tailwind.config.ts
├── tsconfig.json
└── vite.config.ts
```

---

## Quickstart & Setup

### Prerequisites
- **Node.js:** 18+ (or Bun)
- **Python:** 3.10+ (tested on 3.11)
- **MongoDB:** Local `mongodb://localhost:27017/ai_sports` or Atlas `mongodb+srv://...` URI (configured in `server/.env`)

### 1. Backend Setup

```bash
cd server
python -m venv venv
# Windows: venv\Scripts\activate  |  macOS/Linux: source venv/bin/activate
pip install -r requirements.txt

# Optional: seed default roles and benchmarks (requires active MongoDB)
python seed.py

# Start Flask API (http://localhost:5000)
python app.py
```

### 2. Frontend Setup

```bash
# In repository root
npm install
npm run dev
```

Frontend runs at `http://localhost:8080` and proxies `/api` requests to `http://localhost:5000` (configured in `vite.config.ts`).

---

## Verification & Automated Tests

All frontend and backend suites run cleanly offline:

```bash
# Frontend TypeScript check, ESLint (0 errors), Vitest suite, and production build
npx tsc --noEmit
npm run lint
npm run test
npm run build

# Backend Flask API, offline resilience, pose geometry, and ML pipeline tests
cd server
python -m unittest discover -s tests -v
```

### Recorded Dataset Visuals (`docs/assets/`)

<div align="center">
  <img src="docs/assets/cm_all.png" width="46%" alt="Exercise Form Confusion Matrix"/>
  <img src="docs/assets/metrics_graph.png" width="46%" alt="Form Classifier Metrics Plot"/>
</div>

*(Charts above reflect historical recordings from the 99-sample collected video archive across Pushups, Sit-ups, and Pull-ups.)*

---

## License

MIT License — developed by **Shashank Dimri**.

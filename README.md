# 🏋️‍♂️ AI-Powered Sports Performance & Analytics Platform

[![React](https://img.shields.io/badge/React-18.x-blue.svg?logo=react)](https://reactjs.org/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.x-blue.svg?logo=typescript)](https://www.typescriptlang.org/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-3.x-38B2AC.svg?logo=tailwind-css)](https://tailwindcss.com/)
[![Flask](https://img.shields.io/badge/Flask-2.x-black.svg?logo=flask)](https://flask.palletsprojects.com/)
[![MediaPipe](https://img.shields.io/badge/MediaPipe-Pose_Estimation-orange.svg)](https://developers.google.com/mediapipe)
[![MySQL](https://img.shields.io/badge/MySQL-8.0-4479A1.svg?logo=mysql&logoColor=white)](https://www.mysql.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

> An end-to-end full-stack computer vision platform designed for real-time biomechanical analysis, automated repetition counting, form verification, and talent scouting for physical fitness assessments.

---

## 📌 Table of Contents
- [Key Features](#-key-features)
- [System Architecture](#-system-architecture)
- [Biomechanical Analysis & Pose Tracking](#-biomechanical-analysis--pose-tracking)
- [Portal Overview](#-portal-overview)
- [Tech Stack](#-tech-stack)
- [Project Structure](#-project-structure)
- [Installation & Setup](#-installation--setup)
- [Evaluation & Research Results](#-evaluation--research-results)
- [License](#-license)

---

## 🚀 Key Features

- **Real-Time Computer Vision:** Uses Google MediaPipe Pose to track 33 3D skeletal landmarks at high frame rates with low client-side latency.
- **Biomechanical Angle Calculation:** Real-time joint angle trigonometry (elbows, knees, hips, torso) to assess movement range of motion (ROM).
- **Automated Rep Counting & State Machine:** Robust finite state machine (FSM) detecting inflection points, full extensions, and incomplete repetitions.
- **Form Verification & Foul Detection:** Real-time visual feedback distinguishing valid repetitions from fouls (e.g., incomplete arm extension, sagging hip, uneven posture).
- **Dual-Portal Ecosystem:**
  - **Athlete Portal:** Test recording, real-time feedback, performance history, personal benchmarks, and global leaderboard rankings.
  - **Admin / Coach Portal:** Submission review player, automated AI verdicts, talent heatmaps, regional filters, and athlete management.
- **Cloud Video Integration:** Efficient chunked video recording and cloud integration for asynchronous verification.

---

## 🏛️ System Architecture

<p align="center">
  <img src="assets/graphics/architecture-diagram.svg" alt="AI Sports Platform Real-Time Computer Vision and Biomechanical Pipeline" width="100%"/>
</p>

`mermaid
graph TD
    A[Athlete Camera / Video Stream] --> B[MediaPipe Pose Tracking]
    B --> C[Real-Time Joint Angle Engine]
    C --> D[Repetition Counter & Foul Classifier]
    D --> E[React + TypeScript UI]
    E -->|REST APIs| F[Flask Backend Service]
    F --> G[(MySQL Database)]
    F --> H[Cloud Video Storage]
    F --> I[AI Evaluation & Score Engine]
    I --> J[Admin / Coach Dashboard]
`

---
## 📐 Biomechanical Analysis & Pose Tracking

The platform evaluates kinematic data across multiple standardized fitness exercises:

| Exercise | Monitored Joint Angles | Form Checks & Foul Criteria |
|---|---|---|
| **Push-Ups** | Elbow angle, Hip alignment | Depth (< 90° elbow), straight spine (no hip drop), full lockout (> 160°) |
| **Pull-Ups** | Elbow flexion, Shoulder elevation | Chin clearing bar, zero kipping / swinging, complete arm extension at bottom |
| **Sit-Ups** | Hip flexion angle, Knee flexion | Full torso ascent (> 75°), controlled descent, steady foot placement |
| **Squats** | Knee angle, Hip depth | Thighs parallel to floor (< 90° knee), straight back, full hip extension |

### Biomechanical Angle & Skeleton Tracking
<div align="center">
  <img src="docs/assets/skeleton_correct_vs_foul.png" width="80%" alt="Biomechanical Form Comparison">
  <p><em>Real-time skeleton landmark comparison: Correct form vs. Foul execution.</em></p>
</div>

---

## 👥 Portal Overview

### 1. 🏅 Athlete Dashboard
- **Live Test Recorder:** Overlay with real-time joint angles, rep counter, form warnings, and countdown timer.
- **Performance Analytics:** Historical test charts tracking repetition velocity, consistency scores, and stamina trends over time.
- **Leaderboards & Badges:** Gamified rank comparisons across categories and age brackets.

### 2. 🛡️ Admin & Coach Portal
- **Interactive Video Review Player:** Frame-by-frame scrubbing with AI-generated foul timestamps.
- **Talent Discovery Heatmap:** Geospatial and regional talent scouting visualization.
- **Submission Table:** Automated AI verdict review, score validation, and athlete profile auditing.

---

## 🛠️ Tech Stack

### Frontend:
- **Framework:** React 18 with TypeScript & Vite
- **Styling:** Tailwind CSS, Radix UI primitives, Lucide Icons
- **Computer Vision:** MediaPipe Pose (@mediapipe/pose)
- **Charts & Visualizations:** Recharts, Canvas 2D Skeleton Rendering

### Backend:
- **API Framework:** Python Flask (RESTful Architecture)
- **Database:** MySQL (Relational Schema for Athletes, Submissions, Scores)
- **Data Science & ML:** NumPy, Pandas, Scikit-learn, OpenCV
- **Authentication:** Role-based authentication (Athlete / Admin)

---

## 📂 Project Structure

`ash
ai-sports-platform/
├── docs/                     # Project assets and research documentation
│   ├── assets/               # Architecture diagrams and evaluation plots
│   └── research/             # Conference papers and LaTeX research reports
├── public/                   # Static web assets and icons
├── server/                   # Flask REST API Backend
│   ├── ai_training/          # ML classifiers and model evaluation logic
│   ├── routes/               # Modular API routes (athletes, submissions, auth)
│   ├── services/             # Video processing, AI verdict & storage services
│   ├── app.py                # Flask application entrypoint
│   └── db.py                 # MySQL database connection and helpers
├── src/                      # React + TypeScript Frontend
│   ├── components/           # UI components, layout, and video overlays
│   │   ├── admin/            # Admin review player, heatmap, submission table
│   │   ├── athlete/          # Performance charts and benchmark trackers
│   │   └── video/            # Real-time recorder and countdown timer
│   ├── hooks/                # Custom hooks (usePoseDetection, useRepCounter)
│   ├── pages/                # Application routes and views
│   └── App.tsx               # Root component and router
├── package.json              # Frontend dependencies
└── README.md                 # Project documentation
`

---

## ⚡ Installation & Setup

### Prerequisites
- **Node.js:** 18+ or Bun
- **Python:** 3.10+
- **MySQL Server:** Running locally or via cloud instance

### 1. Clone Repository
`ash
git clone https://github.com/dimrishashank/Ai-Sports-platform.git
cd Ai-Sports-platform
`

### 2. Backend Setup
`ash
cd server
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Start the Flask API Server
python app.py
`
*Backend runs at http://localhost:5000*

### 3. Frontend Setup
`ash
# In project root
npm install
npm run dev
`
*Frontend runs at http://localhost:5173*

---

## 📊 Evaluation & Research Results

The automated form detection and repetition counting algorithms have been benchmarked across recorded test sets:

<div align="center">
  <img src="docs/assets/cm_all.png" width="48%" alt="Confusion Matrix">
  <img src="docs/assets/metrics_graph.png" width="48%" alt="Evaluation Metrics">
  <p><em>Model Performance: Confusion matrix across exercises and multi-metric precision/recall scores.</em></p>
</div>

- **Repetition Accuracy:** > 96% accuracy compared against manual referee counts.
- **Foul Classification Precision:** 89.4% precision in identifying sub-90° elbow angles and hip dips.
- **Client-Side Inference Latency:** ~28ms per frame on standard web cameras.

---

## 📜 License
This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

---

<div align="center">
  <b>Developed by <a href="https://github.com/dimrishashank">Shashank Dimri</a></b>
</div>
# 🩺 DiaPredict Pro — Clinical Health Intelligence Platform

[![CI](https://github.com/pratik2716/diabetes-prediction/actions/workflows/ci.yml/badge.svg)](https://github.com/pratik2716/diabetes-prediction/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

A production-grade Machine Learning clinical decision support platform designed to evaluate type-2 diabetes risk based on patient metabolic and physiological biomarkers, deliver actionable lifestyle/dietary guidance, and preserve longitudinal patient evaluation history.

---

## 📌 1. Platform Architecture & Capabilities

1. **Dedicated Landing / Welcome Page (`/`)**:
   - Clean, modern layout introducing the platform mission, clinical capabilities, and interactive diabetes prevention pillars.
   - High-impact call-to-action buttons redirecting directly to the dedicated assessment tool (`/assess`).

2. **Dedicated Patient Health Risk Calculator (`/assess`)**:
   - **Patient Name Input**: Saves and organizes records name-wise.
   - **Smart Biological Sex Logic**:
     - *Female*: Allows input of gestational parity (Pregnancies: 0–20).
     - *Male*: Automatically locks pregnancies to `0` with visual feedback and server-side mathematical enforcement.
   - **Automated Best-Model Inference**: Evaluates profiles using the production **Random Forest Ensemble** with median imputation and standard scaling. No confusing model pickers for patients.
   - **Interactive Scanning Animation**: Pulsing cardiogram and dynamic biomarker analysis ticker before results are displayed.

3. **Separated Database Architecture & Auto-Migration**:
   - `user_predictions`: Permanent private archive for logged-in accounts.
   - `guest_predictions`: Anonymous session records for visitors.
   - **Automated Migration**: When an anonymous visitor registers or signs in after taking an assessment, their guest evaluations are automatically transferred to their permanent user account.

4. **Administrator Command Center (`/admin`)**:
   - Access through the **unified sign-in page (`/login`)**:
     - **Default Username**: `pratik@2716`
     - **Default Password**: `12345`
   - **Topic-Wise Data Auditing**:
     - **Topic 1**: System Telemetry & Cohort Health Metrics (Total users, evaluations, high-risk ratios, glucose/BMI means).
     - **Topic 2**: Registered User Accounts Database (Full name, username, email, sex, role, total assessments completed).
     - **Topic 3**: Logged-In Users' Evaluations (`user_predictions` table).
     - **Topic 4**: Anonymous Guest Visitors' Evaluations (`guest_predictions` table).
     - **Topic 5**: Machine Learning Model Performance Benchmarks (Accuracy, Precision, Recall, F1, ROC-AUC).
     - **Topic 6**: Admin Account & Credential Management (Change admin username and password directly from the portal).

5. **Personalized Metabolic & Diabetes Lowering Instructions**:
   - 🥗 **Dietary Guidelines**: Low-GI substitutions, soluble fiber targets (30–35g/day), list of foods to prioritize vs. avoid.
   - 🏃 **Physical Movement**: 10-minute post-meal walk (triggers GLUT4 muscle glucose clearance), 150-min weekly cardio targets.
   - 🩺 **Clinical Diagnostic Lab Tests**: Panel to discuss with a physician (Fasting Plasma Glucose, HbA1c, Fasting Lipid Profile, HOMA-IR).

6. **Multi-Device Screen Optimization**:
   - Screen ratios calibrated for laptops (1366x768, 1440x900, 1920x1080) and mobile devices (smartphones, tablets).
   - Fluid typography, modern flexbox toolbars (no awkward button stacking), and mobile drawer navigation.

---

## 🚀 2. Quickstart & How to Run

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run Comprehensive Test Suite
```bash
python test_app.py
```
*(Runs 5 unit and integration tests covering welcome redirection, assessment calculator, male auto-zero pregnancies, unified admin login, and credential updating in <0.6s).*

### 3. Start the Web Platform
```bash
python app.py
```
Open **`http://127.0.0.1:5000`** in your browser.

---

## 🔑 3. Administrator Access

- Navigate to `/login` or click **Sign In**.
- Enter:
  - **Username**: `pratik@2716`
  - **Password**: `12345`
- The system automatically detects administrator privilege and opens the **Admin Command Center** (`/admin`).
- Scroll to **Topic 6** to update the admin username and password at any time.

---

## 📁 Project Structure

```text
diabetes-prediction/
├── .github/                  # CI workflow, issue & PR templates
├── app.py                    # Flask web platform & inference routes
├── database.py               # SQLite schema, auth & guest migration layer
├── recommendations.py        # Personalized metabolic & lifestyle guidance
├── train_model.py            # Model training script
├── train_and_evaluate.py     # Evaluation & benchmark metrics generator
├── test_app.py               # Comprehensive unit & integration test suite
├── requirements.txt          # Python dependencies
├── Procfile                  # Deployment process declaration
├── diagrams/                 # System architecture, DFD & UML diagrams
├── docs/                     # Project synopsis & formatted report documents
├── static/                   # Stylesheets & frontend scripts
└── templates/                # Jinja2 HTML templates
```

## 📄 License
Released under the [MIT License](LICENSE).

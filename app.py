"""
DiaPredict Pro - Clinical Health Intelligence Platform
Module: Flask Web Backend (app.py)

Key Features:
1. Dedicated Welcome Landing Page (/) & Dedicated Risk Assessment Page (/assess).
2. Automated Best-Model Inference (Random Forest Ensemble - zero user algorithm picking).
3. Patient Name Collection for personalized, name-wise archiving.
4. Separate Storage for Logged-In Users (user_predictions) vs Guests (guest_predictions).
5. Automated Migration of Guest Predictions to User Profile upon Login or Registration.
6. Unified Login for Users & Administrator (pratik@2716 / 12345).
7. Topic-Wise Admin Portal (/admin) with live auditing and credential update capability.
"""

import os
import sys
import io
import json
import secrets
from datetime import timedelta

# Ensure UTF-8 output on Windows consoles
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import joblib
import numpy as np
import pandas as pd
from functools import wraps
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
    send_file,
    Response
)
from werkzeug.security import generate_password_hash, check_password_hash

import database
import train_model
from recommendations import generate_health_recommendations

app = Flask(__name__)
app.secret_key = "diapredict-clinical-ultra-secure-2026"
app.config["SESSION_PERMANENT"] = True
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=30)
app.config["SESSION_COOKIE_NAME"] = "diapredict_session"
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = False
app.config["SESSION_COOKIE_PATH"] = "/"
app.config["SESSION_REFRESH_EACH_REQUEST"] = True

# Global references for ML pipeline artifacts
model = None
all_models = {}
scaler = None
imputer = None
metrics = {}
last_batch_df = None

ZERO_INVALID_COLS = ['Glucose', 'BloodPressure', 'SkinThickness', 'Insulin', 'BMI']
FEATURE_NAMES = [
    'Pregnancies',
    'Glucose',
    'BloodPressure',
    'SkinThickness',
    'Insulin',
    'BMI',
    'DiabetesPedigreeFunction',
    'Age'
]

def load_artifacts():
    """Ensures model artifacts exist and loads them into memory."""
    global model, all_models, scaler, imputer, metrics

    if not (
        os.path.exists("diabetes_model.pkl") and
        os.path.exists("all_models.pkl") and
        os.path.exists("scaler.pkl") and
        os.path.exists("imputer.pkl") and
        os.path.exists("metrics.json")
    ):
        print("[Startup] Artifacts missing. Running train_model.py...")
        train_model.train_and_save()

    model = joblib.load("diabetes_model.pkl")
    all_models = joblib.load("all_models.pkl")
    scaler = joblib.load("scaler.pkl")
    imputer = joblib.load("imputer.pkl")

    with open("metrics.json", "r", encoding="utf-8") as f:
        metrics = json.load(f)

    database.init_db()
    print("[Startup] Clinical ML engine and database online.")

load_artifacts()

@app.before_request
def ensure_session_state():
    """Ensure every visitor has a guest token and maintain persistent session across page reloads."""
    # Skip static assets to eliminate parallel thread session collisions
    if request.path.startswith("/static"):
        return

    session.permanent = True
    if "guest_token" not in session:
        session["guest_token"] = secrets.token_hex(16)

    # 1. Maintain active session if user_id is already in session
    if "user_id" in session:
        user = database.get_user_by_id(session["user_id"])
        if user:
            session["is_admin"] = bool(user.get("is_admin"))
            session["username"] = user["username"]
            session["full_name"] = user["full_name"]
            session["gender"] = user.get("gender", "Female")
            return
        else:
            session.pop("user_id", None)
            session.pop("is_admin", None)
            session.pop("username", None)
            session.pop("full_name", None)

    # 2. Resilient Auto-Restoration: If user_id missing on page reload, check persistent auth token
    auth_token = request.cookies.get("diapredict_auth_token")
    if auth_token:
        user = database.get_user_by_auth_token(auth_token)
        if user:
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["full_name"] = user["full_name"]
            session["gender"] = user.get("gender", "Female")
            session["is_admin"] = bool(user.get("is_admin", 0))
            session.permanent = True

@app.context_processor
def inject_user():
    """Inject current logged-in user information across all Jinja templates."""
    user = None
    is_admin = False
    if "user_id" in session:
        user = database.get_user_by_id(session["user_id"])
        if user and user.get("is_admin"):
            is_admin = True
    elif request.cookies.get("diapredict_auth_token"):
        user = database.get_user_by_auth_token(request.cookies.get("diapredict_auth_token"))
        if user and user.get("is_admin"):
            is_admin = True
    return dict(current_user=user, is_admin_user=is_admin or bool(session.get("is_admin")))

def admin_required(f):
    """Decorator to protect admin-only routes."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # 1. Direct active session check
        if session.get("is_admin"):
            return f(*args, **kwargs)

        # 2. Check user_id in database
        user_id = session.get("user_id")
        if user_id:
            user = database.get_user_by_id(user_id)
            if user and user.get("is_admin"):
                session["is_admin"] = True
                session["username"] = user["username"]
                session["full_name"] = user["full_name"]
                session.permanent = True
                return f(*args, **kwargs)

        # 3. Check persistent device auth cookie
        auth_token = request.cookies.get("diapredict_auth_token")
        if auth_token:
            user = database.get_user_by_auth_token(auth_token)
            if user and user.get("is_admin"):
                session["user_id"] = user["id"]
                session["username"] = user["username"]
                session["full_name"] = user["full_name"]
                session["gender"] = user.get("gender", "Female")
                session["is_admin"] = True
                session.permanent = True
                return f(*args, **kwargs)

        flash("Admin authorization required. Please sign in with your administrator account.", "danger")
        return redirect(url_for("login"))
    return decorated_function

# --- Landing & Navigation Routes ---

@app.route("/")
def home():
    """Welcome Landing Page highlighting features, prevention guide, and stats."""
    return render_template("index.html")

@app.route("/assess")
def assess():
    """Dedicated Patient Health Risk Calculator Page."""
    # Ensure regular user gets their own name auto-fetched, but administrator NEVER gets prefilled
    # Biological sex must NOT have a default selected
    is_admin = False
    default_name = ""
    default_gender = ""

    if "user_id" in session:
        user = database.get_user_by_id(session["user_id"])
        if user:
            is_admin = bool(user.get("is_admin"))
            if not is_admin:
                default_name = user.get("full_name", "")
                default_gender = ""
        elif session.get("is_admin"):
            is_admin = True

    return render_template("assess.html", default_name=default_name, default_gender=default_gender)

# --- Authentication Routes with Unified Admin Login ---

@app.route("/login", methods=["GET", "POST"])
def login():
    """Unified user & administrator sign in endpoint."""
    if "user_id" in session:
        if session.get("is_admin"):
            return redirect(url_for("admin_dashboard"))
        return redirect(url_for("history"))

    if request.method == "POST":
        login_id = request.form.get("login_id", "").strip().lower()
        password = request.form.get("password", "")

        user = database.get_user_by_username(login_id)
        if not user:
            user = database.get_user_by_email(login_id)

        if user and check_password_hash(user["password_hash"], password):
            session.permanent = True
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["full_name"] = user["full_name"]
            session["gender"] = user.get("gender", "Female")
            session["is_admin"] = bool(user.get("is_admin", 0))

            # Generate long-lived persistent auth token stored in database
            auth_token = secrets.token_hex(32)
            database.set_user_auth_token(user["id"], auth_token)

            target_url = url_for("admin_dashboard") if session["is_admin"] else url_for("history")
            resp = redirect(target_url)
            resp.set_cookie(
                "diapredict_auth_token",
                auth_token,
                max_age=30 * 86400,
                httponly=True,
                samesite="Lax",
                path="/"
            )

            # If Administrator
            if session["is_admin"]:
                flash(f"Welcome to the Administrator Command Center, {user['full_name']}!", "success")
                return resp

            # If Standard User: Migrate guest records performed prior to login
            migrated_count = database.migrate_guest_data_to_user(session.get("guest_token"), user["id"])
            if migrated_count > 0:
                flash(f"Welcome back, {user['full_name']}! {migrated_count} recent evaluation(s) were saved to your account.", "success")
            else:
                flash(f"Welcome back, {user['full_name']}!", "success")

            return resp
        else:
            flash("Invalid username/email or password.", "danger")

    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    """Standard user registration endpoint."""
    if "user_id" in session:
        return redirect(url_for("home"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        username = request.form.get("username", "").strip().lower()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        gender = request.form.get("gender", "").strip()
        if not gender or gender not in ["Female", "Male"]:
            flash("Please select biological sex (Female or Male).", "warning")
            return render_template("register.html")

        if not full_name or not username or not email or not password:
            flash("All fields are required for registration.", "danger")
            return render_template("register.html")

        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template("register.html")

        if len(password) < 5:
            flash("Password must be at least 5 characters long.", "warning")
            return render_template("register.html")

        if database.get_user_by_username(username):
            flash("Username already taken. Please select another.", "warning")
            return render_template("register.html")

        if database.get_user_by_email(email):
            flash("An account with this email address already exists.", "warning")
            return render_template("register.html")

        password_hash = generate_password_hash(password)
        user_id = database.create_user(username, email, password_hash, full_name, gender)

        if user_id:
            auth_token = secrets.token_hex(32)
            database.set_user_auth_token(user_id, auth_token)

            session.permanent = True
            session["user_id"] = user_id
            session["username"] = username
            session["full_name"] = full_name
            session["gender"] = gender
            session["is_admin"] = False

            migrated_count = database.migrate_guest_data_to_user(session.get("guest_token"), user_id)
            if migrated_count > 0:
                flash(f"Welcome, {full_name}! Account created and {migrated_count} recent evaluation(s) saved to your private record.", "success")
            else:
                flash(f"Welcome, {full_name}! Your account has been created successfully.", "success")

            resp = redirect(url_for("history"))
            resp.set_cookie(
                "diapredict_auth_token",
                auth_token,
                max_age=30 * 86400,
                httponly=True,
                samesite="Lax",
                path="/"
            )
            return resp
        else:
            flash("Registration failed due to a database error. Please try again.", "danger")

    return render_template("register.html")

@app.route("/logout")
def logout():
    """Logs out active session, wipes device auth token, and resets session."""
    user_id = session.get("user_id")
    if user_id:
        database.clear_user_auth_token(user_id)

    session.clear()
    session["guest_token"] = secrets.token_hex(16)
    flash("You have been signed out.", "info")
    resp = redirect(url_for("home"))
    resp.delete_cookie("diapredict_auth_token", path="/")
    return resp

# --- Core Prediction Engine & Clinical Validation ---

def validate_diabetes_input(data: dict) -> dict:
    """
    Validates form input against clinical schema (matching Pima dataset limits and clinical sanity checks).
    Returns dict of errors: {field_name: error_message}. Empty dict indicates full validity.
    """
    errors = {}

    # Biological Sex validation (mandatory, no default selected)
    gender = data.get("gender", "").strip()
    if not gender or gender not in ["Female", "Male"]:
        errors["gender"] = "Please select biological sex (Female or Male)."

    integer_ranges = {
        "pregnancies": (0, 17, "Pregnancies must be a whole number between 0 and 17."),
        "glucose": (1, 300, "Plasma glucose must be between 1 and 300 mg/dL."),
        "blood_pressure": (1, 122, "Diastolic blood pressure must be between 1 and 122 mmHg."),
        "insulin": (1, 846, "2-Hr serum insulin must be between 1 and 846 μU/mL (or 0 if unmeasured)."),
        "skin_thickness": (1, 99, "Triceps skinfold must be between 1 and 99 mm (or 0 if unmeasured)."),
        "age": (21, 81, "Patient age must be between 21 and 81 years (Pima study calibration cohort).")
    }

    # Integer field checks
    for field, (minimum, maximum, err_msg) in integer_ranges.items():
        val = data.get(field, "")
        if val is None or str(val).strip() == "":
            if field in ["insulin", "skin_thickness"]:
                continue
            if field == "pregnancies" and gender == "Male":
                continue
            errors[field] = "This field is required."
            continue
        try:
            num = float(val)
            if not num.is_integer() and field in ["pregnancies", "age"]:
                errors[field] = "Enter a valid whole number."
                continue
            # 0 is permitted for unmeasured/auto-imputed clinical fields
            if field in ["insulin", "skin_thickness"] and num == 0:
                continue
            if field == "pregnancies" and gender == "Male":
                continue
            if not (minimum <= num <= maximum):
                errors[field] = err_msg
        except (ValueError, TypeError):
            errors[field] = "Enter a valid numeric value."

    # BMI Validation (10.0–67.1 kg/m²)
    bmi_val = data.get("bmi", "")
    if bmi_val is None or str(bmi_val).strip() == "":
        errors["bmi"] = "Body Mass Index (BMI) is required."
    else:
        try:
            bmi = float(bmi_val)
            if not (10.0 <= bmi <= 67.1):
                errors["bmi"] = "BMI must be between 10.0 and 67.1 kg/m²."
        except (ValueError, TypeError):
            errors["bmi"] = "Enter a valid numeric BMI (10.0–67.1 kg/m²)."

    # DPF Validation (0.08–2.42)
    ped_val = data.get("pedigree", "")
    if ped_val is None or str(ped_val).strip() == "":
        errors["pedigree"] = "Diabetes Pedigree Function (DPF) score is required."
    else:
        try:
            dpf = float(ped_val)
            if not (0.08 <= dpf <= 2.42):
                errors["pedigree"] = "DPF score must be between 0.08 and 2.42."
        except (ValueError, TypeError):
            errors["pedigree"] = "Enter a valid DPF decimal score (0.08–2.42)."

    return errors

@app.route("/predict", methods=["POST"])
def predict():
    """Evaluates patient biomarkers with Random Forest and routes to result page."""
    try:
        # Run clinical boundary validation
        validation_errors = validate_diabetes_input(request.form)
        if validation_errors:
            first_err = next(iter(validation_errors.values()))
            flash(f"Input Validation Error: {first_err}", "warning")
            return redirect(url_for("assess"))

        patient_name = request.form.get("patient_name", "").strip()
        if not patient_name:
            patient_name = "Anonymous Patient"

        gender = request.form.get("gender", "").strip()
        if not gender or gender not in ["Female", "Male"]:
            flash("Input Validation Error: Please select biological sex (Female or Male).", "warning")
            return redirect(url_for("assess"))
        
        # Enforce 0 pregnancies for male patients
        if gender == "Male":
            pregnancies = 0
        else:
            pregnancies = int(request.form.get("pregnancies", 0))

        glucose = float(request.form.get("glucose", 0.0))
        blood_pressure = float(request.form.get("blood_pressure", 0.0))
        skin_thickness = float(request.form.get("skin_thickness", 0.0))
        insulin = float(request.form.get("insulin", 0.0))
        bmi = float(request.form.get("bmi", 0.0))
        pedigree = float(request.form.get("pedigree", 0.0))
        age = int(request.form.get("age", 0))

        active_model = model

        raw_values = [pregnancies, glucose, blood_pressure, skin_thickness, insulin, bmi, pedigree, age]
        input_df = pd.DataFrame([raw_values], columns=FEATURE_NAMES)

        for col in ZERO_INVALID_COLS:
            if input_df[col].iloc[0] == 0:
                input_df[col] = np.nan

        imputed_data = imputer.transform(input_df)
        scaled_data = scaler.transform(imputed_data)

        prediction = int(active_model.predict(scaled_data)[0])

        if hasattr(active_model, "predict_proba"):
            probability = float(active_model.predict_proba(scaled_data)[0][1]) * 100
        else:
            probability = 100.0 if prediction == 1 else 0.0

        risk_label = "Higher predicted risk" if prediction == 1 else "Lower predicted risk"

        # Separate database insertion based on auth state
        if "user_id" in session:
            record_id = database.insert_user_prediction(
                user_id=session["user_id"],
                patient_name=patient_name,
                gender=gender,
                pregnancies=pregnancies,
                glucose=glucose,
                blood_pressure=blood_pressure,
                skin_thickness=skin_thickness,
                insulin=insulin,
                bmi=bmi,
                pedigree=pedigree,
                age=age,
                model_used="Random Forest (Optimized)",
                prediction=prediction,
                risk_label=risk_label,
                probability=probability
            )
            is_guest = False
        else:
            record_id = database.insert_guest_prediction(
                session_token=session["guest_token"],
                patient_name=patient_name,
                gender=gender,
                pregnancies=pregnancies,
                glucose=glucose,
                blood_pressure=blood_pressure,
                skin_thickness=skin_thickness,
                insulin=insulin,
                bmi=bmi,
                pedigree=pedigree,
                age=age,
                model_used="Random Forest (Optimized)",
                prediction=prediction,
                risk_label=risk_label,
                probability=probability
            )
            is_guest = True

        record_data = {
            "id": record_id,
            "patient_name": patient_name,
            "gender": gender,
            "date_time": "Just now",
            "pregnancies": pregnancies,
            "glucose": glucose,
            "blood_pressure": blood_pressure,
            "skin_thickness": skin_thickness,
            "insulin": insulin,
            "bmi": bmi,
            "pedigree": pedigree,
            "age": age
        }

        recommendations = generate_health_recommendations(
            glucose=glucose,
            bmi=bmi,
            blood_pressure=blood_pressure,
            insulin=insulin,
            age=age,
            prediction=prediction,
            probability=probability,
            gender=gender,
            pedigree=pedigree
        )

        return render_template(
            "result.html",
            prediction=prediction,
            risk_label=risk_label,
            probability=round(probability, 1),
            record=record_data,
            record_id=record_id,
            recommendations=recommendations,
            is_guest=is_guest
        )

    except Exception as e:
        flash(f"Error during risk calculation: {str(e)}", "danger")
        return redirect(url_for("assess"))

# --- History & Record Audit ---

@app.route("/history")
def history():
    """Displays name-wise and date-wise prediction history with interactive risk distribution charts."""
    search_query = request.args.get("search", "").strip()
    
    if "user_id" in session:
        history_records = database.get_user_history(
            user_id=session["user_id"],
            search=search_query if search_query else None
        )
        is_guest = False
    else:
        history_records = database.get_guest_history(
            session_token=session["guest_token"],
            search=search_query if search_query else None
        )
        is_guest = True

    # Compute personal telemetry for visual charts and KPI metric summary
    total_evals = len(history_records)
    high_risk_count = sum(1 for r in history_records if r.get("prediction") == 1)
    low_risk_count = sum(1 for r in history_records if r.get("prediction") == 0)
    high_risk_pct = round((high_risk_count / total_evals * 100), 1) if total_evals > 0 else 0.0
    low_risk_pct = round((low_risk_count / total_evals * 100), 1) if total_evals > 0 else 0.0
    avg_glucose = round(sum(r.get("glucose", 0) for r in history_records) / total_evals, 1) if total_evals > 0 else 0.0
    avg_bmi = round(sum(r.get("bmi", 0) for r in history_records) / total_evals, 1) if total_evals > 0 else 0.0

    # Chronological timeline arrays for trends (oldest to newest)
    sorted_chrono = sorted(history_records, key=lambda r: r.get("id", 0))
    timeline_labels = [r.get("date_time", "")[:16] for r in sorted_chrono]
    timeline_glucose = [r.get("glucose", 0) for r in sorted_chrono]
    timeline_bmi = [r.get("bmi", 0) for r in sorted_chrono]
    timeline_risk = [r.get("prediction", 0) for r in sorted_chrono]
    timeline_probs = [r.get("probability", 0) for r in sorted_chrono]

    user_analytics = {
        "total": total_evals,
        "high_risk": high_risk_count,
        "low_risk": low_risk_count,
        "high_risk_pct": high_risk_pct,
        "low_risk_pct": low_risk_pct,
        "avg_glucose": avg_glucose,
        "avg_bmi": avg_bmi,
        "timeline_labels": timeline_labels,
        "timeline_glucose": timeline_glucose,
        "timeline_bmi": timeline_bmi,
        "timeline_risk": timeline_risk,
        "timeline_probs": timeline_probs
    }

    return render_template(
        "history.html",
        history=history_records,
        search_query=search_query,
        is_guest=is_guest,
        analytics=user_analytics
    )

@app.route("/history/delete/<int:record_id>", methods=["POST"])
def delete_history_item(record_id):
    """Deletes a record from the appropriate table."""
    if "user_id" in session:
        success = database.delete_user_prediction(record_id, session["user_id"])
    else:
        success = database.delete_guest_prediction(record_id, session["guest_token"])

    if success:
        flash(f"Record #{record_id} successfully removed.", "success")
    else:
        flash(f"Could not remove record #{record_id}.", "warning")
    return redirect(url_for("history"))

@app.route("/history/clear", methods=["POST"])
def clear_history():
    """Clears history from the appropriate table."""
    if "user_id" in session:
        count = database.clear_user_history(session["user_id"])
    else:
        count = database.clear_guest_history(session["guest_token"])

    flash(f"Cleared {count} record(s).", "info")
    return redirect(url_for("history"))

@app.route("/dashboard")
def dashboard():
    """Displays model telemetry and clinical benchmark data."""
    user_id = session.get("user_id")
    telemetry = database.get_admin_telemetry()
    return render_template("dashboard.html", metrics=metrics, db_stats=telemetry)

# --- Administrator Command Center (Topic-Wise Dashboard) ---

@app.route("/admin")
@app.route("/admin/<topic>")
@admin_required
def admin_dashboard(topic=None):
    """Admin Portal showing each topic as a dedicated single page with side dashboard navigation."""
    if not topic:
        topic = request.args.get("topic", "dashboard")
        
    valid_topics = ["dashboard", "explorer", "users", "user_evals", "guest_evals", "benchmarks", "settings", "exports"]
    if topic not in valid_topics:
        topic = "dashboard"
        
    telemetry = database.get_admin_telemetry()
    registered_users = database.get_all_users()
    user_evals = database.get_all_user_predictions(limit=1000)
    guest_evals = database.get_all_guest_predictions(limit=1000)
    all_evals = database.get_all_predictions_combined(limit=2000)
    analytics = database.get_advanced_analytics()
    
    return render_template(
        "admin.html",
        active_topic=topic,
        telemetry=telemetry,
        users=registered_users,
        user_evals=user_evals,
        guest_evals=guest_evals,
        all_evals=all_evals,
        metrics=metrics,
        analytics=analytics,
        all_records_json=json.dumps(analytics["records"])
    )

@app.route("/admin/export/<dataset>")
@admin_required
def admin_export_data(dataset):
    """Allows administrator to download any dataset as a standard CSV file."""
    import csv
    import time
    
    output = io.StringIO()
    writer = csv.writer(output)
    timestamp = int(time.time())
    
    if dataset == "all":
        records = database.get_all_predictions_combined(limit=5000)
        filename = f"all_patient_evaluations_{timestamp}.csv"
        if records:
            headers = list(records[0].keys())
            writer.writerow(headers)
            for r in records:
                writer.writerow([r[h] for h in headers])
        else:
            writer.writerow(["No records found"])
    elif dataset == "users":
        users = database.get_all_users()
        filename = f"registered_users_{timestamp}.csv"
        if users:
            headers = ["id", "full_name", "username", "email", "gender", "is_admin", "assessment_count", "created_at"]
            writer.writerow(headers)
            for u in users:
                writer.writerow([u.get(h, "") for h in headers])
    elif dataset == "user_predictions":
        records = database.get_all_user_predictions(limit=5000)
        filename = f"user_predictions_{timestamp}.csv"
        if records:
            headers = list(records[0].keys())
            writer.writerow(headers)
            for r in records:
                writer.writerow([r[h] for h in headers])
    elif dataset == "guest_predictions":
        records = database.get_all_guest_predictions(limit=5000)
        filename = f"guest_predictions_{timestamp}.csv"
        if records:
            headers = list(records[0].keys())
            writer.writerow(headers)
            for r in records:
                writer.writerow([r[h] for h in headers])
    elif dataset == "benchmarks":
        filename = f"model_benchmarks_{timestamp}.csv"
        models = metrics.get("models", {})
        writer.writerow(["Algorithm", "Accuracy", "Precision", "Recall", "F1_Score", "ROC_AUC"])
        for name, m in models.items():
            writer.writerow([name, m.get("accuracy"), m.get("precision"), m.get("recall"), m.get("f1_score"), m.get("roc_auc")])
    else:
        flash("Invalid dataset requested for export.", "warning")
        return redirect(url_for("admin_dashboard"))
    
    output.seek(0)
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

# --- Administrator Data Management & Deletion Routes ---

@app.route("/admin/delete-evaluation/<eval_type>/<int:record_id>", methods=["POST"])
@admin_required
def admin_delete_evaluation(eval_type, record_id):
    """Allows administrator to permanently delete a specific evaluation record."""
    clean_type = "user" if eval_type in ["user", "user_predictions"] else "guest"
    success = database.admin_delete_prediction(clean_type, record_id)
    if success:
        flash(f"Evaluation record #{record_id} successfully deleted.", "success")
    else:
        flash(f"Record #{record_id} could not be found or was already deleted.", "warning")

    referrer = request.referrer or ""
    if "user_evals" in referrer:
        return redirect(url_for("admin_dashboard", topic="user_evals"))
    elif "guest_evals" in referrer:
        return redirect(url_for("admin_dashboard", topic="guest_evals"))
    elif "explorer" in referrer:
        return redirect(url_for("admin_dashboard", topic="explorer"))
    return redirect(url_for("admin_dashboard", topic="dashboard"))

@app.route("/admin/delete-user/<int:user_id>", methods=["POST"])
@admin_required
def admin_delete_user_route(user_id):
    """Allows administrator to permanently delete a user account and their evaluation records."""
    if user_id == session.get("user_id"):
        flash("Action Blocked: You cannot delete your currently active administrator account.", "danger")
        return redirect(url_for("admin_dashboard", topic="users"))

    success = database.admin_delete_user(user_id)
    if success:
        flash(f"User account #{user_id} and all their saved evaluations have been permanently removed.", "success")
    else:
        flash("Could not delete user account. Administrator accounts are protected.", "danger")

    return redirect(url_for("admin_dashboard", topic="users"))

@app.route("/admin/purge-data", methods=["POST"])
@admin_required
def admin_purge_data():
    """Allows administrator to bulk purge evaluations (user, guest, or all)."""
    scope = request.form.get("scope", "all")
    if scope not in ["user", "guest", "all"]:
        scope = "all"

    count = database.admin_purge_evaluations(scope)
    scope_names = {
        "user": "registered user evaluations",
        "guest": "anonymous guest evaluations",
        "all": "all patient evaluation records"
    }
    flash(f"Successfully purged {count} {scope_names.get(scope, 'records')} from database.", "success")

    target_topic = "user_evals" if scope == "user" else ("guest_evals" if scope == "guest" else "dashboard")
    return redirect(url_for("admin_dashboard", topic=target_topic))

@app.route("/admin/update-credentials", methods=["POST"])
@admin_required
def admin_update_credentials():
    """Allows administrator to update username and password."""
    new_username = request.form.get("new_username", "").strip().lower()
    new_password = request.form.get("new_password", "").strip()
    confirm_password = request.form.get("confirm_password", "").strip()

    if not new_username:
        flash("Username cannot be empty.", "warning")
        return redirect(url_for("admin_dashboard", topic="settings"))

    pwd_hash = None
    if new_password:
        if new_password != confirm_password:
            flash("New passwords do not match.", "danger")
            return redirect(url_for("admin_dashboard", topic="settings"))
        if len(new_password) < 4:
            flash("Password must be at least 4 characters long.", "warning")
            return redirect(url_for("admin_dashboard", topic="settings"))
        pwd_hash = generate_password_hash(new_password)

    user_id = session.get("user_id")
    if not user_id:
        admin_user = database.get_user_by_username(session.get("username", "pratik@2716"))
        if not admin_user:
            with database.get_db() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT id FROM users WHERE is_admin = 1 LIMIT 1")
                row = cursor.fetchone()
                if row:
                    user_id = row["id"]
        else:
            user_id = admin_user["id"]

    if not user_id:
        flash("Administrator session expired. Please sign in again.", "danger")
        return redirect(url_for("login"))

    success = database.update_admin_credentials(
        user_id=user_id,
        new_username=new_username,
        new_password_hash=pwd_hash
    )

    if success:
        session["username"] = new_username
        flash("Administrator credentials updated successfully!", "success")
    else:
        flash("Failed to update credentials. Username may already be in use.", "danger")

    return redirect(url_for("admin_dashboard", topic="settings"))

if __name__ == "__main__":
    import socket
    local_ip = "127.0.0.1"
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
    except Exception:
        pass

    print("\n" + "=" * 60)
    print("  DiaPredict Pro - Clinical Health Intelligence Platform")
    print("=" * 60)
    print(f"  [Laptop / Local PC] :  http://127.0.0.1:5000")
    print(f"  [Mobile on Same Wi-Fi]: http://{local_ip}:5000")
    print("=" * 60 + "\n")

    app.run(debug=True, host="0.0.0.0", port=5000)

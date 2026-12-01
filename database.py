"""
DiaPredict Pro - Database Engine (database.py)

Manages:
1. Registered Users (users table, including admin roles)
2. Logged-in User Evaluations (user_predictions table)
3. Anonymous Guest Evaluations (guest_predictions table)
4. Admin credentials management and topic-wise data auditing
"""

import os
import sys
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from typing import List, Dict, Any, Optional
from werkzeug.security import generate_password_hash

# Ensure UTF-8 output on Windows consoles
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DB_NAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "diabetes_prediction.db")

@contextmanager
def get_db():
    """Context manager for SQLite connections that guarantees conn.close()."""
    conn = sqlite3.connect(DB_NAME, timeout=15.0)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

def init_db():
    """Creates separated tables for registered user predictions, guests, and default admin."""
    with get_db() as conn:
        cursor = conn.cursor()

        # 1. Registered Users Account Table (with is_admin flag)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                full_name TEXT NOT NULL,
                gender TEXT DEFAULT 'Female',
                is_admin INTEGER DEFAULT 0,
                created_at TEXT NOT NULL
            );
        """)

        # Migration check for is_admin and auth_token columns
        cursor.execute("PRAGMA table_info(users)")
        columns = [col[1] for col in cursor.fetchall()]
        if "is_admin" not in columns:
            cursor.execute("ALTER TABLE users ADD COLUMN is_admin INTEGER DEFAULT 0")
        if "auth_token" not in columns:
            cursor.execute("ALTER TABLE users ADD COLUMN auth_token TEXT")

        # 2. Logged-In User Predictions (Permanent private archive)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                patient_name TEXT NOT NULL,
                gender TEXT DEFAULT 'Female',
                date_time TEXT NOT NULL,
                pregnancies INTEGER NOT NULL,
                glucose REAL NOT NULL,
                blood_pressure REAL NOT NULL,
                skin_thickness REAL NOT NULL,
                insulin REAL NOT NULL,
                bmi REAL NOT NULL,
                pedigree REAL NOT NULL,
                age INTEGER NOT NULL,
                model_used TEXT NOT NULL,
                prediction INTEGER NOT NULL,
                risk_label TEXT NOT NULL,
                probability REAL NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );
        """)

        # 3. Guest Predictions Table (Separated for non-logged-in visitors)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS guest_predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_token TEXT NOT NULL,
                patient_name TEXT NOT NULL,
                gender TEXT DEFAULT 'Female',
                date_time TEXT NOT NULL,
                pregnancies INTEGER NOT NULL,
                glucose REAL NOT NULL,
                blood_pressure REAL NOT NULL,
                skin_thickness REAL NOT NULL,
                insulin REAL NOT NULL,
                bmi REAL NOT NULL,
                pedigree REAL NOT NULL,
                age INTEGER NOT NULL,
                model_used TEXT NOT NULL,
                prediction INTEGER NOT NULL,
                risk_label TEXT NOT NULL,
                probability REAL NOT NULL
            );
        """)

        # 4. Auto-seed default Administrator if not exists
        # Username: pratik@2716, Password: 12345
        cursor.execute("SELECT id FROM users WHERE username = ? OR email = ?", ("pratik@2716", "admin@diapredict.com"))
        admin_row = cursor.fetchone()
        if not admin_row:
            current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            admin_pwd_hash = generate_password_hash("12345")
            cursor.execute("""
                INSERT INTO users (username, email, password_hash, full_name, gender, is_admin, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, ("pratik@2716", "admin@diapredict.com", admin_pwd_hash, "System Administrator (Pratik)", "Male", 1, current_time))
        else:
            # Ensure admin flag is 1
            cursor.execute("UPDATE users SET is_admin = 1 WHERE id = ?", (admin_row["id"],))

        conn.commit()

# --- User Account Management ---

def create_user(username: str, email: str, password_hash: str, full_name: str, gender: str = "Female") -> Optional[int]:
    """Registers a new standard user account."""
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_db() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO users (username, email, password_hash, full_name, gender, is_admin, created_at)
                VALUES (?, ?, ?, ?, ?, 0, ?)
            """, (username.strip().lower(), email.strip().lower(), password_hash, full_name.strip(), gender, current_time))
            conn.commit()
            return cursor.lastrowid
        except sqlite3.IntegrityError:
            return None

def get_user_by_username(username: str) -> Optional[Dict[str, Any]]:
    """Fetches user record by username."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username = ?", (username.strip().lower(),))
        row = cursor.fetchone()
        return dict(row) if row else None

def get_user_by_email(email: str) -> Optional[Dict[str, Any]]:
    """Fetches user record by email."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE email = ?", (email.strip().lower(),))
        row = cursor.fetchone()
        return dict(row) if row else None

def get_user_by_id(user_id: int) -> Optional[Dict[str, Any]]:
    """Fetches user record by ID."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

def set_user_auth_token(user_id: int, token: str) -> bool:
    """Stores a persistent session auth token for a user."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET auth_token = ? WHERE id = ?", (token, user_id))
        conn.commit()
        return cursor.rowcount > 0

def get_user_by_auth_token(token: str) -> Optional[Dict[str, Any]]:
    """Retrieves a user by their persistent session auth token."""
    if not token:
        return None
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE auth_token = ?", (token,))
        row = cursor.fetchone()
        return dict(row) if row else None

def clear_user_auth_token(user_id: int) -> bool:
    """Clears the persistent auth token on logout."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET auth_token = NULL WHERE id = ?", (user_id,))
        conn.commit()
        return cursor.rowcount > 0

def update_admin_credentials(user_id: int, new_username: str, new_password_hash: Optional[str] = None) -> bool:
    """Updates admin username and optionally password."""
    with get_db() as conn:
        cursor = conn.cursor()
        try:
            if new_password_hash:
                cursor.execute("""
                    UPDATE users SET username = ?, password_hash = ? WHERE id = ? AND is_admin = 1
                """, (new_username.strip().lower(), new_password_hash, user_id))
            else:
                cursor.execute("""
                    UPDATE users SET username = ? WHERE id = ? AND is_admin = 1
                """, (new_username.strip().lower(), user_id))
            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.IntegrityError:
            return False

# --- Prediction Inserts ---

def insert_user_prediction(
    user_id: int,
    patient_name: str,
    gender: str,
    pregnancies: int,
    glucose: float,
    blood_pressure: float,
    skin_thickness: float,
    insulin: float,
    bmi: float,
    pedigree: float,
    age: int,
    model_used: str,
    prediction: int,
    risk_label: str,
    probability: float
) -> int:
    """Inserts an evaluation record into the logged-in user_predictions table."""
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO user_predictions (
                user_id, patient_name, gender, date_time, pregnancies, glucose, blood_pressure,
                skin_thickness, insulin, bmi, pedigree, age,
                model_used, prediction, risk_label, probability
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            user_id, patient_name.strip(), gender, current_time, pregnancies, glucose, blood_pressure,
            skin_thickness, insulin, bmi, pedigree, age,
            model_used, prediction, risk_label, round(probability, 2)
        ))
        conn.commit()
        return cursor.lastrowid

def insert_guest_prediction(
    session_token: str,
    patient_name: str,
    gender: str,
    pregnancies: int,
    glucose: float,
    blood_pressure: float,
    skin_thickness: float,
    insulin: float,
    bmi: float,
    pedigree: float,
    age: int,
    model_used: str,
    prediction: int,
    risk_label: str,
    probability: float
) -> int:
    """Inserts an evaluation record into the anonymous guest_predictions table."""
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO guest_predictions (
                session_token, patient_name, gender, date_time, pregnancies, glucose, blood_pressure,
                skin_thickness, insulin, bmi, pedigree, age,
                model_used, prediction, risk_label, probability
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            session_token, patient_name.strip(), gender, current_time, pregnancies, glucose, blood_pressure,
            skin_thickness, insulin, bmi, pedigree, age,
            model_used, prediction, risk_label, round(probability, 2)
        ))
        conn.commit()
        return cursor.lastrowid

def migrate_guest_data_to_user(session_token: str, user_id: int) -> int:
    """Transfers records from guest_predictions into user_predictions."""
    if not session_token or not user_id:
        return 0

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM guest_predictions WHERE session_token = ?", (session_token,))
        guest_records = cursor.fetchall()

        if not guest_records:
            return 0

        migrated_count = 0
        for row in guest_records:
            cursor.execute("""
                INSERT INTO user_predictions (
                    user_id, patient_name, gender, date_time, pregnancies, glucose, blood_pressure,
                    skin_thickness, insulin, bmi, pedigree, age,
                    model_used, prediction, risk_label, probability
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                user_id, row["patient_name"], row["gender"], row["date_time"],
                row["pregnancies"], row["glucose"], row["blood_pressure"],
                row["skin_thickness"], row["insulin"], row["bmi"],
                row["pedigree"], row["age"], row["model_used"],
                row["prediction"], row["risk_label"], row["probability"]
            ))
            migrated_count += 1

        cursor.execute("DELETE FROM guest_predictions WHERE session_token = ?", (session_token,))
        conn.commit()
        return migrated_count

# --- History Retrieval ---

def get_user_history(user_id: int, search: Optional[str] = None, limit: int = 150) -> List[Dict[str, Any]]:
    """Retrieves prediction history for a logged in user."""
    with get_db() as conn:
        cursor = conn.cursor()
        query = "SELECT * FROM user_predictions WHERE user_id = ?"
        params = [user_id]

        if search:
            query += " AND (patient_name LIKE ? OR risk_label LIKE ? OR date_time LIKE ?)"
            s = f"%{search}%"
            params.extend([s, s, s])

        query += " ORDER BY id DESC LIMIT ?"
        params.append(limit)

        cursor.execute(query, tuple(params))
        return [dict(r) for r in cursor.fetchall()]

def get_guest_history(session_token: str, search: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
    """Retrieves session-specific prediction history for an anonymous guest."""
    with get_db() as conn:
        cursor = conn.cursor()
        query = "SELECT * FROM guest_predictions WHERE session_token = ?"
        params = [session_token]

        if search:
            query += " AND (patient_name LIKE ? OR risk_label LIKE ? OR date_time LIKE ?)"
            s = f"%{search}%"
            params.extend([s, s, s])

        query += " ORDER BY id DESC LIMIT ?"
        params.append(limit)

        cursor.execute(query, tuple(params))
        return [dict(r) for r in cursor.fetchall()]

def delete_user_prediction(record_id: int, user_id: int) -> bool:
    """Deletes a specific prediction for a logged-in user."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM user_predictions WHERE id = ? AND user_id = ?", (record_id, user_id))
        conn.commit()
        return cursor.rowcount > 0

def delete_guest_prediction(record_id: int, session_token: str) -> bool:
    """Deletes a specific prediction for a guest session."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM guest_predictions WHERE id = ? AND session_token = ?", (record_id, session_token))
        conn.commit()
        return cursor.rowcount > 0

def clear_user_history(user_id: int) -> int:
    """Clears all records for a logged in user."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM user_predictions WHERE user_id = ?", (user_id,))
        conn.commit()
        return cursor.rowcount

def clear_guest_history(session_token: str) -> int:
    """Clears all records for a guest session."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM guest_predictions WHERE session_token = ?", (session_token,))
        conn.commit()
        return cursor.rowcount

# --- Administrator Data Management & Deletion Engine ---

def admin_delete_prediction(table_type: str, record_id: int) -> bool:
    """Administrator: deletes a single evaluation from user_predictions or guest_predictions."""
    table_name = "user_predictions" if table_type in ["user", "user_predictions"] else "guest_predictions"
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(f"DELETE FROM {table_name} WHERE id = ?", (record_id,))
        conn.commit()
        return cursor.rowcount > 0

def admin_delete_user(user_id: int) -> bool:
    """Administrator: deletes a standard user account and cascades their evaluations (admin is protected)."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT is_admin FROM users WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        if not row or row["is_admin"] == 1:
            # Cannot delete non-existent user or the system administrator
            return False
        cursor.execute("DELETE FROM user_predictions WHERE user_id = ?", (user_id,))
        cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
        conn.commit()
        return cursor.rowcount > 0

def admin_purge_evaluations(scope: str = "all") -> int:
    """Administrator: clears evaluations based on scope ('user', 'guest', or 'all')."""
    with get_db() as conn:
        cursor = conn.cursor()
        deleted = 0
        if scope in ["user", "all"]:
            cursor.execute("DELETE FROM user_predictions")
            deleted += cursor.rowcount
        if scope in ["guest", "all"]:
            cursor.execute("DELETE FROM guest_predictions")
            deleted += cursor.rowcount
        if scope == "all":
            cursor.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='prediction_history'")
            if cursor.fetchone():
                cursor.execute("DELETE FROM prediction_history")
            cursor.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='sqlite_sequence'")
            if cursor.fetchone():
                cursor.execute("DELETE FROM sqlite_sequence WHERE name IN ('user_predictions', 'guest_predictions', 'prediction_history')")
        conn.commit()
        return deleted

# --- Admin Topic-Wise Data Auditing ---

def get_admin_telemetry() -> Dict[str, Any]:
    """Computes comprehensive topic-wise telemetry for the Admin Dashboard."""
    with get_db() as conn:
        cursor = conn.cursor()

        # Topic 1: Accounts & Global Volume
        cursor.execute("SELECT COUNT(*) FROM users")
        total_users = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM user_predictions")
        total_user_evals = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM guest_predictions")
        total_guest_evals = cursor.fetchone()[0]

        total_evals = total_user_evals + total_guest_evals

        # Topic 2: Risk Proportions across all evaluations
        cursor.execute("""
            SELECT 
                SUM(CASE WHEN prediction = 1 THEN 1 ELSE 0 END) as high_risk,
                SUM(CASE WHEN prediction = 0 THEN 1 ELSE 0 END) as low_risk,
                AVG(glucose) as avg_glucose,
                AVG(bmi) as avg_bmi,
                AVG(age) as avg_age
            FROM (
                SELECT prediction, glucose, bmi, age FROM user_predictions
                UNION ALL
                SELECT prediction, glucose, bmi, age FROM guest_predictions
            )
        """)
        stats_row = cursor.fetchone()
        high_risk = stats_row["high_risk"] or 0
        low_risk = stats_row["low_risk"] or 0
        avg_glucose = round(stats_row["avg_glucose"] or 0.0, 1)
        avg_bmi = round(stats_row["avg_bmi"] or 0.0, 1)
        avg_age = round(stats_row["avg_age"] or 0.0, 1)

        high_risk_pct = round((high_risk / total_evals * 100), 1) if total_evals > 0 else 0.0
        low_risk_pct = round((low_risk / total_evals * 100), 1) if total_evals > 0 else 0.0

        return {
            "total_users": total_users,
            "total_evaluations": total_evals,
            "total_predictions": total_evals,
            "user_evaluations": total_user_evals,
            "guest_evaluations": total_guest_evals,
            "high_risk_count": high_risk,
            "higher_risk_count": high_risk,
            "low_risk_count": low_risk,
            "lower_risk_count": low_risk,
            "high_risk_pct": high_risk_pct,
            "higher_risk_pct": high_risk_pct,
            "low_risk_pct": low_risk_pct,
            "lower_risk_pct": low_risk_pct,
            "avg_glucose": avg_glucose,
            "avg_bmi": avg_bmi,
            "avg_age": avg_age
        }

def get_all_users() -> List[Dict[str, Any]]:
    """Returns all registered users with their total completed assessments."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT u.*, COUNT(p.id) as assessment_count
            FROM users u
            LEFT JOIN user_predictions p ON u.id = p.user_id
            GROUP BY u.id
            ORDER BY u.id DESC
        """)
        return [dict(r) for r in cursor.fetchall()]

def get_all_user_predictions(limit: int = 200) -> List[Dict[str, Any]]:
    """Returns all evaluations stored in user_predictions with user email/username."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT p.*, u.username, u.email
            FROM user_predictions p
            JOIN users u ON p.user_id = u.id
            ORDER BY p.id DESC
            LIMIT ?
        """, (limit,))
        return [dict(r) for r in cursor.fetchall()]

def get_all_guest_predictions(limit: int = 200) -> List[Dict[str, Any]]:
    """Returns all evaluations stored in guest_predictions."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM guest_predictions ORDER BY id DESC LIMIT ?", (limit,))
        return [dict(r) for r in cursor.fetchall()]

def get_all_predictions_combined(limit: int = 2000) -> List[Dict[str, Any]]:
    """Returns unified evaluation records from both user_predictions and guest_predictions with all fields."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                p.id, p.patient_name, p.gender, p.pregnancies, p.glucose, p.blood_pressure,
                p.skin_thickness, p.insulin, p.bmi, p.pedigree, p.age, p.model_used, p.prediction,
                p.probability, p.date_time, 'Registered User' as user_type, u.username as account_name,
                u.email as account_email
            FROM user_predictions p
            JOIN users u ON p.user_id = u.id
            UNION ALL
            SELECT 
                g.id, g.patient_name, g.gender, g.pregnancies, g.glucose, g.blood_pressure,
                g.skin_thickness, g.insulin, g.bmi, g.pedigree, g.age, g.model_used, g.prediction,
                g.probability, g.date_time, 'Guest Session' as user_type, 'Guest' as account_name,
                g.session_token as account_email
            FROM guest_predictions g
            ORDER BY id DESC
            LIMIT ?
        """, (limit,))
        return [dict(r) for r in cursor.fetchall()]

def get_advanced_analytics() -> Dict[str, Any]:
    """Computes comprehensive cohort metrics, biomarker distributions, and demographic cross-tabs for the dashboard."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                p.id, p.patient_name, p.gender, p.pregnancies, p.glucose, p.blood_pressure,
                p.skin_thickness, p.insulin, p.bmi, p.pedigree, p.age, p.model_used, p.prediction,
                p.probability, p.date_time, 'Registered' as source_type
            FROM user_predictions p
            UNION ALL
            SELECT 
                g.id, g.patient_name, g.gender, g.pregnancies, g.glucose, g.blood_pressure,
                g.skin_thickness, g.insulin, g.bmi, g.pedigree, g.age, g.model_used, g.prediction,
                g.probability, g.date_time, 'Guest' as source_type
            FROM guest_predictions g
            ORDER BY date_time DESC
        """)
        records = [dict(r) for r in cursor.fetchall()]

    total = len(records)
    if total == 0:
        return {
            "total": 0,
            "records": [],
            "risk_counts": {"high": 0, "low": 0, "high_pct": 0.0, "low_pct": 0.0},
            "gender_counts": {
                "female_total": 0, "male_total": 0,
                "female_high": 0, "female_low": 0,
                "male_high": 0, "male_low": 0
            },
            "glucose_categories": {"normal": 0, "optimal": 0, "impaired": 0, "elevated": 0},
            "bmi_categories": {"normal": 0, "overweight": 0, "obese_1": 0, "obese_2": 0},
            "averages": {
                "glucose": 0.0, "bmi": 0.0, "blood_pressure": 0.0, "age": 0.0,
                "insulin": 0.0, "pedigree": 0.0, "probability": 0.0
            },
            "high_risk_averages": {
                "glucose": 0.0, "bmi": 0.0, "blood_pressure": 0.0, "age": 0.0,
                "insulin": 0.0, "pedigree": 0.0, "probability": 0.0
            },
            "low_risk_averages": {
                "glucose": 0.0, "bmi": 0.0, "blood_pressure": 0.0, "age": 0.0,
                "insulin": 0.0, "pedigree": 0.0, "probability": 0.0
            }
        }

    high_risk_records = [r for r in records if r["prediction"] == 1]
    low_risk_records = [r for r in records if r["prediction"] == 0]

    def calc_mean(rows, key):
        vals = [r[key] for r in rows if r.get(key) is not None and r[key] > 0]
        return round(sum(vals) / len(vals), 1) if vals else 0.0

    keys = ["glucose", "bmi", "blood_pressure", "age", "insulin", "pedigree", "probability"]
    
    averages = {k: calc_mean(records, k) for k in keys}
    high_risk_averages = {k: calc_mean(high_risk_records, k) for k in keys}
    low_risk_averages = {k: calc_mean(low_risk_records, k) for k in keys}

    # Gender metrics
    females = [r for r in records if r["gender"] == "Female"]
    males = [r for r in records if r["gender"] == "Male"]

    female_high = sum(1 for r in females if r["prediction"] == 1)
    female_low = len(females) - female_high
    male_high = sum(1 for r in males if r["prediction"] == 1)
    male_low = len(males) - male_high

    # Glucose categories
    g_normal = sum(1 for r in records if r["glucose"] < 100)
    g_optimal = sum(1 for r in records if 100 <= r["glucose"] < 140)
    g_impaired = sum(1 for r in records if 140 <= r["glucose"] < 200)
    g_elevated = sum(1 for r in records if r["glucose"] >= 200)

    # BMI categories
    b_normal = sum(1 for r in records if r["bmi"] < 25.0)
    b_overweight = sum(1 for r in records if 25.0 <= r["bmi"] < 30.0)
    b_obese_1 = sum(1 for r in records if 30.0 <= r["bmi"] < 35.0)
    b_obese_2 = sum(1 for r in records if r["bmi"] >= 35.0)

    return {
        "total": total,
        "records": records,
        "risk_counts": {
            "high": len(high_risk_records),
            "low": len(low_risk_records),
            "high_pct": round(len(high_risk_records) / total * 100, 1),
            "low_pct": round(len(low_risk_records) / total * 100, 1)
        },
        "gender_counts": {
            "female_total": len(females),
            "male_total": len(males),
            "female_high": female_high,
            "female_low": female_low,
            "male_high": male_high,
            "male_low": male_low
        },
        "glucose_categories": {
            "normal": g_normal,
            "optimal": g_optimal,
            "impaired": g_impaired,
            "elevated": g_elevated
        },
        "bmi_categories": {
            "normal": b_normal,
            "overweight": b_overweight,
            "obese_1": b_obese_1,
            "obese_2": b_obese_2
        },
        "averages": averages,
        "high_risk_averages": high_risk_averages,
        "low_risk_averages": low_risk_averages
    }

if __name__ == "__main__":
    init_db()
    print("Database ready with admin pratik@2716 seeded.")

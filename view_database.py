"""
DiaPredict Pro - Database Inspector Utility
Run this script anytime to inspect, query, and view the contents of your SQLite database:
Usage:
    python view_database.py
"""

import sqlite3
import os
import sys

# Ensure UTF-8 output on Windows consoles
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "diabetes_prediction.db")

def print_separator(char="=", length=80):
    print(char * length)

def view_database():
    if not os.path.exists(DB_PATH):
        print(f"[Error] Database file not found at: {DB_PATH}")
        return

    print_separator("=")
    print("  DiaPredict Pro - SQLite Database Inspector")
    print(f"  Database File: {DB_PATH}")
    print_separator("=")

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # 1. List all tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")
    tables = [row["name"] for row in cursor.fetchall()]

    print(f"\n📂 Found {len(tables)} tables in database:")
    for t in tables:
        cursor.execute(f"SELECT COUNT(*) as cnt FROM {t}")
        cnt = cursor.fetchone()["cnt"]
        print(f"   • {t:<22} ({cnt} records)")

    # 2. Inspect 'users' Table
    print_separator("-")
    print("👥 TABLE: users (Registered Accounts & Administrators)")
    print_separator("-")
    cursor.execute("SELECT id, username, email, full_name, gender, is_admin, created_at FROM users ORDER BY id ASC")
    users = cursor.fetchall()
    if users:
        print(f"{'#ID':<5} {'Username':<18} {'Full Name':<22} {'Role':<14} {'Gender':<8} {'Created At'}")
        print("-" * 85)
        for u in users:
            role = "Admin 🛡️" if u["is_admin"] == 1 else "User 👤"
            print(f"#{u['id']:<4} {u['username']:<18} {u['full_name']:<22} {role:<14} {u['gender']:<8} {u['created_at']}")
    else:
        print("  (No users registered yet)")

    # 3. Inspect 'user_predictions' Table
    print("\n" + "-" * 85)
    print("👤 TABLE: user_predictions (Evaluations Saved Under Registered Accounts)")
    print("-" * 85)
    cursor.execute("""
        SELECT p.id, p.patient_name, u.username, p.gender, p.glucose, p.bmi, p.prediction, p.probability, p.date_time
        FROM user_predictions p
        JOIN users u ON p.user_id = u.id
        ORDER BY p.id DESC
        LIMIT 10
    """)
    user_evals = cursor.fetchall()
    if user_evals:
        print(f"{'#ID':<5} {'Patient Name':<20} {'Account':<14} {'Glucose':<9} {'BMI':<7} {'Prediction':<13} {'Risk %':<8} {'Date/Time'}")
        print("-" * 95)
        for r in user_evals:
            pred = "Higher Risk ⚠️" if r["prediction"] == 1 else "Lower Risk ✅"
            print(f"#{r['id']:<4} {r['patient_name']:<20} {r['username']:<14} {r['glucose']:<9} {r['bmi']:<7} {pred:<13} {r['probability']}%    {r['date_time']}")
    else:
        print("  (No user evaluations recorded yet)")

    # 4. Inspect 'guest_predictions' Table
    print("\n" + "-" * 85)
    print("🌐 TABLE: guest_predictions (Evaluations from Anonymous Visitor Sessions)")
    print("-" * 85)
    cursor.execute("""
        SELECT id, patient_name, substr(session_token, 1, 12) as token, gender, glucose, bmi, prediction, probability, date_time
        FROM guest_predictions
        ORDER BY id DESC
        LIMIT 10
    """)
    guest_evals = cursor.fetchall()
    if guest_evals:
        print(f"{'#ID':<5} {'Patient Name':<20} {'Session Token':<16} {'Glucose':<9} {'BMI':<7} {'Prediction':<13} {'Risk %':<8} {'Date/Time'}")
        print("-" * 95)
        for r in guest_evals:
            pred = "Higher Risk ⚠️" if r["prediction"] == 1 else "Lower Risk ✅"
            print(f"#{r['id']:<4} {r['patient_name']:<20} {r['token'] + '...':<16} {r['glucose']:<9} {r['bmi']:<7} {pred:<13} {r['probability']}%    {r['date_time']}")
    else:
        print("  (No guest evaluations recorded yet)")

    conn.close()
    print_separator("=")
    print("  To view the full interactive GUI, visit http://127.0.0.1:5000/admin")
    print_separator("=")

if __name__ == "__main__":
    view_database()

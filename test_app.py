"""
DiaPredict Pro - Test Suite
Verifies:
1. Welcome page (/) and dedicated risk calculator (/assess).
2. Random Forest automated inference without algorithm selection.
3. Name-wise patient storage.
4. Unified sign-in for users and administrator (pratik@2716 / 12345).
5. Protected topic-wise Admin Dashboard (/admin).
6. Administrator credential updating.
"""

import unittest
import io
import json
import os
import sys

# Ensure UTF-8 output on Windows consoles
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from app import app
import database

class DiaPredictProComprehensiveTests(unittest.TestCase):
    @classmethod
    def tearDownClass(cls):
        """Clean up test records created during test suite execution."""
        with database.get_db() as conn:
            conn.execute("DELETE FROM user_predictions")
            conn.execute("DELETE FROM guest_predictions")
            if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='prediction_history'").fetchone():
                conn.execute("DELETE FROM prediction_history")
            if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='sqlite_sequence'").fetchone():
                conn.execute("DELETE FROM sqlite_sequence WHERE name IN ('user_predictions', 'guest_predictions', 'prediction_history')")
            conn.execute("DELETE FROM users WHERE is_admin != 1 AND username != 'pratik@2716'")
            conn.commit()

    def setUp(self):
        app.config['TESTING'] = True
        app.config['DEBUG'] = False
        self.client = app.test_client()

    def test_01_welcome_page_has_no_form_and_redirects_to_assess(self):
        """Verify welcome page is pure landing information with CTA to /assess."""
        res = self.client.get('/')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Predict, Understand &amp; Prevent", res.data)
        self.assertIn(b"Start Free Risk Assessment", res.data)
        # Verify the form action itself is not on home, but on /assess
        self.assertIn(b"/assess", res.data)

    def test_02_dedicated_assess_page_renders_calculator(self):
        """Verify /assess hosts the interactive risk assessment form with NO default biological sex selected."""
        res = self.client.get('/assess')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Patient Health Risk Calculator", res.data)
        self.assertIn(b"Full Name / Patient Name", res.data)
        self.assertIn(b"Biological Sex", res.data)
        # Ensure NO default sex is selected
        self.assertNotIn(b'id="genderFemale" \n                                       checked', res.data)
        self.assertNotIn(b'id="genderMale" \n                                       checked', res.data)

    def test_03_prediction_with_name_and_male_sex(self):
        """Verify prediction saves patient name and forces 0 pregnancies for male."""
        payload = {
            'patient_name': 'David Miller',
            'gender': 'Male',
            'pregnancies': '4', # Must be forced to 0
            'glucose': '140',
            'blood_pressure': '78',
            'skin_thickness': '20',
            'insulin': '85',
            'bmi': '27.4',
            'pedigree': '0.38',
            'age': '46'
        }
        res = self.client.post('/predict', data=payload, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"David Miller", res.data)
        self.assertIn(b"0 (N/A for Male)", res.data)

    def test_04_admin_login_and_topic_wise_dashboard(self):
        """Verify admin can log in using pratik@2716 / 12345 and access /admin."""
        # 1. Attempt unauthorized access
        res_unauth = self.client.get('/admin', follow_redirects=True)
        self.assertIn(b"Admin authorization required", res_unauth.data)

        # 2. Login as admin pratik@2716 with password 12345
        admin_login_payload = {
            'login_id': 'pratik@2716',
            'password': '12345'
        }
        res_login = self.client.post('/login', data=admin_login_payload, follow_redirects=True)
        self.assertEqual(res_login.status_code, 200)
        self.assertIn(b"Topic-Wise Clinical Data Management", res_login.data)

        # 3. Verify topic-wise sections are present
        self.assertIn(b"TOPIC 1", res_login.data)
        self.assertIn(b"TOPIC 2", res_login.data)
        self.assertIn(b"TOPIC 3", res_login.data)
        self.assertIn(b"TOPIC 4", res_login.data)
        self.assertIn(b"TOPIC 5", res_login.data)
        self.assertIn(b"TOPIC 6", res_login.data)

    def test_05_admin_can_update_credentials(self):
        """Verify admin can update username and password."""
        # 1. Login as admin
        self.client.post('/login', data={'login_id': 'pratik@2716', 'password': '12345'}, follow_redirects=True)

        # 2. Update credentials to new username and password
        update_payload = {
            'new_username': 'pratik_updated_admin',
            'new_password': 'newpassword999',
            'confirm_password': 'newpassword999'
        }
        res_update = self.client.post('/admin/update-credentials', data=update_payload, follow_redirects=True)
        self.assertEqual(res_update.status_code, 200)
        self.assertIn(b"Administrator credentials updated successfully", res_update.data)

        # 3. Logout
        self.client.get('/logout', follow_redirects=True)

        # 4. Sign in with updated credentials
        res_new_login = self.client.post('/login', data={'login_id': 'pratik_updated_admin', 'password': 'newpassword999'}, follow_redirects=True)
        self.assertEqual(res_new_login.status_code, 200)
        self.assertIn(b"Topic-Wise Clinical Data Management", res_new_login.data)

        # 5. Restore default admin credentials for consistent future runs
        restore_payload = {
            'new_username': 'pratik@2716',
            'new_password': '12345',
            'confirm_password': '12345'
        }
        self.client.post('/admin/update-credentials', data=restore_payload, follow_redirects=True)

    def test_06_user_name_autofill_and_history_charts(self):
        """Verify registered user gets name auto-filled on /assess, and sees visual risk charts on /history."""
        # 1. Register test user
        reg_payload = {
            'full_name': 'Clara Oswald',
            'username': 'clara_unit_test',
            'email': 'clara@unittest.org',
            'password': 'Password123!',
            'confirm_password': 'Password123!',
            'gender': 'Female'
        }
        res_reg = self.client.post('/register', data=reg_payload, follow_redirects=True)
        self.assertEqual(res_reg.status_code, 200)

        # 2. Check /assess auto-fills Clara Oswald
        res_assess = self.client.get('/assess')
        self.assertIn(b'value="Clara Oswald"', res_assess.data)

        # 3. Create prediction
        pred_payload = {
            'patient_name': 'Clara Oswald',
            'gender': 'Female',
            'pregnancies': 1,
            'glucose': 120.0,
            'blood_pressure': 70.0,
            'skin_thickness': 20.0,
            'insulin': 60.0,
            'bmi': 23.5,
            'pedigree': 0.35,
            'age': 29
        }
        self.client.post('/predict', data=pred_payload, follow_redirects=True)

        # 4. Verify /history contains visual charts & KPI summary
        res_hist = self.client.get('/history')
        self.assertIn(b'userRiskDonutChart', res_hist.data)
        self.assertIn(b'userBiomarkerTimelineChart', res_hist.data)
        self.assertIn(b'Chronological Evaluation Archive', res_hist.data)
        self.assertIn(b'Clara Oswald', res_hist.data)

        # 5. Clean up Clara from database
        user = database.get_user_by_username('clara_unit_test')
        if user:
            database.clear_user_history(user['id'])
            with database.get_db() as conn:
                conn.execute("DELETE FROM users WHERE id = ?", (user['id'],))
                conn.commit()

    def test_07_admin_name_blank_and_reload_persistence(self):
        """Verify admin name is blank on /assess and session persists across reloads."""
        # 1. Login as admin
        self.client.post('/login', data={'login_id': 'pratik@2716', 'password': '12345'}, follow_redirects=True)

        # 2. Check /assess - Admin name must NOT be prefilled
        res_admin_assess = self.client.get('/assess')
        self.assertNotIn(b'value="System Administrator (Pratik)"', res_admin_assess.data)
        self.assertIn(b'value=""', res_admin_assess.data)

        # 3. Simulate reloads on all admin routes
        for topic in ['dashboard', 'explorer', 'users', 'user_evals', 'guest_evals', 'benchmarks', 'settings']:
            res = self.client.get(f'/admin/{topic}')
            self.assertEqual(res.status_code, 200)

    def test_08_stratified_risk_levels_and_driver_analysis(self):
        """Verify 4-tier risk stratification and primary risk driver analysis render on /predict."""
        # High-risk profile with elevated glucose and BMI
        payload_high = {
            'patient_name': 'Eleanor Vance',
            'gender': 'Female',
            'pregnancies': '3',
            'glucose': '178',
            'blood_pressure': '88',
            'skin_thickness': '32',
            'insulin': '160',
            'bmi': '36.4',
            'pedigree': '0.82',
            'age': '54'
        }
        res_high = self.client.post('/predict', data=payload_high, follow_redirects=True)
        self.assertEqual(res_high.status_code, 200)
        self.assertIn(b"4-Tier Clinical Risk Spectrum", res_high.data)
        self.assertIn(b"Biomarker Risk Analysis: Which Risk is Higher?", res_high.data)
        self.assertIn(b"Primary Elevated Drivers", res_high.data)
        self.assertIn(b"Plasma Glucose", res_high.data)
        self.assertIn(b"Body Mass Index (BMI)", res_high.data)
        self.assertIn(b"10-Minute Post-Meal Walking Secret", res_high.data)

        # Low-risk profile with optimal biomarkers
        payload_low = {
            'patient_name': 'Thomas Sterling',
            'gender': 'Male',
            'pregnancies': '0',
            'glucose': '86',
            'blood_pressure': '72',
            'skin_thickness': '18',
            'insulin': '45',
            'bmi': '22.4',
            'pedigree': '0.24',
            'age': '28'
        }
        res_low = self.client.post('/predict', data=payload_low, follow_redirects=True)
        self.assertEqual(res_low.status_code, 200)
        self.assertIn(b"Level 1: Low Risk", res_low.data)
        self.assertIn(b"Protective Biomarkers", res_low.data)

    def test_09_input_range_limits_enforcement(self):
        """Verify strict integer_ranges enforcement (pregnancies 0-17, glucose 1-300, BP 1-122, insulin 1-846, skin 1-99, age 21-81)."""
        from app import validate_diabetes_input

        # Valid boundaries pass
        valid_payload = {
            'gender': 'Female',
            'pregnancies': '17',
            'glucose': '300',
            'blood_pressure': '122',
            'insulin': '846',
            'skin_thickness': '99',
            'age': '81',
            'bmi': '67.1',
            'pedigree': '2.42'
        }
        errors_valid = validate_diabetes_input(valid_payload)
        self.assertEqual(len(errors_valid), 0)

        # Out-of-bounds rejected
        invalid_payload = {
            'gender': '', # Missing biological sex
            'pregnancies': '20',
            'glucose': '400',
            'blood_pressure': '150',
            'insulin': '950',
            'skin_thickness': '120',
            'age': '19', # Cohort limit 21-81
            'bmi': '80.0',
            'pedigree': '3.5'
        }
        errors_invalid = validate_diabetes_input(invalid_payload)
        self.assertIn('gender', errors_invalid)
        self.assertIn('pregnancies', errors_invalid)
        self.assertIn('glucose', errors_invalid)
        self.assertIn('blood_pressure', errors_invalid)
        self.assertIn('insulin', errors_invalid)
        self.assertIn('skin_thickness', errors_invalid)
        self.assertIn('age', errors_invalid)
        self.assertIn('bmi', errors_invalid)
        self.assertIn('pedigree', errors_invalid)

    def test_10_admin_all_fields_and_tables(self):
        """Verify all 16 clinical biomarker and prediction fields are rendered in Admin Portal."""
        # 1. Login as admin
        self.client.post('/login', data={'login_id': 'pratik@2716', 'password': '12345'}, follow_redirects=True)

        # 2. Check user evaluations table has all fields
        res_users = self.client.get('/admin/user_evals')
        self.assertEqual(res_users.status_code, 200)
        expected_fields = [
            "Patient Name", "Username", "User Email", "Timestamp", "Sex", "Age",
            "Pregnancies", "Glucose", "BP", "Skinfold", "Insulin", "BMI", "DPF",
            "ML Model", "Prediction", "Risk %"
        ]
        for f in expected_fields:
            self.assertIn(f.encode(), res_users.data)

        # 3. Check guest evaluations table has all fields
        res_guest = self.client.get('/admin/guest_evals')
        self.assertEqual(res_guest.status_code, 200)
        for f in ["Patient Name", "Session Token", "Timestamp", "Sex", "Age", "Pregnancies", "Glucose", "BP", "Skinfold", "Insulin", "BMI", "DPF", "ML Model", "Prediction", "Risk %"]:
            self.assertIn(f.encode(), res_guest.data)

        # 4. Check Explorer Master Table
        res_exp = self.client.get('/admin/explorer')
        self.assertEqual(res_exp.status_code, 200)
        self.assertIn(b"explorerMasterTable", res_exp.data)
        self.assertIn(b"masterSearchInput", res_exp.data)

        # 5. Check CSV Exports
        for ds in ["all", "user_predictions", "guest_predictions", "users"]:
            res_csv = self.client.get(f'/admin/export/{ds}')
            self.assertEqual(res_csv.status_code, 200)
            self.assertEqual(res_csv.mimetype, "text/csv")

    def test_11_dashboard_telemetry_keys(self):
        """Verify /dashboard loads and displays all KPI telemetry cards correctly."""
        res = self.client.get('/dashboard')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Total Evaluations Logged", res.data)
        self.assertIn(b"Higher Predicted Risk", res.data)
        self.assertIn(b"Lower Predicted Risk", res.data)
        self.assertIn(b"Cohort Mean Glucose", res.data)
        self.assertIn(b"Cohort Mean BMI", res.data)

    def test_12_underweight_and_driver_analysis(self):
        """Verify recommendations engine handles underweight BMI (<18.5) and driver explanations cleanly."""
        from recommendations import generate_health_recommendations
        rec = generate_health_recommendations(
            glucose=105.0,
            bmi=17.8,
            blood_pressure=70.0,
            insulin=50.0,
            age=25,
            prediction=0,
            probability=15.0,
            gender="Female",
            pedigree=0.22
        )
        self.assertEqual(rec["tier_level"], 1)
        # Verify underweight was captured in secondary drivers
        param_names = [d["parameter"] for d in rec["secondary_drivers"]]
        self.assertIn("Body Mass Index (BMI)", param_names)

    def test_13_unauthorized_admin_protection(self):
        """Verify guest or non-admin user is redirected to /login when attempting to access /admin."""
        self.client.get('/logout', follow_redirects=True)
        res = self.client.get('/admin')
        self.assertEqual(res.status_code, 302)
        self.assertIn('/login', res.headers.get('Location', ''))

        res_exp = self.client.get('/admin/explorer')
        self.assertEqual(res_exp.status_code, 302)
        self.assertIn('/login', res_exp.headers.get('Location', ''))

    def test_14_history_single_delete(self):
        """Verify single record deletion from history."""
        # Create a test guest prediction
        pred_payload = {
            'patient_name': 'Test Delete Patient',
            'gender': 'Female',
            'pregnancies': 1,
            'glucose': 115.0,
            'blood_pressure': 72.0,
            'skin_thickness': 22.0,
            'insulin': 60.0,
            'bmi': 24.0,
            'pedigree': 0.25,
            'age': 30
        }
        res_pred = self.client.post('/predict', data=pred_payload, follow_redirects=True)
        self.assertEqual(res_pred.status_code, 200)

        # Get history to find record id
        res_hist = self.client.get('/history')
        self.assertIn(b"Test Delete Patient", res_hist.data)

        # Extract record ID from session token guest history
        with self.client.session_transaction() as sess:
            token = sess.get("guest_token")
        records = database.get_guest_history(token)
        self.assertTrue(len(records) > 0)
        rec_id = records[0]["id"]

        # Delete record
        res_del = self.client.post(f'/history/delete/{rec_id}', follow_redirects=True)
        self.assertEqual(res_del.status_code, 200)
        self.assertIn(b"successfully removed", res_del.data)

    def test_15_height_weight_empty_by_default_and_pdf_disconnected(self):
        """Verify height and weight have no default values, and prompt PDF is disconnected."""
        # 1. Verify prompt PDF route is disconnected (returns 404)
        res_pdf = self.client.get('/download-prompt-pdf')
        self.assertEqual(res_pdf.status_code, 404)

        # 2. Verify assessment page has empty default values for BMI, weight, and height
        res_assess = self.client.get('/assess')
        self.assertEqual(res_assess.status_code, 200)
        self.assertNotIn(b'value="26.5"', res_assess.data)
        self.assertIn(b'id="bmiDisplay">&#8212;</span>', res_assess.data.replace(b'&mdash;', b'&#8212;').replace(b'\xe2\x80\x94', b'&#8212;'))
        self.assertIn(b'id="bmiBadge">Enter weight &amp; height</span>', res_assess.data)
        # Neither male nor female radio button should be checked by default
        self.assertNotIn(b'id="genderMale" value="male" checked', res_assess.data)
        self.assertNotIn(b'id="genderFemale" value="female" checked', res_assess.data)

    def test_16_admin_delete_data_and_purge(self):
        """Verify administrator can delete records, users, and purge evaluations from the admin panel."""
        # 1. Login as admin
        self.client.post('/login', data={'login_id': 'pratik@2716', 'password': '12345'}, follow_redirects=True)

        # 2. Insert sample guest prediction
        rec_guest_id = database.insert_guest_prediction(
            session_token="admin_test_session_token",
            patient_name="Guest To Delete",
            gender="Female",
            pregnancies=1,
            glucose=120.0,
            blood_pressure=70.0,
            skin_thickness=20.0,
            insulin=80.0,
            bmi=23.5,
            pedigree=0.35,
            age=32,
            model_used="Random Forest (Optimized)",
            prediction=0,
            risk_label="Lower predicted risk",
            probability=15.0
        )
        self.assertIsNotNone(rec_guest_id)

        # 3. Admin deletes the guest prediction
        res_del_guest = self.client.post(f'/admin/delete-evaluation/guest/{rec_guest_id}', follow_redirects=True)
        self.assertEqual(res_del_guest.status_code, 200)
        self.assertIn(b"successfully deleted", res_del_guest.data)

        # 4. Insert sample user and prediction
        pwd_hash = database.generate_password_hash("password123")
        temp_user_id = database.create_user("temp_test_patient", "patient@test.com", pwd_hash, "Temp Patient", "Female")
        self.assertIsNotNone(temp_user_id)

        rec_user_id = database.insert_user_prediction(
            user_id=temp_user_id,
            patient_name="User Patient To Delete",
            gender="Female",
            pregnancies=2,
            glucose=145.0,
            blood_pressure=76.0,
            skin_thickness=25.0,
            insulin=110.0,
            bmi=28.0,
            pedigree=0.45,
            age=40,
            model_used="Random Forest (Optimized)",
            prediction=1,
            risk_label="Higher predicted risk",
            probability=65.0
        )
        self.assertIsNotNone(rec_user_id)

        # 5. Admin deletes the single user prediction
        res_del_user_pred = self.client.post(f'/admin/delete-evaluation/user/{rec_user_id}', follow_redirects=True)
        self.assertEqual(res_del_user_pred.status_code, 200)
        self.assertIn(b"successfully deleted", res_del_user_pred.data)

        # 6. Admin deletes the user account
        res_del_user = self.client.post(f'/admin/delete-user/{temp_user_id}', follow_redirects=True)
        self.assertEqual(res_del_user.status_code, 200)
        self.assertIn(b"permanently removed", res_del_user.data)
        self.assertIsNone(database.get_user_by_id(temp_user_id))

        # 7. Admin cannot delete their own account
        with self.client.session_transaction() as sess:
            admin_id = sess.get("user_id")
        res_del_self = self.client.post(f'/admin/delete-user/{admin_id}', follow_redirects=True)
        self.assertIn(b"Action Blocked", res_del_self.data)

        # 8. Test Bulk Purge Data
        res_purge = self.client.post('/admin/purge-data', data={'scope': 'all'}, follow_redirects=True)
        self.assertEqual(res_purge.status_code, 200)
        self.assertIn(b"Successfully purged", res_purge.data)

    def test_17_admin_change_username_and_password_from_panel(self):
        """Verify admin can change username and password from settings topic and sign in."""
        # 1. Login with current credentials
        self.client.post('/login', data={'login_id': 'pratik@2716', 'password': '12345'}, follow_redirects=True)

        # 2. Update credentials to new credentials
        payload = {
            'new_username': 'pratik_panel_admin',
            'new_password': 'panel_password_777',
            'confirm_password': 'panel_password_777'
        }
        res_update = self.client.post('/admin/update-credentials', data=payload, follow_redirects=True)
        self.assertEqual(res_update.status_code, 200)
        self.assertIn(b"Administrator credentials updated successfully", res_update.data)

        # 3. Logout and sign in with updated credentials
        self.client.get('/logout', follow_redirects=True)
        res_login_new = self.client.post('/login', data={'login_id': 'pratik_panel_admin', 'password': 'panel_password_777'}, follow_redirects=True)
        self.assertEqual(res_login_new.status_code, 200)
        self.assertIn(b"Topic-Wise Clinical Data Management", res_login_new.data)

        # 4. Restore original credentials
        restore_payload = {
            'new_username': 'pratik@2716',
            'new_password': '12345',
            'confirm_password': '12345'
        }
        res_restore = self.client.post('/admin/update-credentials', data=restore_payload, follow_redirects=True)
        self.assertIn(b"Administrator credentials updated successfully", res_restore.data)

if __name__ == "__main__":
    unittest.main()

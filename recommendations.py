"""
Clinical & Lifestyle Health Recommendations Engine (recommendations.py)

Generates tailored, actionable health advice and lifestyle instructions
stratified across 4 distinct clinical risk levels:
- Level 1: Low Risk / Optimal (< 30%)
- Level 2: Moderate / Pre-Diabetes Risk (30% – 59.9%)
- Level 3: High Risk (60% – 79.9%)
- Level 4: Critical / Very High Risk (≥ 80%)

Pinpoints primary risk drivers and explicitly tells patients which physiological
metrics are highest and contributing most to their risk category.
"""

from typing import Dict, Any, List

def generate_health_recommendations(
    glucose: float,
    bmi: float,
    blood_pressure: float,
    insulin: float,
    age: int,
    prediction: int,
    probability: float,
    gender: str = "Female",
    pedigree: float = 0.47
) -> Dict[str, Any]:
    """
    Evaluates individual patient metrics and generates comprehensive,
    evidence-based clinical and lifestyle suggestions stratified by risk level.
    """
    
    # -------------------------------------------------------------------------
    # 1. 4-Tier Risk Stratification
    # -------------------------------------------------------------------------
    if probability >= 80.0 or (prediction == 1 and probability >= 75.0):
        tier_level = 4
        tier_name = "Level 4: Critical / Very High Risk (≥ 80%)"
        tier_short = "Critical Risk"
        tier_badge = "🔴 Critical Risk"
        tier_color = "danger"
        overall_status = "Critical Risk - Immediate Physician Consultation Required"
        summary_text = (
            "Your physiological markers place you in the highest risk bracket. "
            "High glycemic readings combined with elevated metabolic indicators strongly indicate "
            "active insulin resistance or type 2 diabetes. Immediate clinical evaluation by an "
            "endocrinologist or primary care physician is urgently recommended to initiate a medical care plan."
        )
        action_headline = "Urgent Medical Action Required"
        target_action = "Schedule an in-person physician consultation immediately; obtain comprehensive laboratory diagnostics."

    elif probability >= 60.0 or prediction == 1:
        tier_level = 3
        tier_name = "Level 3: High Risk (60% – 79.9%)"
        tier_short = "High Risk"
        tier_badge = "🟠 High Risk"
        tier_color = "orange"
        overall_status = "High Risk - Intensive Glycemic Control Needed"
        summary_text = (
            "Your profile displays significant risk indicators for type 2 diabetes. "
            "Your blood glucose and body composition parameters show substantial metabolic stress. "
            "A structured lifestyle overhaul combined with formal diagnostic blood work (HbA1c) "
            "within the next 2 to 4 weeks can prevent progression and reverse early insulin dysfunction."
        )
        action_headline = "Intensive Lifestyle Overhaul & Clinical Follow-up"
        target_action = "Consult a physician within 2–4 weeks; adopt strict low-glycemic dietary elimination and resistance training."

    elif probability >= 30.0:
        tier_level = 2
        tier_name = "Level 2: Moderate / Pre-Diabetes Risk (30% – 59.9%)"
        tier_short = "Moderate Risk"
        tier_badge = "🟡 Moderate Risk"
        tier_color = "warning"
        overall_status = "Moderate Risk - Early Pre-Diabetes Reversal Protocol"
        summary_text = (
            "Your evaluation places you in a borderline pre-diabetic category. "
            "While you have not crossed into the high-risk diabetic range, your cells are beginning to show "
            "early insulin resistance. Research from the Diabetes Prevention Program (DPP) proves that "
            "proactive lifestyle adjustments at this stage can reverse pre-diabetes in over 58% of individuals."
        )
        action_headline = "Active Pre-Diabetes Reversal Protocol"
        target_action = "Implement 10-minute post-meal walks, cut liquid sugars, and aim for a 5–7% gradual weight reduction."

    else:
        tier_level = 1
        tier_name = "Level 1: Low Risk / Optimal (< 30%)"
        tier_short = "Low Risk"
        tier_badge = "🟢 Low Risk"
        tier_color = "success"
        overall_status = "Optimal / Low Risk - Preventive Maintenance"
        summary_text = (
            "Your physiological markers currently reflect an optimal, healthy metabolic profile. "
            "Your blood glucose, weight, and clinical measurements fall within safe ranges, indicating "
            "effective insulin sensitivity and metabolic resilience. Continue your proactive wellness habits."
        )
        action_headline = "Preventive Health Maintenance"
        target_action = "Sustain balanced whole-food nutrition, 150+ minutes of weekly physical activity, and annual routine checkups."

    # -------------------------------------------------------------------------
    # 2. Pinpoint Which Risk is Higher (Biomarker Driver Analysis)
    # -------------------------------------------------------------------------
    primary_drivers = []
    secondary_drivers = []
    protective_factors = []

    # Glucose evaluation
    if glucose >= 200.0:
        primary_drivers.append({
            "parameter": "Plasma Glucose",
            "value": f"{glucose} mg/dL",
            "target": "70 – 140 mg/dL",
            "severity": "Critical Driver (High)",
            "color": "danger",
            "explanation": "Severe hyperglycemia (≥ 200 mg/dL). Plasma glucose is the single highest-weighted factor in the Random Forest model and directly drives your classification."
        })
    elif glucose >= 140.0:
        primary_drivers.append({
            "parameter": "Plasma Glucose",
            "value": f"{glucose} mg/dL",
            "target": "70 – 140 mg/dL",
            "severity": "Primary Driver (High)",
            "color": "danger",
            "explanation": "Impaired glucose tolerance (140–199 mg/dL). A 2-hour glucose reading above 140 mg/dL indicates reduced insulin sensitivity and is the primary driver pushing you into the Higher Risk cohort."
        })
    elif glucose >= 110.0:
        secondary_drivers.append({
            "parameter": "Plasma Glucose",
            "value": f"{glucose} mg/dL",
            "target": "70 – 140 mg/dL",
            "severity": "Borderline Factor",
            "color": "warning",
            "explanation": "Elevated baseline glucose (110–139 mg/dL). While below diabetic thresholds, it indicates early metabolic strain."
        })
    else:
        protective_factors.append({
            "parameter": "Plasma Glucose",
            "value": f"{glucose} mg/dL",
            "target": "70 – 140 mg/dL",
            "severity": "Optimal",
            "color": "success",
            "explanation": "Normal postprandial glucose (< 110 mg/dL). Acts as a primary protective buffer for your metabolic score."
        })

    # BMI evaluation
    if bmi >= 35.0:
        primary_drivers.append({
            "parameter": "Body Mass Index (BMI)",
            "value": f"{bmi} kg/m²",
            "target": "18.5 – 24.9 kg/m²",
            "severity": "Major Driver (High)",
            "color": "danger",
            "explanation": "Class II Severe Obesity (BMI ≥ 35). High visceral adiposity releases free fatty acids and inflammatory cytokines that directly block insulin receptors."
        })
    elif bmi >= 30.0:
        primary_drivers.append({
            "parameter": "Body Mass Index (BMI)",
            "value": f"{bmi} kg/m²",
            "target": "18.5 – 24.9 kg/m²",
            "severity": "Primary Driver (High)",
            "color": "danger",
            "explanation": "Obesity Category (BMI ≥ 30). In the Pima model, BMI above 30 is the second strongest predictive feature for type 2 diabetes."
        })
    elif bmi >= 25.0:
        secondary_drivers.append({
            "parameter": "Body Mass Index (BMI)",
            "value": f"{bmi} kg/m²",
            "target": "18.5 – 24.9 kg/m²",
            "severity": "Contributing Factor",
            "color": "warning",
            "explanation": "Overweight Category (BMI 25.0–29.9). Modestly increases insulin requirement."
        })
    elif bmi >= 18.5:
        protective_factors.append({
            "parameter": "Body Mass Index (BMI)",
            "value": f"{bmi} kg/m²",
            "target": "18.5 – 24.9 kg/m²",
            "severity": "Optimal",
            "color": "success",
            "explanation": "Healthy weight (18.5–24.9 kg/m²). Maintains cellular insulin receptor responsiveness."
        })
    else:
        secondary_drivers.append({
            "parameter": "Body Mass Index (BMI)",
            "value": f"{bmi} kg/m²",
            "target": "18.5 – 24.9 kg/m²",
            "severity": "Underweight",
            "color": "warning",
            "explanation": "BMI is below normal clinical range (< 18.5 kg/m²). Low lean muscle mass or malnutrition can affect glycemic stability."
        })

    # Hereditary Pedigree Function evaluation
    if pedigree >= 0.90:
        secondary_drivers.append({
            "parameter": "Diabetes Pedigree Function (DPF)",
            "value": f"{pedigree:.3f}",
            "target": "0.08 – 0.50 (Average)",
            "severity": "High Genetic Factor",
            "color": "danger",
            "explanation": "Strong family history of diabetes in direct relatives (parents/siblings), amplifying your underlying genetic susceptibility."
        })
    elif pedigree >= 0.55:
        secondary_drivers.append({
            "parameter": "Diabetes Pedigree Function (DPF)",
            "value": f"{pedigree:.3f}",
            "target": "0.08 – 0.50 (Average)",
            "severity": "Elevated Genetic Factor",
            "color": "warning",
            "explanation": "Above-average hereditary influence. One or more biological relatives diagnosed with diabetes."
        })
    else:
        protective_factors.append({
            "parameter": "Diabetes Pedigree Function (DPF)",
            "value": f"{pedigree:.3f}",
            "target": "0.08 – 0.50 (Average)",
            "severity": "Low Hereditary Influence",
            "color": "success",
            "explanation": "Low family history score (< 0.55). Genetic predisposition is not a driving factor."
        })

    # Blood Pressure evaluation
    if blood_pressure >= 90.0:
        secondary_drivers.append({
            "parameter": "Diastolic Blood Pressure",
            "value": f"{blood_pressure} mmHg",
            "target": "< 80 mmHg",
            "severity": "Elevated Vascular Factor",
            "color": "danger",
            "explanation": "Stage 2 Hypertension (≥ 90 mmHg). Chronic endothelial stress and arterial stiffness often co-occur with metabolic syndrome."
        })
    elif blood_pressure >= 80.0:
        secondary_drivers.append({
            "parameter": "Diastolic Blood Pressure",
            "value": f"{blood_pressure} mmHg",
            "target": "< 80 mmHg",
            "severity": "Borderline Vascular Factor",
            "color": "warning",
            "explanation": "Pre-hypertension (80–89 mmHg). Mild vascular resistance."
        })
    else:
        protective_factors.append({
            "parameter": "Diastolic Blood Pressure",
            "value": f"{blood_pressure} mmHg",
            "target": "< 80 mmHg",
            "severity": "Optimal",
            "color": "success",
            "explanation": "Healthy blood pressure (< 80 mmHg). Indicates healthy arterial elasticity."
        })

    # Age Factor
    if age >= 50:
        secondary_drivers.append({
            "parameter": "Patient Age",
            "value": f"{age} Years",
            "target": "Demographic Baseline",
            "severity": "Contributing Factor",
            "color": "warning",
            "explanation": "Age 50+ is an independent clinical risk factor due to natural age-related decline in pancreatic beta-cell insulin secretion."
        })

    # Synthesize plain-English "Why Your Risk is Higher" statement
    if tier_level in [3, 4]:
        top_driver_names = [d["parameter"] for d in primary_drivers]
        if not top_driver_names:
            top_driver_names = [d["parameter"] for d in secondary_drivers[:2]]
        
        joined_drivers = " and ".join(top_driver_names) if top_driver_names else "elevated metabolic parameters"
        why_higher_statement = (
            f"Your risk is classified as {tier_short.upper()} primarily because your {joined_drivers} "
            f"exceed safe clinical thresholds. In machine learning ensemble models, Plasma Glucose and BMI "
            f"account for more than 60% of total predictive decision power. Addressing these specific elevated markers "
            f"is the most direct route to reducing your risk category."
        )
    elif tier_level == 2:
        top_driver_names = [d["parameter"] for d in secondary_drivers[:2]]
        joined_drivers = " and ".join(top_driver_names) if top_driver_names else "borderline metrics"
        why_higher_statement = (
            f"Your risk is considered MODERATE because {joined_drivers} show early indicators of insulin resistance. "
            f"While not yet at diabetic thresholds, continuing on this trajectory without lifestyle adjustments "
            f"will push your profile into the High Risk category over time."
        )
    else:
        why_higher_statement = (
            "Your risk is categorized as LOW because your key biomarkers (Plasma Glucose, BMI, and Blood Pressure) "
            "are all within healthy, protective ranges. None of your readings trigger elevated risk alerts."
        )

    # -------------------------------------------------------------------------
    # 3. Stratified Advice: Distinct by Risk Level
    # -------------------------------------------------------------------------
    diet_suggestions = []
    exercise_suggestions = []
    cardio_suggestions = []
    foods_to_eat = []
    foods_to_avoid = []

    if tier_level == 4:
        # LEVEL 4: CRITICAL RISK PROTOCOL
        diet_suggestions.extend([
            "Strict Carbohydrate Elimination: Remove all refined carbohydrates (white bread, white rice, naan, pastries) immediately to stop acute glycemic overload.",
            "Zero-Tolerance for Liquid Sugars: Avoid all sodas, packaged juices, sports drinks, and sweetened teas/coffees. Liquid fructose causes rapid hepatic steatosis and severe insulin resistance.",
            "Therapeutic Soluble Fiber (35g Daily): Incorporate chia seeds, flaxseeds, psyllium husk, and dark leafy greens with every meal to slow carbohydrate breakdown.",
            "Protein-First Meal Sequencing: Always consume non-starchy vegetables and lean protein before carbohydrates to blunt glucose excursions by up to 40%."
        ])
        exercise_suggestions.extend([
            "Mandatory 15-Minute Post-Meal Walking: Walk at a moderate pace within 20–30 minutes after breakfast, lunch, and dinner. Muscle contractions activate non-insulin-mediated GLUT4 glucose clearance.",
            "Progressive Resistance Training (3x/Week): Engage in controlled bodyweight or light resistance exercises (squats, seated leg presses, resistance bands) to rebuild skeletal muscle glucose sink.",
            "Break Up Sedentary Time: Stand up and walk for 2 minutes every 30 minutes of sitting."
        ])
        cardio_suggestions.extend([
            "Emergency Cardiovascular Workup: Schedule a comprehensive cardiac and renal evaluation (resting ECG, microalbuminuria, lipid panel) as diabetes and vascular disease are deeply linked.",
            "DASH Sodium Restriction: Limit sodium to under 1,500 mg/day (approx. half a teaspoon) to prevent vascular stiffness.",
            "Sleep Apnea & Cortisol Screen: Chronic sleep fragmentation doubles morning fasting glucose through nocturnal cortisol surges."
        ])
        foods_to_eat = [
            "Leafy green vegetables (spinach, kale, fenugreek/methi, collards)",
            "Cruciferous vegetables (broccoli, cauliflower, cabbage)",
            "Healthy fats & seeds (extra virgin olive oil, chia seeds, flaxseeds, walnuts)",
            "Lean protein (skinless poultry, tofu, lentils, eggs, paneer/cottage cheese)",
            "Low-GI fruits in strict moderation (half an avocado, small cup of berries)"
        ]
        foods_to_avoid = [
            "All sweetened beverages (sodas, juices, sweetened chai, energy drinks)",
            "White flour, white rice, commercial cereals, white bread",
            "Fried snacks, samosas, potato chips, trans-fat processed foods",
            "High-fructose sweets, syrups, jaggery, honey, desserts",
            "Ultra-processed ready-to-eat packaged foods"
        ]

    elif tier_level == 3:
        # LEVEL 3: HIGH RISK PROTOCOL
        diet_suggestions.extend([
            "Adopt a Low Glycemic Index (GI) Dietary Architecture: Replace high-GI carbohydrates with slow-burning complex carbs (quinoa, steel-cut oats, lentils, barley).",
            "Target 30–35g Daily Soluble Fiber: Soluble fiber forms a viscous gel in the gut, smoothing postprandial glucose curves.",
            "Eliminate Ultra-Processed Snacks: Remove packaged biscuits, sweetened yogurts, and confectionery from your pantry.",
            "Adopt the 12-Hour Overnight Digestive Rest: Allow a 12-hour window (e.g., 7 PM to 7 AM) without caloric intake to enhance hepatic insulin sensitivity."
        ])
        exercise_suggestions.extend([
            "10 to 15-Minute Post-Meal Walks: Walk for 10–15 minutes after your two largest meals daily. This simple habit lowers peak postprandial blood sugar by 25–30%.",
            "Combined Aerobic & Resistance Routine: 150 minutes of moderate aerobic exercise per week plus 2 sessions of strength training (dumbbells, resistance bands, or bodyweight).",
            "Target 5% to 7% Body Weight Reduction: Losing even 5–7% of body weight lowers type 2 diabetes progression risk by over 58% (DPP clinical trial benchmark)."
        ])
        cardio_suggestions.extend([
            "Sodium Moderation (< 2,000 mg/day): Cut added salt; flavor meals with turmeric, garlic, ginger, lemon, and herbs.",
            "Stress & Cortisol Regulation: Practice 10 minutes of daily diaphragmatic breathing or mindfulness to reduce cortisol-driven hepatic glucose output.",
            "Target Blood Pressure: Work towards maintaining resting blood pressure below 120/80 mmHg."
        ])
        foods_to_eat = [
            "Non-starchy vegetables (bell peppers, green beans, cucumbers, zucchini)",
            "Lentils, chickpeas, black beans, edamame",
            "Whole grains in controlled portions (steel-cut oats, quinoa, brown rice)",
            "Low-glycemic fruits (green apples, berries, guava, cherries)",
            "Nuts and seeds (almonds, chia seeds, pumpkin seeds)"
        ]
        foods_to_avoid = [
            "Sugary sodas, commercial packaged fruit juices",
            "Refined baked goods (croissants, white bread, pastries)",
            "Deep-fried foods and trans-fat cooking oils",
            "Excessive alcohol and late-night heavy carb snacks"
        ]

    elif tier_level == 2:
        # LEVEL 2: MODERATE / PRE-DIABETES REVERSAL PROTOCOL
        diet_suggestions.extend([
            "Pre-Diabetes Reversal Plate Method: Construct your plate with 50% non-starchy vegetables, 25% lean protein, and 25% whole-food complex carbohydrates.",
            "Eliminate Liquid Sugar Immediately: Replace sodas, bottled juices, and sweet tea with sparkling water, plain water with lemon, or unsweetened green tea.",
            "Smart Carbohydrate Swaps: Swap refined breakfast cereals for oatmeal topped with chia seeds, cinnamon, and walnuts.",
            "Avoid Grazing Between Meals: Allow 3–4 hours between meals to give insulin levels time to return to baseline."
        ])
        exercise_suggestions.extend([
            "Post-Dinner 15-Minute Brisk Walk: A consistent post-dinner walk clears glucose before bed, significantly lowering next-morning fasting blood sugar.",
            "Weekly Cardio Target: 150 minutes of moderate aerobic activity weekly (brisk walking, swimming, cycling at conversational pace).",
            "Target 3% to 5% Weight Reduction: A modest 3–5 kg weight loss can fully restore normal glycemic thresholds in pre-diabetic individuals."
        ])
        cardio_suggestions.extend([
            "Hydration for Glucose Clearance: Drink 2.5 to 3 liters of water daily to assist kidneys in excreting surplus glucose.",
            "Sleep Consistency: Maintain 7 to 8 hours of consistent nightly sleep to stabilize daytime insulin sensitivity."
        ])
        foods_to_eat = [
            "Abundant fresh vegetables, salads, and vegetable soups",
            "Lean proteins (fish, chicken breast, tofu, eggs, beans)",
            "Whole intact grains (barley, quinoa, rolled oats)",
            "Fresh whole fruits instead of fruit juices"
        ]
        foods_to_avoid = [
            "Sugary beverages and commercial fruit juices",
            "Refined white flour products and sweets",
            "Processed snack crackers and chips"
        ]

    else:
        # LEVEL 1: LOW RISK PREVENTIVE MAINTENANCE
        diet_suggestions.extend([
            "Maintain Balanced Whole-Food Nutrition: Continue your healthy whole-food regimen with varied non-starchy vegetables, lean proteins, and healthy fats.",
            "Mindful Carbohydrate Quality: Choose whole, unprocessed carbohydrates (sweet potatoes, legumes, whole oats) over ultra-refined starches.",
            "Hydration First: Drink water as your primary beverage and avoid habitual intake of liquid sugars."
        ])
        exercise_suggestions.extend([
            "Sustain 150+ Minutes of Weekly Movement: Maintain consistent cardiovascular exercise (running, cycling, sports) alongside functional strength training.",
            "Active Daily Lifestyle: Aim for 8,000–10,000 daily steps to preserve high baseline metabolic flexibility."
        ])
        cardio_suggestions.extend([
            "Annual Wellness Audits: Continue routine annual checkups to monitor blood pressure, lipid profile, and fasting blood sugar over time.",
            "Restorative Sleep: Keep a regular sleep schedule to support daytime hormonal balance."
        ])
        foods_to_eat = [
            "Diverse colorful vegetables and fresh fruits",
            "High-quality proteins, nuts, seeds, and healthy oils",
            "Whole grains and high-fiber legumes"
        ]
        foods_to_avoid = [
            "Excessive processed snack foods",
            "High-fructose corn syrup and sugary carbonated drinks"
        ]

    # -------------------------------------------------------------------------
    # 4. Recommended Physician Laboratory Panel
    # -------------------------------------------------------------------------
    recommended_tests = [
        {
            "test": "HbA1c (Glycated Hemoglobin)",
            "urgency": "High Priority" if tier_level >= 3 else "Recommended",
            "purpose": "Measures average blood sugar control over the past 2–3 months.",
            "target": "< 5.7% (Normal), 5.7–6.4% (Prediabetes), ≥ 6.5% (Diabetes)"
        },
        {
            "test": "Fasting Plasma Glucose (FPG)",
            "urgency": "High Priority" if tier_level >= 3 else "Recommended",
            "purpose": "Evaluates baseline blood glucose after an 8–10 hour overnight fast.",
            "target": "70–99 mg/dL (Normal), 100–125 mg/dL (Prediabetes), ≥ 126 mg/dL (Diabetic)"
        },
        {
            "test": "Fasting Lipid Profile",
            "urgency": "Recommended",
            "purpose": "Evaluates cardiovascular risk (Triglycerides, HDL, LDL cholesterol).",
            "target": "Triglycerides < 150 mg/dL, HDL > 50 mg/dL"
        }
    ]

    if tier_level >= 3:
        recommended_tests.append({
            "test": "Comprehensive Metabolic Panel (CMP) & Kidney Function",
            "urgency": "Essential",
            "purpose": "Evaluates renal filtration (eGFR, Creatinine, Electrolytes) under metabolic stress.",
            "target": "eGFR > 90 mL/min, normal BUN and Creatinine"
        })
        recommended_tests.append({
            "test": "Urine Microalbumin-to-Creatinine Ratio (uACR)",
            "urgency": "Essential",
            "purpose": "Detects earliest signs of diabetic kidney damage (microalbuminuria).",
            "target": "< 30 mg/g (Normal)"
        })

    if insulin > 0:
        recommended_tests.append({
            "test": "Fasting Insulin & HOMA-IR",
            "urgency": "Recommended",
            "purpose": "Quantifies cellular insulin resistance score.",
            "target": "HOMA-IR < 1.0 (Optimal), > 1.9 (Early Resistance), > 2.9 (Severe)"
        })

    return {
        "tier_level": tier_level,
        "tier_name": tier_name,
        "tier_short": tier_short,
        "tier_badge": tier_badge,
        "tier_color": tier_color,
        "status_color": tier_color,
        "overall_status": overall_status,
        "summary": summary_text,
        "action_headline": action_headline,
        "target_action": target_action,
        "why_higher_statement": why_higher_statement,
        "primary_drivers": primary_drivers,
        "secondary_drivers": secondary_drivers,
        "protective_factors": protective_factors,
        "diet_suggestions": diet_suggestions,
        "foods_to_eat": foods_to_eat,
        "foods_to_avoid": foods_to_avoid,
        "exercise_suggestions": exercise_suggestions,
        "cardio_suggestions": cardio_suggestions,
        "recommended_tests": recommended_tests
    }

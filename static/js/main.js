/**
 * DiaPredict Pro - Interactive Health Intelligence Client Engine
 * Handles Navigation, Dynamic Biological Sex Logic, Real-Time Feedback,
 * Inline Schema Validation, and Multi-Step Scanning Animations
 */

document.addEventListener('DOMContentLoaded', function() {
    // 1. Mobile Menu Toggle
    const navToggle = document.getElementById('navToggle');
    const navMenu = document.getElementById('navMenu');

    if (navToggle && navMenu) {
        navToggle.addEventListener('click', function() {
            navMenu.classList.toggle('nav-menu-open');
            navToggle.classList.toggle('toggle-active');
        });
    }

    // 2. Initialize Gender State
    handleGenderToggle();

    // 3. Clear Inline Errors on User Input
    const inputs = document.querySelectorAll('.styled-input');
    inputs.forEach(input => {
        input.addEventListener('input', function() {
            clearFieldError(this.id);
        });
    });

    // 4. Animate Probability Number Count-Up on Result Page
    animateCountUp();

    // 5. Initialize Interactive BMI Calculator & DPF Questionnaire
    const weightEl = document.getElementById('weight_kg');
    const heightEl = document.getElementById('height_cm');
    if (weightEl && heightEl && weightEl.value && heightEl.value) {
        calculateBmiFromInputs();
    }
    if (document.getElementById('rel_none')) {
        calculateDpfFromQuestions();
    }
});

// Dynamic Biological Sex / Gender Toggle
function handleGenderToggle() {
    const maleRadio = document.getElementById('genderMale');
    const femaleRadio = document.getElementById('genderFemale');
    const pregBox = document.getElementById('pregnanciesBox');
    const pregInput = document.getElementById('pregnancies');
    const pregBadge = document.getElementById('pregnanciesFeedback');

    if (!pregBox || !pregInput) return;

    clearFieldError('gender');

    if (maleRadio && maleRadio.checked) {
        pregInput.value = 0;
        pregInput.setAttribute('readonly', 'readonly');
        pregBox.classList.add('field-disabled');
        clearFieldError('pregnancies');
        if (pregBadge) {
            pregBadge.innerText = '0 (N/A for Male)';
            pregBadge.className = 'field-feedback-badge badge-neutral';
        }
    } else if (femaleRadio && femaleRadio.checked) {
        pregInput.removeAttribute('readonly');
        pregBox.classList.remove('field-disabled');
        if (pregInput.value === '' || pregInput.value === '0') {
            pregInput.value = 1;
        }
        if (pregBadge) {
            pregBadge.innerText = 'Applies to females';
            pregBadge.className = 'field-feedback-badge';
        }
    } else {
        // Neither selected yet (No default selected)
        pregInput.removeAttribute('readonly');
        pregBox.classList.remove('field-disabled');
        if (pregBadge) {
            pregBadge.innerText = 'Select biological sex above';
            pregBadge.className = 'field-feedback-badge';
        }
    }
}

// Real-Time Visual Feedback for Glucose Input
function updateGlucoseBadge(val) {
    const badge = document.getElementById('glucoseBadge');
    if (!badge) return;

    const num = parseFloat(val);
    if (isNaN(num) || num <= 0) {
        badge.innerText = 'Enter glucose';
        badge.className = 'field-feedback-badge';
        return;
    }

    if (num < 140) {
        badge.innerText = '🟢 Normal (< 140 mg/dL)';
        badge.className = 'field-feedback-badge badge-success-chip';
    } else if (num < 200) {
        badge.innerText = '🟡 Impaired / Pre-diabetes (140–199)';
        badge.className = 'field-feedback-badge badge-warning-chip';
    } else {
        badge.innerText = '🔴 Hyperglycemia (≥ 200 mg/dL)';
        badge.className = 'field-feedback-badge badge-danger-chip';
    }
}

// Real-Time Visual Feedback for BMI Input
function updateBmiBadge(val) {
    const badge = document.getElementById('bmiBadge');
    if (!badge) return;

    const num = parseFloat(val);
    if (isNaN(num) || num <= 0) {
        badge.innerText = 'Enter weight & height';
        badge.className = 'field-feedback-badge';
        return;
    }

    if (num < 18.5) {
        badge.innerText = 'Underweight (< 18.5)';
        badge.className = 'field-feedback-badge badge-warning-chip';
    } else if (num <= 24.9) {
        badge.innerText = '🟢 Healthy Weight (18.5–24.9)';
        badge.className = 'field-feedback-badge badge-success-chip';
    } else if (num <= 29.9) {
        badge.innerText = '🟡 Overweight (25–29.9)';
        badge.className = 'field-feedback-badge badge-warning-chip';
    } else {
        badge.innerText = '🔴 Obesity Category (≥ 30)';
        badge.className = 'field-feedback-badge badge-danger-chip';
    }
}

// Interactive BMI Calculator from Weight (kg) & Height (cm)
function calculateBmiFromInputs() {
    const weightInput = document.getElementById('weight_kg');
    const heightInput = document.getElementById('height_cm');
    const display = document.getElementById('bmiDisplay');
    const hiddenBmi = document.getElementById('bmi');
    const manualBmi = document.getElementById('bmi_manual');

    if (!weightInput || !heightInput) return;

    const weight = parseFloat(weightInput.value);
    const height = parseFloat(heightInput.value);

    if (!isNaN(weight) && weight > 0 && !isNaN(height) && height > 0) {
        const heightM = height / 100;
        const bmi = weight / (heightM * heightM);
        const roundedBmi = parseFloat(bmi.toFixed(1));

        if (display) display.innerText = roundedBmi.toFixed(1);
        if (hiddenBmi) hiddenBmi.value = roundedBmi;
        if (manualBmi) manualBmi.value = roundedBmi;

        updateBmiBadge(roundedBmi);
        clearFieldError('bmi');
    } else {
        if (display) display.innerText = '—';
        if (hiddenBmi) hiddenBmi.value = '';
        if (manualBmi) manualBmi.value = '';
        const badge = document.getElementById('bmiBadge');
        if (badge) {
            badge.innerText = 'Enter weight & height';
            badge.className = 'field-feedback-badge';
        }
    }
}

function toggleBmiMode() {
    const autoWrap = document.getElementById('bmiAutoInputs');
    const directWrap = document.getElementById('bmiDirectInputWrap');
    const toggleBtn = document.getElementById('bmiModeToggleBtn');
    if (!autoWrap || !directWrap) return;

    if (directWrap.style.display === 'none') {
        directWrap.style.display = 'block';
        autoWrap.style.display = 'none';
        if (toggleBtn) toggleBtn.innerHTML = '🔄 Calculate from Weight & Height';
        const manualInput = document.getElementById('bmi_manual');
        const hiddenBmi = document.getElementById('bmi');
        if (manualInput && hiddenBmi) manualInput.value = hiddenBmi.value;
    } else {
        directWrap.style.display = 'none';
        autoWrap.style.display = 'block';
        if (toggleBtn) toggleBtn.innerHTML = '✏️ Enter BMI directly';
        calculateBmiFromInputs();
    }
}

function syncManualBmi(val) {
    const hiddenBmi = document.getElementById('bmi');
    const display = document.getElementById('bmiDisplay');
    const num = parseFloat(val);
    if (!isNaN(num)) {
        if (hiddenBmi) hiddenBmi.value = num;
        if (display) display.innerText = num.toFixed(1);
        updateBmiBadge(num);
        clearFieldError('bmi');
    }
}

// Real-Time Visual Feedback for Diabetes Pedigree Function
function updatePedigreeBadge(val) {
    const badge = document.getElementById('pedigreeBadge');
    if (!badge) return;

    const num = parseFloat(val);
    if (isNaN(num) || num <= 0) {
        badge.innerText = 'Enter or select pedigree score';
        badge.className = 'field-feedback-badge';
        return;
    }

    if (num < 0.25) {
        badge.innerText = `🟢 Low Genetic Influence (${num.toFixed(2)})`;
        badge.className = 'field-feedback-badge badge-success-chip';
    } else if (num <= 0.55) {
        badge.innerText = `🟡 Average Baseline (${num.toFixed(2)})`;
        badge.className = 'field-feedback-badge badge-warning-chip';
    } else if (num <= 0.90) {
        badge.innerText = `🟠 Elevated Hereditary Risk (${num.toFixed(2)})`;
        badge.className = 'field-feedback-badge badge-warning-chip';
    } else {
        badge.innerText = `🔴 High Hereditary Predisposition (${num.toFixed(2)})`;
        badge.className = 'field-feedback-badge badge-danger-chip';
    }
}

// Interactive Family Questionnaire for Diabetes Pedigree Function (DPF)
function calculateDpfFromQuestions() {
    const mother = document.getElementById('rel_mother')?.checked;
    const father = document.getElementById('rel_father')?.checked;
    const sibling = document.getElementById('rel_sibling')?.checked;
    const distant = document.getElementById('rel_distant')?.checked;
    const none = document.getElementById('rel_none');

    // If any relative is selected, uncheck "None"
    if ((mother || father || sibling || distant) && none && none.checked) {
        none.checked = false;
        document.getElementById('card-rel-none')?.classList.remove('is-selected');
    }

    // Highlight selected cards
    ['mother', 'father', 'sibling', 'distant', 'none'].forEach(rel => {
        const chk = document.getElementById(`rel_${rel}`);
        const card = document.getElementById(`card-rel-${rel}`);
        if (chk && card) {
            if (chk.checked) card.classList.add('is-selected');
            else card.classList.remove('is-selected');
        }
    });

    let score = 0.15; // Baseline
    const reasons = [];

    if (none && none.checked) {
        score = 0.15;
        reasons.push("No known family history");
    } else {
        if (mother && father) {
            score += 1.00;
            reasons.push("Both Parents");
        } else if (mother) {
            score += 0.40;
            reasons.push("Mother");
        } else if (father) {
            score += 0.40;
            reasons.push("Father");
        }

        if (sibling) {
            score += 0.30;
            reasons.push("Sibling(s)");
        }

        if (distant) {
            score += 0.18;
            reasons.push("Grandparent / Aunt / Uncle");
        }
    }

    if (reasons.length === 0) {
        score = 0.15;
        reasons.push("Baseline (No relatives selected)");
    }

    const roundedDpf = parseFloat(Math.min(2.42, Math.max(0.08, score)).toFixed(3));

    // Update displays and hidden input
    const display = document.getElementById('dpfScoreDisplay');
    const hiddenPed = document.getElementById('pedigree');
    const manualPed = document.getElementById('pedigree_manual');
    const reasonNote = document.getElementById('dpfReasonNote');

    if (display) display.innerText = roundedDpf.toFixed(2);
    if (hiddenPed) hiddenPed.value = roundedDpf;
    if (manualPed) manualPed.value = roundedDpf;
    if (reasonNote) reasonNote.innerText = `Derived from: ${reasons.join(' + ')}`;

    updatePedigreeBadge(roundedDpf);
    clearFieldError('pedigree');
}

function handleNoFamilyHistoryToggle(noneCheckbox) {
    if (noneCheckbox.checked) {
        ['mother', 'father', 'sibling', 'distant'].forEach(rel => {
            const chk = document.getElementById(`rel_${rel}`);
            const card = document.getElementById(`card-rel-${rel}`);
            if (chk) chk.checked = false;
            if (card) card.classList.remove('is-selected');
        });
        document.getElementById('card-rel-none')?.classList.add('is-selected');
    }
    calculateDpfFromQuestions();
}

function toggleDpfManualMode() {
    const questionsGrid = document.getElementById('familyRelativesGrid');
    const manualBox = document.getElementById('dpfManualBox');
    const toggleBtn = document.getElementById('dpfManualToggleBtn');
    if (!questionsGrid || !manualBox) return;

    if (manualBox.style.display === 'none') {
        manualBox.style.display = 'block';
        questionsGrid.style.display = 'none';
        if (toggleBtn) toggleBtn.innerHTML = '🔄 Use Family Questionnaire';
        const manualInput = document.getElementById('pedigree_manual');
        const hiddenPed = document.getElementById('pedigree');
        if (manualInput && hiddenPed) manualInput.value = hiddenPed.value;
    } else {
        manualBox.style.display = 'none';
        questionsGrid.style.display = 'grid';
        if (toggleBtn) toggleBtn.innerHTML = '✏️ Enter custom score';
        calculateDpfFromQuestions();
    }
}

function syncManualDpf(val) {
    const hiddenPed = document.getElementById('pedigree');
    const display = document.getElementById('dpfScoreDisplay');
    const num = parseFloat(val);
    if (!isNaN(num)) {
        if (hiddenPed) hiddenPed.value = num;
        if (display) display.innerText = num.toFixed(2);
        updatePedigreeBadge(num);
        clearFieldError('pedigree');
    }
}

// Inline Error Helpers (No Alert Popups)
function showFieldError(fieldId, message) {
    const input = document.getElementById(fieldId);
    const errBox = document.getElementById(`err-${fieldId}`);
    if (input) {
        input.classList.add('input-invalid');
    }
    if (errBox) {
        errBox.innerText = message;
        errBox.classList.add('visible');
    }
}

function clearFieldError(fieldId) {
    const input = document.getElementById(fieldId);
    const errBox = document.getElementById(`err-${fieldId}`);
    if (input) {
        input.classList.remove('input-invalid');
    }
    if (errBox) {
        errBox.innerText = '';
        errBox.classList.remove('visible');
    }
}

function clearAllErrors() {
    document.querySelectorAll('.field-error-text').forEach(el => {
        el.innerText = '';
        el.classList.remove('visible');
    });
    document.querySelectorAll('.input-invalid').forEach(el => {
        el.classList.remove('input-invalid');
    });
}

// Quick Test Presets
function loadLowRiskSample() {
    clearAllErrors();
    document.getElementById('patient_name').value = 'Sarah Jenkins';
    const femaleRadio = document.getElementById('genderFemale');
    if (femaleRadio) femaleRadio.checked = true;
    handleGenderToggle();

    document.getElementById('pregnancies').value = 1;
    document.getElementById('glucose').value = 85;
    updateGlucoseBadge(85);

    // Set Weight & Height -> BMI 22.5
    const weightEl = document.getElementById('weight_kg');
    const heightEl = document.getElementById('height_cm');
    if (weightEl) weightEl.value = 57;
    if (heightEl) heightEl.value = 159;
    calculateBmiFromInputs();

    document.getElementById('blood_pressure').value = 66;
    document.getElementById('skin_thickness').value = 23;
    document.getElementById('insulin').value = 75;

    // Family History Questionnaire -> No family history
    const noneBox = document.getElementById('rel_none');
    if (noneBox) {
        noneBox.checked = true;
        handleNoFamilyHistoryToggle(noneBox);
    }
    document.getElementById('pedigree').value = 0.167;
    updatePedigreeBadge(0.167);

    document.getElementById('age').value = 24;
    pulseInputs();
}

function loadHighRiskSample() {
    clearAllErrors();
    document.getElementById('patient_name').value = 'Maria Gonzalez';
    const femaleRadio = document.getElementById('genderFemale');
    if (femaleRadio) femaleRadio.checked = true;
    handleGenderToggle();

    document.getElementById('pregnancies').value = 6;
    document.getElementById('glucose').value = 168;
    updateGlucoseBadge(168);

    // Set Weight & Height -> BMI 37.8
    const weightEl = document.getElementById('weight_kg');
    const heightEl = document.getElementById('height_cm');
    if (weightEl) weightEl.value = 97;
    if (heightEl) heightEl.value = 160;
    calculateBmiFromInputs();

    document.getElementById('blood_pressure').value = 78;
    document.getElementById('skin_thickness').value = 35;
    document.getElementById('insulin').value = 210;

    // Family History Questionnaire -> Father + Sibling
    if (document.getElementById('rel_none')) document.getElementById('rel_none').checked = false;
    if (document.getElementById('rel_father')) document.getElementById('rel_father').checked = true;
    if (document.getElementById('rel_sibling')) document.getElementById('rel_sibling').checked = true;
    calculateDpfFromQuestions();
    document.getElementById('pedigree').value = 0.725;
    updatePedigreeBadge(0.725);

    document.getElementById('age').value = 52;
    pulseInputs();
}

function loadMaleSample() {
    clearAllErrors();
    document.getElementById('patient_name').value = 'Robert Davis';
    const maleRadio = document.getElementById('genderMale');
    if (maleRadio) maleRadio.checked = true;
    handleGenderToggle();

    document.getElementById('pregnancies').value = 0;
    document.getElementById('glucose').value = 145;
    updateGlucoseBadge(145);

    // Set Weight & Height -> BMI 29.4
    const weightEl = document.getElementById('weight_kg');
    const heightEl = document.getElementById('height_cm');
    if (weightEl) weightEl.value = 85;
    if (heightEl) heightEl.value = 170;
    calculateBmiFromInputs();

    document.getElementById('blood_pressure').value = 82;
    document.getElementById('skin_thickness').value = 0;
    document.getElementById('insulin').value = 0;

    // Family History Questionnaire -> Grandparent
    if (document.getElementById('rel_none')) document.getElementById('rel_none').checked = false;
    if (document.getElementById('rel_distant')) document.getElementById('rel_distant').checked = true;
    calculateDpfFromQuestions();
    document.getElementById('pedigree').value = 0.38;
    updatePedigreeBadge(0.38);

    document.getElementById('age').value = 48;
    pulseInputs();
}

function pulseInputs() {
    const inputs = document.querySelectorAll('.styled-input');
    inputs.forEach(input => {
        input.style.transition = 'box-shadow 0.4s ease, border-color 0.4s ease';
        input.style.borderColor = '#3b82f6';
        input.style.boxShadow = '0 0 0 4px rgba(59, 130, 246, 0.25)';
        setTimeout(() => {
            input.style.borderColor = '';
            input.style.boxShadow = '';
        }, 500);
    });
}

// Client-Side Inline Validation and Animated Prediction Overlay
function handleFormSubmit(event) {
    clearAllErrors();

    const form = document.getElementById('assessmentForm');
    const name = document.getElementById('patient_name').value.trim();
    const glucose = parseFloat(document.getElementById('glucose').value);
    const bmi = parseFloat(document.getElementById('bmi').value);
    const bp = parseFloat(document.getElementById('blood_pressure').value);
    const age = parseInt(document.getElementById('age').value);
    const pedigree = parseFloat(document.getElementById('pedigree').value);
    const pregInput = document.getElementById('pregnancies');
    const pregnancies = pregInput ? parseInt(pregInput.value) : 0;
    const isFemale = document.getElementById('genderFemale')?.checked;
    const isMale = document.getElementById('genderMale')?.checked;

    let hasError = false;
    let firstInvalidField = null;

    function markError(fieldId, msg) {
        showFieldError(fieldId, msg);
        hasError = true;
        if (!firstInvalidField) {
            firstInvalidField = document.getElementById(fieldId) || document.getElementById('genderFemale');
        }
    }

    // 1. Biological Sex (Required, no default selected)
    if (!isFemale && !isMale) {
        markError('gender', 'Please select biological sex (Female or Male).');
    }

    // 2. Patient Name (Optional for estimation; 2–100 chars if provided)
    if (name.length > 0 && name.length < 2) {
        markError('patient_name', 'Patient name must be at least 2 characters.');
    } else if (name.length > 100) {
        markError('patient_name', 'Patient name cannot exceed 100 characters.');
    }

    // 3. Pregnancies (if female, 0–17)
    if (isFemale) {
        if (isNaN(pregnancies) || pregnancies < 0 || pregnancies > 17) {
            markError('pregnancies', 'Pregnancies must be a whole number between 0 and 17.');
        }
    }

    // 3. Plasma Glucose (1–300 mg/dL)
    if (isNaN(glucose) || glucose < 1 || glucose > 300) {
        markError('glucose', 'Enter a valid glucose reading between 1 and 300 mg/dL (2-hour OGTT).');
    }

    // 4. Body Mass Index (10.0–67.1 kg/m²)
    if (isNaN(bmi) || bmi < 10.0 || bmi > 67.1) {
        const weightVal = document.getElementById('weight_kg')?.value;
        const heightVal = document.getElementById('height_cm')?.value;
        if (!weightVal || !heightVal) {
            markError('bmi', 'Please enter your weight and height to calculate BMI (or enter BMI directly).');
            if (!firstInvalidField) {
                firstInvalidField = !weightVal ? document.getElementById('weight_kg') : document.getElementById('height_cm');
            }
        } else {
            markError('bmi', 'Enter a valid Body Mass Index between 10.0 and 67.1 kg/m².');
        }
    }

    // 5. Diastolic Blood Pressure (1–122 mmHg)
    if (isNaN(bp) || bp < 1 || bp > 122) {
        markError('blood_pressure', 'Enter a valid diastolic blood pressure between 1 and 122 mmHg.');
    }

    // 6. Serum Insulin (1–846 μU/mL, or 0 if unmeasured)
    const insulinVal = document.getElementById('insulin')?.value.trim();
    if (insulinVal !== '' && insulinVal !== '0') {
        const ins = parseFloat(insulinVal);
        if (isNaN(ins) || ins < 1 || ins > 846) {
            markError('insulin', 'Enter a valid insulin level between 1 and 846 μU/mL (or 0 if unmeasured).');
        }
    }

    // 7. Triceps Skinfold (1–99 mm, or 0 if unmeasured)
    const skinVal = document.getElementById('skin_thickness')?.value.trim();
    if (skinVal !== '' && skinVal !== '0') {
        const skin = parseFloat(skinVal);
        if (isNaN(skin) || skin < 1 || skin > 99) {
            markError('skin_thickness', 'Enter a valid triceps skinfold between 1 and 99 mm (or 0 if unmeasured).');
        }
    }

    // 8. Patient Age (21–81 years; Pima calibration cohort)
    if (isNaN(age) || age < 21 || age > 81) {
        markError('age', 'Enter a valid patient age between 21 and 81 years (cohort boundary).');
    }

    // 9. Diabetes Pedigree Function (0.08–2.42)
    if (isNaN(pedigree) || pedigree < 0.08 || pedigree > 2.42) {
        markError('pedigree', 'Enter a valid pedigree score between 0.08 and 2.42 (or click a family preset).');
    }

    // If validation fails, halt submission and smoothly scroll to first invalid field
    if (hasError) {
        event.preventDefault();
        if (firstInvalidField) {
            firstInvalidField.scrollIntoView({ behavior: 'smooth', block: 'center' });
            firstInvalidField.focus();
        }
        return false;
    }

    // Trigger Multi-Step Scanning Animation Overlay
    event.preventDefault();
    const overlay = document.getElementById('analyzingOverlay');
    const statusText = document.getElementById('analyzingStatusText');
    const progressBar = document.getElementById('analyzingProgressBar');

    if (overlay && statusText && progressBar) {
        overlay.classList.add('overlay-active');
        progressBar.style.width = '15%';
        statusText.innerText = "Ingesting clinical measurements & demographic profile...";

        setTimeout(() => {
            statusText.innerText = "Cross-referencing metabolic indicators with Random Forest engine...";
            progressBar.style.width = '45%';
        }, 400);

        setTimeout(() => {
            statusText.innerText = "Evaluating oral glucose tolerance & insulin sensitivity...";
            progressBar.style.width = '75%';
        }, 900);

        setTimeout(() => {
            statusText.innerText = "Synthesizing personalized nutrition & GLUT4 clearance protocol...";
            progressBar.style.width = '95%';
        }, 1400);

        setTimeout(() => {
            progressBar.style.width = '100%';
            form.submit();
        }, 1800);
    } else {
        form.submit();
    }

    return true;
}

// Animate Result Score Count-Up on Result Page
function animateCountUp() {
    const counter = document.querySelector('.animate-count');
    if (!counter) return;

    const targetText = counter.innerText.replace('%', '').trim();
    const target = parseFloat(targetText);
    if (isNaN(target)) return;

    let current = 0;
    const duration = 1200; // ms
    const stepTime = 20;
    const steps = duration / stepTime;
    const increment = target / steps;

    const timer = setInterval(() => {
        current += increment;
        if (current >= target) {
            current = target;
            clearInterval(timer);
        }
        counter.innerText = current.toFixed(1) + '%';
    }, stepTime);
}

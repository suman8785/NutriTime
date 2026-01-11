import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useDispatch, useSelector } from 'react-redux';
import { AppDispatch, RootState } from '../store';
import api from '../services/api';
import { fetchCurrentUser } from '../store/slices/authSlice';

interface Disease {
    code: string;
    name: string;
    description: string;
}

const DISEASES: Disease[] = [
    { code: 'diabetes_type1', name: 'Diabetes Type 1', description: 'Insulin-dependent diabetes' },
    { code: 'diabetes_type2', name: 'Diabetes Type 2', description: 'Diet and lifestyle related' },
    { code: 'thyroid_hypothyroid', name: 'Hypothyroidism', description: 'Underactive thyroid' },
    { code: 'thyroid_hyperthyroid', name: 'Hyperthyroidism', description: 'Overactive thyroid' },
    { code: 'pcod', name: 'PCOD/PCOS', description: 'Polycystic ovarian syndrome' },
    { code: 'ibs', name: 'IBS', description: 'Irritable bowel syndrome' },
    { code: 'anemia', name: 'Anemia', description: 'Low iron/hemoglobin' },
    { code: 'high_bp', name: 'Hypertension', description: 'High blood pressure' },
    { code: 'low_bp', name: 'Hypotension', description: 'Low blood pressure' },
    { code: 'fatty_liver', name: 'Fatty Liver', description: 'Non-alcoholic fatty liver' },
    { code: 'jaundice', name: 'Jaundice', description: 'Liver condition' },
];

const DIETARY_OPTIONS = [
    { value: 'vegetarian', label: 'Vegetarian' },
    { value: 'non_vegetarian', label: 'Non-Vegetarian' },
    { value: 'eggetarian', label: 'Eggetarian' },
    { value: 'vegan', label: 'Vegan' },
];

function Onboarding() {
    const dispatch = useDispatch<AppDispatch>();
    const navigate = useNavigate();
    const { user } = useSelector((state: RootState) => state.auth);

    const [step, setStep] = useState(1);
    const [isLoading, setIsLoading] = useState(false);
    const [error, setError] = useState('');

    // Profile data
    const [birthDate, setBirthDate] = useState('');
    const [gender, setGender] = useState('');
    const [weight, setWeight] = useState('');
    const [height, setHeight] = useState('');

    // Health conditions
    const [selectedDiseases, setSelectedDiseases] = useState<string[]>([]);

    // Preferences
    const [dietary, setDietary] = useState('vegetarian');
    const [allergies, setAllergies] = useState<string[]>([]);
    const [allergyInput, setAllergyInput] = useState('');

    // Schedule
    const [wakeTime, setWakeTime] = useState('06:30');
    const [sleepTime, setSleepTime] = useState('22:30');

    const totalSteps = 5;

    const toggleDisease = (code: string) => {
        if (selectedDiseases.includes(code)) {
            setSelectedDiseases(selectedDiseases.filter(d => d !== code));
        } else {
            setSelectedDiseases([...selectedDiseases, code]);
        }
    };

    const addAllergy = () => {
        const trimmed = allergyInput.trim();
        if (trimmed && !allergies.includes(trimmed)) {
            setAllergies([...allergies, trimmed]);
            setAllergyInput('');
        }
    };

    const removeAllergy = (allergy: string) => {
        setAllergies(allergies.filter(a => a !== allergy));
    };

    const canProceed = () => {
        switch (step) {
            case 1: return true;
            case 2: return birthDate && gender;
            case 3: return selectedDiseases.length > 0;
            case 4: return dietary !== '';
            case 5: return wakeTime && sleepTime;
            default: return false;
        }
    };

    const handleComplete = async () => {
        setIsLoading(true);
        setError('');

        try {
            const payload = {
                date_of_birth: birthDate,
                gender: gender,
                weight_kg: weight ? parseFloat(weight) : null,
                height_cm: height ? parseFloat(height) : null,
                diseases: selectedDiseases,
                dietary_preference: dietary,
                allergies: allergies,
                wake_up_time: wakeTime,
                sleep_time: sleepTime,
            };

            await api.post('/users/me/onboarding/complete', payload);

            // Fetch updated user to get is_onboarded status
            await dispatch(fetchCurrentUser());

            navigate('/dashboard');
        } catch (err: any) {
            setError(err.response?.data?.detail || 'Failed to complete setup. Please try again.');
        } finally {
            setIsLoading(false);
        }
    };

    return (
        <div className="onboarding">
            {/* Progress */}
            <div className="progress-header">
                <div className="progress-track">
                    <div
                        className="progress-fill"
                        style={{ width: `${(step / totalSteps) * 100}%` }}
                    />
                </div>
                <span className="progress-text">Step {step} of {totalSteps}</span>
            </div>

            <div className="onboarding-content">
                {/* Step 1: Welcome */}
                {step === 1 && (
                    <div className="step-card">
                        <div className="step-header">
                            <h1>Welcome to NutriTime</h1>
                            <p>Let's personalize your diet plan. This takes about 2 minutes.</p>
                        </div>

                        <div className="features-list">
                            <div className="feature-row">
                                <svg className="feature-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                                    <path d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                                </svg>
                                <span>Disease-specific meal timing</span>
                            </div>
                            <div className="feature-row">
                                <svg className="feature-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                                    <path d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                                </svg>
                                <span>Dynamic meal schedule based on your routine</span>
                            </div>
                            <div className="feature-row">
                                <svg className="feature-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                                    <path d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
                                </svg>
                                <span>Track your health score</span>
                            </div>
                        </div>
                    </div>
                )}

                {/* Step 2: Profile */}
                {step === 2 && (
                    <div className="step-card">
                        <div className="step-header">
                            <h2>Your Profile</h2>
                            <p>This helps us calculate your nutritional needs</p>
                        </div>

                        <div className="form-grid">
                            <div className="form-field">
                                <label>Date of Birth *</label>
                                <input
                                    type="date"
                                    value={birthDate}
                                    onChange={(e) => setBirthDate(e.target.value)}
                                    max={new Date().toISOString().split('T')[0]}
                                />
                            </div>

                            <div className="form-field">
                                <label>Gender *</label>
                                <div className="radio-group">
                                    {['male', 'female', 'other'].map(g => (
                                        <label key={g} className={`radio-option ${gender === g ? 'selected' : ''}`}>
                                            <input
                                                type="radio"
                                                name="gender"
                                                value={g}
                                                checked={gender === g}
                                                onChange={(e) => setGender(e.target.value)}
                                            />
                                            <span>{g.charAt(0).toUpperCase() + g.slice(1)}</span>
                                        </label>
                                    ))}
                                </div>
                            </div>

                            <div className="form-field">
                                <label>Weight (kg) - Optional</label>
                                <input
                                    type="number"
                                    placeholder="e.g., 65"
                                    value={weight}
                                    onChange={(e) => setWeight(e.target.value)}
                                    min="30"
                                    max="300"
                                />
                            </div>

                            <div className="form-field">
                                <label>Height (cm) - Optional</label>
                                <input
                                    type="number"
                                    placeholder="e.g., 165"
                                    value={height}
                                    onChange={(e) => setHeight(e.target.value)}
                                    min="100"
                                    max="250"
                                />
                            </div>
                        </div>
                    </div>
                )}

                {/* Step 3: Health Conditions */}
                {step === 3 && (
                    <div className="step-card">
                        <div className="step-header">
                            <h2>Health Conditions</h2>
                            <p>Select all that apply. We'll optimize your meal timing accordingly.</p>
                        </div>

                        <div className="disease-grid">
                            {DISEASES.map((disease) => (
                                <button
                                    key={disease.code}
                                    type="button"
                                    className={`disease-card ${selectedDiseases.includes(disease.code) ? 'selected' : ''}`}
                                    onClick={() => toggleDisease(disease.code)}
                                >
                                    <span className="disease-name">{disease.name}</span>
                                    <span className="disease-desc">{disease.description}</span>
                                    {selectedDiseases.includes(disease.code) && (
                                        <svg className="check-icon" viewBox="0 0 24 24" fill="currentColor">
                                            <path d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                                        </svg>
                                    )}
                                </button>
                            ))}
                        </div>

                        {selectedDiseases.length === 0 && (
                            <p className="hint-text">Please select at least one condition</p>
                        )}
                    </div>
                )}

                {/* Step 4: Diet Preferences */}
                {step === 4 && (
                    <div className="step-card">
                        <div className="step-header">
                            <h2>Diet Preferences</h2>
                            <p>We'll customize food recommendations based on your preference</p>
                        </div>

                        <div className="dietary-grid">
                            {DIETARY_OPTIONS.map((option) => (
                                <button
                                    key={option.value}
                                    type="button"
                                    className={`dietary-option ${dietary === option.value ? 'selected' : ''}`}
                                    onClick={() => setDietary(option.value)}
                                >
                                    {option.label}
                                </button>
                            ))}
                        </div>

                        <div className="allergy-section">
                            <label>Food Allergies (Optional)</label>
                            <div className="allergy-input-row">
                                <input
                                    type="text"
                                    placeholder="e.g., Peanuts, Gluten"
                                    value={allergyInput}
                                    onChange={(e) => setAllergyInput(e.target.value)}
                                    onKeyPress={(e) => e.key === 'Enter' && addAllergy()}
                                />
                                <button type="button" onClick={addAllergy} className="btn-add">Add</button>
                            </div>
                            {allergies.length > 0 && (
                                <div className="allergy-tags">
                                    {allergies.map((allergy) => (
                                        <span key={allergy} className="allergy-tag">
                                            {allergy}
                                            <button type="button" onClick={() => removeAllergy(allergy)}>×</button>
                                        </span>
                                    ))}
                                </div>
                            )}
                        </div>
                    </div>
                )}

                {/* Step 5: Schedule */}
                {step === 5 && (
                    <div className="step-card">
                        <div className="step-header">
                            <h2>Your Daily Schedule</h2>
                            <p>We'll generate optimal meal times based on when you wake up and sleep</p>
                        </div>

                        <div className="schedule-inputs">
                            <div className="schedule-field">
                                <label>
                                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                                        <circle cx="12" cy="12" r="5" />
                                        <path d="M12 1v2m0 18v2M4.22 4.22l1.42 1.42m12.72 12.72l1.42 1.42M1 12h2m18 0h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42" />
                                    </svg>
                                    Wake-up Time
                                </label>
                                <input
                                    type="time"
                                    value={wakeTime}
                                    onChange={(e) => setWakeTime(e.target.value)}
                                />
                            </div>

                            <div className="schedule-field">
                                <label>
                                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                                        <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z" />
                                    </svg>
                                    Sleep Time
                                </label>
                                <input
                                    type="time"
                                    value={sleepTime}
                                    onChange={(e) => setSleepTime(e.target.value)}
                                />
                            </div>
                        </div>

                        <div className="summary-section">
                            <h3>Summary</h3>
                            <div className="summary-grid">
                                <div className="summary-item">
                                    <span className="summary-label">Conditions</span>
                                    <span className="summary-value">
                                        {selectedDiseases.map(d => DISEASES.find(dd => dd.code === d)?.name).join(', ')}
                                    </span>
                                </div>
                                <div className="summary-item">
                                    <span className="summary-label">Diet</span>
                                    <span className="summary-value">
                                        {DIETARY_OPTIONS.find(o => o.value === dietary)?.label}
                                    </span>
                                </div>
                                {allergies.length > 0 && (
                                    <div className="summary-item">
                                        <span className="summary-label">Allergies</span>
                                        <span className="summary-value">{allergies.join(', ')}</span>
                                    </div>
                                )}
                            </div>
                        </div>

                        {error && (
                            <div className="error-message">{error}</div>
                        )}
                    </div>
                )}
            </div>

            {/* Navigation */}
            <div className="nav-buttons">
                {step > 1 && (
                    <button
                        type="button"
                        className="btn-secondary"
                        onClick={() => setStep(step - 1)}
                        disabled={isLoading}
                    >
                        Back
                    </button>
                )}

                {step < totalSteps ? (
                    <button
                        type="button"
                        className="btn-primary"
                        onClick={() => setStep(step + 1)}
                        disabled={!canProceed()}
                    >
                        Continue
                    </button>
                ) : (
                    <button
                        type="button"
                        className="btn-primary"
                        onClick={handleComplete}
                        disabled={isLoading || !canProceed()}
                    >
                        {isLoading ? 'Creating your plan...' : 'Complete Setup'}
                    </button>
                )}
            </div>

            <style>{`
                .onboarding {
                    min-height: 100vh;
                    display: flex;
                    flex-direction: column;
                    background: #F9FAFB;
                }
                
                .progress-header {
                    padding: 1.5rem 2rem;
                    background: white;
                    border-bottom: 1px solid #E5E7EB;
                    display: flex;
                    align-items: center;
                    gap: 1rem;
                }
                
                .progress-track {
                    flex: 1;
                    height: 6px;
                    background: #E5E7EB;
                    border-radius: 3px;
                    overflow: hidden;
                }
                
                .progress-fill {
                    height: 100%;
                    background: #0D9488;
                    transition: width 0.3s ease;
                }
                
                .progress-text {
                    font-size: 0.875rem;
                    color: #6B7280;
                    white-space: nowrap;
                }
                
                .onboarding-content {
                    flex: 1;
                    padding: 2rem;
                    max-width: 640px;
                    margin: 0 auto;
                    width: 100%;
                }
                
                .step-card {
                    background: white;
                    border-radius: 0.75rem;
                    padding: 2rem;
                    box-shadow: 0 1px 3px rgba(0,0,0,0.1);
                }
                
                .step-header {
                    margin-bottom: 2rem;
                }
                
                .step-header h1, .step-header h2 {
                    font-size: 1.5rem;
                    font-weight: 600;
                    color: #111827;
                    margin: 0 0 0.5rem;
                }
                
                .step-header p {
                    color: #6B7280;
                    margin: 0;
                }
                
                .features-list {
                    display: flex;
                    flex-direction: column;
                    gap: 1rem;
                }
                
                .feature-row {
                    display: flex;
                    align-items: center;
                    gap: 0.75rem;
                    padding: 1rem;
                    background: #F0FDFA;
                    border-radius: 0.5rem;
                    color: #0D9488;
                }
                
                .feature-icon {
                    width: 24px;
                    height: 24px;
                    flex-shrink: 0;
                }
                
                .form-grid {
                    display: grid;
                    gap: 1.25rem;
                }
                
                .form-field {
                    display: flex;
                    flex-direction: column;
                    gap: 0.5rem;
                }
                
                .form-field label {
                    font-size: 0.875rem;
                    font-weight: 500;
                    color: #374151;
                }
                
                .form-field input[type="date"],
                .form-field input[type="number"],
                .form-field input[type="text"],
                .form-field input[type="time"] {
                    padding: 0.75rem 1rem;
                    border: 1px solid #D1D5DB;
                    border-radius: 0.5rem;
                    font-size: 1rem;
                    color: #111827;
                }
                
                .form-field input:focus {
                    outline: none;
                    border-color: #0D9488;
                    box-shadow: 0 0 0 3px rgba(13,148,136,0.1);
                }
                
                .radio-group {
                    display: flex;
                    gap: 0.75rem;
                }
                
                .radio-option {
                    flex: 1;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    padding: 0.75rem;
                    border: 1px solid #D1D5DB;
                    border-radius: 0.5rem;
                    cursor: pointer;
                    transition: all 0.15s ease;
                }
                
                .radio-option input {
                    display: none;
                }
                
                .radio-option.selected {
                    border-color: #0D9488;
                    background: #F0FDFA;
                    color: #0D9488;
                }
                
                .disease-grid {
                    display: grid;
                    grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
                    gap: 0.75rem;
                }
                
                .disease-card {
                    position: relative;
                    display: flex;
                    flex-direction: column;
                    align-items: flex-start;
                    padding: 1rem;
                    background: white;
                    border: 1px solid #E5E7EB;
                    border-radius: 0.5rem;
                    cursor: pointer;
                    text-align: left;
                    transition: all 0.15s ease;
                }
                
                .disease-card:hover {
                    border-color: #0D9488;
                }
                
                .disease-card.selected {
                    border-color: #0D9488;
                    background: #F0FDFA;
                }
                
                .disease-name {
                    font-weight: 500;
                    color: #111827;
                    margin-bottom: 0.25rem;
                }
                
                .disease-desc {
                    font-size: 0.75rem;
                    color: #6B7280;
                }
                
                .check-icon {
                    position: absolute;
                    top: 0.5rem;
                    right: 0.5rem;
                    width: 20px;
                    height: 20px;
                    color: #0D9488;
                }
                
                .hint-text {
                    color: #EAB308;
                    font-size: 0.875rem;
                    margin-top: 1rem;
                    text-align: center;
                }
                
                .dietary-grid {
                    display: grid;
                    grid-template-columns: repeat(2, 1fr);
                    gap: 0.75rem;
                    margin-bottom: 2rem;
                }
                
                .dietary-option {
                    padding: 1rem;
                    background: white;
                    border: 1px solid #E5E7EB;
                    border-radius: 0.5rem;
                    cursor: pointer;
                    font-size: 0.9375rem;
                    font-weight: 500;
                    color: #374151;
                    transition: all 0.15s ease;
                }
                
                .dietary-option.selected {
                    border-color: #0D9488;
                    background: #F0FDFA;
                    color: #0D9488;
                }
                
                .allergy-section label {
                    display: block;
                    font-size: 0.875rem;
                    font-weight: 500;
                    color: #374151;
                    margin-bottom: 0.5rem;
                }
                
                .allergy-input-row {
                    display: flex;
                    gap: 0.5rem;
                }
                
                .allergy-input-row input {
                    flex: 1;
                    padding: 0.75rem 1rem;
                    border: 1px solid #D1D5DB;
                    border-radius: 0.5rem;
                }
                
                .allergy-input-row input:focus {
                    outline: none;
                    border-color: #0D9488;
                }
                
                .btn-add {
                    padding: 0.75rem 1rem;
                    background: #F3F4F6;
                    border: 1px solid #D1D5DB;
                    border-radius: 0.5rem;
                    cursor: pointer;
                    color: #374151;
                    font-weight: 500;
                }
                
                .btn-add:hover {
                    background: #E5E7EB;
                }
                
                .allergy-tags {
                    display: flex;
                    flex-wrap: wrap;
                    gap: 0.5rem;
                    margin-top: 0.75rem;
                }
                
                .allergy-tag {
                    display: flex;
                    align-items: center;
                    gap: 0.375rem;
                    padding: 0.375rem 0.75rem;
                    background: #F3F4F6;
                    border-radius: 9999px;
                    font-size: 0.875rem;
                    color: #374151;
                }
                
                .allergy-tag button {
                    background: none;
                    border: none;
                    cursor: pointer;
                    color: #9CA3AF;
                    font-size: 1rem;
                    line-height: 1;
                }
                
                .allergy-tag button:hover {
                    color: #EF4444;
                }
                
                .schedule-inputs {
                    display: grid;
                    grid-template-columns: repeat(2, 1fr);
                    gap: 1.5rem;
                    margin-bottom: 2rem;
                }
                
                .schedule-field label {
                    display: flex;
                    align-items: center;
                    gap: 0.5rem;
                    font-size: 0.875rem;
                    font-weight: 500;
                    color: #374151;
                    margin-bottom: 0.5rem;
                }
                
                .schedule-field label svg {
                    width: 18px;
                    height: 18px;
                    color: #0D9488;
                }
                
                .schedule-field input {
                    width: 100%;
                    padding: 0.75rem 1rem;
                    border: 1px solid #D1D5DB;
                    border-radius: 0.5rem;
                    font-size: 1rem;
                }
                
                .schedule-field input:focus {
                    outline: none;
                    border-color: #0D9488;
                }
                
                .summary-section {
                    background: #F9FAFB;
                    border-radius: 0.5rem;
                    padding: 1.25rem;
                }
                
                .summary-section h3 {
                    font-size: 0.875rem;
                    font-weight: 600;
                    color: #374151;
                    margin: 0 0 1rem;
                }
                
                .summary-grid {
                    display: flex;
                    flex-direction: column;
                    gap: 0.75rem;
                }
                
                .summary-item {
                    display: flex;
                    justify-content: space-between;
                    font-size: 0.875rem;
                }
                
                .summary-label {
                    color: #6B7280;
                }
                
                .summary-value {
                    color: #111827;
                    font-weight: 500;
                    text-align: right;
                    max-width: 60%;
                }
                
                .error-message {
                    margin-top: 1rem;
                    padding: 0.875rem;
                    background: #FEF2F2;
                    border: 1px solid #FECACA;
                    border-radius: 0.5rem;
                    color: #B91C1C;
                    font-size: 0.875rem;
                }
                
                .nav-buttons {
                    display: flex;
                    justify-content: space-between;
                    gap: 1rem;
                    padding: 1.5rem 2rem;
                    background: white;
                    border-top: 1px solid #E5E7EB;
                    max-width: 640px;
                    margin: 0 auto;
                    width: 100%;
                }
                
                .btn-primary, .btn-secondary {
                    padding: 0.875rem 1.5rem;
                    border-radius: 0.5rem;
                    font-size: 0.9375rem;
                    font-weight: 600;
                    cursor: pointer;
                    transition: all 0.15s ease;
                    min-width: 120px;
                }
                
                .btn-primary {
                    background: #0D9488;
                    color: white;
                    border: none;
                    margin-left: auto;
                }
                
                .btn-primary:hover:not(:disabled) {
                    background: #0F766E;
                }
                
                .btn-primary:disabled {
                    opacity: 0.5;
                    cursor: not-allowed;
                }
                
                .btn-secondary {
                    background: white;
                    color: #374151;
                    border: 1px solid #D1D5DB;
                }
                
                .btn-secondary:hover:not(:disabled) {
                    background: #F9FAFB;
                }
            `}</style>
        </div>
    );
}

export default Onboarding;

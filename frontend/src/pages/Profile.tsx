import { useState, useEffect } from 'react';
import { useSelector, useDispatch } from 'react-redux';
import { RootState, AppDispatch } from '../store';
import api from '../services/api';
import { fetchCurrentUser } from '../store/slices/authSlice';

const DISEASES = [
    { code: 'diabetes_type1', name: 'Diabetes Type 1' },
    { code: 'diabetes_type2', name: 'Diabetes Type 2' },
    { code: 'thyroid_hypothyroid', name: 'Hypothyroidism' },
    { code: 'thyroid_hyperthyroid', name: 'Hyperthyroidism' },
    { code: 'pcod', name: 'PCOD/PCOS' },
    { code: 'ibs', name: 'IBS' },
    { code: 'anemia', name: 'Anemia' },
    { code: 'high_bp', name: 'Hypertension' },
    { code: 'low_bp', name: 'Hypotension' },
    { code: 'fatty_liver', name: 'Fatty Liver' },
    { code: 'jaundice', name: 'Jaundice' },
];

const DIETARY_OPTIONS = [
    { value: 'vegetarian', label: 'Vegetarian' },
    { value: 'non_vegetarian', label: 'Non-Vegetarian' },
    { value: 'eggetarian', label: 'Eggetarian' },
    { value: 'vegan', label: 'Vegan' },
];

function Profile() {
    const dispatch = useDispatch<AppDispatch>();
    const { user } = useSelector((state: RootState) => state.auth);

    const [isEditing, setIsEditing] = useState(false);
    const [isSaving, setIsSaving] = useState(false);
    const [message, setMessage] = useState({ type: '', text: '' });

    // Form state
    const [formData, setFormData] = useState({
        full_name: '',
        date_of_birth: '',
        gender: '',
        weight_kg: '',
        height_cm: '',
        activity_level: 'moderate',
    });

    const [preferences, setPreferences] = useState({
        dietary_preference: 'vegetarian',
        allergies: [] as string[],
        wake_up_time: '06:30',
        sleep_time: '22:30',
    });

    const [selectedDiseases, setSelectedDiseases] = useState<string[]>([]);
    const [allergyInput, setAllergyInput] = useState('');

    // Load user data
    useEffect(() => {
        if (user) {
            setFormData({
                full_name: user.full_name || '',
                date_of_birth: user.date_of_birth ? user.date_of_birth.split('T')[0] : '',
                gender: user.gender || '',
                weight_kg: user.weight_kg?.toString() || '',
                height_cm: user.height_cm?.toString() || '',
                activity_level: user.activity_level || 'moderate',
            });

            setPreferences({
                dietary_preference: user.preferences?.dietary_preference || 'vegetarian',
                allergies: user.preferences?.allergies || [],
                wake_up_time: user.preferences?.wake_up_time || '06:30',
                sleep_time: user.preferences?.sleep_time || '22:30',
            });

            setSelectedDiseases(user.diseases?.map((d: any) => d.disease_type) || []);
        }
    }, [user]);

    const handleSave = async () => {
        setIsSaving(true);
        setMessage({ type: '', text: '' });

        try {
            // Update basic profile
            await api.patch('/users/me', {
                full_name: formData.full_name,
                date_of_birth: formData.date_of_birth || null,
                gender: formData.gender || null,
                weight_kg: formData.weight_kg ? parseFloat(formData.weight_kg) : null,
                height_cm: formData.height_cm ? parseFloat(formData.height_cm) : null,
                activity_level: formData.activity_level,
            });

            // Update preferences
            await api.put('/users/me/preferences', {
                dietary_preference: preferences.dietary_preference,
                allergies: preferences.allergies,
                wake_up_time: preferences.wake_up_time,
                sleep_time: preferences.sleep_time,
                notification_enabled: true,
                email_notifications: true,
                push_notifications: true,
            });

            // Refresh user data
            await dispatch(fetchCurrentUser());

            setMessage({ type: 'success', text: 'Profile updated successfully!' });
            setIsEditing(false);
        } catch (error: any) {
            setMessage({ type: 'error', text: error.response?.data?.detail || 'Failed to update profile' });
        } finally {
            setIsSaving(false);
        }
    };

    const addAllergy = () => {
        const trimmed = allergyInput.trim();
        if (trimmed && !preferences.allergies.includes(trimmed)) {
            setPreferences({ ...preferences, allergies: [...preferences.allergies, trimmed] });
            setAllergyInput('');
        }
    };

    const removeAllergy = (allergy: string) => {
        setPreferences({
            ...preferences,
            allergies: preferences.allergies.filter(a => a !== allergy)
        });
    };

    const calculateAge = (dob: string) => {
        if (!dob) return null;
        const birth = new Date(dob);
        const today = new Date();
        let age = today.getFullYear() - birth.getFullYear();
        const monthDiff = today.getMonth() - birth.getMonth();
        if (monthDiff < 0 || (monthDiff === 0 && today.getDate() < birth.getDate())) {
            age--;
        }
        return age;
    };

    return (
        <div className="profile-page">
            <div className="page-header">
                <h1>Profile</h1>
                {!isEditing ? (
                    <button className="btn-edit" onClick={() => setIsEditing(true)}>
                        Edit Profile
                    </button>
                ) : (
                    <div className="header-actions">
                        <button className="btn-cancel" onClick={() => setIsEditing(false)} disabled={isSaving}>
                            Cancel
                        </button>
                        <button className="btn-save" onClick={handleSave} disabled={isSaving}>
                            {isSaving ? 'Saving...' : 'Save Changes'}
                        </button>
                    </div>
                )}
            </div>

            {message.text && (
                <div className={`message ${message.type}`}>
                    {message.text}
                </div>
            )}

            <div className="profile-grid">
                {/* Basic Info */}
                <div className="profile-card">
                    <h2>Basic Information</h2>

                    <div className="field">
                        <label>Full Name</label>
                        {isEditing ? (
                            <input
                                type="text"
                                value={formData.full_name}
                                onChange={(e) => setFormData({ ...formData, full_name: e.target.value })}
                            />
                        ) : (
                            <span className="value">{formData.full_name || '-'}</span>
                        )}
                    </div>

                    <div className="field">
                        <label>Date of Birth</label>
                        {isEditing ? (
                            <input
                                type="date"
                                value={formData.date_of_birth}
                                onChange={(e) => setFormData({ ...formData, date_of_birth: e.target.value })}
                                max={new Date().toISOString().split('T')[0]}
                            />
                        ) : (
                            <span className="value">
                                {formData.date_of_birth ?
                                    `${formData.date_of_birth} (${calculateAge(formData.date_of_birth)} years)` : '-'}
                            </span>
                        )}
                    </div>

                    <div className="field">
                        <label>Gender</label>
                        {isEditing ? (
                            <select
                                value={formData.gender}
                                onChange={(e) => setFormData({ ...formData, gender: e.target.value })}
                            >
                                <option value="">Select</option>
                                <option value="male">Male</option>
                                <option value="female">Female</option>
                                <option value="other">Other</option>
                            </select>
                        ) : (
                            <span className="value">{formData.gender || '-'}</span>
                        )}
                    </div>

                    <div className="field-row">
                        <div className="field">
                            <label>Weight (kg)</label>
                            {isEditing ? (
                                <input
                                    type="number"
                                    value={formData.weight_kg}
                                    onChange={(e) => setFormData({ ...formData, weight_kg: e.target.value })}
                                    placeholder="kg"
                                />
                            ) : (
                                <span className="value">{formData.weight_kg ? `${formData.weight_kg} kg` : '-'}</span>
                            )}
                        </div>
                        <div className="field">
                            <label>Height (cm)</label>
                            {isEditing ? (
                                <input
                                    type="number"
                                    value={formData.height_cm}
                                    onChange={(e) => setFormData({ ...formData, height_cm: e.target.value })}
                                    placeholder="cm"
                                />
                            ) : (
                                <span className="value">{formData.height_cm ? `${formData.height_cm} cm` : '-'}</span>
                            )}
                        </div>
                    </div>
                </div>

                {/* Health Conditions */}
                <div className="profile-card">
                    <h2>Health Conditions</h2>
                    <div className="disease-list">
                        {selectedDiseases.length > 0 ? (
                            selectedDiseases.map(code => {
                                const disease = DISEASES.find(d => d.code === code);
                                return (
                                    <span key={code} className="disease-tag">
                                        {disease?.name || code}
                                    </span>
                                );
                            })
                        ) : (
                            <span className="empty-text">No conditions added</span>
                        )}
                    </div>
                    <p className="note">To update health conditions, please contact support or go through onboarding again.</p>
                </div>

                {/* Diet Preferences */}
                <div className="profile-card">
                    <h2>Diet Preferences</h2>

                    <div className="field">
                        <label>Dietary Preference</label>
                        {isEditing ? (
                            <select
                                value={preferences.dietary_preference}
                                onChange={(e) => setPreferences({ ...preferences, dietary_preference: e.target.value })}
                            >
                                {DIETARY_OPTIONS.map(opt => (
                                    <option key={opt.value} value={opt.value}>{opt.label}</option>
                                ))}
                            </select>
                        ) : (
                            <span className="value">
                                {DIETARY_OPTIONS.find(o => o.value === preferences.dietary_preference)?.label}
                            </span>
                        )}
                    </div>

                    <div className="field">
                        <label>Allergies</label>
                        {isEditing && (
                            <div className="allergy-input">
                                <input
                                    type="text"
                                    placeholder="Add allergy"
                                    value={allergyInput}
                                    onChange={(e) => setAllergyInput(e.target.value)}
                                    onKeyPress={(e) => e.key === 'Enter' && addAllergy()}
                                />
                                <button type="button" onClick={addAllergy}>Add</button>
                            </div>
                        )}
                        <div className="allergy-tags">
                            {preferences.allergies.length > 0 ? (
                                preferences.allergies.map(allergy => (
                                    <span key={allergy} className="allergy-tag">
                                        {allergy}
                                        {isEditing && (
                                            <button onClick={() => removeAllergy(allergy)}>×</button>
                                        )}
                                    </span>
                                ))
                            ) : (
                                <span className="empty-text">None</span>
                            )}
                        </div>
                    </div>
                </div>

                {/* Schedule */}
                <div className="profile-card">
                    <h2>Daily Schedule</h2>

                    <div className="field-row">
                        <div className="field">
                            <label>Wake-up Time</label>
                            {isEditing ? (
                                <input
                                    type="time"
                                    value={preferences.wake_up_time}
                                    onChange={(e) => setPreferences({ ...preferences, wake_up_time: e.target.value })}
                                />
                            ) : (
                                <span className="value">{preferences.wake_up_time}</span>
                            )}
                        </div>
                        <div className="field">
                            <label>Sleep Time</label>
                            {isEditing ? (
                                <input
                                    type="time"
                                    value={preferences.sleep_time}
                                    onChange={(e) => setPreferences({ ...preferences, sleep_time: e.target.value })}
                                />
                            ) : (
                                <span className="value">{preferences.sleep_time}</span>
                            )}
                        </div>
                    </div>
                    <p className="note">Meal times are calculated based on your wake/sleep schedule.</p>
                </div>
            </div>

            <style>{`
                .profile-page {
                    max-width: 900px;
                    margin: 0 auto;
                }
                
                .page-header {
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                    margin-bottom: 1.5rem;
                }
                
                .page-header h1 {
                    font-size: 1.5rem;
                    font-weight: 600;
                    color: #111827;
                    margin: 0;
                }
                
                .header-actions {
                    display: flex;
                    gap: 0.75rem;
                }
                
                .btn-edit, .btn-save, .btn-cancel {
                    padding: 0.625rem 1rem;
                    border-radius: 0.5rem;
                    font-size: 0.875rem;
                    font-weight: 500;
                    cursor: pointer;
                    transition: all 0.15s ease;
                }
                
                .btn-edit {
                    background: #0D9488;
                    color: white;
                    border: none;
                }
                
                .btn-edit:hover {
                    background: #0F766E;
                }
                
                .btn-save {
                    background: #0D9488;
                    color: white;
                    border: none;
                }
                
                .btn-save:disabled {
                    opacity: 0.6;
                    cursor: not-allowed;
                }
                
                .btn-cancel {
                    background: white;
                    color: #374151;
                    border: 1px solid #D1D5DB;
                }
                
                .message {
                    padding: 0.875rem 1rem;
                    border-radius: 0.5rem;
                    margin-bottom: 1.5rem;
                    font-size: 0.875rem;
                }
                
                .message.success {
                    background: #DCFCE7;
                    color: #166534;
                    border: 1px solid #BBF7D0;
                }
                
                .message.error {
                    background: #FEF2F2;
                    color: #B91C1C;
                    border: 1px solid #FECACA;
                }
                
                .profile-grid {
                    display: grid;
                    gap: 1.25rem;
                }
                
                @media (min-width: 768px) {
                    .profile-grid {
                        grid-template-columns: repeat(2, 1fr);
                    }
                }
                
                .profile-card {
                    background: white;
                    border-radius: 0.75rem;
                    padding: 1.5rem;
                    box-shadow: 0 1px 3px rgba(0,0,0,0.1);
                }
                
                .profile-card h2 {
                    font-size: 1rem;
                    font-weight: 600;
                    color: #111827;
                    margin: 0 0 1.25rem;
                    padding-bottom: 0.75rem;
                    border-bottom: 1px solid #E5E7EB;
                }
                
                .field {
                    margin-bottom: 1rem;
                }
                
                .field:last-child {
                    margin-bottom: 0;
                }
                
                .field label {
                    display: block;
                    font-size: 0.75rem;
                    font-weight: 500;
                    color: #6B7280;
                    text-transform: uppercase;
                    margin-bottom: 0.375rem;
                }
                
                .field .value {
                    font-size: 0.9375rem;
                    color: #111827;
                    text-transform: capitalize;
                }
                
                .field input, .field select {
                    width: 100%;
                    padding: 0.625rem 0.875rem;
                    border: 1px solid #D1D5DB;
                    border-radius: 0.5rem;
                    font-size: 0.9375rem;
                    color: #111827;
                }
                
                .field input:focus, .field select:focus {
                    outline: none;
                    border-color: #0D9488;
                }
                
                .field-row {
                    display: grid;
                    grid-template-columns: repeat(2, 1fr);
                    gap: 1rem;
                }
                
                .disease-list {
                    display: flex;
                    flex-wrap: wrap;
                    gap: 0.5rem;
                    margin-bottom: 0.75rem;
                }
                
                .disease-tag {
                    padding: 0.375rem 0.75rem;
                    background: #F0FDFA;
                    color: #0D9488;
                    border-radius: 9999px;
                    font-size: 0.8125rem;
                    font-weight: 500;
                }
                
                .note {
                    font-size: 0.75rem;
                    color: #9CA3AF;
                    margin: 0.75rem 0 0;
                }
                
                .allergy-input {
                    display: flex;
                    gap: 0.5rem;
                    margin-bottom: 0.75rem;
                }
                
                .allergy-input input {
                    flex: 1;
                }
                
                .allergy-input button {
                    padding: 0.625rem 1rem;
                    background: #F3F4F6;
                    border: 1px solid #D1D5DB;
                    border-radius: 0.5rem;
                    cursor: pointer;
                }
                
                .allergy-tags {
                    display: flex;
                    flex-wrap: wrap;
                    gap: 0.5rem;
                }
                
                .allergy-tag {
                    display: flex;
                    align-items: center;
                    gap: 0.375rem;
                    padding: 0.25rem 0.625rem;
                    background: #F3F4F6;
                    border-radius: 9999px;
                    font-size: 0.8125rem;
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
                
                .empty-text {
                    color: #9CA3AF;
                    font-style: italic;
                    font-size: 0.875rem;
                }
            `}</style>
        </div>
    );
}

export default Profile;

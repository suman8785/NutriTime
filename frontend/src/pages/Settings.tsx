import { useState, useEffect } from 'react';
import { useSelector, useDispatch } from 'react-redux';
import { RootState, AppDispatch } from '../store';
import api from '../services/api';
import { fetchCurrentUser, logout } from '../store/slices/authSlice';
import { useNavigate } from 'react-router-dom';

function Settings() {
    const dispatch = useDispatch<AppDispatch>();
    const navigate = useNavigate();
    const { user } = useSelector((state: RootState) => state.auth);

    const [isSaving, setIsSaving] = useState(false);
    const [message, setMessage] = useState({ type: '', text: '' });

    // Notification settings
    const [notifications, setNotifications] = useState({
        email_notifications: true,
        push_notifications: true,
        meal_reminders: true,
        reminder_before_minutes: 15,
    });

    // Password change
    const [passwordData, setPasswordData] = useState({
        current_password: '',
        new_password: '',
        confirm_password: '',
    });
    const [showPasswordSection, setShowPasswordSection] = useState(false);

    useEffect(() => {
        if (user?.preferences) {
            setNotifications({
                email_notifications: user.preferences.email_notifications ?? true,
                push_notifications: user.preferences.push_notifications ?? true,
                meal_reminders: user.preferences.notification_enabled ?? true,
                reminder_before_minutes: 15,
            });
        }
    }, [user]);

    const handleNotificationSave = async () => {
        setIsSaving(true);
        setMessage({ type: '', text: '' });

        try {
            await api.put('/users/me/preferences', {
                ...user?.preferences,
                notification_enabled: notifications.meal_reminders,
                email_notifications: notifications.email_notifications,
                push_notifications: notifications.push_notifications,
            });

            await dispatch(fetchCurrentUser());
            setMessage({ type: 'success', text: 'Notification settings saved!' });
        } catch (error: any) {
            setMessage({ type: 'error', text: error.response?.data?.detail || 'Failed to save settings' });
        } finally {
            setIsSaving(false);
        }
    };

    const handlePasswordChange = async () => {
        if (passwordData.new_password !== passwordData.confirm_password) {
            setMessage({ type: 'error', text: 'New passwords do not match' });
            return;
        }

        if (passwordData.new_password.length < 8) {
            setMessage({ type: 'error', text: 'Password must be at least 8 characters' });
            return;
        }

        setIsSaving(true);
        setMessage({ type: '', text: '' });

        try {
            await api.post('/auth/change-password', {
                current_password: passwordData.current_password,
                new_password: passwordData.new_password,
            });

            setMessage({ type: 'success', text: 'Password changed successfully!' });
            setPasswordData({ current_password: '', new_password: '', confirm_password: '' });
            setShowPasswordSection(false);
        } catch (error: any) {
            setMessage({ type: 'error', text: error.response?.data?.detail || 'Failed to change password' });
        } finally {
            setIsSaving(false);
        }
    };

    const handleLogout = () => {
        dispatch(logout());
        navigate('/login');
    };

    const handleDeleteAccount = async () => {
        if (window.confirm('Are you sure you want to delete your account? This action cannot be undone.')) {
            try {
                await api.delete('/users/me');
                dispatch(logout());
                navigate('/login');
            } catch (error: any) {
                setMessage({ type: 'error', text: error.response?.data?.detail || 'Failed to delete account' });
            }
        }
    };

    return (
        <div className="settings-page">
            <div className="page-header">
                <h1>Settings</h1>
            </div>

            {message.text && (
                <div className={`message ${message.type}`}>
                    {message.text}
                </div>
            )}

            <div className="settings-grid">
                {/* Notification Settings */}
                <div className="settings-card">
                    <h2>Notifications</h2>

                    <div className="toggle-field">
                        <div className="toggle-info">
                            <span className="toggle-label">Email Notifications</span>
                            <span className="toggle-desc">Receive email reminders and updates</span>
                        </div>
                        <label className="toggle">
                            <input
                                type="checkbox"
                                checked={notifications.email_notifications}
                                onChange={(e) => setNotifications({ ...notifications, email_notifications: e.target.checked })}
                            />
                            <span className="toggle-slider"></span>
                        </label>
                    </div>

                    <div className="toggle-field">
                        <div className="toggle-info">
                            <span className="toggle-label">Push Notifications</span>
                            <span className="toggle-desc">Receive push notifications on your device</span>
                        </div>
                        <label className="toggle">
                            <input
                                type="checkbox"
                                checked={notifications.push_notifications}
                                onChange={(e) => setNotifications({ ...notifications, push_notifications: e.target.checked })}
                            />
                            <span className="toggle-slider"></span>
                        </label>
                    </div>

                    <div className="toggle-field">
                        <div className="toggle-info">
                            <span className="toggle-label">Meal Reminders</span>
                            <span className="toggle-desc">Get reminded before each scheduled meal</span>
                        </div>
                        <label className="toggle">
                            <input
                                type="checkbox"
                                checked={notifications.meal_reminders}
                                onChange={(e) => setNotifications({ ...notifications, meal_reminders: e.target.checked })}
                            />
                            <span className="toggle-slider"></span>
                        </label>
                    </div>

                    {notifications.meal_reminders && (
                        <div className="field">
                            <label>Remind me before meal</label>
                            <select
                                value={notifications.reminder_before_minutes}
                                onChange={(e) => setNotifications({ ...notifications, reminder_before_minutes: parseInt(e.target.value) })}
                            >
                                <option value={5}>5 minutes before</option>
                                <option value={10}>10 minutes before</option>
                                <option value={15}>15 minutes before</option>
                                <option value={30}>30 minutes before</option>
                            </select>
                        </div>
                    )}

                    <button
                        className="btn-save"
                        onClick={handleNotificationSave}
                        disabled={isSaving}
                    >
                        {isSaving ? 'Saving...' : 'Save Notification Settings'}
                    </button>
                </div>

                {/* Account Settings */}
                <div className="settings-card">
                    <h2>Account</h2>

                    <div className="field">
                        <label>Email Address</label>
                        <span className="value">{user?.email}</span>
                    </div>

                    <div className="field">
                        <label>Account Created</label>
                        <span className="value">
                            {user?.created_at ? new Date(user.created_at).toLocaleDateString() : '-'}
                        </span>
                    </div>

                    <button
                        className="btn-secondary"
                        onClick={() => setShowPasswordSection(!showPasswordSection)}
                    >
                        {showPasswordSection ? 'Cancel' : 'Change Password'}
                    </button>

                    {showPasswordSection && (
                        <div className="password-section">
                            <div className="field">
                                <label>Current Password</label>
                                <input
                                    type="password"
                                    value={passwordData.current_password}
                                    onChange={(e) => setPasswordData({ ...passwordData, current_password: e.target.value })}
                                />
                            </div>
                            <div className="field">
                                <label>New Password</label>
                                <input
                                    type="password"
                                    value={passwordData.new_password}
                                    onChange={(e) => setPasswordData({ ...passwordData, new_password: e.target.value })}
                                />
                            </div>
                            <div className="field">
                                <label>Confirm New Password</label>
                                <input
                                    type="password"
                                    value={passwordData.confirm_password}
                                    onChange={(e) => setPasswordData({ ...passwordData, confirm_password: e.target.value })}
                                />
                            </div>
                            <button
                                className="btn-save"
                                onClick={handlePasswordChange}
                                disabled={isSaving}
                            >
                                Update Password
                            </button>
                        </div>
                    )}
                </div>

                {/* Session */}
                <div className="settings-card">
                    <h2>Session</h2>
                    <button className="btn-logout" onClick={handleLogout}>
                        Sign Out
                    </button>
                </div>

                {/* Danger Zone */}
                <div className="settings-card danger">
                    <h2>Danger Zone</h2>
                    <p className="warning-text">
                        Deleting your account will permanently remove all your data, including diet plans, meal logs, and health scores.
                    </p>
                    <button className="btn-danger" onClick={handleDeleteAccount}>
                        Delete Account
                    </button>
                </div>
            </div>

            <style>{`
                .settings-page {
                    max-width: 700px;
                    margin: 0 auto;
                }
                
                .page-header {
                    margin-bottom: 1.5rem;
                }
                
                .page-header h1 {
                    font-size: 1.5rem;
                    font-weight: 600;
                    color: #111827;
                    margin: 0;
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
                
                .settings-grid {
                    display: flex;
                    flex-direction: column;
                    gap: 1.25rem;
                }
                
                .settings-card {
                    background: white;
                    border-radius: 0.75rem;
                    padding: 1.5rem;
                    box-shadow: 0 1px 3px rgba(0,0,0,0.1);
                }
                
                .settings-card.danger {
                    border: 1px solid #FECACA;
                }
                
                .settings-card h2 {
                    font-size: 1rem;
                    font-weight: 600;
                    color: #111827;
                    margin: 0 0 1.25rem;
                    padding-bottom: 0.75rem;
                    border-bottom: 1px solid #E5E7EB;
                }
                
                .settings-card.danger h2 {
                    color: #B91C1C;
                }
                
                .toggle-field {
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                    padding: 0.75rem 0;
                    border-bottom: 1px solid #F3F4F6;
                }
                
                .toggle-field:last-of-type {
                    border-bottom: none;
                }
                
                .toggle-info {
                    display: flex;
                    flex-direction: column;
                    gap: 0.25rem;
                }
                
                .toggle-label {
                    font-size: 0.9375rem;
                    font-weight: 500;
                    color: #111827;
                }
                
                .toggle-desc {
                    font-size: 0.75rem;
                    color: #6B7280;
                }
                
                .toggle {
                    position: relative;
                    display: inline-block;
                    width: 44px;
                    height: 24px;
                }
                
                .toggle input {
                    opacity: 0;
                    width: 0;
                    height: 0;
                }
                
                .toggle-slider {
                    position: absolute;
                    cursor: pointer;
                    top: 0;
                    left: 0;
                    right: 0;
                    bottom: 0;
                    background-color: #D1D5DB;
                    transition: 0.2s;
                    border-radius: 24px;
                }
                
                .toggle-slider:before {
                    position: absolute;
                    content: "";
                    height: 18px;
                    width: 18px;
                    left: 3px;
                    bottom: 3px;
                    background-color: white;
                    transition: 0.2s;
                    border-radius: 50%;
                }
                
                .toggle input:checked + .toggle-slider {
                    background-color: #0D9488;
                }
                
                .toggle input:checked + .toggle-slider:before {
                    transform: translateX(20px);
                }
                
                .field {
                    margin-bottom: 1rem;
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
                
                .password-section {
                    margin-top: 1rem;
                    padding-top: 1rem;
                    border-top: 1px solid #E5E7EB;
                }
                
                .btn-save, .btn-secondary, .btn-logout, .btn-danger {
                    display: block;
                    width: 100%;
                    padding: 0.75rem 1rem;
                    border-radius: 0.5rem;
                    font-size: 0.9375rem;
                    font-weight: 500;
                    cursor: pointer;
                    transition: all 0.15s ease;
                    margin-top: 1rem;
                }
                
                .btn-save {
                    background: #0D9488;
                    color: white;
                    border: none;
                }
                
                .btn-save:hover:not(:disabled) {
                    background: #0F766E;
                }
                
                .btn-save:disabled {
                    opacity: 0.6;
                    cursor: not-allowed;
                }
                
                .btn-secondary {
                    background: white;
                    color: #374151;
                    border: 1px solid #D1D5DB;
                }
                
                .btn-secondary:hover {
                    background: #F9FAFB;
                }
                
                .btn-logout {
                    background: #F3F4F6;
                    color: #374151;
                    border: 1px solid #E5E7EB;
                }
                
                .btn-logout:hover {
                    background: #E5E7EB;
                }
                
                .warning-text {
                    font-size: 0.875rem;
                    color: #6B7280;
                    margin: 0 0 1rem;
                }
                
                .btn-danger {
                    background: white;
                    color: #EF4444;
                    border: 1px solid #FECACA;
                }
                
                .btn-danger:hover {
                    background: #FEF2F2;
                }
            `}</style>
        </div>
    );
}

export default Settings;

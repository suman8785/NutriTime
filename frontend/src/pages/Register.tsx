import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useDispatch, useSelector } from 'react-redux';
import { AppDispatch, RootState } from '../store';
import { register, clearError } from '../store/slices/authSlice';

function Register() {
    const dispatch = useDispatch<AppDispatch>();
    const navigate = useNavigate();
    const { isLoading, error } = useSelector((state: RootState) => state.auth);

    const [formData, setFormData] = useState({
        full_name: '',
        email: '',
        password: '',
        confirmPassword: ''
    });
    const [showPassword, setShowPassword] = useState(false);
    const [validationError, setValidationError] = useState('');

    const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        setFormData({ ...formData, [e.target.name]: e.target.value });
        setValidationError('');
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        dispatch(clearError());
        setValidationError('');

        if (formData.password !== formData.confirmPassword) {
            setValidationError('Passwords do not match');
            return;
        }

        if (formData.password.length < 8) {
            setValidationError('Password must be at least 8 characters');
            return;
        }

        const result = await dispatch(register({
            full_name: formData.full_name,
            email: formData.email,
            password: formData.password
        }));

        if (register.fulfilled.match(result)) {
            navigate('/onboarding');
        }
    };

    const displayError = error || validationError;

    return (
        <div className="register-page">
            {/* Mobile Logo */}
            <div className="mobile-logo">
                <svg width="40" height="40" viewBox="0 0 48 48" fill="none">
                    <rect width="48" height="48" rx="12" fill="#0D9488" />
                    <path d="M24 12C17.373 12 12 17.373 12 24C12 30.627 17.373 36 24 36C30.627 36 36 30.627 36 24C36 17.373 30.627 12 24 12ZM24 18L26 22H30L27 25L28 29L24 27L20 29L21 25L18 22H22L24 18Z" fill="white" />
                </svg>
                <span className="logo-text">NutriTime</span>
            </div>

            <div className="form-header">
                <h1>Create your account</h1>
                <p>Start your personalized nutrition journey today</p>
            </div>

            {displayError && (
                <div className="alert alert-error">
                    <svg className="alert-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                        <path d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                    </svg>
                    <span>{displayError}</span>
                </div>
            )}

            <form onSubmit={handleSubmit} className="auth-form">
                <div className="form-field">
                    <label htmlFor="full_name">Full name</label>
                    <input
                        id="full_name"
                        name="full_name"
                        type="text"
                        placeholder="John Doe"
                        value={formData.full_name}
                        onChange={handleChange}
                        required
                        autoComplete="name"
                    />
                </div>

                <div className="form-field">
                    <label htmlFor="email">Email address</label>
                    <input
                        id="email"
                        name="email"
                        type="email"
                        placeholder="name@example.com"
                        value={formData.email}
                        onChange={handleChange}
                        required
                        autoComplete="email"
                    />
                </div>

                <div className="form-field">
                    <label htmlFor="password">Password</label>
                    <div className="password-field">
                        <input
                            id="password"
                            name="password"
                            type={showPassword ? 'text' : 'password'}
                            placeholder="Create a password (8+ chars)"
                            value={formData.password}
                            onChange={handleChange}
                            required
                            autoComplete="new-password"
                        />
                        <button
                            type="button"
                            className="toggle-password"
                            onClick={() => setShowPassword(!showPassword)}
                        >
                            {showPassword ? (
                                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                                    <path d="M13.875 18.825A10.05 10.05 0 0112 19c-4.478 0-8.268-2.943-9.543-7a9.97 9.97 0 011.563-3.029m5.858.908a3 3 0 114.243 4.243M9.878 9.878l4.242 4.242M9.88 9.88l-3.29-3.29m7.532 7.532l3.29 3.29M3 3l3.59 3.59m0 0A9.953 9.953 0 0112 5c4.478 0 8.268 2.943 9.543 7a10.025 10.025 0 01-4.132 5.411m0 0L21 21" />
                                </svg>
                            ) : (
                                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                                    <path d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                                    <path d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                                </svg>
                            )}
                        </button>
                    </div>
                </div>

                <div className="form-field">
                    <label htmlFor="confirmPassword">Confirm password</label>
                    <input
                        id="confirmPassword"
                        name="confirmPassword"
                        type="password"
                        placeholder="Confirm your password"
                        value={formData.confirmPassword}
                        onChange={handleChange}
                        required
                        autoComplete="new-password"
                    />
                </div>

                <button
                    type="submit"
                    className="btn-submit"
                    disabled={isLoading}
                >
                    {isLoading ? (
                        <>
                            <svg className="spinner" viewBox="0 0 24 24">
                                <circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" opacity="0.25" />
                                <path fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                            </svg>
                            Creating account...
                        </>
                    ) : (
                        'Create account'
                    )}
                </button>
            </form>

            <p className="terms-notice">
                By creating an account, you agree to our{' '}
                <a href="#">Terms of Service</a> and <a href="#">Privacy Policy</a>
            </p>

            <p className="login-prompt">
                Already have an account? <Link to="/login">Sign in</Link>
            </p>

            <style>{`
                .register-page {
                    width: 100%;
                }
                
                .mobile-logo {
                    display: flex;
                    align-items: center;
                    gap: 0.625rem;
                    margin-bottom: 2rem;
                }
                
                @media (min-width: 1024px) {
                    .mobile-logo {
                        display: none;
                    }
                }
                
                .mobile-logo .logo-text {
                    font-size: 1.25rem;
                    font-weight: 700;
                    color: #0D9488;
                    letter-spacing: -0.025em;
                }
                
                .form-header {
                    margin-bottom: 1.75rem;
                }
                
                .form-header h1 {
                    font-size: 1.75rem;
                    font-weight: 600;
                    color: #111827;
                    margin: 0 0 0.5rem;
                    letter-spacing: -0.025em;
                }
                
                .form-header p {
                    color: #6B7280;
                    margin: 0;
                    font-size: 0.9375rem;
                }
                
                .alert {
                    display: flex;
                    align-items: center;
                    gap: 0.625rem;
                    padding: 0.875rem 1rem;
                    border-radius: 0.5rem;
                    margin-bottom: 1.5rem;
                    font-size: 0.875rem;
                }
                
                .alert-error {
                    background: #FEF2F2;
                    color: #B91C1C;
                    border: 1px solid #FECACA;
                }
                
                .alert-icon {
                    width: 18px;
                    height: 18px;
                    flex-shrink: 0;
                }
                
                .auth-form {
                    display: flex;
                    flex-direction: column;
                    gap: 1.125rem;
                }
                
                .form-field {
                    display: flex;
                    flex-direction: column;
                    gap: 0.375rem;
                }
                
                .form-field label {
                    font-size: 0.875rem;
                    font-weight: 500;
                    color: #374151;
                }
                
                .form-field input {
                    padding: 0.75rem 1rem;
                    font-size: 0.9375rem;
                    border: 1px solid #D1D5DB;
                    border-radius: 0.5rem;
                    background: white;
                    color: #111827;
                    transition: all 0.15s ease;
                    width: 100%;
                }
                
                .form-field input:focus {
                    outline: none;
                    border-color: #0D9488;
                    box-shadow: 0 0 0 3px rgba(13, 148, 136, 0.1);
                }
                
                .form-field input::placeholder {
                    color: #9CA3AF;
                }
                
                .password-field {
                    position: relative;
                }
                
                .password-field input {
                    padding-right: 2.75rem;
                }
                
                .toggle-password {
                    position: absolute;
                    right: 0.75rem;
                    top: 50%;
                    transform: translateY(-50%);
                    background: none;
                    border: none;
                    padding: 0.25rem;
                    cursor: pointer;
                    color: #6B7280;
                    display: flex;
                }
                
                .toggle-password:hover {
                    color: #374151;
                }
                
                .toggle-password svg {
                    width: 20px;
                    height: 20px;
                }
                
                .btn-submit {
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    gap: 0.5rem;
                    padding: 0.875rem 1.5rem;
                    font-size: 0.9375rem;
                    font-weight: 600;
                    color: white;
                    background: #0D9488;
                    border: none;
                    border-radius: 0.5rem;
                    cursor: pointer;
                    transition: all 0.15s ease;
                    margin-top: 0.5rem;
                }
                
                .btn-submit:hover:not(:disabled) {
                    background: #0F766E;
                }
                
                .btn-submit:disabled {
                    opacity: 0.7;
                    cursor: not-allowed;
                }
                
                .spinner {
                    width: 18px;
                    height: 18px;
                    animation: spin 1s linear infinite;
                }
                
                @keyframes spin {
                    from { transform: rotate(0deg); }
                    to { transform: rotate(360deg); }
                }
                
                .terms-notice {
                    text-align: center;
                    margin-top: 1.5rem;
                    font-size: 0.8125rem;
                    color: #6B7280;
                }
                
                .terms-notice a {
                    color: #0D9488;
                }
                
                .terms-notice a:hover {
                    text-decoration: underline;
                }
                
                .login-prompt {
                    text-align: center;
                    margin-top: 1rem;
                    font-size: 0.875rem;
                    color: #6B7280;
                }
                
                .login-prompt a {
                    color: #0D9488;
                    font-weight: 500;
                }
                
                .login-prompt a:hover {
                    color: #0F766E;
                }
            `}</style>
        </div>
    );
}

export default Register;

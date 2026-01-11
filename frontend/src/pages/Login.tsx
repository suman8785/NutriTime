import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useDispatch, useSelector } from 'react-redux';
import { AppDispatch, RootState } from '../store';
import { login, clearError } from '../store/slices/authSlice';

function Login() {
  const dispatch = useDispatch<AppDispatch>();
  const navigate = useNavigate();
  const { isLoading, error } = useSelector((state: RootState) => state.auth);

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    dispatch(clearError());

    const result = await dispatch(login({ email, password }));
    if (login.fulfilled.match(result)) {
      navigate('/dashboard');
    }
  };

  return (
    <div className="login-page">
      {/* Mobile Logo */}
      <div className="mobile-logo">
        <svg width="40" height="40" viewBox="0 0 48 48" fill="none">
          <rect width="48" height="48" rx="12" fill="#0D9488" />
          <path d="M24 12C17.373 12 12 17.373 12 24C12 30.627 17.373 36 24 36C30.627 36 36 30.627 36 24C36 17.373 30.627 12 24 12ZM24 18L26 22H30L27 25L28 29L24 27L20 29L21 25L18 22H22L24 18Z" fill="white" />
        </svg>
        <span className="logo-text">NutriTime</span>
      </div>

      <div className="form-header">
        <h1>Welcome back</h1>
        <p>Enter your credentials to access your account</p>
      </div>

      {error && (
        <div className="alert alert-error">
          <svg className="alert-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          <span>{error}</span>
        </div>
      )}

      <form onSubmit={handleSubmit} className="auth-form">
        <div className="form-field">
          <label htmlFor="email">Email address</label>
          <input
            id="email"
            type="email"
            placeholder="name@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
            autoComplete="email"
          />
        </div>

        <div className="form-field">
          <div className="label-row">
            <label htmlFor="password">Password</label>
            <Link to="/forgot-password" className="forgot-link">
              Forgot password?
            </Link>
          </div>
          <div className="password-field">
            <input
              id="password"
              type={showPassword ? 'text' : 'password'}
              placeholder="Enter your password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              autoComplete="current-password"
            />
            <button
              type="button"
              className="toggle-password"
              onClick={() => setShowPassword(!showPassword)}
              aria-label={showPassword ? 'Hide password' : 'Show password'}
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
              Signing in...
            </>
          ) : (
            'Sign in'
          )}
        </button>
      </form>

      <div className="form-divider">
        <span>or</span>
      </div>

      <button
        type="button"
        className="btn-google"
        onClick={() => window.location.href = '/api/v1/auth/google'}
      >
        <svg className="google-icon" viewBox="0 0 24 24">
          <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" />
          <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" />
          <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z" />
          <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" />
        </svg>
        Continue with Google
      </button>

      <p className="signup-prompt">
        Don't have an account? <Link to="/register">Create account</Link>
      </p>

      <style>{`
                .login-page {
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
                    margin-bottom: 2rem;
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
                    gap: 1.25rem;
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
                
                .label-row {
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                }
                
                .forgot-link {
                    font-size: 0.8125rem;
                    color: #0D9488;
                    font-weight: 500;
                }
                
                .forgot-link:hover {
                    color: #0F766E;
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
                    align-items: center;
                    justify-content: center;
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
                
                .form-divider {
                    display: flex;
                    align-items: center;
                    margin: 1.5rem 0;
                    color: #9CA3AF;
                    font-size: 0.8125rem;
                }
                
                .form-divider::before,
                .form-divider::after {
                    content: '';
                    flex: 1;
                    height: 1px;
                    background: #E5E7EB;
                }
                
                .form-divider span {
                    padding: 0 1rem;
                }
                
                .btn-google {
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    gap: 0.75rem;
                    width: 100%;
                    padding: 0.75rem 1rem;
                    font-size: 0.9375rem;
                    font-weight: 500;
                    color: #374151;
                    background: white;
                    border: 1px solid #D1D5DB;
                    border-radius: 0.5rem;
                    cursor: pointer;
                    transition: all 0.15s ease;
                }
                
                .btn-google:hover {
                    background: #F9FAFB;
                    border-color: #9CA3AF;
                }
                
                .google-icon {
                    width: 20px;
                    height: 20px;
                }
                
                .signup-prompt {
                    text-align: center;
                    margin-top: 1.75rem;
                    font-size: 0.875rem;
                    color: #6B7280;
                }
                
                .signup-prompt a {
                    color: #0D9488;
                    font-weight: 500;
                }
                
                .signup-prompt a:hover {
                    color: #0F766E;
                }
            `}</style>
    </div>
  );
}

export default Login;

import { Outlet } from 'react-router-dom';

function AuthLayout() {
  return (
    <div className="auth-layout">
      {/* Left Side - Branding */}
      <div className="auth-branding">
        <div className="branding-content">
          <div className="brand-logo">
            <svg width="48" height="48" viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
              <rect width="48" height="48" rx="12" fill="#0D9488" />
              <path d="M24 12C17.373 12 12 17.373 12 24C12 30.627 17.373 36 24 36C30.627 36 36 30.627 36 24C36 17.373 30.627 12 24 12ZM24 14C29.523 14 34 18.477 34 24C34 29.523 29.523 34 24 34C18.477 34 14 29.523 14 24C14 18.477 18.477 14 24 14ZM24 16C19.582 16 16 19.582 16 24C16 28.418 19.582 32 24 32C28.418 32 32 28.418 32 24C32 19.582 28.418 16 24 16ZM24 18L26 22H30L27 25L28 29L24 27L20 29L21 25L18 22H22L24 18Z" fill="white" />
            </svg>
            <span className="brand-name">NutriTime</span>
          </div>

          <h1 className="brand-headline">
            Personalized Nutrition<br />
            <span className="highlight">For Your Health Journey</span>
          </h1>

          <p className="brand-description">
            Disease-aware meal planning with intelligent timing optimization.
            Trusted by healthcare professionals and individuals managing chronic conditions.
          </p>

          <div className="brand-features">
            <div className="feature-item">
              <svg className="feature-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <span>Personalized for 8+ health conditions</span>
            </div>
            <div className="feature-item">
              <svg className="feature-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <span>Smart meal timing optimization</span>
            </div>
            <div className="feature-item">
              <svg className="feature-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
              </svg>
              <span>Track progress with Health Score</span>
            </div>
          </div>
        </div>

        <div className="brand-footer">
          <p className="medical-note">
            <svg className="note-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            Always consult healthcare professionals for medical advice.
          </p>
        </div>
      </div>

      {/* Right Side - Form */}
      <div className="auth-form-container">
        <div className="auth-form-wrapper">
          <Outlet />
        </div>
      </div>

      <style>{`
                .auth-layout {
                    display: flex;
                    min-height: 100vh;
                }
                
                .auth-branding {
                    flex: 1;
                    display: none;
                    flex-direction: column;
                    justify-content: space-between;
                    background: linear-gradient(135deg, #0D9488 0%, #0F766E 100%);
                    padding: 3rem;
                    color: white;
                }
                
                @media (min-width: 1024px) {
                    .auth-branding {
                        display: flex;
                    }
                }
                
                .branding-content {
                    max-width: 480px;
                }
                
                .brand-logo {
                    display: flex;
                    align-items: center;
                    gap: 0.75rem;
                    margin-bottom: 3rem;
                }
                
                .brand-name {
                    font-size: 1.5rem;
                    font-weight: 700;
                    letter-spacing: -0.025em;
                }
                
                .brand-headline {
                    font-size: 2.5rem;
                    font-weight: 700;
                    line-height: 1.2;
                    margin-bottom: 1.5rem;
                    letter-spacing: -0.025em;
                }
                
                .brand-headline .highlight {
                    color: rgba(255, 255, 255, 0.85);
                    font-weight: 400;
                }
                
                .brand-description {
                    font-size: 1.125rem;
                    line-height: 1.7;
                    color: rgba(255, 255, 255, 0.9);
                    margin-bottom: 2.5rem;
                }
                
                .brand-features {
                    display: flex;
                    flex-direction: column;
                    gap: 1rem;
                }
                
                .feature-item {
                    display: flex;
                    align-items: center;
                    gap: 0.75rem;
                    font-size: 0.9375rem;
                    color: rgba(255, 255, 255, 0.95);
                }
                
                .feature-icon {
                    width: 22px;
                    height: 22px;
                    flex-shrink: 0;
                }
                
                .brand-footer {
                    padding-top: 2rem;
                    border-top: 1px solid rgba(255, 255, 255, 0.2);
                }
                
                .medical-note {
                    display: flex;
                    align-items: center;
                    gap: 0.5rem;
                    font-size: 0.8125rem;
                    color: rgba(255, 255, 255, 0.75);
                    margin: 0;
                }
                
                .note-icon {
                    width: 16px;
                    height: 16px;
                    flex-shrink: 0;
                }
                
                .auth-form-container {
                    flex: 1;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    padding: 2rem;
                    background: #FAFAFA;
                }
                
                @media (min-width: 1024px) {
                    .auth-form-container {
                        max-width: 50%;
                    }
                }
                
                .auth-form-wrapper {
                    width: 100%;
                    max-width: 400px;
                }
            `}</style>
    </div>
  );
}

export default AuthLayout;

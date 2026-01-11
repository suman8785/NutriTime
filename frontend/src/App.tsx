import { Routes, Route, Navigate } from 'react-router-dom';
import { useSelector } from 'react-redux';
import { RootState } from './store';
import React, { Suspense, lazy } from 'react';

// Error Boundary Component
class ErrorBoundary extends React.Component<
    { children: React.ReactNode; fallback?: React.ReactNode },
    { hasError: boolean; error: Error | null }
> {
    constructor(props: { children: React.ReactNode; fallback?: React.ReactNode }) {
        super(props);
        this.state = { hasError: false, error: null };
    }

    static getDerivedStateFromError(error: Error) {
        return { hasError: true, error };
    }

    componentDidCatch(error: Error, errorInfo: React.ErrorInfo) {
        console.error('React Error Boundary caught:', error, errorInfo);
    }

    render() {
        if (this.state.hasError) {
            if (this.props.fallback) {
                return this.props.fallback;
            }
            return (
                <div style={{
                    padding: '2rem',
                    textAlign: 'center',
                    fontFamily: 'system-ui, sans-serif',
                    minHeight: '100vh',
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: 'center',
                    justifyContent: 'center',
                    background: '#fef2f2'
                }}>
                    <h1 style={{ color: '#dc2626' }}>Something went wrong</h1>
                    <pre style={{
                        background: '#fee2e2',
                        padding: '1rem',
                        borderRadius: '8px',
                        textAlign: 'left',
                        overflow: 'auto',
                        maxWidth: '600px',
                        border: '1px solid #fca5a5'
                    }}>
                        {this.state.error?.message}
                    </pre>
                    <button
                        onClick={() => window.location.reload()}
                        style={{
                            marginTop: '1rem',
                            padding: '0.75rem 1.5rem',
                            background: '#dc2626',
                            color: 'white',
                            border: 'none',
                            borderRadius: '8px',
                            cursor: 'pointer'
                        }}
                    >
                        Reload Page
                    </button>
                </div>
            );
        }
        return this.props.children;
    }
}

// Loading component
function LoadingScreen() {
    return (
        <div style={{
            minHeight: '100vh',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            background: 'linear-gradient(135deg, #10b981, #059669)',
            fontFamily: 'system-ui, sans-serif',
            color: 'white'
        }}>
            <div style={{ textAlign: 'center' }}>
                <span style={{ fontSize: '3rem' }}>🥗</span>
                <p>Loading...</p>
            </div>
        </div>
    );
}

// Lazy load pages for better performance
const Login = lazy(() => import('./pages/Login'));
const Register = lazy(() => import('./pages/Register'));
const Onboarding = lazy(() => import('./pages/Onboarding'));
const Dashboard = lazy(() => import('./pages/Dashboard'));
const DietPlan = lazy(() => import('./pages/DietPlan'));
const MealTracker = lazy(() => import('./pages/MealTracker'));
const HealthScore = lazy(() => import('./pages/HealthScore'));
const Profile = lazy(() => import('./pages/Profile'));
const Settings = lazy(() => import('./pages/Settings'));

// Lazy load layouts
const MainLayout = lazy(() => import('./layouts/MainLayout'));
const AuthLayout = lazy(() => import('./layouts/AuthLayout'));

// Protected Route Component
function ProtectedRoute({ children }: { children: React.ReactNode }) {
    const authState = useSelector((state: RootState) => state.auth);
    const { isAuthenticated, user } = authState || { isAuthenticated: false, user: null };

    if (!isAuthenticated) {
        return <Navigate to="/login" replace />;
    }

    // Redirect to onboarding if not completed
    if (user && !user.is_onboarded) {
        return <Navigate to="/onboarding" replace />;
    }

    return <>{children}</>;
}

// Public Route (redirect if already logged in)
function PublicRoute({ children }: { children: React.ReactNode }) {
    const authState = useSelector((state: RootState) => state.auth);
    const { isAuthenticated, user } = authState || { isAuthenticated: false, user: null };

    if (isAuthenticated) {
        if (user && !user.is_onboarded) {
            return <Navigate to="/onboarding" replace />;
        }
        return <Navigate to="/dashboard" replace />;
    }

    return <>{children}</>;
}

function App() {
    return (
        <ErrorBoundary>
            <Suspense fallback={<LoadingScreen />}>
                <Routes>
                    {/* Public Routes */}
                    <Route element={
                        <ErrorBoundary>
                            <AuthLayout />
                        </ErrorBoundary>
                    }>
                        <Route
                            path="/login"
                            element={
                                <PublicRoute>
                                    <ErrorBoundary>
                                        <Login />
                                    </ErrorBoundary>
                                </PublicRoute>
                            }
                        />
                        <Route
                            path="/register"
                            element={
                                <PublicRoute>
                                    <ErrorBoundary>
                                        <Register />
                                    </ErrorBoundary>
                                </PublicRoute>
                            }
                        />
                    </Route>

                    {/* Onboarding Route */}
                    <Route path="/onboarding" element={
                        <ErrorBoundary>
                            <Onboarding />
                        </ErrorBoundary>
                    } />

                    {/* Protected Routes */}
                    <Route element={
                        <ErrorBoundary>
                            <MainLayout />
                        </ErrorBoundary>
                    }>
                        <Route
                            path="/dashboard"
                            element={
                                <ProtectedRoute>
                                    <ErrorBoundary>
                                        <Dashboard />
                                    </ErrorBoundary>
                                </ProtectedRoute>
                            }
                        />
                        <Route
                            path="/diet-plan"
                            element={
                                <ProtectedRoute>
                                    <ErrorBoundary>
                                        <DietPlan />
                                    </ErrorBoundary>
                                </ProtectedRoute>
                            }
                        />
                        <Route
                            path="/meals"
                            element={
                                <ProtectedRoute>
                                    <ErrorBoundary>
                                        <MealTracker />
                                    </ErrorBoundary>
                                </ProtectedRoute>
                            }
                        />
                        <Route
                            path="/health-score"
                            element={
                                <ProtectedRoute>
                                    <ErrorBoundary>
                                        <HealthScore />
                                    </ErrorBoundary>
                                </ProtectedRoute>
                            }
                        />
                        <Route
                            path="/profile"
                            element={
                                <ProtectedRoute>
                                    <ErrorBoundary>
                                        <Profile />
                                    </ErrorBoundary>
                                </ProtectedRoute>
                            }
                        />
                        <Route
                            path="/settings"
                            element={
                                <ProtectedRoute>
                                    <ErrorBoundary>
                                        <Settings />
                                    </ErrorBoundary>
                                </ProtectedRoute>
                            }
                        />
                    </Route>

                    {/* Default Route - go to login for unauthenticated users */}
                    <Route path="/" element={<Navigate to="/login" replace />} />
                    <Route path="*" element={<Navigate to="/login" replace />} />
                </Routes>
            </Suspense>
        </ErrorBoundary>
    );
}

export default App;

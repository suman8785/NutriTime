import axios from 'axios';
import { store } from '../store';
import { logout, setTokens } from '../store/slices/authSlice';

const API_BASE_URL = (import.meta as any).env?.VITE_API_URL || '/api/v1';

const api = axios.create({
    baseURL: API_BASE_URL,
    headers: {
        'Content-Type': 'application/json',
    },
});

// Request interceptor to add auth token
api.interceptors.request.use(
    (config) => {
        const token = localStorage.getItem('accessToken');
        if (token) {
            config.headers.Authorization = `Bearer ${token}`;
        }
        return config;
    },
    (error) => {
        return Promise.reject(error);
    }
);

// Response interceptor to handle token refresh
api.interceptors.response.use(
    (response) => response,
    async (error) => {
        const originalRequest = error.config;

        // If 401 and we haven't tried to refresh yet
        if (error.response?.status === 401 && !originalRequest._retry) {
            originalRequest._retry = true;

            const refreshToken = localStorage.getItem('refreshToken');

            if (refreshToken) {
                try {
                    const response = await axios.post(`${API_BASE_URL}/auth/refresh`, {
                        refresh_token: refreshToken,
                    });

                    const { access_token, refresh_token: newRefreshToken } = response.data;

                    store.dispatch(setTokens({
                        access_token,
                        refresh_token: newRefreshToken,
                    }));

                    originalRequest.headers.Authorization = `Bearer ${access_token}`;
                    return api(originalRequest);
                } catch (refreshError) {
                    // Refresh failed, logout user
                    store.dispatch(logout());
                    window.location.href = '/login';
                    return Promise.reject(refreshError);
                }
            } else {
                store.dispatch(logout());
                window.location.href = '/login';
            }
        }

        return Promise.reject(error);
    }
);

export default api;

// API helper functions
export const authAPI = {
    login: (email: string, password: string) => api.post('/auth/login', { email, password }),
    register: (data: { email: string; password: string; full_name: string }) => api.post('/auth/register', data),
    logout: () => api.post('/auth/logout'),
    refresh: (refreshToken: string) => api.post('/auth/refresh', { refresh_token: refreshToken }),
    googleAuth: () => api.get('/auth/google'),
    verifyEmail: (token: string) => api.get(`/auth/verify/${token}`),
    forgotPassword: (email: string) => api.post('/auth/forgot-password', { email }),
    resetPassword: (token: string, password: string) => api.post('/auth/reset-password', { token, new_password: password }),
};

export const userAPI = {
    getCurrentUser: () => api.get('/users/me'),
    updateProfile: (data: any) => api.patch('/users/me', data),
    getDiseases: () => api.get('/users/diseases'),
    addDisease: (disease: string, severity?: string) => api.post('/users/me/diseases', { disease_type: disease, severity }),
    removeDisease: (disease: string) => api.delete(`/users/me/diseases/${disease}`),
    updatePreferences: (prefs: any) => api.put('/users/me/preferences', prefs),
    completeOnboarding: () => api.post('/users/me/onboarding/complete'),
    getStats: () => api.get('/users/me/stats'),
};

export const dietAPI = {
    generatePlan: (data?: any) => api.post('/diet/generate', data),
    getCurrentPlan: () => api.get('/diet/current'),
    getTodayPlan: () => api.get('/diet/today'),
    getDayPlan: (date: string) => api.get(`/diet/day/${date}`),
    getPlanHistory: (limit?: number) => api.get(`/diet/history?limit=${limit || 4}`),
    deletePlan: (planId: string) => api.delete(`/diet/${planId}`),
};

export const mealAPI = {
    completeMeal: (data: any) => api.post('/meals/complete', data),
    reportMissed: (data: any) => api.post('/meals/missed', data),
    chooseRecovery: (data: any) => api.post('/meals/recovery', data),
    getMealStatus: (mealType: string) => api.get(`/meals/status/${mealType}`),
    getTodayStatus: () => api.get('/meals/today-status'),
    getHistory: (days?: number) => api.get(`/meals/history?days=${days || 7}`),
    getPendingAlerts: () => api.get('/meals/alerts/pending'),
};

export const healthScoreAPI = {
    getCurrentScore: () => api.get('/health-score/current'),
    getWeeklySummary: () => api.get('/health-score/weekly-summary'),
    getHistory: (days?: number) => api.get(`/health-score/history?days=${days || 30}`),
    getBreakdown: () => api.get('/health-score/breakdown'),
    getLeaderboard: () => api.get('/health-score/leaderboard'),
    checkBonuses: () => api.post('/health-score/check-bonuses'),
};

export const notificationAPI = {
    subscribe: (subscription: any) => api.post('/notifications/subscribe', subscription),
    unsubscribe: (endpoint: string) => api.delete(`/notifications/subscribe?endpoint=${endpoint}`),
    getPreferences: () => api.get('/notifications/preferences'),
    updatePreferences: (prefs: any) => api.put('/notifications/preferences', prefs),
    getNotifications: (unreadOnly?: boolean) => api.get(`/notifications/list?unread_only=${unreadOnly || false}`),
    markRead: (id: string) => api.post(`/notifications/mark-read/${id}`),
    markAllRead: () => api.post('/notifications/mark-all-read'),
    getVapidKey: () => api.get('/notifications/vapid-key'),
};

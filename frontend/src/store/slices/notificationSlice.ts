import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit';
import api from '../../services/api';

interface Notification {
    id: string;
    title: string;
    body: string;
    type: string;
    read: boolean;
    created_at: string;
}

interface NotificationState {
    notifications: Notification[];
    unreadCount: number;
    preferences: {
        push_enabled: boolean;
        email_enabled: boolean;
        meal_reminders: boolean;
        missed_meal_alerts: boolean;
        daily_summary: boolean;
        weekly_report: boolean;
        reminder_minutes_before: number;
    };
    isLoading: boolean;
}

const initialState: NotificationState = {
    notifications: [],
    unreadCount: 0,
    preferences: {
        push_enabled: true,
        email_enabled: true,
        meal_reminders: true,
        missed_meal_alerts: true,
        daily_summary: true,
        weekly_report: true,
        reminder_minutes_before: 15,
    },
    isLoading: false,
};

// Async thunks
export const fetchNotifications = createAsyncThunk(
    'notifications/fetch',
    async (unreadOnly: boolean = false, { rejectWithValue }) => {
        try {
            const response = await api.get(`/notifications/list?unread_only=${unreadOnly}`);
            return response.data;
        } catch (error: any) {
            return rejectWithValue(error.response?.data?.detail || 'Failed to fetch notifications');
        }
    }
);

export const markAsRead = createAsyncThunk(
    'notifications/markRead',
    async (notificationId: string, { rejectWithValue }) => {
        try {
            await api.post(`/notifications/mark-read/${notificationId}`);
            return notificationId;
        } catch (error: any) {
            return rejectWithValue(error.response?.data?.detail || 'Failed to mark as read');
        }
    }
);

export const markAllAsRead = createAsyncThunk(
    'notifications/markAllRead',
    async (_, { rejectWithValue }) => {
        try {
            await api.post('/notifications/mark-all-read');
            return true;
        } catch (error: any) {
            return rejectWithValue(error.response?.data?.detail || 'Failed to mark all as read');
        }
    }
);

export const fetchPreferences = createAsyncThunk(
    'notifications/fetchPrefs',
    async (_, { rejectWithValue }) => {
        try {
            const response = await api.get('/notifications/preferences');
            return response.data;
        } catch (error: any) {
            return rejectWithValue(error.response?.data?.detail || 'Failed to fetch preferences');
        }
    }
);

export const updatePreferences = createAsyncThunk(
    'notifications/updatePrefs',
    async (preferences: Partial<NotificationState['preferences']>, { rejectWithValue }) => {
        try {
            await api.put('/notifications/preferences', preferences);
            return preferences;
        } catch (error: any) {
            return rejectWithValue(error.response?.data?.detail || 'Failed to update preferences');
        }
    }
);

const notificationSlice = createSlice({
    name: 'notifications',
    initialState,
    reducers: {
        addNotification: (state, action: PayloadAction<Notification>) => {
            state.notifications.unshift(action.payload);
            if (!action.payload.read) {
                state.unreadCount += 1;
            }
        },
        clearNotifications: (state) => {
            state.notifications = [];
            state.unreadCount = 0;
        },
    },
    extraReducers: (builder) => {
        builder
            // Fetch notifications
            .addCase(fetchNotifications.pending, (state) => {
                state.isLoading = true;
            })
            .addCase(fetchNotifications.fulfilled, (state, action) => {
                state.isLoading = false;
                state.notifications = action.payload.notifications;
                state.unreadCount = action.payload.unread_count;
            })

            // Mark as read
            .addCase(markAsRead.fulfilled, (state, action) => {
                const notification = state.notifications.find(n => n.id === action.payload);
                if (notification && !notification.read) {
                    notification.read = true;
                    state.unreadCount = Math.max(0, state.unreadCount - 1);
                }
            })

            // Mark all as read
            .addCase(markAllAsRead.fulfilled, (state) => {
                state.notifications.forEach(n => n.read = true);
                state.unreadCount = 0;
            })

            // Fetch preferences
            .addCase(fetchPreferences.fulfilled, (state, action) => {
                state.preferences = { ...state.preferences, ...action.payload };
            })

            // Update preferences
            .addCase(updatePreferences.fulfilled, (state, action) => {
                state.preferences = { ...state.preferences, ...action.payload };
            });
    },
});

export const { addNotification, clearNotifications } = notificationSlice.actions;
export default notificationSlice.reducer;

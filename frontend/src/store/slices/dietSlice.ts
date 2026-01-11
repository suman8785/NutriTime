import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit';
import api from '../../services/api';

// Types
interface FoodItem {
    name: string;
    name_hindi?: string;
    quantity: string;
    category: string;
    alternatives?: string[];
}

interface MealPlan {
    id: string;
    meal_type: string;
    scheduled_time: string;
    window_start: string;
    window_end: string;
    foods: FoodItem[];
    portion_guidance: string;
    disease_warnings: string[];
    is_required: boolean;
}

interface DailyPlan {
    date: string;
    day_name: string;
    meals: MealPlan[];
    daily_notes: string[];
    hydration_reminders: string[];
    exercise_suggestion: string;
}

interface WeeklyPlan {
    id: string;
    user_id: string;
    week_start: string;
    week_end: string;
    days: DailyPlan[];
    disease_codes: string[];
    dietary_preference: string;
    personalization_notes: string[];
}

interface MealLog {
    meal_type: string;
    scheduled_time: string;
    status: 'pending' | 'completed' | 'delayed' | 'missed';
    actual_time?: string;
    delay_minutes?: number;
}

interface DietState {
    currentPlan: WeeklyPlan | null;
    todayPlan: DailyPlan | null;
    mealLogs: MealLog[];
    pendingAlerts: any[];
    isLoading: boolean;
    isGenerating: boolean;
    error: string | null;
}

const initialState: DietState = {
    currentPlan: null,
    todayPlan: null,
    mealLogs: [],
    pendingAlerts: [],
    isLoading: false,
    isGenerating: false,
    error: null,
};

// Async thunks
export const generateDietPlan = createAsyncThunk(
    'diet/generate',
    async (data: { start_date?: string; regenerate_existing?: boolean }, { rejectWithValue }) => {
        try {
            const response = await api.post('/diet/generate', data);
            return response.data;
        } catch (error: any) {
            return rejectWithValue(error.response?.data?.detail || 'Failed to generate diet plan');
        }
    }
);

export const fetchCurrentPlan = createAsyncThunk(
    'diet/fetchCurrent',
    async (_, { rejectWithValue }) => {
        try {
            const response = await api.get('/diet/current');
            return response.data;
        } catch (error: any) {
            return rejectWithValue(error.response?.data?.detail || 'No active plan found');
        }
    }
);

export const fetchTodayPlan = createAsyncThunk(
    'diet/fetchToday',
    async (_, { rejectWithValue }) => {
        try {
            const response = await api.get('/diet/today');
            return response.data;
        } catch (error: any) {
            return rejectWithValue(error.response?.data?.detail || 'Failed to fetch today\'s plan');
        }
    }
);

export const completeMeal = createAsyncThunk(
    'diet/completeMeal',
    async (data: {
        meal_id: string;
        actual_time: string;
        foods_eaten?: string[];
        energy_level?: number;
        mood?: string;
        notes?: string;
    }, { rejectWithValue }) => {
        try {
            const response = await api.post('/meals/complete', data);
            return response.data;
        } catch (error: any) {
            return rejectWithValue(error.response?.data?.detail || 'Failed to log meal');
        }
    }
);

export const reportMissedMeal = createAsyncThunk(
    'diet/reportMissed',
    async (data: { meal_id: string; reason?: string; will_take_recovery: boolean }, { rejectWithValue }) => {
        try {
            const response = await api.post('/meals/missed', data);
            return response.data;
        } catch (error: any) {
            return rejectWithValue(error.response?.data?.detail || 'Failed to report missed meal');
        }
    }
);

export const chooseRecovery = createAsyncThunk(
    'diet/chooseRecovery',
    async (data: { alert_id: string; recovery_option_index: number }, { rejectWithValue }) => {
        try {
            const response = await api.post('/meals/recovery', data);
            return response.data;
        } catch (error: any) {
            return rejectWithValue(error.response?.data?.detail || 'Failed to process recovery');
        }
    }
);

export const fetchTodayStatus = createAsyncThunk(
    'diet/fetchTodayStatus',
    async (_, { rejectWithValue }) => {
        try {
            const response = await api.get('/meals/today-status');
            return response.data;
        } catch (error: any) {
            return rejectWithValue(error.response?.data?.detail || 'Failed to fetch status');
        }
    }
);

export const fetchPendingAlerts = createAsyncThunk(
    'diet/fetchPendingAlerts',
    async (_, { rejectWithValue }) => {
        try {
            const response = await api.get('/meals/alerts/pending');
            return response.data.alerts;
        } catch (error: any) {
            return rejectWithValue(error.response?.data?.detail || 'Failed to fetch alerts');
        }
    }
);

const dietSlice = createSlice({
    name: 'diet',
    initialState,
    reducers: {
        clearError: (state) => {
            state.error = null;
        },
        updateMealStatus: (state, action: PayloadAction<{ meal_type: string; status: string }>) => {
            const mealIndex = state.mealLogs.findIndex(m => m.meal_type === action.payload.meal_type);
            if (mealIndex >= 0) {
                state.mealLogs[mealIndex].status = action.payload.status as any;
            }
        },
    },
    extraReducers: (builder) => {
        builder
            // Generate diet plan
            .addCase(generateDietPlan.pending, (state) => {
                state.isGenerating = true;
                state.error = null;
            })
            .addCase(generateDietPlan.fulfilled, (state, action) => {
                state.isGenerating = false;
                state.currentPlan = action.payload;
                // Set today's plan
                const today = new Date().toISOString().split('T')[0];
                state.todayPlan = action.payload.days?.find((d: DailyPlan) => d.date === today) || action.payload.days?.[0];
            })
            .addCase(generateDietPlan.rejected, (state, action) => {
                state.isGenerating = false;
                state.error = action.payload as string;
            })

            // Fetch current plan
            .addCase(fetchCurrentPlan.pending, (state) => {
                state.isLoading = true;
            })
            .addCase(fetchCurrentPlan.fulfilled, (state, action) => {
                state.isLoading = false;
                state.currentPlan = action.payload;
            })
            .addCase(fetchCurrentPlan.rejected, (state, action) => {
                state.isLoading = false;
                state.error = action.payload as string;
            })

            // Fetch today's plan
            .addCase(fetchTodayPlan.fulfilled, (state, action) => {
                state.todayPlan = action.payload;
            })

            // Complete meal
            .addCase(completeMeal.fulfilled, (state, action) => {
                // Update meal log status
                const mealType = action.meta.arg.meal_id;
                const existing = state.mealLogs.find(m => m.meal_type === mealType);
                if (existing) {
                    existing.status = action.payload.status;
                    existing.actual_time = action.meta.arg.actual_time;
                } else {
                    state.mealLogs.push({
                        meal_type: mealType,
                        scheduled_time: '',
                        status: action.payload.status,
                        actual_time: action.meta.arg.actual_time,
                    });
                }
            })

            // Fetch today status
            .addCase(fetchTodayStatus.fulfilled, (state, action) => {
                state.mealLogs = action.payload.meals;
            })

            // Fetch pending alerts
            .addCase(fetchPendingAlerts.fulfilled, (state, action) => {
                state.pendingAlerts = action.payload;
            });
    },
});

export const { clearError, updateMealStatus } = dietSlice.actions;
export default dietSlice.reducer;

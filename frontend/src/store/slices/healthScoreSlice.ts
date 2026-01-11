import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import api from '../../services/api';

// Types
interface ScoreChange {
    type: string;
    points: number;
    reason: string;
    timestamp: string;
}

interface ScoreInsight {
    category: string;
    title: string;
    description: string;
    suggestion: string;
    priority: string;
}

interface HealthScoreState {
    currentScore: number;
    tier: 'gold' | 'silver' | 'bronze' | 'needs_attention';
    tierProgress: number;
    streakDays: number;
    todayChanges: ScoreChange[];
    insights: ScoreInsight[];
    weeklyTrend: string;
    motivationalMessage: string;
    weeklySummary: any | null;
    history: any[];
    isLoading: boolean;
    error: string | null;
}

const initialState: HealthScoreState = {
    currentScore: 70,
    tier: 'bronze',
    tierProgress: 50,
    streakDays: 0,
    todayChanges: [],
    insights: [],
    weeklyTrend: 'stable',
    motivationalMessage: '',
    weeklySummary: null,
    history: [],
    isLoading: false,
    error: null,
};

// Async thunks
export const fetchHealthScore = createAsyncThunk(
    'healthScore/fetch',
    async (_, { rejectWithValue }) => {
        try {
            const response = await api.get('/health-score/current');
            return response.data;
        } catch (error: any) {
            return rejectWithValue(error.response?.data?.detail || 'Failed to fetch health score');
        }
    }
);

export const fetchWeeklySummary = createAsyncThunk(
    'healthScore/fetchWeekly',
    async (_, { rejectWithValue }) => {
        try {
            const response = await api.get('/health-score/weekly-summary');
            return response.data;
        } catch (error: any) {
            return rejectWithValue(error.response?.data?.detail || 'Failed to fetch weekly summary');
        }
    }
);

export const fetchScoreHistory = createAsyncThunk(
    'healthScore/fetchHistory',
    async (days: number = 30, { rejectWithValue }) => {
        try {
            const response = await api.get(`/health-score/history?days=${days}`);
            return response.data;
        } catch (error: any) {
            return rejectWithValue(error.response?.data?.detail || 'Failed to fetch history');
        }
    }
);

export const checkBonuses = createAsyncThunk(
    'healthScore/checkBonuses',
    async (_, { rejectWithValue }) => {
        try {
            const response = await api.post('/health-score/check-bonuses');
            return response.data;
        } catch (error: any) {
            return rejectWithValue(error.response?.data?.detail || 'Failed to check bonuses');
        }
    }
);

const healthScoreSlice = createSlice({
    name: 'healthScore',
    initialState,
    reducers: {
        updateScore: (state, action) => {
            state.currentScore = Math.max(0, Math.min(100, state.currentScore + action.payload.points));
            if (action.payload.change) {
                state.todayChanges.unshift(action.payload.change);
            }
        },
    },
    extraReducers: (builder) => {
        builder
            // Fetch health score
            .addCase(fetchHealthScore.pending, (state) => {
                state.isLoading = true;
            })
            .addCase(fetchHealthScore.fulfilled, (state, action) => {
                state.isLoading = false;
                state.currentScore = action.payload.current_score;
                state.tier = action.payload.tier;
                state.tierProgress = action.payload.tier_progress;
                state.streakDays = action.payload.streak_days;
                state.todayChanges = action.payload.today_changes || [];
                state.insights = action.payload.insights || [];
                state.weeklyTrend = action.payload.weekly_trend;
                state.motivationalMessage = action.payload.motivational_message;
            })
            .addCase(fetchHealthScore.rejected, (state, action) => {
                state.isLoading = false;
                state.error = action.payload as string;
            })

            // Fetch weekly summary
            .addCase(fetchWeeklySummary.fulfilled, (state, action) => {
                state.weeklySummary = action.payload;
            })

            // Fetch history
            .addCase(fetchScoreHistory.fulfilled, (state, action) => {
                state.history = action.payload.history || [];
            })

            // Check bonuses
            .addCase(checkBonuses.fulfilled, (state, action) => {
                if (action.payload.bonuses_awarded > 0) {
                    state.todayChanges.unshift(...action.payload.details);
                }
            });
    },
});

export const { updateScore } = healthScoreSlice.actions;
export default healthScoreSlice.reducer;

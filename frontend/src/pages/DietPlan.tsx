import { useState, useEffect } from 'react';
import { useSelector } from 'react-redux';
import { RootState } from '../store';
import api from '../services/api';

interface Meal {
  meal_type: string;
  scheduled_time: string;
  window_start: string;
  window_end: string;
  foods: Array<{
    name: string;
    name_hindi?: string;
    quantity: string;
    alternatives?: string[];
  }>;
  portion_guidance: string;
  is_required: boolean;
  pre_meal_note?: string;
  post_meal_note?: string;
  disease_warnings?: string[];
}

interface DayPlan {
  date: string;
  day_name: string;
  meals: Meal[];
  daily_notes: string[];
  hydration_reminders: string[];
  exercise_suggestion: string;
}

interface DietPlan {
  id: string;
  week_start: string;
  week_end: string;
  days: DayPlan[];
  disease_codes: string[];
  dietary_preference: string;
  personalization_notes: string[];
}

function DietPlan() {
  const { user } = useSelector((state: RootState) => state.auth);

  const [plan, setPlan] = useState<DietPlan | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isGenerating, setIsGenerating] = useState(false);
  const [error, setError] = useState('');
  const [selectedDay, setSelectedDay] = useState(0);

  useEffect(() => {
    fetchCurrentPlan();
  }, []);

  const fetchCurrentPlan = async () => {
    setIsLoading(true);
    setError('');
    try {
      const response = await api.get('/diet/current');
      setPlan(response.data);
    } catch (err: any) {
      if (err.response?.status === 404) {
        setPlan(null);
      } else {
        setError(err.response?.data?.detail || 'Failed to load diet plan');
      }
    } finally {
      setIsLoading(false);
    }
  };

  const generatePlan = async () => {
    setIsGenerating(true);
    setError('');
    try {
      const response = await api.post('/diet/generate', { regenerate_existing: true });
      setPlan(response.data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to generate diet plan');
    } finally {
      setIsGenerating(false);
    }
  };

  const formatMealType = (type: string) => {
    return type.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
  };

  const formatDate = (dateStr: string) => {
    const d = new Date(dateStr);
    return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
  };

  if (isLoading) {
    return (
      <div className="loading-container">
        <div className="spinner"></div>
        <p>Loading your diet plan...</p>
        <style>{`
                    .loading-container {
                        display: flex;
                        flex-direction: column;
                        align-items: center;
                        justify-content: center;
                        min-height: 400px;
                        color: #6B7280;
                    }
                    .spinner {
                        width: 40px;
                        height: 40px;
                        border: 3px solid #E5E7EB;
                        border-top-color: #0D9488;
                        border-radius: 50%;
                        animation: spin 0.8s linear infinite;
                        margin-bottom: 1rem;
                    }
                    @keyframes spin {
                        to { transform: rotate(360deg); }
                    }
                `}</style>
      </div>
    );
  }

  if (!plan) {
    return (
      <div className="no-plan">
        <div className="no-plan-content">
          <svg className="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
          </svg>
          <h2>No Diet Plan Yet</h2>
          <p>Generate a personalized 7-day diet plan based on your health conditions and preferences.</p>
          {error && <p className="error-text">{error}</p>}
          <button
            className="btn-generate"
            onClick={generatePlan}
            disabled={isGenerating}
          >
            {isGenerating ? 'Generating...' : 'Generate Diet Plan'}
          </button>
        </div>
        <style>{`
                    .no-plan {
                        display: flex;
                        align-items: center;
                        justify-content: center;
                        min-height: 500px;
                    }
                    .no-plan-content {
                        text-align: center;
                        max-width: 400px;
                    }
                    .no-plan .icon {
                        width: 64px;
                        height: 64px;
                        color: #9CA3AF;
                        margin-bottom: 1.5rem;
                    }
                    .no-plan h2 {
                        font-size: 1.25rem;
                        font-weight: 600;
                        color: #111827;
                        margin: 0 0 0.5rem;
                    }
                    .no-plan p {
                        color: #6B7280;
                        margin: 0 0 1.5rem;
                    }
                    .error-text {
                        color: #EF4444;
                    }
                    .btn-generate {
                        padding: 0.875rem 1.5rem;
                        background: #0D9488;
                        color: white;
                        border: none;
                        border-radius: 0.5rem;
                        font-size: 1rem;
                        font-weight: 600;
                        cursor: pointer;
                    }
                    .btn-generate:hover:not(:disabled) {
                        background: #0F766E;
                    }
                    .btn-generate:disabled {
                        opacity: 0.6;
                        cursor: not-allowed;
                    }
                `}</style>
      </div>
    );
  }

  const currentDay = plan.days[selectedDay];

  return (
    <div className="diet-plan-page">
      {/* Header */}
      <div className="page-header">
        <div className="header-info">
          <h1>Your Diet Plan</h1>
          <p className="date-range">{formatDate(plan.week_start)} - {formatDate(plan.week_end)}</p>
        </div>
        <button
          className="btn-regenerate"
          onClick={generatePlan}
          disabled={isGenerating}
        >
          {isGenerating ? 'Regenerating...' : 'Regenerate Plan'}
        </button>
      </div>

      {error && <div className="error-banner">{error}</div>}

      {/* Day Selector */}
      <div className="day-tabs">
        {plan.days.map((day, idx) => (
          <button
            key={day.date}
            className={`day-tab ${idx === selectedDay ? 'active' : ''}`}
            onClick={() => setSelectedDay(idx)}
          >
            <span className="day-name">{day.day_name.slice(0, 3)}</span>
            <span className="day-date">{formatDate(day.date)}</span>
          </button>
        ))}
      </div>

      {/* Daily Plan */}
      <div className="day-plan">
        {/* Daily Notes */}
        {currentDay.daily_notes.length > 0 && (
          <div className="daily-notes">
            {currentDay.daily_notes.map((note, idx) => (
              <div key={idx} className="note-item">{note}</div>
            ))}
          </div>
        )}

        {/* Meals */}
        <div className="meals-list">
          {currentDay.meals.map((meal, idx) => (
            <div key={idx} className={`meal-card ${!meal.is_required ? 'optional' : ''}`}>
              <div className="meal-header">
                <div className="meal-info">
                  <span className="meal-type">{formatMealType(meal.meal_type)}</span>
                  {!meal.is_required && <span className="optional-badge">Optional</span>}
                </div>
                <div className="meal-time">
                  <span className="scheduled">{meal.scheduled_time}</span>
                  <span className="window">({meal.window_start} - {meal.window_end})</span>
                </div>
              </div>

              {meal.pre_meal_note && (
                <div className="meal-note pre">{meal.pre_meal_note}</div>
              )}

              <div className="foods-list">
                {meal.foods.map((food, fidx) => (
                  <div key={fidx} className="food-item">
                    <div className="food-main">
                      <span className="food-name">{food.name}</span>
                      {food.name_hindi && <span className="food-hindi">({food.name_hindi})</span>}
                      <span className="food-qty">{food.quantity}</span>
                    </div>
                    {food.alternatives && food.alternatives.length > 0 && (
                      <div className="food-alternatives">
                        Or try: {food.alternatives.slice(0, 2).join(', ')}
                      </div>
                    )}
                  </div>
                ))}
              </div>

              {meal.disease_warnings && meal.disease_warnings.length > 0 && (
                <div className="meal-warnings">
                  {meal.disease_warnings.map((w, widx) => (
                    <div key={widx} className="warning-item">{w}</div>
                  ))}
                </div>
              )}

              {meal.post_meal_note && (
                <div className="meal-note post">{meal.post_meal_note}</div>
              )}

              <div className="portion-badge">Portion: {meal.portion_guidance}</div>
            </div>
          ))}
        </div>

        {/* Hydration & Exercise */}
        <div className="extras-section">
          <div className="extras-card">
            <h3>Hydration</h3>
            <ul>
              {currentDay.hydration_reminders.map((h, idx) => (
                <li key={idx}>{h}</li>
              ))}
            </ul>
          </div>
          <div className="extras-card">
            <h3>Exercise</h3>
            <p>{currentDay.exercise_suggestion}</p>
          </div>
        </div>
      </div>

      <style>{`
                .diet-plan-page {
                    max-width: 900px;
                    margin: 0 auto;
                }
                
                .page-header {
                    display: flex;
                    justify-content: space-between;
                    align-items: flex-start;
                    margin-bottom: 1.5rem;
                }
                
                .page-header h1 {
                    font-size: 1.5rem;
                    font-weight: 600;
                    color: #111827;
                    margin: 0 0 0.25rem;
                }
                
                .date-range {
                    font-size: 0.875rem;
                    color: #6B7280;
                    margin: 0;
                }
                
                .btn-regenerate {
                    padding: 0.625rem 1rem;
                    background: white;
                    color: #0D9488;
                    border: 1px solid #0D9488;
                    border-radius: 0.5rem;
                    font-size: 0.875rem;
                    font-weight: 500;
                    cursor: pointer;
                }
                
                .btn-regenerate:hover:not(:disabled) {
                    background: #F0FDFA;
                }
                
                .btn-regenerate:disabled {
                    opacity: 0.6;
                    cursor: not-allowed;
                }
                
                .error-banner {
                    padding: 0.875rem 1rem;
                    background: #FEF2F2;
                    border: 1px solid #FECACA;
                    border-radius: 0.5rem;
                    color: #B91C1C;
                    margin-bottom: 1rem;
                }
                
                .day-tabs {
                    display: flex;
                    gap: 0.5rem;
                    overflow-x: auto;
                    padding-bottom: 0.5rem;
                    margin-bottom: 1.5rem;
                }
                
                .day-tab {
                    display: flex;
                    flex-direction: column;
                    align-items: center;
                    padding: 0.75rem 1rem;
                    background: white;
                    border: 1px solid #E5E7EB;
                    border-radius: 0.5rem;
                    cursor: pointer;
                    min-width: 70px;
                    transition: all 0.15s ease;
                }
                
                .day-tab:hover {
                    border-color: #0D9488;
                }
                
                .day-tab.active {
                    background: #0D9488;
                    border-color: #0D9488;
                    color: white;
                }
                
                .day-name {
                    font-weight: 600;
                    font-size: 0.875rem;
                }
                
                .day-date {
                    font-size: 0.75rem;
                    opacity: 0.8;
                }
                
                .daily-notes {
                    background: #FEF3C7;
                    border: 1px solid #FCD34D;
                    border-radius: 0.5rem;
                    padding: 1rem;
                    margin-bottom: 1rem;
                }
                
                .note-item {
                    font-size: 0.875rem;
                    color: #92400E;
                    margin-bottom: 0.5rem;
                }
                
                .note-item:last-child {
                    margin-bottom: 0;
                }
                
                .meals-list {
                    display: flex;
                    flex-direction: column;
                    gap: 1rem;
                }
                
                .meal-card {
                    background: white;
                    border: 1px solid #E5E7EB;
                    border-radius: 0.75rem;
                    padding: 1.25rem;
                }
                
                .meal-card.optional {
                    opacity: 0.9;
                    border-style: dashed;
                }
                
                .meal-header {
                    display: flex;
                    justify-content: space-between;
                    align-items: flex-start;
                    margin-bottom: 1rem;
                }
                
                .meal-info {
                    display: flex;
                    align-items: center;
                    gap: 0.5rem;
                }
                
                .meal-type {
                    font-weight: 600;
                    font-size: 1rem;
                    color: #111827;
                }
                
                .optional-badge {
                    font-size: 0.625rem;
                    padding: 0.25rem 0.5rem;
                    background: #F3F4F6;
                    border-radius: 9999px;
                    color: #6B7280;
                    text-transform: uppercase;
                }
                
                .meal-time {
                    text-align: right;
                }
                
                .scheduled {
                    font-weight: 600;
                    font-size: 0.9375rem;
                    color: #0D9488;
                }
                
                .window {
                    display: block;
                    font-size: 0.75rem;
                    color: #9CA3AF;
                }
                
                .meal-note {
                    font-size: 0.8125rem;
                    padding: 0.625rem 0.75rem;
                    border-radius: 0.375rem;
                    margin-bottom: 0.75rem;
                }
                
                .meal-note.pre {
                    background: #EFF6FF;
                    color: #1E40AF;
                }
                
                .meal-note.post {
                    background: #F0FDF4;
                    color: #166534;
                    margin-top: 0.75rem;
                    margin-bottom: 0;
                }
                
                .foods-list {
                    display: flex;
                    flex-direction: column;
                    gap: 0.75rem;
                }
                
                .food-item {
                    padding-left: 1rem;
                    border-left: 2px solid #E5E7EB;
                }
                
                .food-main {
                    display: flex;
                    flex-wrap: wrap;
                    align-items: baseline;
                    gap: 0.375rem;
                }
                
                .food-name {
                    font-weight: 500;
                    color: #111827;
                }
                
                .food-hindi {
                    font-size: 0.8125rem;
                    color: #6B7280;
                }
                
                .food-qty {
                    font-size: 0.8125rem;
                    color: #0D9488;
                    font-weight: 500;
                }
                
                .food-alternatives {
                    font-size: 0.75rem;
                    color: #9CA3AF;
                    margin-top: 0.25rem;
                }
                
                .meal-warnings {
                    margin-top: 0.75rem;
                    padding: 0.625rem 0.75rem;
                    background: #FEF2F2;
                    border-radius: 0.375rem;
                }
                
                .warning-item {
                    font-size: 0.8125rem;
                    color: #B91C1C;
                }
                
                .portion-badge {
                    display: inline-block;
                    margin-top: 1rem;
                    font-size: 0.75rem;
                    padding: 0.25rem 0.625rem;
                    background: #F3F4F6;
                    border-radius: 9999px;
                    color: #6B7280;
                    text-transform: capitalize;
                }
                
                .extras-section {
                    display: grid;
                    grid-template-columns: repeat(2, 1fr);
                    gap: 1rem;
                    margin-top: 1.5rem;
                }
                
                @media (max-width: 640px) {
                    .extras-section {
                        grid-template-columns: 1fr;
                    }
                }
                
                .extras-card {
                    background: white;
                    border: 1px solid #E5E7EB;
                    border-radius: 0.75rem;
                    padding: 1.25rem;
                }
                
                .extras-card h3 {
                    font-size: 0.875rem;
                    font-weight: 600;
                    color: #111827;
                    margin: 0 0 0.75rem;
                }
                
                .extras-card ul {
                    margin: 0;
                    padding-left: 1.25rem;
                    color: #6B7280;
                    font-size: 0.875rem;
                }
                
                .extras-card li {
                    margin-bottom: 0.375rem;
                }
                
                .extras-card p {
                    margin: 0;
                    color: #6B7280;
                    font-size: 0.875rem;
                }
            `}</style>
    </div>
  );
}

export default DietPlan;

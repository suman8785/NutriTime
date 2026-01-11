import { useState, useEffect } from 'react';
import { useSelector } from 'react-redux';
import { RootState } from '../store';
import { useNavigate } from 'react-router-dom';
import api from '../services/api';

interface TodayMeal {
  meal_type: string;
  scheduled_time: string;
  foods: Array<{ name: string; quantity: string }>;
  is_required: boolean;
}

interface DashboardData {
  today_plan: {
    date: string;
    day_name: string;
    meals: TodayMeal[];
    daily_notes: string[];
  } | null;
  health_score: number;
  streak_days: number;
  next_meal: TodayMeal | null;
  next_meal_in_minutes: number;
}

function Dashboard() {
  const { user } = useSelector((state: RootState) => state.auth);
  const navigate = useNavigate();

  const [data, setData] = useState<DashboardData | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const fetchDashboardData = async () => {
    setIsLoading(true);
    try {
      // Try to get today's diet plan
      let todayPlan = null;
      try {
        const planRes = await api.get('/diet/today');
        todayPlan = planRes.data;
      } catch (err: any) {
        if (err.response?.status !== 404) {
          console.error('Error fetching diet plan:', err);
        }
      }

      // Calculate next meal
      let nextMeal = null;
      let nextMealInMinutes = 0;

      if (todayPlan?.meals) {
        const now = new Date();
        const currentMins = now.getHours() * 60 + now.getMinutes();

        for (const meal of todayPlan.meals) {
          const [h, m] = meal.scheduled_time.split(':').map(Number);
          const mealMins = h * 60 + m;
          if (mealMins > currentMins) {
            nextMeal = meal;
            nextMealInMinutes = mealMins - currentMins;
            break;
          }
        }
      }

      setData({
        today_plan: todayPlan,
        health_score: user?.health_score || 70,
        streak_days: user?.streak_days || 0,
        next_meal: nextMeal,
        next_meal_in_minutes: nextMealInMinutes,
      });
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load dashboard');
    } finally {
      setIsLoading(false);
    }
  };

  const formatMealType = (type: string) => {
    return type.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
  };

  const getScoreColor = (score: number) => {
    if (score >= 90) return '#22C55E';
    if (score >= 75) return '#84CC16';
    if (score >= 60) return '#EAB308';
    if (score >= 40) return '#F97316';
    return '#EF4444';
  };

  const getScoreLabel = (score: number) => {
    if (score >= 90) return 'Excellent';
    if (score >= 75) return 'Good';
    if (score >= 60) return 'Fair';
    if (score >= 40) return 'Needs Work';
    return 'At Risk';
  };

  if (isLoading) {
    return (
      <div className="loading">
        <div className="spinner"></div>
        <style>{`
                    .loading { display: flex; justify-content: center; align-items: center; min-height: 400px; }
                    .spinner { width: 40px; height: 40px; border: 3px solid #E5E7EB; border-top-color: #0D9488; border-radius: 50%; animation: spin 0.8s linear infinite; }
                    @keyframes spin { to { transform: rotate(360deg); } }
                `}</style>
      </div>
    );
  }

  return (
    <div className="dashboard">
      {/* Welcome Header */}
      <div className="welcome-section">
        <h1>Hello, {user?.full_name?.split(' ')[0] || 'there'}!</h1>
        <p>Here's your health overview for today</p>
      </div>

      {error && <div className="error-banner">{error}</div>}

      {/* Stats Grid */}
      <div className="stats-grid">
        {/* Health Score */}
        <div className="stat-card score-card" onClick={() => navigate('/health-score')}>
          <div className="score-visual">
            <svg viewBox="0 0 100 50" className="score-gauge">
              <path
                d="M 10 45 A 35 35 0 1 1 90 45"
                fill="none"
                stroke="#E5E7EB"
                strokeWidth="8"
                strokeLinecap="round"
              />
              <path
                d="M 10 45 A 35 35 0 1 1 90 45"
                fill="none"
                stroke={getScoreColor(data?.health_score || 70)}
                strokeWidth="8"
                strokeLinecap="round"
                strokeDasharray={`${(data?.health_score || 70) * 1.1} 110`}
              />
            </svg>
            <div className="score-value">{Math.round(data?.health_score || 70)}</div>
          </div>
          <div className="score-label" style={{ color: getScoreColor(data?.health_score || 70) }}>
            {getScoreLabel(data?.health_score || 70)}
          </div>
          <span className="card-title">Health Score</span>
        </div>

        {/* Streak */}
        <div className="stat-card">
          <span className="stat-value">{data?.streak_days || 0}</span>
          <span className="stat-label">Day Streak</span>
          {(data?.streak_days || 0) > 0 && (
            <span className="streak-emoji">🔥</span>
          )}
        </div>

        {/* Next Meal */}
        <div className="stat-card next-meal-card">
          {data?.next_meal ? (
            <>
              <span className="next-meal-time">{data.next_meal.scheduled_time}</span>
              <span className="next-meal-type">{formatMealType(data.next_meal.meal_type)}</span>
              <span className="next-meal-in">
                in {Math.floor(data.next_meal_in_minutes / 60)}h {data.next_meal_in_minutes % 60}m
              </span>
            </>
          ) : (
            <>
              <span className="next-meal-type">All done!</span>
              <span className="next-meal-in">No more meals today</span>
            </>
          )}
        </div>
      </div>

      {/* Today's Plan */}
      {data?.today_plan ? (
        <div className="today-section">
          <div className="section-header">
            <h2>Today's Meals</h2>
            <span className="day-label">{data.today_plan.day_name}</span>
          </div>

          {data.today_plan.daily_notes.length > 0 && (
            <div className="daily-tip">
              {data.today_plan.daily_notes[0]}
            </div>
          )}

          <div className="meals-timeline">
            {data.today_plan.meals.map((meal, idx) => {
              const now = new Date();
              const currentMins = now.getHours() * 60 + now.getMinutes();
              const [h, m] = meal.scheduled_time.split(':').map(Number);
              const mealMins = h * 60 + m;
              const isPast = mealMins < currentMins;
              const isCurrent = Math.abs(mealMins - currentMins) < 30;

              return (
                <div
                  key={idx}
                  className={`meal-item ${isPast ? 'past' : ''} ${isCurrent ? 'current' : ''}`}
                >
                  <div className="meal-time">{meal.scheduled_time}</div>
                  <div className="meal-dot"></div>
                  <div className="meal-content">
                    <span className="meal-name">{formatMealType(meal.meal_type)}</span>
                    <span className="meal-foods">
                      {meal.foods.slice(0, 2).map(f => f.name).join(', ')}
                      {meal.foods.length > 2 && ` +${meal.foods.length - 2} more`}
                    </span>
                  </div>
                </div>
              );
            })}
          </div>

          <button className="btn-view-plan" onClick={() => navigate('/diet-plan')}>
            View Full Diet Plan
          </button>
        </div>
      ) : (
        <div className="no-plan-section">
          <h2>No Diet Plan Yet</h2>
          <p>Generate your personalized 7-day diet plan based on your health conditions.</p>
          <button className="btn-generate" onClick={() => navigate('/diet-plan')}>
            Generate Diet Plan
          </button>
        </div>
      )}

      <style>{`
                .dashboard {
                    max-width: 800px;
                    margin: 0 auto;
                }
                
                .welcome-section {
                    margin-bottom: 1.5rem;
                }
                
                .welcome-section h1 {
                    font-size: 1.5rem;
                    font-weight: 600;
                    color: #111827;
                    margin: 0 0 0.25rem;
                }
                
                .welcome-section p {
                    color: #6B7280;
                    margin: 0;
                }
                
                .error-banner {
                    padding: 0.875rem 1rem;
                    background: #FEF2F2;
                    border: 1px solid #FECACA;
                    border-radius: 0.5rem;
                    color: #B91C1C;
                    margin-bottom: 1rem;
                }
                
                .stats-grid {
                    display: grid;
                    grid-template-columns: repeat(3, 1fr);
                    gap: 1rem;
                    margin-bottom: 1.5rem;
                }
                
                @media (max-width: 640px) {
                    .stats-grid { grid-template-columns: 1fr; }
                }
                
                .stat-card {
                    background: white;
                    border-radius: 0.75rem;
                    padding: 1.25rem;
                    box-shadow: 0 1px 3px rgba(0,0,0,0.1);
                    display: flex;
                    flex-direction: column;
                    align-items: center;
                    text-align: center;
                    cursor: pointer;
                    transition: transform 0.15s ease;
                }
                
                .stat-card:hover {
                    transform: translateY(-2px);
                }
                
                .score-card {
                    position: relative;
                }
                
                .score-visual {
                    position: relative;
                    width: 100px;
                    height: 60px;
                }
                
                .score-gauge {
                    width: 100%;
                    height: 100%;
                }
                
                .score-value {
                    position: absolute;
                    bottom: 0;
                    left: 50%;
                    transform: translateX(-50%);
                    font-size: 1.5rem;
                    font-weight: 700;
                    color: #111827;
                }
                
                .score-label {
                    font-size: 0.875rem;
                    font-weight: 600;
                    margin: 0.5rem 0 0.25rem;
                }
                
                .card-title {
                    font-size: 0.75rem;
                    color: #9CA3AF;
                }
                
                .stat-value {
                    font-size: 2rem;
                    font-weight: 700;
                    color: #111827;
                }
                
                .stat-label {
                    font-size: 0.875rem;
                    color: #6B7280;
                }
                
                .streak-emoji {
                    font-size: 1.25rem;
                    margin-top: 0.25rem;
                }
                
                .next-meal-card {
                    background: linear-gradient(135deg, #0D9488 0%, #0F766E 100%);
                    color: white;
                }
                
                .next-meal-time {
                    font-size: 1.75rem;
                    font-weight: 700;
                }
                
                .next-meal-type {
                    font-size: 0.9375rem;
                    opacity: 0.9;
                }
                
                .next-meal-in {
                    font-size: 0.75rem;
                    opacity: 0.8;
                    margin-top: 0.25rem;
                }
                
                .today-section, .no-plan-section {
                    background: white;
                    border-radius: 0.75rem;
                    padding: 1.5rem;
                    box-shadow: 0 1px 3px rgba(0,0,0,0.1);
                }
                
                .section-header {
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                    margin-bottom: 1rem;
                }
                
                .section-header h2 {
                    font-size: 1.125rem;
                    font-weight: 600;
                    color: #111827;
                    margin: 0;
                }
                
                .day-label {
                    font-size: 0.875rem;
                    color: #0D9488;
                    font-weight: 500;
                }
                
                .daily-tip {
                    font-size: 0.875rem;
                    color: #92400E;
                    background: #FEF3C7;
                    padding: 0.75rem 1rem;
                    border-radius: 0.5rem;
                    margin-bottom: 1rem;
                }
                
                .meals-timeline {
                    position: relative;
                    padding-left: 100px;
                }
                
                .meal-item {
                    position: relative;
                    padding: 0.75rem 0 0.75rem 1.5rem;
                    border-left: 2px solid #E5E7EB;
                }
                
                .meal-item.past {
                    opacity: 0.5;
                }
                
                .meal-item.current {
                    border-left-color: #0D9488;
                }
                
                .meal-item.current .meal-dot {
                    background: #0D9488;
                    box-shadow: 0 0 0 4px rgba(13,148,136,0.2);
                }
                
                .meal-time {
                    position: absolute;
                    left: -100px;
                    width: 80px;
                    text-align: right;
                    font-size: 0.875rem;
                    font-weight: 500;
                    color: #6B7280;
                }
                
                .meal-dot {
                    position: absolute;
                    left: -6px;
                    top: 1rem;
                    width: 10px;
                    height: 10px;
                    background: #D1D5DB;
                    border-radius: 50%;
                }
                
                .meal-content {
                    display: flex;
                    flex-direction: column;
                }
                
                .meal-name {
                    font-weight: 500;
                    color: #111827;
                }
                
                .meal-foods {
                    font-size: 0.8125rem;
                    color: #6B7280;
                }
                
                .btn-view-plan, .btn-generate {
                    display: block;
                    width: 100%;
                    padding: 0.875rem 1rem;
                    background: #0D9488;
                    color: white;
                    border: none;
                    border-radius: 0.5rem;
                    font-size: 0.9375rem;
                    font-weight: 600;
                    cursor: pointer;
                    margin-top: 1.25rem;
                    transition: background 0.15s ease;
                }
                
                .btn-view-plan:hover, .btn-generate:hover {
                    background: #0F766E;
                }
                
                .no-plan-section {
                    text-align: center;
                    padding: 2.5rem 1.5rem;
                }
                
                .no-plan-section h2 {
                    font-size: 1.125rem;
                    font-weight: 600;
                    color: #111827;
                    margin: 0 0 0.5rem;
                }
                
                .no-plan-section p {
                    color: #6B7280;
                    margin: 0 0 1rem;
                }
            `}</style>
    </div>
  );
}

export default Dashboard;

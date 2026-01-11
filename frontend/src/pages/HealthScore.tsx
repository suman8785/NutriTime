import { useState, useEffect } from 'react';
import { useSelector } from 'react-redux';
import { RootState } from '../store';
import api from '../services/api';

interface ScoreData {
  current_score: number;
  tier: {
    label: string;
    color: string;
  };
  streak_days: number;
  today_changes: Array<{
    type: string;
    points: number;
    reason: string;
  }>;
  insights: Array<{
    type: string;
    title: string;
    message: string;
  }>;
}

interface HistoryPoint {
  date: string;
  total_change: number;
}

function HealthScore() {
  const { user } = useSelector((state: RootState) => state.auth);

  const [scoreData, setScoreData] = useState<ScoreData | null>(null);
  const [history, setHistory] = useState<HistoryPoint[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    fetchScoreData();
  }, []);

  const fetchScoreData = async () => {
    setIsLoading(true);
    try {
      // Get current score
      const scoreRes = await api.get('/health-score/current');
      setScoreData(scoreRes.data);

      // Get history
      try {
        const historyRes = await api.get('/health-score/history?days=14');
        setHistory(historyRes.data.history || []);
      } catch (e) {
        // History may not exist yet
        setHistory([]);
      }
    } catch (err: any) {
      // Use user's score if API fails
      setScoreData({
        current_score: user?.health_score || 70,
        tier: { label: 'Fair', color: '#EAB308' },
        streak_days: user?.streak_days || 0,
        today_changes: [],
        insights: [
          {
            type: 'tip',
            title: 'Get Started',
            message: 'Log your meals on time to start building your health score!'
          }
        ]
      });
    } finally {
      setIsLoading(false);
    }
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

  const score = scoreData?.current_score || user?.health_score || 70;
  const scoreColor = getScoreColor(score);

  return (
    <div className="health-score-page">
      <div className="page-header">
        <h1>Health Score</h1>
      </div>

      {error && <div className="error-banner">{error}</div>}

      {/* Score Display */}
      <div className="score-section">
        <div className="score-circle" style={{ borderColor: scoreColor }}>
          <span className="score-value">{Math.round(score)}</span>
          <span className="score-max">/100</span>
        </div>
        <div className="score-info">
          <span className="score-tier" style={{ color: scoreColor }}>
            {scoreData?.tier?.label || getScoreLabel(score)}
          </span>
          <span className="score-desc">Your overall health adherence score</span>
        </div>
      </div>

      {/* Stats Row */}
      <div className="stats-row">
        <div className="stat-item">
          <span className="stat-value">{scoreData?.streak_days || 0}</span>
          <span className="stat-label">Day Streak</span>
        </div>
        <div className="stat-item">
          <span className="stat-value">
            {scoreData?.today_changes?.reduce((sum, c) => sum + c.points, 0) || 0}
          </span>
          <span className="stat-label">Today's Points</span>
        </div>
        <div className="stat-item">
          <span className="stat-value">
            {history.length > 0 ?
              Math.round(history.reduce((s, h) => s + h.total_change, 0) / history.length) : 0}
          </span>
          <span className="stat-label">Avg Daily Change</span>
        </div>
      </div>

      {/* Today's Activity */}
      {scoreData?.today_changes && scoreData.today_changes.length > 0 && (
        <div className="section-card">
          <h2>Today's Activity</h2>
          <div className="activity-list">
            {scoreData.today_changes.map((change, idx) => (
              <div key={idx} className={`activity-item ${change.points >= 0 ? 'positive' : 'negative'}`}>
                <span className="activity-points">
                  {change.points >= 0 ? '+' : ''}{change.points}
                </span>
                <span className="activity-reason">{change.reason}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Insights */}
      {scoreData?.insights && scoreData.insights.length > 0 && (
        <div className="section-card">
          <h2>Insights & Tips</h2>
          <div className="insights-list">
            {scoreData.insights.map((insight, idx) => (
              <div key={idx} className={`insight-item ${insight.type}`}>
                <span className="insight-title">{insight.title}</span>
                <span className="insight-message">{insight.message}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* How Score Works */}
      <div className="section-card">
        <h2>How Your Score Works</h2>
        <div className="rules-grid">
          <div className="rule-item positive">
            <span className="rule-icon">+</span>
            <div className="rule-content">
              <span className="rule-title">Meal on time</span>
              <span className="rule-points">+3 points</span>
            </div>
          </div>
          <div className="rule-item positive">
            <span className="rule-icon">+</span>
            <div className="rule-content">
              <span className="rule-title">Meal within window</span>
              <span className="rule-points">+2 points</span>
            </div>
          </div>
          <div className="rule-item positive">
            <span className="rule-icon">+</span>
            <div className="rule-content">
              <span className="rule-title">Daily streak bonus</span>
              <span className="rule-points">+1 per day</span>
            </div>
          </div>
          <div className="rule-item negative">
            <span className="rule-icon">-</span>
            <div className="rule-content">
              <span className="rule-title">Missed meal</span>
              <span className="rule-points">-5 points</span>
            </div>
          </div>
        </div>
      </div>

      {/* Score Tiers */}
      <div className="section-card">
        <h2>Score Tiers</h2>
        <div className="tiers-list">
          <div className={`tier-item ${score >= 90 ? 'active' : ''}`}>
            <span className="tier-bar" style={{ background: '#22C55E' }}></span>
            <span className="tier-label">Excellent</span>
            <span className="tier-range">90-100</span>
          </div>
          <div className={`tier-item ${score >= 75 && score < 90 ? 'active' : ''}`}>
            <span className="tier-bar" style={{ background: '#84CC16' }}></span>
            <span className="tier-label">Good</span>
            <span className="tier-range">75-89</span>
          </div>
          <div className={`tier-item ${score >= 60 && score < 75 ? 'active' : ''}`}>
            <span className="tier-bar" style={{ background: '#EAB308' }}></span>
            <span className="tier-label">Fair</span>
            <span className="tier-range">60-74</span>
          </div>
          <div className={`tier-item ${score >= 40 && score < 60 ? 'active' : ''}`}>
            <span className="tier-bar" style={{ background: '#F97316' }}></span>
            <span className="tier-label">Needs Work</span>
            <span className="tier-range">40-59</span>
          </div>
          <div className={`tier-item ${score < 40 ? 'active' : ''}`}>
            <span className="tier-bar" style={{ background: '#EF4444' }}></span>
            <span className="tier-label">At Risk</span>
            <span className="tier-range">0-39</span>
          </div>
        </div>
      </div>

      <style>{`
                .health-score-page {
                    max-width: 700px;
                    margin: 0 auto;
                }
                
                .page-header {
                    margin-bottom: 1.5rem;
                }
                
                .page-header h1 {
                    font-size: 1.5rem;
                    font-weight: 600;
                    color: #111827;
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
                
                .score-section {
                    display: flex;
                    flex-direction: column;
                    align-items: center;
                    background: white;
                    border-radius: 1rem;
                    padding: 2rem;
                    box-shadow: 0 1px 3px rgba(0,0,0,0.1);
                    margin-bottom: 1rem;
                }
                
                .score-circle {
                    width: 140px;
                    height: 140px;
                    border-radius: 50%;
                    border: 8px solid;
                    display: flex;
                    flex-direction: column;
                    align-items: center;
                    justify-content: center;
                    margin-bottom: 1rem;
                }
                
                .score-value {
                    font-size: 2.5rem;
                    font-weight: 700;
                    color: #111827;
                    line-height: 1;
                }
                
                .score-max {
                    font-size: 1rem;
                    color: #9CA3AF;
                }
                
                .score-info {
                    text-align: center;
                }
                
                .score-tier {
                    display: block;
                    font-size: 1.25rem;
                    font-weight: 600;
                    margin-bottom: 0.25rem;
                }
                
                .score-desc {
                    font-size: 0.875rem;
                    color: #6B7280;
                }
                
                .stats-row {
                    display: grid;
                    grid-template-columns: repeat(3, 1fr);
                    gap: 0.75rem;
                    margin-bottom: 1.25rem;
                }
                
                .stat-item {
                    background: white;
                    border-radius: 0.75rem;
                    padding: 1rem;
                    text-align: center;
                    box-shadow: 0 1px 3px rgba(0,0,0,0.1);
                }
                
                .stat-item .stat-value {
                    display: block;
                    font-size: 1.5rem;
                    font-weight: 700;
                    color: #111827;
                }
                
                .stat-item .stat-label {
                    font-size: 0.75rem;
                    color: #6B7280;
                }
                
                .section-card {
                    background: white;
                    border-radius: 0.75rem;
                    padding: 1.25rem;
                    box-shadow: 0 1px 3px rgba(0,0,0,0.1);
                    margin-bottom: 1rem;
                }
                
                .section-card h2 {
                    font-size: 1rem;
                    font-weight: 600;
                    color: #111827;
                    margin: 0 0 1rem;
                }
                
                .activity-list {
                    display: flex;
                    flex-direction: column;
                    gap: 0.5rem;
                }
                
                .activity-item {
                    display: flex;
                    align-items: center;
                    gap: 0.75rem;
                    padding: 0.625rem 0.75rem;
                    border-radius: 0.5rem;
                }
                
                .activity-item.positive {
                    background: #F0FDF4;
                }
                
                .activity-item.negative {
                    background: #FEF2F2;
                }
                
                .activity-points {
                    font-weight: 600;
                    font-size: 0.9375rem;
                    min-width: 40px;
                }
                
                .activity-item.positive .activity-points {
                    color: #22C55E;
                }
                
                .activity-item.negative .activity-points {
                    color: #EF4444;
                }
                
                .activity-reason {
                    font-size: 0.875rem;
                    color: #374151;
                }
                
                .insights-list {
                    display: flex;
                    flex-direction: column;
                    gap: 0.75rem;
                }
                
                .insight-item {
                    padding: 1rem;
                    border-radius: 0.5rem;
                    border-left: 3px solid;
                }
                
                .insight-item.positive {
                    background: #F0FDF4;
                    border-color: #22C55E;
                }
                
                .insight-item.neutral, .insight-item.tip {
                    background: #EFF6FF;
                    border-color: #3B82F6;
                }
                
                .insight-item.warning {
                    background: #FEF3C7;
                    border-color: #F59E0B;
                }
                
                .insight-title {
                    display: block;
                    font-weight: 600;
                    font-size: 0.9375rem;
                    color: #111827;
                    margin-bottom: 0.25rem;
                }
                
                .insight-message {
                    font-size: 0.875rem;
                    color: #4B5563;
                }
                
                .rules-grid {
                    display: grid;
                    grid-template-columns: repeat(2, 1fr);
                    gap: 0.75rem;
                }
                
                @media (max-width: 500px) {
                    .rules-grid { grid-template-columns: 1fr; }
                }
                
                .rule-item {
                    display: flex;
                    align-items: center;
                    gap: 0.75rem;
                    padding: 0.75rem;
                    border-radius: 0.5rem;
                }
                
                .rule-item.positive {
                    background: #F0FDF4;
                }
                
                .rule-item.negative {
                    background: #FEF2F2;
                }
                
                .rule-icon {
                    width: 24px;
                    height: 24px;
                    border-radius: 50%;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    font-weight: 700;
                    font-size: 1rem;
                }
                
                .rule-item.positive .rule-icon {
                    background: #22C55E;
                    color: white;
                }
                
                .rule-item.negative .rule-icon {
                    background: #EF4444;
                    color: white;
                }
                
                .rule-content {
                    display: flex;
                    flex-direction: column;
                }
                
                .rule-title {
                    font-size: 0.875rem;
                    font-weight: 500;
                    color: #111827;
                }
                
                .rule-points {
                    font-size: 0.75rem;
                    color: #6B7280;
                }
                
                .tiers-list {
                    display: flex;
                    flex-direction: column;
                    gap: 0.5rem;
                }
                
                .tier-item {
                    display: flex;
                    align-items: center;
                    gap: 0.75rem;
                    padding: 0.625rem 0.75rem;
                    border-radius: 0.5rem;
                    background: #F9FAFB;
                }
                
                .tier-item.active {
                    background: #F0FDFA;
                    border: 1px solid #0D9488;
                }
                
                .tier-bar {
                    width: 8px;
                    height: 24px;
                    border-radius: 4px;
                }
                
                .tier-label {
                    flex: 1;
                    font-weight: 500;
                    color: #111827;
                }
                
                .tier-range {
                    font-size: 0.875rem;
                    color: #6B7280;
                }
            `}</style>
    </div>
  );
}

export default HealthScore;

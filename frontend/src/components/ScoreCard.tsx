import { motion } from 'framer-motion';

interface ScoreCardProps {
    score: number;
    tier: 'gold' | 'silver' | 'bronze' | 'needs_attention';
    streakDays: number;
    showDetails?: boolean;
}

function ScoreCard({ score, tier, streakDays, showDetails = false }: ScoreCardProps) {
    const getTierConfig = () => {
        switch (tier) {
            case 'gold':
                return {
                    label: 'GOLD',
                    gradient: 'linear-gradient(135deg, #fbbf24, #f59e0b, #d97706)',
                    shadow: '0 4px 20px rgba(251, 191, 36, 0.4)',
                    emoji: '🏆',
                    message: 'Outstanding! You\'re a health champion!',
                };
            case 'silver':
                return {
                    label: 'SILVER',
                    gradient: 'linear-gradient(135deg, #9ca3af, #6b7280, #4b5563)',
                    shadow: '0 4px 20px rgba(107, 114, 128, 0.4)',
                    emoji: '🥈',
                    message: 'Great work! Keep pushing for Gold!',
                };
            case 'bronze':
                return {
                    label: 'BRONZE',
                    gradient: 'linear-gradient(135deg, #d97706, #b45309, #92400e)',
                    shadow: '0 4px 20px rgba(180, 83, 9, 0.4)',
                    emoji: '🥉',
                    message: 'Good start! Consistency will pay off!',
                };
            default:
                return {
                    label: 'NEEDS ATTENTION',
                    gradient: 'linear-gradient(135deg, #ef4444, #dc2626, #b91c1c)',
                    shadow: '0 4px 20px rgba(239, 68, 68, 0.4)',
                    emoji: '💪',
                    message: 'Don\'t give up! Small steps lead to big changes!',
                };
        }
    };

    const tierConfig = getTierConfig();

    // Calculate circle progress
    const radius = 60;
    const circumference = 2 * Math.PI * radius;
    const progress = ((score || 0) / 100) * circumference;

    return (
        <motion.div
            className="score-card card"
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
        >
            <div className="score-visual">
                <svg width="140" height="140" viewBox="0 0 140 140">
                    {/* Background circle */}
                    <circle
                        cx="70"
                        cy="70"
                        r={radius}
                        fill="none"
                        stroke="#e5e7eb"
                        strokeWidth="12"
                    />
                    {/* Progress circle */}
                    <circle
                        cx="70"
                        cy="70"
                        r={radius}
                        fill="none"
                        stroke="url(#scoreGradient)"
                        strokeWidth="12"
                        strokeLinecap="round"
                        strokeDasharray={circumference}
                        strokeDashoffset={circumference - progress}
                        transform="rotate(-90 70 70)"
                        style={{ transition: 'stroke-dashoffset 1s ease' }}
                    />
                    <defs>
                        <linearGradient id="scoreGradient" x1="0%" y1="0%" x2="100%" y2="0%">
                            <stop offset="0%" stopColor="#10b981" />
                            <stop offset="100%" stopColor="#34d399" />
                        </linearGradient>
                    </defs>
                </svg>

                <div className="score-value">
                    <span className="score-number">{Math.round(score)}</span>
                    <span className="score-max">/100</span>
                </div>
            </div>

            <div
                className="tier-badge"
                style={{
                    background: tierConfig.gradient,
                    boxShadow: tierConfig.shadow,
                }}
            >
                {tierConfig.emoji} {tierConfig.label}
            </div>

            {streakDays > 0 && (
                <div className="streak-display">
                    <span className="fire">🔥</span>
                    <span className="streak-count">{streakDays}</span>
                    <span className="streak-label">day streak</span>
                </div>
            )}

            {showDetails && (
                <div className="tier-message">
                    {tierConfig.message}
                </div>
            )}

            <style>{`
        .score-card {
          text-align: center;
          padding: var(--spacing-xl);
        }
        
        .score-visual {
          position: relative;
          display: inline-flex;
          align-items: center;
          justify-content: center;
          margin-bottom: var(--spacing-lg);
        }
        
        .score-value {
          position: absolute;
          display: flex;
          flex-direction: column;
          align-items: center;
        }
        
        .score-number {
          font-size: var(--font-size-4xl);
          font-weight: 700;
          color: var(--color-gray-900);
          line-height: 1;
        }
        
        .score-max {
          font-size: var(--font-size-sm);
          color: var(--color-gray-400);
        }
        
        .tier-badge {
          display: inline-flex;
          align-items: center;
          gap: var(--spacing-sm);
          padding: var(--spacing-sm) var(--spacing-lg);
          color: white;
          font-weight: 700;
          font-size: var(--font-size-sm);
          border-radius: var(--radius-full);
          text-shadow: 0 1px 2px rgba(0, 0, 0, 0.2);
        }
        
        .streak-display {
          display: flex;
          align-items: center;
          justify-content: center;
          gap: var(--spacing-xs);
          margin-top: var(--spacing-md);
          padding: var(--spacing-sm);
          background: linear-gradient(135deg, #fef3c7, #fde68a);
          border-radius: var(--radius-lg);
        }
        
        .streak-display .fire {
          font-size: 1.25rem;
          animation: flicker 1s infinite alternate;
        }
        
        @keyframes flicker {
          0% { transform: scale(1); }
          100% { transform: scale(1.1); }
        }
        
        .streak-count {
          font-size: var(--font-size-xl);
          font-weight: 700;
          color: var(--color-accent-700);
        }
        
        .streak-label {
          font-size: var(--font-size-sm);
          color: var(--color-accent-600);
        }
        
        .tier-message {
          margin-top: var(--spacing-md);
          font-size: var(--font-size-sm);
          color: var(--color-gray-600);
          font-style: italic;
        }
      `}</style>
        </motion.div>
    );
}

export default ScoreCard;

import { motion } from 'framer-motion';

interface MealCardProps {
    meal: {
        meal_type: string;
        scheduled_time: string;
        window_start?: string;
        window_end?: string;
        foods?: { name: string; name_hindi?: string; quantity: string }[];
        disease_warnings?: string[];
        is_required?: boolean;
    };
    status: 'pending' | 'completed' | 'delayed' | 'missed';
    actualTime?: string;
}

function MealCard({ meal, status, actualTime }: MealCardProps) {
    const getStatusIcon = () => {
        switch (status) {
            case 'completed': return '✅';
            case 'delayed': return '⏰';
            case 'missed': return '❌';
            default: return '⏳';
        }
    };

    const getStatusLabel = () => {
        switch (status) {
            case 'completed': return 'Completed';
            case 'delayed': return 'Delayed';
            case 'missed': return 'Missed';
            default: return 'Pending';
        }
    };

    const formatTime = (time: string) => {
        const [hours, mins] = time.split(':').map(Number);
        const ampm = hours >= 12 ? 'PM' : 'AM';
        const hour12 = hours % 12 || 12;
        return `${hour12}:${mins.toString().padStart(2, '0')} ${ampm}`;
    };

    return (
        <motion.div
            className={`meal-card ${status}`}
            whileHover={{ scale: 1.01 }}
        >
            <div className="meal-time-block">
                <span className="meal-time-value">{formatTime(meal.scheduled_time)}</span>
                {meal.window_start && meal.window_end && (
                    <span className="meal-window">
                        {formatTime(meal.window_start)} - {formatTime(meal.window_end)}
                    </span>
                )}
            </div>

            <div className="meal-content">
                <div className="meal-header">
                    <span className="meal-type-label">
                        {meal.meal_type.replace(/_/g, ' ')}
                    </span>
                    <span className={`meal-status ${status}`}>
                        {getStatusIcon()} {getStatusLabel()}
                    </span>
                </div>

                {meal.foods && meal.foods.length > 0 && (
                    <div className="meal-foods-list">
                        {meal.foods.slice(0, 3).map((food, i) => (
                            <span key={i} className="food-item">
                                {food.name}
                                {food.name_hindi && <span className="food-hindi">({food.name_hindi})</span>}
                                <span className="food-qty">{food.quantity}</span>
                            </span>
                        ))}
                        {meal.foods.length > 3 && (
                            <span className="more-foods">+{meal.foods.length - 3} more</span>
                        )}
                    </div>
                )}

                {meal.disease_warnings && meal.disease_warnings.length > 0 && (
                    <div className="meal-warnings">
                        {meal.disease_warnings.map((warning, i) => (
                            <span key={i} className="warning-tag">⚠️ {warning}</span>
                        ))}
                    </div>
                )}

                {actualTime && status !== 'pending' && (
                    <div className="actual-time">
                        Eaten at: {formatTime(actualTime)}
                    </div>
                )}
            </div>

            <style>{`
        .meal-card {
          display: flex;
          gap: var(--spacing-lg);
          padding: var(--spacing-md);
          background: white;
          border-radius: var(--radius-lg);
          border-left: 4px solid var(--color-gray-300);
          transition: all var(--transition-base);
        }
        
        .meal-card.pending {
          border-left-color: var(--color-gray-400);
        }
        
        .meal-card.completed {
          border-left-color: var(--color-risk-low);
          background: #f0fdf4;
        }
        
        .meal-card.delayed {
          border-left-color: var(--color-risk-moderate);
          background: #fffbeb;
        }
        
        .meal-card.missed {
          border-left-color: var(--color-risk-critical);
          background: #fef2f2;
        }
        
        .meal-time-block {
          display: flex;
          flex-direction: column;
          align-items: center;
          justify-content: center;
          min-width: 80px;
          padding: var(--spacing-sm);
          background: var(--color-gray-50);
          border-radius: var(--radius-md);
        }
        
        .meal-time-value {
          font-size: var(--font-size-lg);
          font-weight: 600;
          color: var(--color-gray-900);
        }
        
        .meal-window {
          font-size: var(--font-size-xs);
          color: var(--color-gray-500);
          text-align: center;
        }
        
        .meal-content {
          flex: 1;
        }
        
        .meal-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: var(--spacing-sm);
        }
        
        .meal-type-label {
          font-weight: 600;
          text-transform: capitalize;
          color: var(--color-gray-900);
        }
        
        .meal-status {
          font-size: var(--font-size-xs);
          padding: var(--spacing-xs) var(--spacing-sm);
          border-radius: var(--radius-full);
        }
        
        .meal-status.pending {
          background: var(--color-gray-100);
          color: var(--color-gray-600);
        }
        
        .meal-status.completed {
          background: var(--color-primary-100);
          color: var(--color-primary-700);
        }
        
        .meal-status.delayed {
          background: var(--color-accent-100);
          color: var(--color-accent-700);
        }
        
        .meal-status.missed {
          background: #fee2e2;
          color: #dc2626;
        }
        
        .meal-foods-list {
          display: flex;
          flex-wrap: wrap;
          gap: var(--spacing-sm);
        }
        
        .food-item {
          font-size: var(--font-size-sm);
          color: var(--color-gray-600);
        }
        
        .food-hindi {
          font-size: var(--font-size-xs);
          color: var(--color-gray-400);
          margin-left: 2px;
        }
        
        .food-qty {
          font-size: var(--font-size-xs);
          color: var(--color-gray-400);
          margin-left: 4px;
        }
        
        .food-item::after {
          content: '•';
          margin-left: var(--spacing-sm);
          color: var(--color-gray-300);
        }
        
        .food-item:last-of-type::after {
          display: none;
        }
        
        .more-foods {
          font-size: var(--font-size-xs);
          color: var(--color-primary-600);
          cursor: pointer;
        }
        
        .meal-warnings {
          margin-top: var(--spacing-sm);
        }
        
        .warning-tag {
          display: inline-block;
          font-size: var(--font-size-xs);
          background: #fef3c7;
          color: var(--color-accent-700);
          padding: 2px var(--spacing-sm);
          border-radius: var(--radius-sm);
          margin-right: var(--spacing-xs);
        }
        
        .actual-time {
          margin-top: var(--spacing-sm);
          font-size: var(--font-size-xs);
          color: var(--color-gray-500);
        }
      `}</style>
        </motion.div>
    );
}

export default MealCard;

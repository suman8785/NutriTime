import { useState } from 'react';
import { useDispatch } from 'react-redux';
import { motion } from 'framer-motion';
import { AppDispatch } from '../store';
import { chooseRecovery } from '../store/slices/dietSlice';

interface AlertCardProps {
    alert: {
        id: string;
        meal_type: string;
        reason: string;
        risk_level: string;
        disease_specific_warnings: string[];
        recovery_options: {
            type: string;
            description: string;
            foods: { name: string; quantity: string }[];
            timing_note: string;
            score_bonus: number;
        }[];
        created_at: string;
    };
}

function AlertCard({ alert }: AlertCardProps) {
    const dispatch = useDispatch<AppDispatch>();
    const [showRecovery, setShowRecovery] = useState(false);
    const [selectedOption, setSelectedOption] = useState<number | null>(null);

    const getRiskBadge = () => {
        switch (alert.risk_level) {
            case 'critical':
                return { label: 'Critical', color: '#dc2626', bg: '#fef2f2' };
            case 'high':
                return { label: 'High Risk', color: '#ea580c', bg: '#fff7ed' };
            case 'moderate':
                return { label: 'Moderate', color: '#ca8a04', bg: '#fefce8' };
            default:
                return { label: 'Low', color: '#16a34a', bg: '#f0fdf4' };
        }
    };

    const handleChooseRecovery = async (index: number) => {
        await dispatch(chooseRecovery({
            alert_id: alert.id,
            recovery_option_index: index,
        }));
        setShowRecovery(false);
    };

    const riskBadge = getRiskBadge();

    return (
        <motion.div
            className="alert-card"
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
        >
            <div className="alert-header">
                <div className="alert-icon">⚠️</div>
                <div className="alert-title">
                    <h4>Missed {alert.meal_type.replace(/_/g, ' ')}</h4>
                    <span
                        className="risk-badge"
                        style={{ backgroundColor: riskBadge.bg, color: riskBadge.color }}
                    >
                        {riskBadge.label}
                    </span>
                </div>
                <button
                    className="btn btn-sm btn-primary"
                    onClick={() => setShowRecovery(!showRecovery)}
                >
                    {showRecovery ? 'Hide Options' : 'View Recovery'}
                </button>
            </div>

            {alert.disease_specific_warnings?.length > 0 && (
                <div className="alert-warnings">
                    {alert.disease_specific_warnings.map((warning, i) => (
                        <p key={i}>{warning}</p>
                    ))}
                </div>
            )}

            {showRecovery && alert.recovery_options && (
                <motion.div
                    className="recovery-options"
                    initial={{ opacity: 0, height: 0 }}
                    animate={{ opacity: 1, height: 'auto' }}
                >
                    <h5>Recovery Options:</h5>
                    <div className="options-grid">
                        {alert.recovery_options.map((option, index) => (
                            <div
                                key={index}
                                className={`recovery-option ${selectedOption === index ? 'selected' : ''}`}
                                onClick={() => setSelectedOption(index)}
                            >
                                <div className="option-header">
                                    <span className="option-type">{option.type}</span>
                                    <span className="option-bonus">+{option.score_bonus} pts</span>
                                </div>
                                <p className="option-desc">{option.description}</p>
                                {option.foods?.length > 0 && (
                                    <div className="option-foods">
                                        {option.foods.map((f, i) => (
                                            <span key={i}>{f.name} ({f.quantity})</span>
                                        ))}
                                    </div>
                                )}
                                <p className="option-timing">{option.timing_note}</p>
                            </div>
                        ))}
                    </div>

                    {selectedOption !== null && (
                        <button
                            className="btn btn-primary mt-md"
                            onClick={() => handleChooseRecovery(selectedOption)}
                        >
                            Choose This Recovery
                        </button>
                    )}
                </motion.div>
            )}

            <style>{`
        .alert-card {
          background: white;
          border: 1px solid #fecaca;
          border-radius: var(--radius-lg);
          padding: var(--spacing-lg);
          box-shadow: var(--shadow-md);
        }
        
        .alert-header {
          display: flex;
          align-items: center;
          gap: var(--spacing-md);
        }
        
        .alert-icon {
          font-size: 1.5rem;
        }
        
        .alert-title {
          flex: 1;
          display: flex;
          align-items: center;
          gap: var(--spacing-md);
        }
        
        .alert-title h4 {
          margin: 0;
          text-transform: capitalize;
        }
        
        .risk-badge {
          padding: 2px var(--spacing-sm);
          border-radius: var(--radius-full);
          font-size: var(--font-size-xs);
          font-weight: 600;
        }
        
        .alert-warnings {
          margin-top: var(--spacing-md);
          padding: var(--spacing-md);
          background: #fef3c7;
          border-radius: var(--radius-md);
        }
        
        .alert-warnings p {
          margin: 0;
          font-size: var(--font-size-sm);
          color: var(--color-accent-700);
        }
        
        .recovery-options {
          margin-top: var(--spacing-lg);
          padding-top: var(--spacing-lg);
          border-top: 1px solid var(--color-gray-200);
        }
        
        .recovery-options h5 {
          margin-bottom: var(--spacing-md);
        }
        
        .options-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
          gap: var(--spacing-md);
        }
        
        .recovery-option {
          padding: var(--spacing-md);
          background: var(--color-gray-50);
          border: 2px solid var(--color-gray-200);
          border-radius: var(--radius-md);
          cursor: pointer;
          transition: all var(--transition-fast);
        }
        
        .recovery-option:hover {
          border-color: var(--color-primary-300);
        }
        
        .recovery-option.selected {
          border-color: var(--color-primary-500);
          background: var(--color-primary-50);
        }
        
        .option-header {
          display: flex;
          justify-content: space-between;
          margin-bottom: var(--spacing-sm);
        }
        
        .option-type {
          font-weight: 600;
          text-transform: capitalize;
        }
        
        .option-bonus {
          font-size: var(--font-size-sm);
          color: var(--color-primary-600);
          font-weight: 600;
        }
        
        .option-desc {
          font-size: var(--font-size-sm);
          color: var(--color-gray-600);
          margin: 0 0 var(--spacing-sm);
        }
        
        .option-foods {
          display: flex;
          flex-wrap: wrap;
          gap: var(--spacing-xs);
        }
        
        .option-foods span {
          font-size: var(--font-size-xs);
          background: white;
          padding: 2px var(--spacing-sm);
          border-radius: var(--radius-sm);
        }
        
        .option-timing {
          margin-top: var(--spacing-sm);
          font-size: var(--font-size-xs);
          color: var(--color-gray-500);
          font-style: italic;
        }
      `}</style>
        </motion.div>
    );
}

export default AlertCard;

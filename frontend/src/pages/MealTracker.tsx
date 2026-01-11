import { useState, useEffect } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { motion } from 'framer-motion';
import { AppDispatch, RootState } from '../store';
import { fetchTodayPlan, fetchTodayStatus, completeMeal, reportMissedMeal } from '../store/slices/dietSlice';
import MealCard from '../components/MealCard';

function MealTracker() {
    const dispatch = useDispatch<AppDispatch>();
    const { todayPlan, mealLogs, isLoading } = useSelector((state: RootState) => state.diet);
    const [selectedMeal, setSelectedMeal] = useState<any>(null);
    const [showModal, setShowModal] = useState(false);
    const [logData, setLogData] = useState({
        actual_time: new Date().toTimeString().slice(0, 5),
        energy_level: 3,
        mood: 'good',
        notes: '',
    });

    useEffect(() => {
        dispatch(fetchTodayPlan());
        dispatch(fetchTodayStatus());
    }, [dispatch]);

    const handleLogMeal = async () => {
        if (!selectedMeal) return;

        await dispatch(completeMeal({
            meal_id: selectedMeal.meal_type,
            actual_time: logData.actual_time,
            energy_level: logData.energy_level,
            mood: logData.mood,
            notes: logData.notes,
        }));

        setShowModal(false);
        setSelectedMeal(null);
        dispatch(fetchTodayStatus());
    };

    const handleMissedMeal = async (mealType: string) => {
        await dispatch(reportMissedMeal({
            meal_id: mealType,
            will_take_recovery: true,
        }));
        dispatch(fetchTodayStatus());
    };

    const getMealStatus = (mealType: string) => {
        const log = mealLogs.find(l => l.meal_type === mealType);
        return log?.status || 'pending';
    };

    const completedCount = mealLogs.filter(l => l.status === 'completed' || l.status === 'delayed').length;
    const totalCount = todayPlan?.meals?.length || 0;

    return (
        <div className="meal-tracker-page">
            <div className="page-header">
                <div>
                    <h1>Meal Tracker</h1>
                    <p className="text-muted">Log your meals to track your health progress</p>
                </div>

                <div className="completion-badge">
                    <span className="completion-count">{completedCount}/{totalCount}</span>
                    <span className="completion-label">meals logged</span>
                </div>
            </div>

            {/* Progress Bar */}
            <div className="day-progress">
                <div
                    className="day-progress-fill"
                    style={{ width: `${(completedCount / totalCount) * 100}%` }}
                />
            </div>

            {/* Meals List */}
            {isLoading ? (
                <div className="loading-state">Loading meals...</div>
            ) : todayPlan?.meals ? (
                <div className="meals-list">
                    {todayPlan.meals.map((meal, index) => {
                        const status = getMealStatus(meal.meal_type);
                        const log = mealLogs.find(l => l.meal_type === meal.meal_type);

                        return (
                            <motion.div
                                key={meal.meal_type}
                                initial={{ opacity: 0, x: -20 }}
                                animate={{ opacity: 1, x: 0 }}
                                transition={{ delay: index * 0.05 }}
                                className="meal-tracker-card"
                            >
                                <MealCard
                                    meal={meal}
                                    status={status}
                                    actualTime={log?.actual_time}
                                />

                                {status === 'pending' && (
                                    <div className="meal-actions">
                                        <button
                                            className="btn btn-primary"
                                            onClick={() => {
                                                setSelectedMeal(meal);
                                                setShowModal(true);
                                            }}
                                        >
                                            ✓ Log Meal
                                        </button>
                                        <button
                                            className="btn btn-secondary"
                                            onClick={() => handleMissedMeal(meal.meal_type)}
                                        >
                                            ✕ Missed
                                        </button>
                                    </div>
                                )}
                            </motion.div>
                        );
                    })}
                </div>
            ) : (
                <div className="empty-state card">
                    <p>No meals for today. Generate a diet plan first.</p>
                </div>
            )}

            {/* Log Meal Modal */}
            {showModal && selectedMeal && (
                <div className="modal-overlay" onClick={() => setShowModal(false)}>
                    <motion.div
                        className="modal card"
                        initial={{ opacity: 0, scale: 0.9 }}
                        animate={{ opacity: 1, scale: 1 }}
                        onClick={(e) => e.stopPropagation()}
                    >
                        <h2>Log {selectedMeal.meal_type.replace('_', ' ')}</h2>

                        <div className="form-group">
                            <label className="form-label">Time Eaten</label>
                            <input
                                type="time"
                                className="form-input"
                                value={logData.actual_time}
                                onChange={(e) => setLogData({ ...logData, actual_time: e.target.value })}
                            />
                        </div>

                        <div className="form-group">
                            <label className="form-label">Energy Level</label>
                            <div className="energy-levels">
                                {[1, 2, 3, 4, 5].map((level) => (
                                    <button
                                        key={level}
                                        className={`energy-btn ${logData.energy_level === level ? 'active' : ''}`}
                                        onClick={() => setLogData({ ...logData, energy_level: level })}
                                    >
                                        {level === 1 ? '😴' : level === 2 ? '😐' : level === 3 ? '🙂' : level === 4 ? '😊' : '🤩'}
                                    </button>
                                ))}
                            </div>
                        </div>

                        <div className="form-group">
                            <label className="form-label">Mood After Eating</label>
                            <select
                                className="form-input"
                                value={logData.mood}
                                onChange={(e) => setLogData({ ...logData, mood: e.target.value })}
                            >
                                <option value="great">Great 😊</option>
                                <option value="good">Good 🙂</option>
                                <option value="okay">Okay 😐</option>
                                <option value="not_good">Not Good 😕</option>
                            </select>
                        </div>

                        <div className="form-group">
                            <label className="form-label">Notes (Optional)</label>
                            <textarea
                                className="form-input"
                                rows={2}
                                placeholder="Any symptoms, feelings, or notes..."
                                value={logData.notes}
                                onChange={(e) => setLogData({ ...logData, notes: e.target.value })}
                            />
                        </div>

                        <div className="modal-actions">
                            <button className="btn btn-secondary" onClick={() => setShowModal(false)}>
                                Cancel
                            </button>
                            <button className="btn btn-primary" onClick={handleLogMeal}>
                                Save
                            </button>
                        </div>
                    </motion.div>
                </div>
            )}

            <style>{`
        .meal-tracker-page {
          max-width: 800px;
          margin: 0 auto;
        }
        
        .page-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: var(--spacing-lg);
        }
        
        .completion-badge {
          text-align: center;
          background: var(--glass-bg);
          padding: var(--spacing-md) var(--spacing-lg);
          border-radius: var(--radius-lg);
        }
        
        .completion-count {
          display: block;
          font-size: var(--font-size-2xl);
          font-weight: 700;
          color: var(--color-primary-600);
        }
        
        .completion-label {
          font-size: var(--font-size-sm);
          color: var(--color-gray-500);
        }
        
        .day-progress {
          height: 8px;
          background: var(--color-gray-200);
          border-radius: var(--radius-full);
          margin-bottom: var(--spacing-xl);
          overflow: hidden;
        }
        
        .day-progress-fill {
          height: 100%;
          background: linear-gradient(90deg, var(--color-primary-500), var(--color-primary-400));
          border-radius: var(--radius-full);
          transition: width var(--transition-slow);
        }
        
        .meals-list {
          display: flex;
          flex-direction: column;
          gap: var(--spacing-lg);
        }
        
        .meal-tracker-card {
          background: white;
          border-radius: var(--radius-lg);
          padding: var(--spacing-lg);
          box-shadow: var(--shadow-sm);
        }
        
        .meal-actions {
          display: flex;
          gap: var(--spacing-md);
          margin-top: var(--spacing-md);
          padding-top: var(--spacing-md);
          border-top: 1px solid var(--color-gray-100);
        }
        
        .modal-overlay {
          position: fixed;
          inset: 0;
          background: rgba(0, 0, 0, 0.5);
          display: flex;
          align-items: center;
          justify-content: center;
          z-index: 200;
        }
        
        .modal {
          width: 100%;
          max-width: 400px;
          margin: var(--spacing-lg);
        }
        
        .modal h2 {
          text-transform: capitalize;
          margin-bottom: var(--spacing-lg);
        }
        
        .energy-levels {
          display: flex;
          gap: var(--spacing-sm);
        }
        
        .energy-btn {
          flex: 1;
          padding: var(--spacing-md);
          font-size: 1.5rem;
          background: var(--color-gray-100);
          border: 2px solid transparent;
          border-radius: var(--radius-md);
          cursor: pointer;
          transition: all var(--transition-fast);
        }
        
        .energy-btn.active {
          border-color: var(--color-primary-500);
          background: var(--color-primary-50);
        }
        
        .modal-actions {
          display: flex;
          gap: var(--spacing-md);
          margin-top: var(--spacing-lg);
        }
        
        .modal-actions .btn {
          flex: 1;
        }
        
        .loading-state,
        .empty-state {
          text-align: center;
          padding: var(--spacing-3xl);
          color: var(--color-gray-500);
        }
      `}</style>
        </div>
    );
}

export default MealTracker;

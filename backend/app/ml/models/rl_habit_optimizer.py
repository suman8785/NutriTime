"""
Reinforcement Learning Habit Optimizer
PPO agent for learning optimal nudging strategies.
"""

import numpy as np
from typing import Dict, List, Optional, Tuple, Any
import logging
import os
import json

# Note: In production, uncomment and use stable-baselines3
# from stable_baselines3 import PPO
# from stable_baselines3.common.vec_env import DummyVecEnv
# import gymnasium as gym
# from gymnasium import spaces

logger = logging.getLogger(__name__)


class HabitEnvironment:
    """
    Custom environment for habit formation optimization.
    
    State space:
        - Current time (hour, minute) - normalized
        - User's historical adherence rate (0-1)
        - Current streak days (normalized)
        - Time since last meal (normalized)
        - Upcoming meal urgency (0-1)
        - User's responsiveness to nudges (0-1)
        - Energy level prediction (0-1)
        - Disease risk score (0-1)
        
    Action space:
        - 0: No intervention
        - 1: Gentle reminder (low urgency)
        - 2: Standard notification
        - 3: Urgent alert with explanation
        - 4: Personalized motivation message
        - 5: Delay suggestion (for early eaters)
        
    Reward:
        - +10: Meal eaten on time
        - +5: Meal eaten after intervention
        - -2: Meal missed
        - -5: Notification ignored repeatedly
        - +3: User engagement (opened app)
        - -0.1: Per intervention (to avoid spam)
    """
    
    def __init__(self):
        self.state_dim = 8
        self.action_dim = 6
        
        # For compatibility, we'll use simple numpy-based implementation
        self.state = None
        self.step_count = 0
        self.max_steps = 24  # 24 hours sim
        
    def reset(self) -> np.ndarray:
        """Reset environment to initial state."""
        self.step_count = 0
        
        # Initialize random user state
        self.state = np.array([
            np.random.uniform(0.25, 0.9),   # Time of day normalized
            np.random.uniform(0.5, 0.95),   # Adherence rate
            np.random.uniform(0, 1),        # Streak (normalized)
            np.random.uniform(0, 0.3),      # Time since last meal
            np.random.uniform(0, 1),        # Meal urgency
            np.random.uniform(0.3, 0.9),    # Responsiveness
            np.random.uniform(0.4, 0.8),    # Energy level
            np.random.uniform(0.1, 0.6)     # Risk score
        ], dtype=np.float32)
        
        return self.state
    
    def step(self, action: int) -> Tuple[np.ndarray, float, bool, Dict]:
        """
        Take action and return new state, reward, done, info.
        """
        reward = 0.0
        info = {}
        
        # Cost for intervention (to prevent spam)
        if action > 0:
            reward -= 0.1
        
        # Simulate user response based on action and state
        adherence = self.state[1]
        urgency = self.state[4]
        responsiveness = self.state[5]
        
        # Probability of eating on time
        base_prob = adherence * 0.6 + urgency * 0.2
        
        # Action effects
        if action == 0:  # No intervention
            eat_prob = base_prob
        elif action == 1:  # Gentle reminder
            eat_prob = base_prob + 0.1 * responsiveness
        elif action == 2:  # Standard notification
            eat_prob = base_prob + 0.15 * responsiveness
        elif action == 3:  # Urgent alert
            eat_prob = base_prob + 0.2 * responsiveness
        elif action == 4:  # Personalized message
            eat_prob = base_prob + 0.25 * responsiveness
        elif action == 5:  # Delay suggestion
            eat_prob = base_prob * 0.8  # Less effective
        else:
            eat_prob = base_prob
        
        eat_prob = min(1.0, eat_prob)
        
        # Simulate outcome
        if np.random.random() < eat_prob:
            if action == 0:
                reward += 10  # Ate on time without intervention (best)
                info['outcome'] = 'meal_on_time'
            else:
                reward += 5   # Ate after intervention
                info['outcome'] = 'meal_after_intervention'
        else:
            reward -= 2   # Missed meal
            info['outcome'] = 'meal_missed'
            
            # Extra penalty if intervention was ignored
            if action > 0:
                reward -= 3
                info['intervention_ignored'] = True
        
        # Update state
        self._update_state(action, info.get('outcome', 'meal_missed'))
        
        self.step_count += 1
        done = self.step_count >= self.max_steps
        
        return self.state, reward, done, info
    
    def _update_state(self, action: int, outcome: str):
        """Update internal state based on action and outcome."""
        
        # Time advances
        self.state[0] = (self.state[0] + 0.04) % 1.0  # ~1 hour
        
        # Update adherence based on outcome
        if outcome == 'meal_on_time':
            self.state[1] = min(1.0, self.state[1] + 0.02)
            self.state[2] = min(1.0, self.state[2] + 0.03)  # Streak
        elif outcome == 'meal_missed':
            self.state[1] = max(0.3, self.state[1] - 0.03)
            self.state[2] = 0  # Reset streak
        
        # Time since last meal
        if outcome in ['meal_on_time', 'meal_after_intervention']:
            self.state[3] = 0
        else:
            self.state[3] = min(1.0, self.state[3] + 0.2)
        
        # Update urgency (next meal approaching)
        self.state[4] = min(1.0, self.state[4] + 0.1 + np.random.uniform(-0.05, 0.15))
        if outcome in ['meal_on_time', 'meal_after_intervention']:
            self.state[4] = 0.1
        
        # Responsiveness changes based on intervention spam
        if action > 2:  # Heavy intervention
            self.state[5] = max(0.2, self.state[5] - 0.02)
        elif action == 0 and outcome == 'meal_on_time':
            self.state[5] = min(1.0, self.state[5] + 0.01)
        
        # Energy and risk fluctuate
        self.state[6] = np.clip(self.state[6] + np.random.uniform(-0.1, 0.1), 0.2, 0.9)
        self.state[7] = np.clip(self.state[7] + np.random.uniform(-0.1, 0.1), 0.1, 0.8)


class SimplePPOAgent:
    """
    Simplified PPO-like agent for demonstration.
    
    In production, use stable-baselines3:
    ```python
    from stable_baselines3 import PPO
    model = PPO("MlpPolicy", env, verbose=1)
    model.learn(total_timesteps=100000)
    ```
    """
    
    def __init__(
        self,
        state_dim: int = 8,
        action_dim: int = 6,
        hidden_dim: int = 64,
        lr: float = 0.001
    ):
        self.state_dim = state_dim
        self.action_dim = action_dim
        
        # Simple policy network (numpy-based for portability)
        self.policy_weights = {
            'w1': np.random.randn(state_dim, hidden_dim) * 0.1,
            'b1': np.zeros(hidden_dim),
            'w2': np.random.randn(hidden_dim, action_dim) * 0.1,
            'b2': np.zeros(action_dim)
        }
        
        self.lr = lr
        self.gamma = 0.99
        self.eps_clip = 0.2
        
        # Experience buffer
        self.buffer = {
            'states': [],
            'actions': [],
            'rewards': [],
            'log_probs': [],
            'values': []
        }
    
    def _forward(self, state: np.ndarray) -> np.ndarray:
        """Forward pass through policy network."""
        h = np.maximum(0, state @ self.policy_weights['w1'] + self.policy_weights['b1'])
        logits = h @ self.policy_weights['w2'] + self.policy_weights['b2']
        return logits
    
    def _softmax(self, x: np.ndarray) -> np.ndarray:
        """Stable softmax."""
        exp_x = np.exp(x - np.max(x))
        return exp_x / exp_x.sum()
    
    def select_action(self, state: np.ndarray, training: bool = True) -> Tuple[int, float]:
        """Select action using current policy."""
        logits = self._forward(state)
        probs = self._softmax(logits)
        
        if training:
            action = np.random.choice(self.action_dim, p=probs)
        else:
            action = np.argmax(probs)
        
        log_prob = np.log(probs[action] + 1e-8)
        
        return action, log_prob
    
    def store_transition(
        self,
        state: np.ndarray,
        action: int,
        reward: float,
        log_prob: float
    ):
        """Store transition in buffer."""
        self.buffer['states'].append(state.copy())
        self.buffer['actions'].append(action)
        self.buffer['rewards'].append(reward)
        self.buffer['log_probs'].append(log_prob)
    
    def update(self) -> float:
        """Update policy using collected experience."""
        if len(self.buffer['rewards']) < 10:
            return 0.0
        
        # Compute returns
        rewards = np.array(self.buffer['rewards'])
        returns = np.zeros_like(rewards)
        running_return = 0
        for t in reversed(range(len(rewards))):
            running_return = rewards[t] + self.gamma * running_return
            returns[t] = running_return
        
        # Normalize returns
        returns = (returns - returns.mean()) / (returns.std() + 1e-8)
        
        # Simple policy gradient update
        states = np.array(self.buffer['states'])
        actions = np.array(self.buffer['actions'])
        
        # Compute gradients (simplified)
        total_loss = 0
        for i, (state, action, ret) in enumerate(zip(states, actions, returns)):
            logits = self._forward(state)
            probs = self._softmax(logits)
            
            # Policy gradient
            grad_logits = -probs.copy()
            grad_logits[action] += 1
            grad_logits *= ret
            
            # Update weights (simplified gradient descent)
            h = np.maximum(0, state @ self.policy_weights['w1'] + self.policy_weights['b1'])
            
            self.policy_weights['w2'] += self.lr * np.outer(h, grad_logits)
            self.policy_weights['b2'] += self.lr * grad_logits
            
            total_loss += -np.log(probs[action] + 1e-8) * ret
        
        # Clear buffer
        self.buffer = {k: [] for k in self.buffer}
        
        return total_loss / len(states)
    
    def train(self, env: HabitEnvironment, episodes: int = 1000) -> Dict[str, List]:
        """Train agent on environment."""
        
        history = {'episode_rewards': [], 'losses': []}
        
        for ep in range(episodes):
            state = env.reset()
            episode_reward = 0
            
            while True:
                action, log_prob = self.select_action(state, training=True)
                next_state, reward, done, info = env.step(action)
                
                self.store_transition(state, action, reward, log_prob)
                episode_reward += reward
                state = next_state
                
                if done:
                    break
            
            # Update policy
            loss = self.update()
            
            history['episode_rewards'].append(episode_reward)
            history['losses'].append(loss)
            
            if (ep + 1) % 100 == 0:
                avg_reward = np.mean(history['episode_rewards'][-100:])
                logger.info(f"Episode {ep + 1}, Avg Reward: {avg_reward:.2f}")
        
        return history
    
    def save(self, path: str):
        """Save agent to disk."""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        np.savez(path, **self.policy_weights)
        logger.info(f"Agent saved to {path}")
    
    def load(self, path: str):
        """Load agent from disk."""
        data = np.load(path)
        self.policy_weights = {k: data[k] for k in data.files}
        logger.info(f"Agent loaded from {path}")


class HabitOptimizer:
    """
    High-level interface for habit optimization.
    
    Purpose: Learn optimal nudging strategies for habit formation.
    
    Inputs:
        - User state (adherence, streak, time since meal, etc.)
        - Historical response data
        
    Outputs:
        - Optimal intervention type
        - Optimal timing for intervention
        - Explanation of choice
    """
    
    ACTION_LABELS = [
        'no_intervention',
        'gentle_reminder',
        'standard_notification',
        'urgent_alert',
        'personalized_message',
        'delay_suggestion'
    ]
    
    ACTION_DESCRIPTIONS = [
        "User is on track, no intervention needed",
        "Gentle reminder: 'Time for your meal soon! 🍽️'",
        "Standard notification with meal details",
        "Urgent alert with disease-specific explanation",
        "Personalized motivational message based on streak",
        "Suggest waiting a bit before eating"
    ]
    
    def __init__(self, model_path: Optional[str] = None):
        self.agent = SimplePPOAgent()
        
        if model_path and os.path.exists(model_path):
            self.agent.load(model_path)
    
    def get_optimal_intervention(
        self,
        user_state: Dict[str, float]
    ) -> Dict[str, Any]:
        """
        Get optimal intervention for current user state.
        
        Args:
            user_state: Dict with keys:
                - current_hour: 0-23
                - adherence_rate: 0-1
                - streak_days: int
                - hours_since_meal: float
                - next_meal_urgency: 0-1
                - responsiveness: 0-1 (based on past)
                - energy_level: 0-1
                - risk_score: 0-1
                
        Returns:
            Dict with intervention recommendation
        """
        
        # Build state vector
        state = np.array([
            user_state.get('current_hour', 12) / 24,
            user_state.get('adherence_rate', 0.7),
            min(user_state.get('streak_days', 0) / 30, 1.0),
            min(user_state.get('hours_since_meal', 0) / 8, 1.0),
            user_state.get('next_meal_urgency', 0.5),
            user_state.get('responsiveness', 0.7),
            user_state.get('energy_level', 0.6),
            user_state.get('risk_score', 0.3)
        ], dtype=np.float32)
        
        # Get action
        action, _ = self.agent.select_action(state, training=False)
        
        # Get probability distribution
        logits = self.agent._forward(state)
        probs = self.agent._softmax(logits)
        
        return {
            'recommended_action': self.ACTION_LABELS[action],
            'action_description': self.ACTION_DESCRIPTIONS[action],
            'confidence': float(probs[action]),
            'all_probabilities': {
                label: float(prob) 
                for label, prob in zip(self.ACTION_LABELS, probs)
            },
            'explanation': self._generate_explanation(action, user_state, probs)
        }
    
    def _generate_explanation(
        self,
        action: int,
        user_state: Dict,
        probs: np.ndarray
    ) -> str:
        """Generate human-readable explanation for the intervention choice."""
        
        explanations = []
        
        adherence = user_state.get('adherence_rate', 0.7)
        urgency = user_state.get('next_meal_urgency', 0.5)
        streak = user_state.get('streak_days', 0)
        risk = user_state.get('risk_score', 0.3)
        
        if action == 0:  # No intervention
            if adherence > 0.8:
                explanations.append(f"Your adherence rate of {adherence:.0%} is excellent.")
            if streak > 7:
                explanations.append(f"You're on a {streak}-day streak - you've got this!")
            if urgency < 0.3:
                explanations.append("Your next meal isn't due for a while.")
            
        elif action == 1:  # Gentle reminder
            explanations.append("A gentle nudge is usually enough for you.")
            if urgency > 0.5:
                explanations.append("Your meal time is approaching.")
                
        elif action == 2:  # Standard notification
            explanations.append("A clear notification helps maintain your routine.")
            
        elif action == 3:  # Urgent alert
            if risk > 0.5:
                explanations.append(f"Your current risk level ({risk:.0%}) suggests urgent attention.")
            if user_state.get('hours_since_meal', 0) > 5:
                explanations.append("It's been a while since your last meal.")
                
        elif action == 4:  # Personalized message
            if streak > 0:
                explanations.append(f"Let's celebrate your {streak}-day streak with motivation!")
            explanations.append("A personalized touch works well for you.")
            
        elif action == 5:  # Delay suggestion
            explanations.append("It might be too early for this meal.")
        
        if not explanations:
            explanations.append("Based on your historical patterns and current state.")
        
        return " ".join(explanations)
    
    def save(self, path: str):
        """Save optimizer."""
        self.agent.save(path)
    
    def load(self, path: str):
        """Load optimizer."""
        self.agent.load(path)


# Singleton
_habit_optimizer: Optional[HabitOptimizer] = None


def get_habit_optimizer() -> HabitOptimizer:
    global _habit_optimizer
    if _habit_optimizer is None:
        model_path = os.path.join(
            os.path.dirname(__file__),
            '..', 'saved_models', 'habit_optimizer.npz'
        )
        _habit_optimizer = HabitOptimizer(model_path)
    return _habit_optimizer

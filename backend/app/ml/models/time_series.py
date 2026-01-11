"""
Time Series Model for Energy & Risk Prediction
LSTM with attention for predicting energy levels and risk windows.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader
import numpy as np
from typing import List, Dict, Optional, Tuple
import logging
import os

logger = logging.getLogger(__name__)


class LSTMWithAttention(nn.Module):
    """LSTM with attention mechanism for time series."""
    
    def __init__(
        self,
        input_dim: int,
        hidden_dim: int,
        num_layers: int = 2,
        dropout: float = 0.2
    ):
        super().__init__()
        
        self.lstm = nn.LSTM(
            input_dim,
            hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0,
            bidirectional=True
        )
        
        # Attention
        self.attention = nn.Sequential(
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.Tanh(),
            nn.Linear(hidden_dim, 1)
        )
        
    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        """
        Args:
            x: [batch, seq_len, input_dim]
            
        Returns:
            output: [batch, hidden_dim * 2]
            attention_weights: [batch, seq_len]
        """
        # LSTM
        lstm_out, _ = self.lstm(x)  # [batch, seq_len, hidden_dim * 2]
        
        # Attention
        attn_scores = self.attention(lstm_out).squeeze(-1)  # [batch, seq_len]
        attn_weights = F.softmax(attn_scores, dim=-1)  # [batch, seq_len]
        
        # Weighted sum
        context = torch.bmm(attn_weights.unsqueeze(1), lstm_out).squeeze(1)  # [batch, hidden_dim * 2]
        
        return context, attn_weights


class TimeSeriesModel(nn.Module):
    """
    Time-series model for energy & risk prediction.
    
    Purpose: Predict energy levels and risk windows based on meal history.
    
    Inputs:
        - meal_history: Sequence of past meal features
            - meal_type (one-hot)
            - time of day
            - was_on_time (binary)
            - energy_level_after
            - symptoms (binary vector)
        - user_features: Static user features
        - current_time: Current time features
        
    Outputs:
        - energy_curve: Predicted energy levels for next 12 hours (hourly)
        - risk_predictions: Risk scores for each hour
        - next_optimal_meal: When to eat next
        
    Architecture: Bidirectional LSTM with attention
    """
    
    def __init__(
        self,
        meal_feature_dim: int = 24,  # 7 meal types + time + status + energy + symptoms
        user_feature_dim: int = 64,
        hidden_dim: int = 64,
        num_layers: int = 2,
        output_hours: int = 12
    ):
        super().__init__()
        
        self.output_hours = output_hours
        
        # Meal sequence encoder
        self.meal_encoder = LSTMWithAttention(
            meal_feature_dim,
            hidden_dim,
            num_layers
        )
        
        # User feature projection
        self.user_projection = nn.Linear(user_feature_dim, hidden_dim)
        
        # Time encoder
        self.time_encoder = nn.Linear(4, 16)  # sin/cos of hour and minute
        
        # Combined feature processor
        combined_dim = hidden_dim * 2 + hidden_dim + 16  # LSTM + user + time
        self.feature_processor = nn.Sequential(
            nn.Linear(combined_dim, hidden_dim * 2),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.ReLU()
        )
        
        # Output heads
        # 1. Energy curve prediction (0-100 for each hour)
        self.energy_head = nn.Sequential(
            nn.Linear(hidden_dim, output_hours),
            nn.Sigmoid()
        )
        
        # 2. Risk prediction (0-1 for each hour)
        self.risk_head = nn.Sequential(
            nn.Linear(hidden_dim, output_hours),
            nn.Sigmoid()
        )
        
        # 3. Next optimal meal time (regression)
        self.meal_timing_head = nn.Sequential(
            nn.Linear(hidden_dim, 32),
            nn.ReLU(),
            nn.Linear(32, 2),  # hours and minutes until next meal
            nn.ReLU()
        )
        
    def forward(
        self,
        meal_history: torch.Tensor,
        user_features: torch.Tensor,
        current_time: torch.Tensor
    ) -> Dict[str, torch.Tensor]:
        """
        Args:
            meal_history: [batch, seq_len, meal_feature_dim]
            user_features: [batch, user_feature_dim]
            current_time: [batch, 4] - sin/cos of hour and minute
            
        Returns:
            Dict with energy_curve, risk_predictions, next_meal_timing
        """
        
        # Encode meal history
        meal_context, attn_weights = self.meal_encoder(meal_history)
        
        # Process user features
        user_context = self.user_projection(user_features)
        
        # Process time
        time_context = self.time_encoder(current_time)
        
        # Combine all features
        combined = torch.cat([meal_context, user_context, time_context], dim=-1)
        features = self.feature_processor(combined)
        
        # Generate outputs
        energy_curve = self.energy_head(features) * 100  # Scale to 0-100
        risk_predictions = self.risk_head(features)
        next_meal_timing = self.meal_timing_head(features)
        
        return {
            'energy_curve': energy_curve,
            'risk_predictions': risk_predictions,
            'next_meal_hours': next_meal_timing[:, 0].clamp(0, 12),
            'next_meal_minutes': next_meal_timing[:, 1].clamp(0, 59),
            'attention_weights': attn_weights
        }


class TimeSeriesDataset(Dataset):
    """Dataset for training time series model."""
    
    def __init__(
        self,
        data: List[Dict],
        seq_len: int = 10,
        meal_feature_dim: int = 24
    ):
        """
        data: List of dicts with user meal histories
        """
        self.data = data
        self.seq_len = seq_len
        self.meal_feature_dim = meal_feature_dim
        
    def __len__(self):
        return len(self.data)
    
    def __getitem__(self, idx):
        item = self.data[idx]
        
        # Pad or truncate meal history
        history = item['meal_history']
        if len(history) < self.seq_len:
            padding = [[0] * self.meal_feature_dim for _ in range(self.seq_len - len(history))]
            history = padding + history
        else:
            history = history[-self.seq_len:]
        
        return {
            'meal_history': torch.tensor(history, dtype=torch.float),
            'user_features': torch.tensor(item['user_features'], dtype=torch.float),
            'current_time': torch.tensor(item['current_time'], dtype=torch.float),
            'energy_labels': torch.tensor(item['energy_labels'], dtype=torch.float),
            'risk_labels': torch.tensor(item['risk_labels'], dtype=torch.float),
            'timing_labels': torch.tensor(item['timing_labels'], dtype=torch.float)
        }


def generate_synthetic_timeseries_data(num_samples: int = 5000) -> List[Dict]:
    """Generate synthetic time series data for training."""
    
    data = []
    
    for _ in range(num_samples):
        # Generate meal history (last 10 meals)
        meal_history = []
        for i in range(10):
            # Meal type one-hot (7 dims)
            meal_type = np.zeros(7)
            meal_type[np.random.randint(0, 7)] = 1
            
            # Time features (2 dims)
            hour = np.random.randint(6, 22)
            minute = np.random.randint(0, 60)
            time_sin = np.sin(2 * np.pi * hour / 24)
            time_cos = np.cos(2 * np.pi * hour / 24)
            
            # Status (3 dims)
            on_time = np.random.choice([0, 1], p=[0.2, 0.8])
            delay_minutes = np.random.randint(0, 60) / 60 if not on_time else 0
            missed = 0 if on_time else np.random.choice([0, 1], p=[0.7, 0.3])
            
            # Energy and symptoms (12 dims)
            energy = np.random.uniform(0.3, 0.9)
            symptoms = np.random.choice([0, 1], size=11, p=[0.8, 0.2])
            
            meal_features = np.concatenate([
                meal_type,
                [time_sin, time_cos],
                [on_time, delay_minutes, missed],
                [energy],
                symptoms
            ])
            meal_history.append(meal_features.tolist())
        
        # User features (64 dims)
        user_features = np.random.uniform(0, 1, 64).tolist()
        
        # Current time
        current_hour = np.random.randint(6, 22)
        current_minute = np.random.randint(0, 60)
        current_time = [
            np.sin(2 * np.pi * current_hour / 24),
            np.cos(2 * np.pi * current_hour / 24),
            np.sin(2 * np.pi * current_minute / 60),
            np.cos(2 * np.pi * current_minute / 60)
        ]
        
        # Labels
        # Energy curve for next 12 hours (influenced by meal history)
        base_energy = 60 + 20 * np.mean([m[14] for m in meal_history])  # Based on past energy
        energy_labels = np.clip(
            base_energy + np.random.normal(0, 10, 12) + np.sin(np.linspace(0, 2*np.pi, 12)) * 15,
            0, 100
        ) / 100  # Normalize to 0-1
        
        # Risk predictions (higher risk when energy is low)
        risk_labels = np.clip(1 - energy_labels + np.random.normal(0, 0.1, 12), 0, 1)
        
        # Next meal timing (0-12 hours, 0-59 minutes)
        timing_labels = [np.random.uniform(1, 5), np.random.randint(0, 60)]
        
        data.append({
            'meal_history': meal_history,
            'user_features': user_features,
            'current_time': current_time,
            'energy_labels': energy_labels.tolist(),
            'risk_labels': risk_labels.tolist(),
            'timing_labels': timing_labels
        })
    
    return data


class TimeSeriesTrainer:
    """Trainer for time series model."""
    
    def __init__(self, model: TimeSeriesModel, device: str = 'cpu'):
        self.model = model.to(device)
        self.device = device
        self.optimizer = torch.optim.Adam(model.parameters(), lr=0.001)
        self.scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
            self.optimizer, patience=5, factor=0.5
        )
        
    def train(
        self,
        train_data: List[Dict],
        epochs: int = 50,
        batch_size: int = 32
    ) -> Dict[str, List[float]]:
        """Train the model."""
        
        dataset = TimeSeriesDataset(train_data)
        dataloader = DataLoader(dataset, batch_size=batch_size, shuffle=True)
        
        history = {'loss': [], 'energy_loss': [], 'risk_loss': [], 'timing_loss': []}
        
        self.model.train()
        for epoch in range(epochs):
            epoch_losses = []
            
            for batch in dataloader:
                meal_history = batch['meal_history'].to(self.device)
                user_features = batch['user_features'].to(self.device)
                current_time = batch['current_time'].to(self.device)
                energy_labels = batch['energy_labels'].to(self.device)
                risk_labels = batch['risk_labels'].to(self.device)
                timing_labels = batch['timing_labels'].to(self.device)
                
                # Forward
                outputs = self.model(meal_history, user_features, current_time)
                
                # Losses
                energy_loss = F.mse_loss(outputs['energy_curve'] / 100, energy_labels)
                risk_loss = F.mse_loss(outputs['risk_predictions'], risk_labels)
                timing_loss = F.mse_loss(
                    torch.stack([outputs['next_meal_hours'], outputs['next_meal_minutes']], dim=-1),
                    timing_labels
                )
                
                loss = energy_loss + risk_loss + 0.1 * timing_loss
                
                # Backward
                self.optimizer.zero_grad()
                loss.backward()
                torch.nn.utils.clip_grad_norm_(self.model.parameters(), 1.0)
                self.optimizer.step()
                
                epoch_losses.append(loss.item())
            
            avg_loss = np.mean(epoch_losses)
            history['loss'].append(avg_loss)
            self.scheduler.step(avg_loss)
            
            if (epoch + 1) % 10 == 0:
                logger.info(f"Epoch {epoch + 1}/{epochs}, Loss: {avg_loss:.4f}")
        
        return history
    
    def save(self, path: str):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        torch.save({
            'model_state_dict': self.model.state_dict(),
            'optimizer_state_dict': self.optimizer.state_dict()
        }, path)
        logger.info(f"Model saved to {path}")
    
    def load(self, path: str):
        checkpoint = torch.load(path, map_location=self.device)
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.optimizer.load_state_dict(checkpoint['optimizer_state_dict'])


class TimeSeriesPredictor:
    """Inference for time series predictions."""
    
    def __init__(self, model_path: Optional[str] = None, device: str = 'cpu'):
        self.device = device
        self.model = TimeSeriesModel()
        
        if model_path and os.path.exists(model_path):
            checkpoint = torch.load(model_path, map_location=device)
            self.model.load_state_dict(checkpoint['model_state_dict'])
        
        self.model.to(device)
        self.model.eval()
    
    def predict_energy_and_risk(
        self,
        meal_history: List[Dict],
        user_embedding: np.ndarray,
        current_hour: int,
        current_minute: int
    ) -> Dict[str, any]:
        """
        Predict energy curve and risk levels.
        
        Args:
            meal_history: List of recent meal logs
            user_embedding: 64-dim user embedding
            current_hour: Current hour (0-23)
            current_minute: Current minute (0-59)
            
        Returns:
            Dict with predictions
        """
        
        # Build meal features from history
        meal_features = self._build_meal_features(meal_history)
        
        # Time features
        current_time = np.array([
            np.sin(2 * np.pi * current_hour / 24),
            np.cos(2 * np.pi * current_hour / 24),
            np.sin(2 * np.pi * current_minute / 60),
            np.cos(2 * np.pi * current_minute / 60)
        ])
        
        # Prepare tensors
        meal_tensor = torch.tensor([meal_features], dtype=torch.float, device=self.device)
        user_tensor = torch.tensor([user_embedding], dtype=torch.float, device=self.device)
        time_tensor = torch.tensor([current_time], dtype=torch.float, device=self.device)
        
        with torch.no_grad():
            outputs = self.model(meal_tensor, user_tensor, time_tensor)
        
        energy_curve = outputs['energy_curve'].cpu().numpy().squeeze().tolist()
        risk_preds = outputs['risk_predictions'].cpu().numpy().squeeze().tolist()
        
        # Generate hourly labels
        hours = [(current_hour + i) % 24 for i in range(12)]
        
        return {
            'energy_curve': [
                {'hour': h, 'energy': e}
                for h, e in zip(hours, energy_curve)
            ],
            'risk_windows': [
                {'hour': h, 'risk_score': r, 'risk_level': 'high' if r > 0.7 else 'moderate' if r > 0.4 else 'low'}
                for h, r in zip(hours, risk_preds)
            ],
            'next_meal_in': {
                'hours': int(outputs['next_meal_hours'].item()),
                'minutes': int(outputs['next_meal_minutes'].item())
            },
            'attention_on_meals': outputs['attention_weights'].cpu().numpy().squeeze().tolist()
        }
    
    def _build_meal_features(self, meal_history: List[Dict], seq_len: int = 10) -> List[List[float]]:
        """Convert meal history to feature vectors."""
        
        features = []
        
        for meal in meal_history[-seq_len:]:
            # Meal type one-hot
            meal_type_map = {
                'early_morning': 0, 'breakfast': 1, 'mid_morning': 2,
                'lunch': 3, 'evening_snack': 4, 'dinner': 5, 'bedtime': 6
            }
            meal_type = np.zeros(7)
            meal_type[meal_type_map.get(meal.get('meal_type'), 3)] = 1
            
            # Time
            hour = meal.get('hour', 12)
            time_sin = np.sin(2 * np.pi * hour / 24)
            time_cos = np.cos(2 * np.pi * hour / 24)
            
            # Status
            on_time = 1 if meal.get('status') == 'completed' else 0
            delay = min(meal.get('delay_minutes', 0) / 60, 1)
            missed = 1 if meal.get('status') == 'missed' else 0
            
            # Energy and symptoms
            energy = meal.get('energy_level', 3) / 5
            symptoms = np.zeros(11)  # Placeholder
            
            feature = np.concatenate([
                meal_type,
                [time_sin, time_cos],
                [on_time, delay, missed],
                [energy],
                symptoms
            ])
            features.append(feature.tolist())
        
        # Pad if needed
        while len(features) < seq_len:
            features.insert(0, [0] * 24)
        
        return features


# Singleton
_ts_predictor: Optional[TimeSeriesPredictor] = None


def get_timeseries_predictor() -> TimeSeriesPredictor:
    global _ts_predictor
    if _ts_predictor is None:
        model_path = os.path.join(
            os.path.dirname(__file__),
            '..', 'saved_models', 'time_series.pt'
        )
        _ts_predictor = TimeSeriesPredictor(model_path)
    return _ts_predictor

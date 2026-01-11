"""
Disease Constraint Model
Uses weak supervision to encode disease-specific meal timing rules.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader
import numpy as np
from typing import List, Dict, Tuple, Optional
from datetime import datetime
import logging
import os

logger = logging.getLogger(__name__)


class DiseaseEmbedding(nn.Module):
    """Embedding layer for diseases."""
    
    def __init__(self, num_diseases: int = 12, embedding_dim: int = 32):
        super().__init__()
        self.embedding = nn.Embedding(num_diseases, embedding_dim)
        self.num_diseases = num_diseases
        
    def forward(self, disease_ids: torch.Tensor) -> torch.Tensor:
        return self.embedding(disease_ids)


class TimeEncoder(nn.Module):
    """Encode time of day as cyclical features."""
    
    def __init__(self, hidden_dim: int = 16):
        super().__init__()
        # Time is encoded as sin/cos of hour (cyclical)
        self.fc = nn.Linear(4, hidden_dim)  # sin(h), cos(h), sin(m), cos(m)
        
    def forward(self, hour: torch.Tensor, minute: torch.Tensor) -> torch.Tensor:
        # Normalize to [0, 2*pi]
        hour_rad = hour.float() / 24.0 * 2 * np.pi
        minute_rad = minute.float() / 60.0 * 2 * np.pi
        
        time_features = torch.stack([
            torch.sin(hour_rad),
            torch.cos(hour_rad),
            torch.sin(minute_rad),
            torch.cos(minute_rad)
        ], dim=-1)
        
        return self.fc(time_features)


class MealTypeEmbedding(nn.Module):
    """Embedding for meal types."""
    
    def __init__(self, num_meal_types: int = 7, embedding_dim: int = 16):
        super().__init__()
        self.embedding = nn.Embedding(num_meal_types, embedding_dim)
        
    def forward(self, meal_type_ids: torch.Tensor) -> torch.Tensor:
        return self.embedding(meal_type_ids)


class DiseaseConstraintModel(nn.Module):
    """
    Multi-task neural network for disease-specific meal constraints.
    
    Purpose: Encode disease-specific meal timing rules using weak supervision.
    
    Inputs:
        - disease_ids: List of disease identifiers (encoded)
        - time_of_day: Current time (hour, minute)
        - meal_type: Type of meal (breakfast, lunch, etc.)
        
    Outputs:
        - constraint_score: How appropriate is this meal at this time (0-1)
        - risk_level: Risk level if eating at this time (0-3: low to critical)
        - delay_tolerance: How much delay is acceptable (in minutes)
    """
    
    def __init__(
        self,
        num_diseases: int = 12,
        num_meal_types: int = 7,
        disease_embed_dim: int = 32,
        time_embed_dim: int = 16,
        meal_embed_dim: int = 16,
        hidden_dim: int = 64
    ):
        super().__init__()
        
        # Embeddings
        self.disease_embed = DiseaseEmbedding(num_diseases, disease_embed_dim)
        self.time_encoder = TimeEncoder(time_embed_dim)
        self.meal_embed = MealTypeEmbedding(num_meal_types, meal_embed_dim)
        
        # Feature combination
        combined_dim = disease_embed_dim + time_embed_dim + meal_embed_dim
        
        # Shared layers
        self.shared = nn.Sequential(
            nn.Linear(combined_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.2)
        )
        
        # Task-specific heads
        # 1. Constraint score (0-1): Is this meal appropriate now?
        self.constraint_head = nn.Sequential(
            nn.Linear(hidden_dim, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
        
        # 2. Risk level (0-3): low, moderate, high, critical
        self.risk_head = nn.Sequential(
            nn.Linear(hidden_dim, 32),
            nn.ReLU(),
            nn.Linear(32, 4),
            nn.Softmax(dim=-1)
        )
        
        # 3. Delay tolerance (in minutes, 0-120)
        self.delay_head = nn.Sequential(
            nn.Linear(hidden_dim, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.ReLU()  # Ensure positive
        )
        
    def forward(
        self,
        disease_id: torch.Tensor,
        hour: torch.Tensor,
        minute: torch.Tensor,
        meal_type_id: torch.Tensor
    ) -> Dict[str, torch.Tensor]:
        # Embed inputs
        disease_emb = self.disease_embed(disease_id)
        time_emb = self.time_encoder(hour, minute)
        meal_emb = self.meal_embed(meal_type_id)
        
        # Combine features
        combined = torch.cat([disease_emb, time_emb, meal_emb], dim=-1)
        
        # Shared representation
        hidden = self.shared(combined)
        
        # Task outputs
        constraint_score = self.constraint_head(hidden)
        risk_probs = self.risk_head(hidden)
        delay_tolerance = self.delay_head(hidden) * 120  # Scale to max 120 minutes
        
        return {
            'constraint_score': constraint_score.squeeze(-1),
            'risk_probs': risk_probs,
            'risk_level': torch.argmax(risk_probs, dim=-1),
            'delay_tolerance': delay_tolerance.squeeze(-1).clamp(0, 120)
        }


class ConstraintDataset(Dataset):
    """Dataset for training the constraint model with weak supervision."""
    
    def __init__(self, data: List[Dict]):
        """
        data: List of dicts with keys:
            - disease_id: int
            - hour: int (0-23)
            - minute: int (0-59)
            - meal_type_id: int
            - constraint_label: float (0-1)
            - risk_label: int (0-3)
            - delay_label: float (0-120)
        """
        self.data = data
        
    def __len__(self):
        return len(self.data)
    
    def __getitem__(self, idx):
        item = self.data[idx]
        return {
            'disease_id': torch.tensor(item['disease_id'], dtype=torch.long),
            'hour': torch.tensor(item['hour'], dtype=torch.long),
            'minute': torch.tensor(item['minute'], dtype=torch.long),
            'meal_type_id': torch.tensor(item['meal_type_id'], dtype=torch.long),
            'constraint_label': torch.tensor(item['constraint_label'], dtype=torch.float),
            'risk_label': torch.tensor(item['risk_label'], dtype=torch.long),
            'delay_label': torch.tensor(item['delay_label'], dtype=torch.float)
        }


def generate_weak_supervision_data() -> List[Dict]:
    """
    Generate training data using weak supervision from domain knowledge.
    
    This creates synthetic labels based on the disease constraints defined
    in the disease.py file.
    """
    
    # Disease mapping
    diseases = {
        0: 'diabetes_type1',
        1: 'diabetes_type2',
        2: 'thyroid_hypothyroid',
        3: 'thyroid_hyperthyroid',
        4: 'pcod',
        5: 'pcos',
        6: 'ibs',
        7: 'jaundice',
        8: 'anemia',
        9: 'high_bp',
        10: 'low_bp',
        11: 'fatty_liver'
    }
    
    # Meal type mapping
    meal_types = {
        0: 'early_morning',
        1: 'breakfast',
        2: 'mid_morning',
        3: 'lunch',
        4: 'evening_snack',
        5: 'dinner',
        6: 'bedtime'
    }
    
    # Optimal times for each meal
    optimal_times = {
        0: (6, 15),   # early_morning
        1: (7, 30),   # breakfast
        2: (10, 30),  # mid_morning
        3: (12, 30),  # lunch
        4: (16, 30),  # evening_snack
        5: (19, 30),  # dinner
        6: (21, 45)   # bedtime
    }
    
    data = []
    
    for disease_id in diseases.keys():
        for meal_type_id in meal_types.keys():
            opt_hour, opt_min = optimal_times[meal_type_id]
            
            # Generate samples around optimal time
            for h_offset in range(-4, 5):
                for m_offset in range(-30, 31, 15):
                    hour = opt_hour + h_offset
                    minute = opt_min + m_offset
                    
                    # Normalize time
                    if minute < 0:
                        hour -= 1
                        minute += 60
                    elif minute >= 60:
                        hour += 1
                        minute -= 60
                    
                    if hour < 0:
                        hour = 0
                    elif hour > 23:
                        hour = 23
                    
                    # Calculate constraint score (1 = perfect, 0 = bad)
                    time_diff = abs(h_offset * 60 + m_offset)
                    constraint_score = max(0, 1 - time_diff / 180)  # Decay over 3 hours
                    
                    # Calculate risk level based on disease and time
                    if disease_id in [0, 10]:  # Diabetes T1, Low BP - higher risk
                        risk_label = min(3, int(time_diff / 45))
                    else:
                        risk_label = min(3, int(time_diff / 60))
                    
                    # Delay tolerance based on disease
                    if disease_id in [0, 10]:  # Strict timing
                        delay_label = max(0, 30 - time_diff / 2)
                    elif disease_id in [1, 4, 5]:  # Moderate
                        delay_label = max(0, 45 - time_diff / 2)
                    else:
                        delay_label = max(0, 60 - time_diff / 2)
                    
                    data.append({
                        'disease_id': disease_id,
                        'hour': hour,
                        'minute': minute,
                        'meal_type_id': meal_type_id,
                        'constraint_label': constraint_score,
                        'risk_label': risk_label,
                        'delay_label': delay_label
                    })
    
    return data


class ConstraintModelTrainer:
    """Trainer for the disease constraint model."""
    
    def __init__(self, model: DiseaseConstraintModel, device: str = 'cpu'):
        self.model = model.to(device)
        self.device = device
        self.optimizer = torch.optim.Adam(model.parameters(), lr=0.001)
        
    def train(
        self,
        train_data: List[Dict],
        epochs: int = 50,
        batch_size: int = 64
    ) -> Dict[str, List[float]]:
        """Train the model."""
        
        dataset = ConstraintDataset(train_data)
        dataloader = DataLoader(dataset, batch_size=batch_size, shuffle=True)
        
        # Loss functions
        constraint_loss_fn = nn.MSELoss()
        risk_loss_fn = nn.CrossEntropyLoss()
        delay_loss_fn = nn.MSELoss()
        
        history = {'loss': [], 'constraint_loss': [], 'risk_loss': [], 'delay_loss': []}
        
        self.model.train()
        for epoch in range(epochs):
            epoch_losses = []
            
            for batch in dataloader:
                # Move to device
                disease_id = batch['disease_id'].to(self.device)
                hour = batch['hour'].to(self.device)
                minute = batch['minute'].to(self.device)
                meal_type_id = batch['meal_type_id'].to(self.device)
                constraint_label = batch['constraint_label'].to(self.device)
                risk_label = batch['risk_label'].to(self.device)
                delay_label = batch['delay_label'].to(self.device)
                
                # Forward pass
                outputs = self.model(disease_id, hour, minute, meal_type_id)
                
                # Calculate losses
                c_loss = constraint_loss_fn(outputs['constraint_score'], constraint_label)
                r_loss = risk_loss_fn(outputs['risk_probs'], risk_label)
                d_loss = delay_loss_fn(outputs['delay_tolerance'], delay_label)
                
                # Combined loss
                loss = c_loss + 0.5 * r_loss + 0.1 * d_loss
                
                # Backward pass
                self.optimizer.zero_grad()
                loss.backward()
                self.optimizer.step()
                
                epoch_losses.append(loss.item())
            
            avg_loss = np.mean(epoch_losses)
            history['loss'].append(avg_loss)
            
            if (epoch + 1) % 10 == 0:
                logger.info(f"Epoch {epoch + 1}/{epochs}, Loss: {avg_loss:.4f}")
        
        return history
    
    def save(self, path: str):
        """Save model to disk."""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        torch.save({
            'model_state_dict': self.model.state_dict(),
            'optimizer_state_dict': self.optimizer.state_dict()
        }, path)
        logger.info(f"Model saved to {path}")
    
    def load(self, path: str):
        """Load model from disk."""
        checkpoint = torch.load(path, map_location=self.device)
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.optimizer.load_state_dict(checkpoint['optimizer_state_dict'])
        logger.info(f"Model loaded from {path}")


class ConstraintPredictor:
    """Inference class for the constraint model."""
    
    # Disease name to ID mapping
    DISEASE_MAP = {
        'diabetes_type1': 0,
        'diabetes_type2': 1,
        'thyroid_hypothyroid': 2,
        'thyroid_hyperthyroid': 3,
        'pcod': 4,
        'pcos': 5,
        'ibs': 6,
        'jaundice': 7,
        'anemia': 8,
        'high_bp': 9,
        'low_bp': 10,
        'fatty_liver': 11
    }
    
    # Meal type to ID mapping
    MEAL_TYPE_MAP = {
        'early_morning': 0,
        'breakfast': 1,
        'mid_morning': 2,
        'lunch': 3,
        'evening_snack': 4,
        'dinner': 5,
        'bedtime': 6
    }
    
    def __init__(self, model_path: Optional[str] = None, device: str = 'cpu'):
        self.device = device
        self.model = DiseaseConstraintModel()
        
        if model_path and os.path.exists(model_path):
            checkpoint = torch.load(model_path, map_location=device)
            self.model.load_state_dict(checkpoint['model_state_dict'])
        
        self.model.to(device)
        self.model.eval()
    
    def predict(
        self,
        disease_code: str,
        hour: int,
        minute: int,
        meal_type: str
    ) -> Dict[str, float]:
        """
        Predict constraint score for a meal.
        
        Args:
            disease_code: Disease code string (e.g., 'diabetes_type1')
            hour: Hour of day (0-23)
            minute: Minute (0-59)
            meal_type: Meal type string (e.g., 'breakfast')
            
        Returns:
            Dict with constraint_score, risk_level, delay_tolerance
        """
        
        # Map inputs to IDs
        disease_id = self.DISEASE_MAP.get(disease_code, 0)
        meal_type_id = self.MEAL_TYPE_MAP.get(meal_type, 3)
        
        # Prepare tensors
        disease_tensor = torch.tensor([disease_id], dtype=torch.long, device=self.device)
        hour_tensor = torch.tensor([hour], dtype=torch.long, device=self.device)
        minute_tensor = torch.tensor([minute], dtype=torch.long, device=self.device)
        meal_tensor = torch.tensor([meal_type_id], dtype=torch.long, device=self.device)
        
        # Predict
        with torch.no_grad():
            outputs = self.model(disease_tensor, hour_tensor, minute_tensor, meal_tensor)
        
        risk_levels = ['low', 'moderate', 'high', 'critical']
        
        return {
            'constraint_score': outputs['constraint_score'].item(),
            'risk_level': risk_levels[outputs['risk_level'].item()],
            'risk_probs': outputs['risk_probs'].squeeze().tolist(),
            'delay_tolerance_minutes': int(outputs['delay_tolerance'].item())
        }
    
    def predict_batch(
        self,
        disease_codes: List[str],
        hours: List[int],
        minutes: List[int],
        meal_types: List[str]
    ) -> List[Dict[str, float]]:
        """Batch prediction."""
        
        results = []
        for dc, h, m, mt in zip(disease_codes, hours, minutes, meal_types):
            results.append(self.predict(dc, h, m, mt))
        return results


# Singleton instance
_predictor: Optional[ConstraintPredictor] = None


def get_constraint_predictor() -> ConstraintPredictor:
    """Get or create constraint predictor instance."""
    global _predictor
    if _predictor is None:
        model_path = os.path.join(
            os.path.dirname(__file__),
            '..', 'saved_models', 'disease_constraint.pt'
        )
        _predictor = ConstraintPredictor(model_path)
    return _predictor

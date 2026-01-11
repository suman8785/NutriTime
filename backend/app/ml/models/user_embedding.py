"""
User Embedding Model
Collaborative filtering-based personalization with attention mechanism.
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


class UserEmbeddingModel(nn.Module):
    """
    User embedding model for personalization.
    
    Purpose: Learn user preferences and personalization vectors.
    
    Inputs:
        - user_id: Unique user identifier
        - disease_features: User's disease profile (binary vector)
        - behavior_features: Historical meal adherence patterns
        - feedback_features: User feedback and preferences
        
    Outputs:
        - user_embedding: 64-dimensional personalization vector
        - preference_scores: Food category preference scores
        
    Architecture: Collaborative filtering with attention
    """
    
    def __init__(
        self,
        num_users: int = 10000,
        num_diseases: int = 12,
        num_food_categories: int = 10,
        embedding_dim: int = 64,
        behavior_dim: int = 32,
        hidden_dim: int = 128
    ):
        super().__init__()
        
        self.embedding_dim = embedding_dim
        self.num_food_categories = num_food_categories
        
        # User base embedding (trainable)
        self.user_embedding = nn.Embedding(num_users, embedding_dim)
        
        # Disease profile encoder
        self.disease_encoder = nn.Sequential(
            nn.Linear(num_diseases, 32),
            nn.ReLU(),
            nn.Linear(32, embedding_dim)
        )
        
        # Behavior pattern encoder
        self.behavior_encoder = nn.Sequential(
            nn.Linear(behavior_dim, 64),
            nn.ReLU(),
            nn.Linear(64, embedding_dim)
        )
        
        # Attention mechanism for combining embeddings
        self.attention = nn.MultiheadAttention(
            embed_dim=embedding_dim,
            num_heads=4,
            dropout=0.1
        )
        
        # Final embedding projection
        self.embedding_projection = nn.Sequential(
            nn.Linear(embedding_dim * 3, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim, embedding_dim)
        )
        
        # Food preference decoder
        self.preference_decoder = nn.Sequential(
            nn.Linear(embedding_dim, 64),
            nn.ReLU(),
            nn.Linear(64, num_food_categories),
            nn.Sigmoid()
        )
        
        # Timing preference decoder
        self.timing_decoder = nn.Sequential(
            nn.Linear(embedding_dim, 32),
            nn.ReLU(),
            nn.Linear(32, 7)  # 7 meal types
        )
        
    def forward(
        self,
        user_id: torch.Tensor,
        disease_features: torch.Tensor,
        behavior_features: torch.Tensor
    ) -> Dict[str, torch.Tensor]:
        
        batch_size = user_id.shape[0]
        
        # Get base embeddings
        user_emb = self.user_embedding(user_id)  # [batch, embedding_dim]
        disease_emb = self.disease_encoder(disease_features)  # [batch, embedding_dim]
        behavior_emb = self.behavior_encoder(behavior_features)  # [batch, embedding_dim]
        
        # Stack for attention
        embeddings = torch.stack([user_emb, disease_emb, behavior_emb], dim=0)  # [3, batch, embedding_dim]
        
        # Apply attention
        attended, _ = self.attention(embeddings, embeddings, embeddings)
        
        # Combine embeddings
        combined = torch.cat([
            attended[0],  # Attended user embedding
            attended[1],  # Attended disease embedding
            attended[2]   # Attended behavior embedding
        ], dim=-1)
        
        # Get final user embedding
        final_embedding = self.embedding_projection(combined)
        final_embedding = F.normalize(final_embedding, p=2, dim=-1)  # L2 normalize
        
        # Get preferences
        food_preferences = self.preference_decoder(final_embedding)
        timing_preferences = self.timing_decoder(final_embedding)
        
        return {
            'embedding': final_embedding,
            'food_preferences': food_preferences,
            'timing_preferences': timing_preferences
        }
    
    def get_user_embedding(
        self,
        user_id: torch.Tensor,
        disease_features: torch.Tensor,
        behavior_features: torch.Tensor
    ) -> torch.Tensor:
        """Get just the user embedding vector."""
        outputs = self.forward(user_id, disease_features, behavior_features)
        return outputs['embedding']


class UserSimilarity(nn.Module):
    """Compute similarity between users for collaborative filtering."""
    
    def __init__(self, embedding_dim: int = 64):
        super().__init__()
        self.embedding_dim = embedding_dim
        
    def forward(
        self,
        user_emb: torch.Tensor,
        candidate_embs: torch.Tensor
    ) -> torch.Tensor:
        """
        Compute cosine similarity between a user and candidates.
        
        Args:
            user_emb: [embedding_dim] or [1, embedding_dim]
            candidate_embs: [num_candidates, embedding_dim]
            
        Returns:
            similarities: [num_candidates]
        """
        if user_emb.dim() == 1:
            user_emb = user_emb.unsqueeze(0)
        
        return F.cosine_similarity(user_emb, candidate_embs, dim=-1)


class UserPreferenceDataset(Dataset):
    """Dataset for training user embeddings."""
    
    def __init__(self, data: List[Dict]):
        """
        data: List of dicts with keys:
            - user_id: int
            - disease_features: List[float] (binary, length 12)
            - behavior_features: List[float] (length 32)
            - food_preferences: List[float] (length 10)
            - timing_preferences: List[float] (length 7)
        """
        self.data = data
        
    def __len__(self):
        return len(self.data)
    
    def __getitem__(self, idx):
        item = self.data[idx]
        return {
            'user_id': torch.tensor(item['user_id'], dtype=torch.long),
            'disease_features': torch.tensor(item['disease_features'], dtype=torch.float),
            'behavior_features': torch.tensor(item['behavior_features'], dtype=torch.float),
            'food_preferences': torch.tensor(item['food_preferences'], dtype=torch.float),
            'timing_preferences': torch.tensor(item['timing_preferences'], dtype=torch.float)
        }


def generate_synthetic_user_data(num_users: int = 1000) -> List[Dict]:
    """Generate synthetic user data for training."""
    
    data = []
    
    for user_id in range(num_users):
        # Random disease profile (multi-hot encoding)
        num_diseases = np.random.randint(1, 4)
        disease_features = np.zeros(12)
        disease_indices = np.random.choice(12, num_diseases, replace=False)
        disease_features[disease_indices] = 1
        
        # Generate correlated behavior features
        base_adherence = np.random.uniform(0.4, 0.95)
        behavior_features = np.random.normal(base_adherence, 0.1, 32).clip(0, 1)
        
        # Generate food preferences (correlated with diseases)
        food_preferences = np.random.uniform(0.3, 0.9, 10)
        # Vegetarian preference if certain diseases
        if disease_features[4] or disease_features[5]:  # PCOD/PCOS
            food_preferences[0] = np.random.uniform(0.7, 1.0)  # More veggies
        
        # Generate timing preferences
        timing_preferences = np.random.normal(0, 1, 7)
        timing_preferences = (timing_preferences - timing_preferences.min()) / (timing_preferences.max() - timing_preferences.min() + 1e-6)
        
        data.append({
            'user_id': user_id,
            'disease_features': disease_features.tolist(),
            'behavior_features': behavior_features.tolist(),
            'food_preferences': food_preferences.tolist(),
            'timing_preferences': timing_preferences.tolist()
        })
    
    return data


class UserEmbeddingTrainer:
    """Trainer for user embedding model."""
    
    def __init__(self, model: UserEmbeddingModel, device: str = 'cpu'):
        self.model = model.to(device)
        self.device = device
        self.optimizer = torch.optim.Adam(model.parameters(), lr=0.001, weight_decay=1e-5)
        
    def train(
        self,
        train_data: List[Dict],
        epochs: int = 30,
        batch_size: int = 32
    ) -> Dict[str, List[float]]:
        """Train the model."""
        
        dataset = UserPreferenceDataset(train_data)
        dataloader = DataLoader(dataset, batch_size=batch_size, shuffle=True)
        
        # Loss functions
        preference_loss_fn = nn.MSELoss()
        
        history = {'loss': []}
        
        self.model.train()
        for epoch in range(epochs):
            epoch_losses = []
            
            for batch in dataloader:
                user_id = batch['user_id'].to(self.device)
                disease_features = batch['disease_features'].to(self.device)
                behavior_features = batch['behavior_features'].to(self.device)
                food_labels = batch['food_preferences'].to(self.device)
                timing_labels = batch['timing_preferences'].to(self.device)
                
                # Forward pass
                outputs = self.model(user_id, disease_features, behavior_features)
                
                # Calculate losses
                food_loss = preference_loss_fn(outputs['food_preferences'], food_labels)
                timing_loss = preference_loss_fn(outputs['timing_preferences'], timing_labels)
                
                # Regularization: encourage diverse embeddings
                embeddings = outputs['embedding']
                similarity = torch.mm(embeddings, embeddings.t())
                diversity_loss = (similarity - torch.eye(len(embeddings), device=self.device)).pow(2).mean()
                
                loss = food_loss + timing_loss + 0.01 * diversity_loss
                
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


class UserEmbeddingPredictor:
    """Inference for user embeddings."""
    
    FOOD_CATEGORIES = [
        'grains', 'proteins', 'vegetables', 'dairy', 'fruits',
        'nuts_seeds', 'beverages', 'snacks', 'soups', 'desserts'
    ]
    
    MEAL_TYPES = [
        'early_morning', 'breakfast', 'mid_morning', 'lunch',
        'evening_snack', 'dinner', 'bedtime'
    ]
    
    def __init__(self, model_path: Optional[str] = None, device: str = 'cpu'):
        self.device = device
        self.model = UserEmbeddingModel()
        
        if model_path and os.path.exists(model_path):
            checkpoint = torch.load(model_path, map_location=device)
            self.model.load_state_dict(checkpoint['model_state_dict'])
        
        self.model.to(device)
        self.model.eval()
        
        self.similarity = UserSimilarity()
    
    def get_embedding(
        self,
        user_id: int,
        disease_codes: List[str],
        behavior_stats: Dict[str, float]
    ) -> np.ndarray:
        """
        Get user embedding vector.
        
        Args:
            user_id: User ID (can be hash of actual ID)
            disease_codes: List of disease code strings
            behavior_stats: Dict with behavior metrics
            
        Returns:
            64-dimensional embedding vector
        """
        
        # Build disease features
        disease_map = {
            'diabetes_type1': 0, 'diabetes_type2': 1,
            'thyroid_hypothyroid': 2, 'thyroid_hyperthyroid': 3,
            'pcod': 4, 'pcos': 5, 'ibs': 6, 'jaundice': 7,
            'anemia': 8, 'high_bp': 9, 'low_bp': 10, 'fatty_liver': 11
        }
        
        disease_features = np.zeros(12)
        for code in disease_codes:
            if code in disease_map:
                disease_features[disease_map[code]] = 1
        
        # Build behavior features (32 dims)
        behavior_features = np.zeros(32)
        behavior_features[0] = behavior_stats.get('meal_adherence_rate', 0.7)
        behavior_features[1] = behavior_stats.get('avg_delay_minutes', 15) / 60
        behavior_features[2] = behavior_stats.get('recovery_rate', 0.5)
        behavior_features[3] = behavior_stats.get('streak_days', 0) / 30
        # Pad rest with reasonable defaults
        behavior_features[4:] = np.random.normal(0.5, 0.1, 28).clip(0, 1)
        
        # Prepare tensors
        user_tensor = torch.tensor([user_id % 10000], dtype=torch.long, device=self.device)
        disease_tensor = torch.tensor([disease_features], dtype=torch.float, device=self.device)
        behavior_tensor = torch.tensor([behavior_features], dtype=torch.float, device=self.device)
        
        with torch.no_grad():
            outputs = self.model(user_tensor, disease_tensor, behavior_tensor)
        
        return outputs['embedding'].cpu().numpy().squeeze()
    
    def get_preferences(
        self,
        user_id: int,
        disease_codes: List[str],
        behavior_stats: Dict[str, float]
    ) -> Dict[str, Dict[str, float]]:
        """Get food and timing preferences."""
        
        # Prepare inputs (same as get_embedding)
        disease_map = {
            'diabetes_type1': 0, 'diabetes_type2': 1,
            'thyroid_hypothyroid': 2, 'thyroid_hyperthyroid': 3,
            'pcod': 4, 'pcos': 5, 'ibs': 6, 'jaundice': 7,
            'anemia': 8, 'high_bp': 9, 'low_bp': 10, 'fatty_liver': 11
        }
        
        disease_features = np.zeros(12)
        for code in disease_codes:
            if code in disease_map:
                disease_features[disease_map[code]] = 1
        
        behavior_features = np.zeros(32)
        behavior_features[0] = behavior_stats.get('meal_adherence_rate', 0.7)
        behavior_features[1] = behavior_stats.get('avg_delay_minutes', 15) / 60
        behavior_features[2] = behavior_stats.get('recovery_rate', 0.5)
        behavior_features[3] = behavior_stats.get('streak_days', 0) / 30
        behavior_features[4:] = 0.5
        
        user_tensor = torch.tensor([user_id % 10000], dtype=torch.long, device=self.device)
        disease_tensor = torch.tensor([disease_features], dtype=torch.float, device=self.device)
        behavior_tensor = torch.tensor([behavior_features], dtype=torch.float, device=self.device)
        
        with torch.no_grad():
            outputs = self.model(user_tensor, disease_tensor, behavior_tensor)
        
        food_prefs = outputs['food_preferences'].cpu().numpy().squeeze()
        timing_prefs = outputs['timing_preferences'].cpu().numpy().squeeze()
        
        return {
            'food_preferences': {
                cat: float(score) 
                for cat, score in zip(self.FOOD_CATEGORIES, food_prefs)
            },
            'timing_preferences': {
                meal: float(score)
                for meal, score in zip(self.MEAL_TYPES, timing_prefs)
            }
        }


# Singleton instance
_user_predictor: Optional[UserEmbeddingPredictor] = None


def get_user_embedding_predictor() -> UserEmbeddingPredictor:
    """Get or create user embedding predictor instance."""
    global _user_predictor
    if _user_predictor is None:
        model_path = os.path.join(
            os.path.dirname(__file__),
            '..', 'saved_models', 'user_embedding.pt'
        )
        _user_predictor = UserEmbeddingPredictor(model_path)
    return _user_predictor

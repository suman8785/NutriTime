# 🥗 NutriTime - Disease-Aware Diet & Meal-Timing Web App

A production-ready, ML-driven web application that generates personalized disease-aware diet plans with intelligent meal-timing optimization, missed-meal recovery logic, and a gamified Health Credit Score system.

## ✨ Features

### 🎯 Core Functionality
- **Disease-Specific Meal Timing**: Optimized meal schedules for 11 health conditions
- **Intelligent Diet Generation**: 7-day personalized meal plans with Indian cuisine focus
- **Missed-Meal Detection**: Real-time detection with disease-specific recovery strategies
- **Health Credit Score**: Gamified scoring system using behavioral psychology principles

### 🧠 Machine Learning Models
- **Disease Constraint Model**: Weak supervision for encoding meal timing rules
- **User Embedding Model**: Collaborative filtering for personalization
- **Time-Series Model**: LSTM with attention for energy/risk prediction
- **RL Habit Optimizer**: PPO agent for optimal nudging strategies
- **SHAP Explainability**: Human-readable explanations for ML predictions

### 📱 User Experience
- Responsive glassmorphism design
- Real-time notifications
- Progress tracking with streaks
- Weekly insights and analytics

## 🏥 Supported Health Conditions

| Condition | Key Constraints |
|-----------|-----------------|
| Diabetes Type 1 | Strict timing, insulin sync |
| Diabetes Type 2 | Complex carb timing |
| Hypothyroidism | Medication gap needed |
| Hyperthyroidism | Metabolic balance |
| PCOD/PCOS | Low GI, early dinner |
| IBS | Small, frequent meals |
| Jaundice | Light, easy digestible |
| Anemia | Iron absorption timing |
| High BP | Low sodium, DASH diet |
| Low BP | Small frequent meals |
| Fatty Liver | Low fat, no alcohol |

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Node.js 20+ (for local development)
- Python 3.11+ (for local development)

### Run with Docker

```bash
# Clone the repository
git clone <repo-url>
cd obsidian-parsec

# Copy environment file
cp .env.example .env
# Edit .env with your values

# Start all services
docker-compose up --build

# Access the app
# Frontend: http://localhost
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

### Local Development

```bash
# Backend
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload

# Frontend (separate terminal)
cd frontend
npm install
npm run dev
```

## 📁 Project Structure

```
obsidian-parsec/
├── backend/
│   ├── app/
│   │   ├── api/routes/      # API endpoints
│   │   ├── core/            # Security, JWT, OAuth
│   │   ├── db/              # MongoDB, Redis, Models
│   │   ├── ml/models/       # ML models
│   │   └── services/        # Business logic
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/      # React components
│   │   ├── pages/           # Page components
│   │   ├── store/           # Redux store
│   │   └── services/        # API client
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml
└── .env.example
```

## 🔌 API Endpoints

### Authentication
- `POST /api/auth/register` - User registration
- `POST /api/auth/login` - Email/password login
- `GET /api/auth/google` - Google OAuth
- `POST /api/auth/refresh` - Token refresh

### Diet Management
- `POST /api/diet/generate` - Generate 7-day plan
- `GET /api/diet/current` - Get active plan
- `GET /api/diet/today` - Get today's meals

### Meal Tracking
- `POST /api/meals/complete` - Log meal completion
- `POST /api/meals/missed` - Report missed meal
- `POST /api/meals/recovery` - Choose recovery option
- `GET /api/meals/today-status` - Today's meal status

### Health Score
- `GET /api/health-score/current` - Current score
- `GET /api/health-score/weekly-summary` - Weekly stats
- `GET /api/health-score/history` - Score history

## 🎮 Health Credit Score System

```
Base Score = 70

Daily Adjustments:
  + Meal on time: +3 points (max 15/day)
  + Recovery meal taken: +5 points
  + Consistent pattern (7 days): +10 bonus
  - Missed meal (no recovery): -2 points
  - Ignored recovery advice: -5 points
  - High-risk window violation: -3 points

Score Tiers:
  🏆 90-100: Gold (Excellent)
  🥈 75-89: Silver (Good)
  🥉 60-74: Bronze (Fair)
  ⚠️ Below 60: Needs Attention
```

## 🔒 Security

- JWT-based authentication with refresh tokens
- Password hashing with bcrypt
- Rate limiting per endpoint
- CORS configuration
- Environment-based secrets management

## ⚠️ Medical Disclaimer

> **This application provides dietary timing suggestions based on general guidelines and should NOT be considered medical advice. Always consult healthcare professionals for disease management.**

## 📄 License

MIT License - See LICENSE file for details

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

---

Built with ❤️ for better health management

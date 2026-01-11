// MongoDB initialization script
// This runs when the database is first created

// Create application database user
db = db.getSiblingDB('nutritime');

db.createUser({
    user: 'nutritime_user',
    pwd: 'nutritime_password',
    roles: [
        { role: 'readWrite', db: 'nutritime' }
    ]
});

// Create indexes for better performance
db.users.createIndex({ "email": 1 }, { unique: true });
db.users.createIndex({ "created_at": -1 });
db.users.createIndex({ "diseases.disease_type": 1 });

db.diet_plans.createIndex({ "user_id": 1, "week_start": -1 });
db.diet_plans.createIndex({ "created_at": -1 });

db.meals.createIndex({ "user_id": 1, "date": -1 });
db.meals.createIndex({ "user_id": 1, "meal_type": 1, "date": -1 });

db.health_scores.createIndex({ "user_id": 1, "date": -1 });
db.health_scores.createIndex({ "user_id": 1 }, { unique: true });

db.meal_logs.createIndex({ "user_id": 1, "timestamp": -1 });
db.meal_logs.createIndex({ "user_id": 1, "meal_type": 1, "date": -1 });

db.notifications.createIndex({ "user_id": 1, "created_at": -1 });
db.notifications.createIndex({ "user_id": 1, "read": 1 });

print('Database initialized successfully!');

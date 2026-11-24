# Model training configuration
MODEL_CONFIG = {
    'max_iter': 300,
    'max_depth': 4,
    'min_samples_leaf': 100,
    'learning_rate': 0.02,
    'random_state': 42,
    'early_stopping': False
}

FEATURE_COLUMNS = [
    'distance', 
    'angle', 
    'is_pp', 
    'is_sh', 
    'time_since_last_shot_capped', 
    'is_same_team', 
    'is_rebound', 
    'is_rush',
    'is_en'
]

TRAINING_SEASON = [2022, 2023, 2024, 2025]
TEST_SEASON = [2026]

# Data download information
GAMES_BY_SEASON = {
    2019: 300,
    2020: 300,
    2021: 312,
    2022: 338,
    2023: 364,
    2024: 364,
    2025: 364,
    2026: 364,
    # 2027: 364
}

# API configuration
API_BASE_URL = "https://www.nationalleague.ch/api/games/"
BASE_GAME_ID = '1105000000'

# Database file
DB_PATH = 'db/xg_data.db'
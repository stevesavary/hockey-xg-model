# Model training configuration
from typing import Any, Final, List

MODEL_CONFIG: Final[dict[str, Any]] = {
    'max_iter': 300,
    'max_depth': 4,
    'min_samples_leaf': 100,
    'learning_rate': 0.02,
    'random_state': 42,
    'early_stopping': False
}

FEATURE_COLUMNS: Final[List[str]] = [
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

TRAINING_SEASON: Final[List[int]] = [2023, 2024, 2025, 2026]
TEST_SEASON: Final[List[int]] = [2027]

# Data download information
GAMES_BY_SEASON: Final[dict[int, int]] = {
    #2019: 300,
    #2020: 300,
    2021: 312,
    2022: 338,
    2023: 364,
    2024: 364,
    2025: 364,
    2026: 364,
    2027: 364
}

# API configuration
API_BASE_URL: Final[str] = "https://www.nationalleague.ch/api/games/"
BASE_GAME_ID: Final[str] = '1105000000'

# Database file
DB_PATH: Final[str] = 'db/xg_data.db'
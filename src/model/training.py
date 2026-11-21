import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
import joblib


TRAINING_SEASON = [2022, 2023, 2024, 2025, 2026]
TEST_SEASON = []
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

# Receives a dataframe with the model's features for each season, split the seasons
# between training and testing dataframes and trains the model
def train_model(dict_df_training_data: dict[str, pd.DataFrame]) -> None:
    training_data = []
    test_data = []

    for season, df in dict_df_training_data.items():
        if int(season) in TRAINING_SEASON:
            training_data.append(df)
        if int(season) in TEST_SEASON:
            test_data.append(df)

    df_training_data = pd.concat(training_data)

    X_train = df_training_data[FEATURE_COLUMNS]
    y_train = df_training_data['is_goal']

    if len(TEST_SEASON) > 0:
        df_test_data = pd.concat(test_data)
        X_test = df_test_data[FEATURE_COLUMNS]
        y_test = df_test_data['is_goal']

    xg_model = HistGradientBoostingClassifier(
        max_iter=300,
        max_depth=4,
        min_samples_leaf=100,
        learning_rate=0.02,
        random_state=42,
        early_stopping=False
    )
    print('Training model')
    xg_model.fit(X_train, y_train)

    if len(TEST_SEASON) > 0:
        test_probs = xg_model.predict_proba(X_test)[:, 1]
        print(f'Total goals scored in test data: {y_test.sum()}')
        print(f'Goals predicted by model: {test_probs.sum()}')

    joblib.dump(xg_model, 'model/xg_model.joblib')
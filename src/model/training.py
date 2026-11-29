import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
import joblib

from config import MODEL_CONFIG, FEATURE_COLUMNS, TRAINING_SEASON, TEST_SEASON


"""
Receives a dataframe with the model's features for each season, split the seasons
between training and testing dataframes and trains the model
"""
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

    xg_model = HistGradientBoostingClassifier(**MODEL_CONFIG)
    print('Training model')
    xg_model.fit(X_train, y_train)

    if len(TEST_SEASON) > 0:
        test_probs = xg_model.predict_proba(X_test)[:, 1]
        print(f'Total goals scored in test data: {y_test.sum()}')
        print(f'Goals predicted by model: {test_probs.sum()}')

    model_file_name = 'xg_model'
    if len(TEST_SEASON) > 0:
        model_file_name = f'{model_file_name}_{TEST_SEASON[-1]}'

    joblib.dump(xg_model, f'model/{model_file_name}.joblib')
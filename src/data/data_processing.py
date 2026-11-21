import pandas as pd
import numpy as np


POSX_GOAL = 15
POSY_GOAL = 4


def process_data(dict_df_raw_data: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    dict_df_training_data = {}

    for season, df_raw_data in dict_df_raw_data.items():
        print(f'Processing data for {season} season')

        # Remove blocked shots
        df_training_data = df_raw_data[df_raw_data['type'] != 'BLOCK']

        # Calculate shot position
        df_training_data['distance'] = np.sqrt((df_training_data['posX'] - POSX_GOAL)**2 + (df_training_data['posY'] - POSY_GOAL)**2)
        df_training_data['angle'] = np.arctan(np.abs((df_training_data['posX'] - POSX_GOAL)/(df_training_data['posY'] - POSY_GOAL)))
        df_training_data['posXToGoal'] = df_training_data['posX'] - POSX_GOAL
        df_training_data['posYToGoal'] = df_training_data['posY'] - POSY_GOAL

        # Variable for PP / SH situations
        df_training_data['is_pp'] = np.where(df_training_data['sit'] == 'PP', 1, 0)
        df_training_data['is_sh'] = np.where(df_training_data['sit'] == 'PK', 1 ,0)

        # Calculate time since last shot
        df_training_data = df_training_data.sort_values(by=['game_id', 'time']).reset_index(drop=True)
        df_training_data['prev_game_id'] = df_training_data['game_id'].shift(1)
        df_training_data['prev_team_id'] = df_training_data['team_id'].shift(1)
        df_training_data['prev_time'] = df_training_data['time'].shift(1)
        df_training_data['raw_time_elapsed'] = df_training_data['time'] - df_training_data['prev_time']

        # Set time since last shot to 999 for the first shot of a game
        df_training_data['time_since_last_shot'] = np.where(
            df_training_data['game_id'] == df_training_data['prev_game_id'], 
            df_training_data['raw_time_elapsed'], 
            999
        )

        # Cap time since last shot to 20s
        df_training_data['time_since_last_shot_capped'] = df_training_data['time_since_last_shot'].clip(upper=20)

        df_training_data['is_same_team'] = np.where(
            (df_training_data['game_id'] == df_training_data['prev_game_id']) & (df_training_data['team_id'] == df_training_data['prev_team_id']), 
            1, 
            0
        )

        # Flag for rebounds
        df_training_data['is_rebound'] = np.where((
            df_training_data['time_since_last_shot'] <= 3) & (df_training_data['is_same_team'] == 1), 
            1, 
            0
        )

        # Flag for rushes
        df_training_data['is_rush'] = np.where(
            (df_training_data['time_since_last_shot'] <= 8) & (df_training_data['is_same_team'] == 0), 
            1, 
            0
        )

        # Flag for shots resulting in a goal
        df_training_data['is_goal'] = np.where(df_training_data['type'] == 'GOAL', 1, 0)

        # Keep only model features
        df_training_data = df_training_data[[
            'distance', 
            'angle', 
            'is_pp', 
            'is_sh', 
            'time_since_last_shot_capped', 
            'is_same_team', 
            'is_rebound', 
            'is_rush',
            'is_en',
            'is_goal'
        ]]

        dict_df_training_data[season] = df_training_data

    return dict_df_training_data
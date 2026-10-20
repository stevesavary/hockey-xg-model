import pandas as pd
import numpy as np


POSX_GOAL = 0.5
POSY_GOAL = 4/24


def process_data(dict_df_raw_data: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    dict_df_training_data = {}

    for season, df_raw_data in dict_df_raw_data.items():
        print(f'Processing data for {season} season')

        # Enlever les tirs contrés
        df_training_data = df_raw_data[df_raw_data['type'] != 'BLOCK']

        # Calculer position
        df_training_data['distance'] = np.sqrt((df_training_data['posXPercentage'] - POSX_GOAL)**2 + (df_training_data['posYPercentage'] - POSY_GOAL)**2)
        df_training_data['angle'] = np.arctan(np.abs((df_training_data['posXPercentage'] - POSX_GOAL)/(df_training_data['posYPercentage'] - POSY_GOAL)))
        df_training_data['posXToGoal'] = abs(df_training_data['posXPercentage'] - POSX_GOAL)
        df_training_data['posYToGoal'] = df_training_data['posYPercentage'] - POSY_GOAL

        # Créer variables pour situations PP / SH
        df_training_data['is_pp'] = np.where(df_training_data['sit'] == 'PP', 1, 0)
        df_training_data['is_sh'] = np.where(df_training_data['sit'] == 'PK', 1 ,0)

        # Calculer temps depuis dernier tir
        df_training_data = df_training_data.sort_values(by=['game_id', 'time']).reset_index(drop=True)
        df_training_data['prev_game_id'] = df_training_data['game_id'].shift(1)
        df_training_data['prev_team_id'] = df_training_data['team_id'].shift(1)
        df_training_data['prev_time'] = df_training_data['time'].shift(1)
        df_training_data['raw_time_elapsed'] = df_training_data['time'] - df_training_data['prev_time']

        # temps depuis le dernier tir = 999 pour 1er tir d'un match
        df_training_data['time_since_last_shot'] = np.where(
            df_training_data['game_id'] == df_training_data['prev_game_id'], 
            df_training_data['raw_time_elapsed'], 
            999
        )

        # limiter à 20s la durée entre deux tirs
        df_training_data['time_since_last_shot_capped'] = df_training_data['time_since_last_shot'].clip(upper=20)

        df_training_data['is_same_team'] = np.where(
            (df_training_data['game_id'] == df_training_data['prev_game_id']) & (df_training_data['team_id'] == df_training_data['prev_team_id']), 
            1, 
            0
        )

        # Flag pour les rebonds
        df_training_data['is_rebound'] = np.where((
            df_training_data['time_since_last_shot'] <= 3) & (df_training_data['is_same_team'] == 1), 
            1, 
            0
        )

        # Flag pour les contres
        df_training_data['is_rush'] = np.where(
            (df_training_data['time_since_last_shot'] <= 8) & (df_training_data['is_same_team'] == 0), 
            1, 
            0
        )

        # Créer une variable pour les buts
        df_training_data['is_goal'] = np.where(df_training_data['type'] == 'GOAL', 1, 0)

        # Nettoyer le dataframe
        df_training_data = df_training_data.drop(columns=[
            'game_id',
            'team_id',
            'pid',
            'sec',
            'time',
            'sit',
            'type',
            'posX',
            'posY',
            'posXPercentage',
            'posYPercentage',
            'videoTime',
            'xg',
            'xgSum',
            'unix',
            'unixStart',
            'prev_game_id', 
            'prev_team_id', 
            'prev_time', 
            'raw_time_elapsed',
            'time_since_last_shot'
        ])

        dict_df_training_data[season] = df_training_data

    return dict_df_training_data
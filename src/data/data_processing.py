from __future__ import annotations
from typing import TYPE_CHECKING
import pandas as pd
import numpy as np
import math

from config import GAMES_BY_SEASON

if TYPE_CHECKING:
    from db_manager import DataFrameStore


POSX_GOAL = 15
POSY_GOAL = 4


# Receives a dataframe of raw shot data for each season with columns:
#
# game_id: unique ID of the game
# team_id: unique ID of the team who took the shot
# posX: X coordinate where the shot was taken (0 = right board, 30 = left board)
# posY: Y coordinate where the shot was taken (0 = back board, 4 = goal line, 24 = blue line)
# sit: EQ = equal strength, PP = power play, PK = shorthanded
# time: time in seconds at which the shot was taken
# type: result of the shot (possible values: BLOCK, MISS, SOG, POST, GOAL)
# 
# Returns a dataframe of the shot features used to train the model for each season with columns:
#
# distance: distance to the centre of the net
# angle: angle to the centre of the net (absolute value as there is no feature differenciating shots taken from the left or right side,
#        negative values indicate shots taken from behind the goal line)
# is_pp: 1 if the shot is taken by a team on the power play
# is_sh: 1 if the shot is taken by a team playing shorthanded
# time_since_last_shot_capped: how many seconds passed since the last shot (capped at 20s)
# is_same_team: 1 if the shot is taken by the team who took the last shot
# is_rebound: 1 if the shot is taken by the team who took the last shot and within 3 seconds of it
# is_rush: 1 if the shot is not taken by the team who took the last shot and within 8 seconds of it
# is_en: 1 if the shot is taken against an empty net
# is_goal: 1 if the shot results in a goal

def process_data(dict_df_raw_data: dict[str, pd.DataFrame], df_store: DataFrameStore, do_processing: bool=True) -> dict[str, pd.DataFrame]:
    if not do_processing:
        return load_processed_data(list(dict_df_raw_data.keys()), df_store)

    dict_df_training_data = {}

    for season, df_raw_data in dict_df_raw_data.items():
        print(f'Processing data for {season} season')

        # Remove blocked shots
        df_training_data = df_raw_data[df_raw_data['type'] != 'BLOCK']

        # Remove duplicates
        df_training_data = df_training_data.drop_duplicates(subset=['game_id', 'team_id', 'pid', 'sec', 'time', 'posX', 'posY', 'type'])

        # Calculate shot position
        df_training_data['distance'] = np.sqrt((df_training_data['posX'] - POSX_GOAL)**2 + (df_training_data['posY'] - POSY_GOAL)**2)
        df_training_data['angle'] = np.arctan(np.abs((df_training_data['posX'] - POSX_GOAL)/(df_training_data['posY'] - POSY_GOAL)))
        df_training_data['posXToGoal'] = df_training_data['posX'] - POSX_GOAL
        df_training_data['posYToGoal'] = df_training_data['posY'] - POSY_GOAL

        # Shots from behind the net should have an angle between pi/2 and pi
        df_training_data.loc[df_training_data['posYToGoal'] < 0, 'angle'] = math.pi - df_training_data['angle']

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
        df_store.save_data(df_training_data, f'training_data_{season}')

    return dict_df_training_data


# Load processed shot data from the database into dataframes and returns a dictionary of all dataframes
def load_processed_data(seasons: list[str], df_store: DataFrameStore) -> dict[str, pd.DataFrame]:
    print('Loading processed data from database')
    dict_df_training_data = {}

    for season in seasons:
        dict_df_training_data[season] = df_store.load_data(get_data_table_name(season))

    return dict_df_training_data


# Check whether all preprocessed data are present in the database
def preprocessed_data_in_db(df_store: DataFrameStore) -> bool:
    for season in GAMES_BY_SEASON:
        if not df_store.table_has_data(get_data_table_name(str(season))):
            return False
    return True


def get_data_table_name(season: str) -> str:
    return f'training_data_{season}'
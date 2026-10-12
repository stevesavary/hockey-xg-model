from db_manager import SQLConnectionManager, DataFrameStore
from data import ingest_data


DB_PATH = 'db/xg_data.db'

db_connection_manager = SQLConnectionManager(DB_PATH)
df_store = DataFrameStore(db_connection_manager)

df_dict = ingest_data(df_store, get_from_api=False)

for season, df in df_dict.items():
    print(season)
    print(df)



# # Enlever les tirs contrés
# df_training = df[df['type'] != 'BLOCK']

# # Caculer distance au but
# POSX_GOAL = 0.5
# POSY_GOAL = 4/24
# df_training['distance'] = np.sqrt((df_training['posXPercentage'] - POSX_GOAL)**2 + (df_training['posYPercentage'] - POSY_GOAL)**2)

# # Caculer angle par rapport au but
# df_training['angle'] = np.arctan(np.abs((df_training['posXPercentage'] - POSX_GOAL)/(df_training['posYPercentage'] - POSY_GOAL)))

# # Créer variables pour situations PP / SH
# df_training['is_pp'] = (df_training['sit'] == 'PP').astype(int)
# df_training['is_sh'] = (df_training['sit'] == 'PK').astype(int)

# # Calculer temps depuis dernier tir
# df_training = df_training.sort_values(by=['game_id', 'time']).reset_index(drop=True)

# df_training['prev_game_id'] = df_training['game_id'].shift(1)
# df_training['prev_team_id'] = df_training['team_id'].shift(1)
# df_training['prev_time'] = df_training['time'].shift(1)

# df_training['raw_time_elapsed'] = df_training['time'] - df_training['prev_time']

# df_training['time_since_last_shot'] = np.where(
#     df_training['game_id'] == df_training['prev_game_id'], 
#     df_training['raw_time_elapsed'], 
#     999
# ) # temps = 999 pour 1er tir d'un match
# df_training['time_since_last_shot_capped'] = df_training['time_since_last_shot'].clip(upper=20) # limiter à 20s

# df_training['is_same_team'] = np.where(
#     (df_training['game_id'] == df_training['prev_game_id']) & (df_training['team_id'] == df_training['prev_team_id']), 
#     1, 
#     0
# )

# df_training['is_rebound'] = np.where((
#     df_training['time_since_last_shot'] <= 3) & (df_training['is_same_team'] == 1), 
#     1, 
#     0
# ) # Flag pour les rebonds

# df_training['is_rush'] = np.where(
#     (df_training['time_since_last_shot'] <= 8) & (df_training['is_same_team'] == 0), 
#     1, 
#     0
# ) # Flag pour les contres

# # Créer une variable pour les buts
# df_training['is_goal'] = (df_training['type'] == 'GOAL').astype(int)

# # Nettoyer le dataframe
# df_training = df_training.drop(columns=[
#     'game_id',
#     'team_id',
#     'pid',
#     'sec',
#     'time',
#     'sit',
#     'type',
#     'posX',
#     'posY',
#     'posXPercentage',
#     'posYPercentage',
#     'videoTime',
#     'xg',
#     'xgSum',
#     'unix',
#     'unixStart',
#     'prev_game_id', 
#     'prev_team_id', 
#     'prev_time', 
#     'raw_time_elapsed',
#     'time_since_last_shot'
# ])

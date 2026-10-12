import requests
import pandas as pd
import numpy as np


url = "https://www.nationalleague.ch/api/games/"

data = []
for game_id in range(20261105000001, 20261105000365):
    response = requests.get(url + str(game_id))
    payload = response.json()
    data.append(payload)

home_shots = [
    {"game_id": game_data["overview"]["gameId"], "team_id": game_data["overview"]["homeTeamId"], **shot} 
    for game_data in data 
    for shot in game_data["shotsHome"]
    if "shotsHome" in game_data
]

away_shots = [
    {"game_id": game_data["overview"]["gameId"], "team_id": game_data["overview"]["awayTeamId"], **shot} 
    for game_data in data 
    for shot in game_data["shotsAway"]
    if "shotsAway" in game_data
]


df_home = pd.DataFrame(home_shots)
df_away = pd.DataFrame(away_shots)
df = pd.DataFrame(home_shots + away_shots)

df.sort_values(by="xg", ascending=False).iloc[0:20]

# Enlever les tirs contrés
df_training = df[df['type'] != 'BLOCK']

# Caculer distance au but
POSX_GOAL = 0.5
POSY_GOAL = 4/24
df_training['distance'] = np.sqrt((df_training['posXPercentage'] - POSX_GOAL)**2 + (df_training['posYPercentage'] - POSY_GOAL)**2)

# Caculer angle par rapport au but
df_training['angle'] = np.arctan(np.abs((df_training['posXPercentage'] - POSX_GOAL)/(df_training['posYPercentage'] - POSY_GOAL)))

# Créer variables pour situations PP / SH
df_training['is_pp'] = (df_training['sit'] == 'PP').astype(int)
df_training['is_sh'] = (df_training['sit'] == 'PK').astype(int)

# Calculer temps depuis dernier tir
df_training = df_training.sort_values(by=['game_id', 'time']).reset_index(drop=True)

df_training['prev_game_id'] = df_training['game_id'].shift(1)
df_training['prev_team_id'] = df_training['team_id'].shift(1)
df_training['prev_time'] = df_training['time'].shift(1)

df_training['raw_time_elapsed'] = df_training['time'] - df_training['prev_time']

df_training['time_since_last_shot'] = np.where(
    df_training['game_id'] == df_training['prev_game_id'], 
    df_training['raw_time_elapsed'], 
    999
) # temps = 999 pour 1er tir d'un match
df_training['time_since_last_shot_capped'] = df_training['time_since_last_shot'].clip(upper=20) # limiter à 20s

df_training['is_same_team'] = np.where(
    (df_training['game_id'] == df_training['prev_game_id']) & (df_training['team_id'] == df_training['prev_team_id']), 
    1, 
    0
)

df_training['is_rebound'] = np.where((
    df_training['time_since_last_shot'] <= 3) & (df_training['is_same_team'] == 1), 
    1, 
    0
) # Flag pour les rebonds

df_training['is_rush'] = np.where(
    (df_training['time_since_last_shot'] <= 8) & (df_training['is_same_team'] == 0), 
    1, 
    0
) # Flag pour les contres

# Créer une variable pour les buts
df_training['is_goal'] = (df_training['type'] == 'GOAL').astype(int)

# Nettoyer le dataframe
df_training = df_training.drop(columns=[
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

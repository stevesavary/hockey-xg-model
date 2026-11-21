from __future__ import annotations
from typing import TYPE_CHECKING, Any
import pandas as pd

from http_request import fetch_payload

if TYPE_CHECKING:
    from db_manager import DataFrameStore


BASE_URL = "https://www.nationalleague.ch/api/games/"
GAME_ID = '1105000000'
FIRST_SEASON = 2023
LAST_SEASON = 2026
TABLE_NAME = f'shot_'
GAMES_BY_SEASON = {
    2019: 300,
    2020: 300,
    2021: 312,
    2022: 338,
    2023: 364,
    2024: 364,
    2025: 364,
    2026: 364
}


def ingest_data(df_store: DataFrameStore, get_from_api: bool = False) -> dict[str, pd.DataFrame]:
    if get_from_api:
        all_seasons_data = fetch_data()

        data_dict = {}
        for season, season_data in all_seasons_data.items():

            # Extract shotsHome and shotsAway data structure and concatenate them
            home_shots = [
                {"game_id": game_data["overview"]["gameId"], "team_id": game_data["overview"]["homeTeamId"], **shot} 
                for game_data in season_data 
                for shot in game_data["shotsHome"]
                if "shotsHome" in game_data
            ]
            away_shots = [
                {"game_id": game_data["overview"]["gameId"], "team_id": game_data["overview"]["awayTeamId"], **shot} 
                for game_data in season_data 
                for shot in game_data["shotsAway"]
                if "shotsAway" in game_data
            ]

            df_season = pd.DataFrame(home_shots + away_shots)

            # Extract "in" and "out" from the actions data to get empty net time to create the is_en variable
            print(f'Adding EN data for {season} season')
            gk_actions = [
                {'game_id': game_data['overview']['gameId'], **action}
                for game_data in season_data
                for actions_by_third in game_data['actions']
                for action in actions_by_third['actions']
                if 'actions' in game_data and action['action'] in ['in', 'out']
            ]
            en_times = get_en_times(gk_actions)
            df_season['is_en'] = df_season.apply(lambda row: get_is_en(row, en_times), axis=1)

            print(f'Saving {season} data to database')
            df_store.save_data(df_season, get_shot_table_name(season))
            data_dict[season] = df_season

        return data_dict

    else:
        return load_data(df_store)


def fetch_data() -> dict[str, list[dict[str, Any]]]:
    print('Getting data from league API')
    data_dict = {}

    for season, num_games in GAMES_BY_SEASON.items():
        print(f'Fetching data for {season} season')
        season_data = []
        base_game_id = int(str(season) + GAME_ID)

        for game_id in range(base_game_id + 1 , base_game_id + num_games + 1):
            payload = fetch_payload(BASE_URL + str(game_id))
            season_data.append(payload)

        data_dict[str(season)] = season_data
        print(f'Fetched data for {season} season')

    return data_dict


def load_data(df_store: DataFrameStore) -> dict[str, pd.DataFrame]:
    print('Loading data from database')
    data_dict = {}

    for season in GAMES_BY_SEASON.keys():
        data_dict[str(season)] = df_store.load_data(get_shot_table_name(str(season)))

    return data_dict


def get_shot_table_name(season: str) -> str:
    return f'shot_{season}'


def get_time_sec(time_str: str) -> int:
    min, sec = int(time_str[:-2]), int(time_str[-2:])
    return min*60 + sec


def get_en_times(gk_actions: list[dict]) -> list[dict]:
    en_times = []
    for gk_action in gk_actions:    
        if gk_action['action'] == 'out':
            time_sec = get_time_sec(gk_action['time'])
            en_time = {
                'game_id': gk_action['game_id'],
                'team_id': str(gk_action['teamId']),
                'gk_out': time_sec,
                'gk_in': 3900 if time_sec > 3600 else 3600
            }
            en_times.append(en_time)
        if gk_action['action'] == 'in':
            en_times[-1]['gk_in'] = get_time_sec(gk_action['time'])

    return en_times


def get_is_en(row: pd.Series, en_times: list[dict]) -> bool:
    return any(
        en_time['gk_out'] <= row['time'] <= en_time['gk_in'] 
        for en_time in en_times 
        if row['team_id'] != en_time['team_id'] and row['game_id'] == en_time['game_id']
    )
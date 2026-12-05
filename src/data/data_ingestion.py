from __future__ import annotations
from typing import TYPE_CHECKING, Any
import pandas as pd

from http_request import fetch_payload
from config import API_BASE_URL, BASE_GAME_ID, GAMES_BY_SEASON

if TYPE_CHECKING:
    from db_manager import DataFrameStore


"""
Load the raw data from the database if get_from_api = False
Call the API and extract the data if get_from_api = True

Relevant fields contained in the JSON structure received from the API:
actions: summary of goals, penalties and goalkeeper changes. Used to deduce which shots were taken against an empty
shotsHome: all shots taken by the home team
shotsAway: all shots taken by the visiting team
"""
def ingest_data(df_store: DataFrameStore, get_from_api: bool = False) -> dict[str, dict[str, pd.DataFrame]]:
    if get_from_api:
        print('Getting data from public API')

        data_dict = {}
        for season in GAMES_BY_SEASON:
            season_data = fetch_data(season)

            # Extract shotsHome and shotsAway data structures and concatenate them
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

            # The EQ / PP / SH in the sit field is given from the point of view of the home team
            # => Modify the list of away shots to give the situation from a point of view of the team taking the shot
            df_shots_home = pd.DataFrame(home_shots)
            df_shots_away = pd.DataFrame(away_shots)
            df_shots_away['sit'] = df_shots_away['sit'].replace({'PP': 'PK', 'PK': 'PP'})
            df_shots = pd.concat([df_shots_home, df_shots_away])

            # Extract "in" and "out" actions from the actions data to get empty net time to create the is_en variable
            # Format of the actions field:
            # "actions": [
            #   {
            #       "third": "1",
            #       "actions": [
            #           "teamId": unique ID of the team that did the action
            #           "action": "goal" / "faul" / "in" / "out",
            #           "time": game time as a string (ex: "4724" = 47 minutes 24 seconds)
            #       ]
            #   },
            #   ... (same for 2nd and 3rd period) ...
            # ]
            gk_actions = [
                {'game_id': game_data['overview']['gameId'], **action}
                for game_data in season_data
                for actions_by_period in game_data['actions']
                for action in actions_by_period['actions']
                if 'actions' in game_data and action['action'] in ['in', 'out']
            ]
            df_gk_changes = pd.DataFrame(gk_actions)

            print(f'Saving {season} data to database')
            df_store.save_data(df_shots, get_shot_table_name(season))
            df_store.save_data(df_gk_changes, get_gk_change_table_name(season))
            
            data_dict[season] = {
                'shots': df_shots,
                'gk_changes': df_gk_changes
            }

        return data_dict

    else:
        return load_data(df_store)


"""
Fetch a single season worth of game data from the API and puts them in a list
"""
def fetch_data(season: int) -> list[dict[str, Any]]:
    print(f'Fetching data for {season} season')
    
    season_data = []
    base_game_id = int(str(season) + BASE_GAME_ID)
    num_games = GAMES_BY_SEASON[season]

    for game_id in range(base_game_id + 1 , base_game_id + num_games + 1):
        try:
            payload = fetch_payload(API_BASE_URL + str(game_id))
            season_data.append(payload)
        except Exception as exp:
            print(f'Exception while fetching data for game {game_id}: {exp}')

    print(f'Fetched data for {season} season')

    return season_data


"""
Load shot data from the database into dataframes and returns a dictionary of all dataframes
"""
def load_data(df_store: DataFrameStore) -> dict[str, dict[str, pd.DataFrame]]:
    print('Loading raw data from database')
    data_dict = {}

    for season in GAMES_BY_SEASON.keys():
        data_dict[str(season)] = {
            'shots': df_store.load_data(get_shot_table_name(season)),
            'gk_changes': df_store.load_data(get_gk_change_table_name(season))
        }

    return data_dict


def get_shot_table_name(season: int) -> str:
    return f'shot_{season}'


def get_gk_change_table_name(season: int) -> str:
    return f'gk_change_{season}'


def raw_data_in_db(df_store: DataFrameStore) -> bool:
    for season in GAMES_BY_SEASON:
        if not df_store.table_has_data(get_shot_table_name(season)):
            return False
        if not df_store.table_has_data(get_gk_change_table_name(season)):
            return False
    return True
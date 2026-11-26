from __future__ import annotations
from typing import TYPE_CHECKING, Any
import pandas as pd

from http_request import fetch_payload
from config import API_BASE_URL, BASE_GAME_ID, GAMES_BY_SEASON

if TYPE_CHECKING:
    from db_manager import DataFrameStore


# Load the raw data from the database if get_from_api = False
# Call the API and extract the data if get_from_api = True
# 
# Relevant fields contained in the JSON structure received from the API:
# actions: summary of goals, penalties and goalkeeper changes. Used to deduce which shots were taken against an empty
# shotsHome: all shots taken by the home team
# shotsAway: all shots taken by the visiting team
def ingest_data(df_store: DataFrameStore, get_from_api: bool = False) -> dict[str, pd.DataFrame]:
    if get_from_api:
        print('Getting data from public API')

        data_dict = {}
        for season in GAMES_BY_SEASON:
            season_data = fetch_data(season)

            print(f'Processing shot data for {season} season')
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

            df_season = pd.DataFrame(home_shots + away_shots)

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
            print(f'Processing EN data for {season} season')
            gk_actions = [
                {'game_id': game_data['overview']['gameId'], **action}
                for game_data in season_data
                for actions_by_period in game_data['actions']
                for action in actions_by_period['actions']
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


# Fetch season data from the API and puts them in a list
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


# Load shot data from the database into dataframes and returns a dictionary of all dataframes
def load_data(df_store: DataFrameStore) -> dict[str, pd.DataFrame]:
    print('Loading raw data from database')
    data_dict = {}

    for season in GAMES_BY_SEASON.keys():
        data_dict[str(season)] = df_store.load_data(get_shot_table_name(season))

    return data_dict


def get_shot_table_name(season: int) -> str:
    return f'shot_{season}'


# Turns the string encode game time from the "actions" field into a timestamp in seconds as used in the 
# "shotsHome" and "shotsAway" fields
# Ex: "4724" = 47 minutes 24 seconds = 2844 seconds
def get_time_sec(time_str: str) -> int:
    min, sec = int(time_str[:-2]), int(time_str[-2:])
    return min*60 + sec


# Receives a list of dictionaries with goalkeeper actions with format
# {
#   "teamId": unique ID of the team that pulled or put back the goalkeeper
#   "action": "in" / "out"
#   "time": game time as a string (ex: "4724" = 47 minutes 24 seconds)
# }
# Returns a list of dictonaries containing all the period in which a team pulled its goalkeeper with format
# {
#   "game_id": unique ID of the game in which the goalkeeper was pulled
#   "team_id": unique ID of the team that pulled the goalkeeper
#   "gk_out": the game time (in seconds) at which the goalkeeper was pulled
#   "gk_in": the game time (in seconds) at which the goalkeeper was put back 
#            (3600 if a team ends regulation with the goalkeeper pulled, 3900 if it ends overtime with the goalkeeper pulled)
# }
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


# Receives a row from the shot dataframe and the list of time periods in which a goalkeeper was pulled built by
# the get_en_times function
# Returns a boolean that says whether a shot was taken against an empty net
def get_is_en(row: pd.Series, en_times: list[dict]) -> bool:
    return any(
        en_time['gk_out'] <= row['time'] <= en_time['gk_in'] 
        for en_time in en_times 
        if row['team_id'] != en_time['team_id'] and row['game_id'] == en_time['game_id']
    )


def raw_data_in_db(df_store: DataFrameStore) -> bool:
    for season in GAMES_BY_SEASON:
        if not df_store.table_has_data(get_shot_table_name(season)):
            return False
    return True
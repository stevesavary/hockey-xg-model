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


def ingest_data(df_store: DataFrameStore, get_from_api: bool = False) -> None:
    if get_from_api:
        all_seasons_data = fetch_data()

        for season, season_data in all_seasons_data.items():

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
            df_store.save_data(df_season, f'shot_{season}')

    else:
        load_data()


# TODO: inclure un dict avec nombre d'équipes par saison et calculer le nombre de matchs
def fetch_data() -> dict[str, list[dict[str, Any]]]:
    data = {}

    for season in range(FIRST_SEASON, LAST_SEASON + 1):
        season_data = []
        base_game_id = int(str(season) + GAME_ID)

        for game_id in range(base_game_id + 1 , base_game_id + 365):
            payload = fetch_payload(BASE_URL + str(game_id))
            season_data.append(payload)

        data[str(season)] = season_data

    return data


def load_data():
    pass
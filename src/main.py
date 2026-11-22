from db_manager import SQLConnectionManager, DataFrameStore
from data import ingest_data, process_data
from model import train_model

from config import DB_PATH


def main():
    db_connection_manager = SQLConnectionManager(DB_PATH)
    df_store = DataFrameStore(db_connection_manager)

    # Set get_from_api to True to download game data from the api
    dict_df_raw_data = ingest_data(df_store, get_from_api=False)
    dict_df_training_data = process_data(dict_df_raw_data)

    for season, df_training_data in dict_df_training_data.items():
        df_store.save_data(df_training_data, f'training_data_{season}')

    train_model(dict_df_training_data)


if __name__ == '__main__':
    main()
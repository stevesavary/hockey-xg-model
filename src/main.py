import sys

from db_manager import SQLConnectionManager, DataFrameStore
from data import ingest_data, raw_data_in_db, process_data, preprocessed_data_in_db
from model import train_model

from config import DB_PATH


def main():
    db_connection_manager = SQLConnectionManager(DB_PATH)
    df_store = DataFrameStore(db_connection_manager)

    raw_data_available = raw_data_in_db(df_store)
    preprocessed_data_available = preprocessed_data_in_db(df_store)

    print(raw_data_available, preprocessed_data_available)

    get_from_api = '--api' in sys.argv or not raw_data_available
    process = '--preprocess' in sys.argv or not preprocessed_data_available
    train = '--train' in sys.argv

    dict_df_raw_data = ingest_data(df_store, get_from_api=get_from_api)
    dict_df_training_data = process_data(dict_df_raw_data, df_store, do_processing=process)
    
    if train:
        train_model(dict_df_training_data)


if __name__ == '__main__':
    main()
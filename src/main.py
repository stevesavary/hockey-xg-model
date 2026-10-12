from db_manager import SQLConnectionManager, DataFrameStore
from data import ingest_data, process_data


DB_PATH = 'db/xg_data.db'

db_connection_manager = SQLConnectionManager(DB_PATH)
df_store = DataFrameStore(db_connection_manager)

dict_df_raw_data = ingest_data(df_store, get_from_api=False)
dict_df_training_data = process_data(dict_df_raw_data)

for season, df_training_data in dict_df_training_data.items():
    df_store.save_data(df_training_data, f'training_data_{season}')
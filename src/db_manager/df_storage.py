from typing import Final

import pandas as pd
import sqlite3

from db_manager import SQLConnectionManager


MAX_SQLITE_PARAMS: Final[int] = 32766 # The amount of dataframe columns SQLite can save in a single chunk


"""
Class that handle saving a pandas dataframe to the database and loading
a pandas dataframe from the database
"""
class DataFrameStore:
    def __init__(self, connection_manager: SQLConnectionManager):
        self.connection_manager = connection_manager

    
    def save_data(self, df: pd.DataFrame, table_name: str) -> None:
        if df.empty:
            return
        
        num_columns = len(df.columns)
        ideal_chunksize = MAX_SQLITE_PARAMS // num_columns
        chunksize = min(ideal_chunksize, 50000)

        with self.connection_manager.get_connection() as conn:
            df.to_sql(
                name=table_name,
                con=conn,
                if_exists='replace',
                index=False,
                chunksize=chunksize,
                method='multi'
            )


    def load_data(self, table_name: str) -> pd.DataFrame:
        query = f'SELECT * FROM {table_name}'.strip()

        with self.connection_manager.get_connection() as conn:
            df = pd.read_sql_query(query, con=conn)

        return df


    def table_has_data(self, table_name: str) -> bool:
        # Query to check whether the table exists
        exists_query = "SELECT name FROM sqlite_master WHERE type='table' AND name=?;"
        
        # Query to check whether the table contains data
        data_query = f'SELECT 1 FROM [{table_name}] LIMIT 1;'

        with self.connection_manager.get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute(exists_query, (table_name,))
            if not cursor.fetchone():
                return False
                
            try:
                cursor.execute(data_query)
                return cursor.fetchone() is not None
            except sqlite3.OperationalError:
                return False
import pandas as pd

from db_manager import SQLConnectionManager


MAX_SQLITE_PARAMS = 32766 # Le nombre de colonne de dataframe que sqlite peut enregistrer en un seul chunk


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
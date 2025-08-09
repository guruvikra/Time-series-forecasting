from clickhouse_driver import Client
import pandas as pd
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ClickHouseService:
    
    #TODO this is default one we will replace later with the env variables or config file
    def __init__(self, host='localhost', port=9000, user='default', password=''):
        
        logging.info("Initializing ClickHouseService")
        self.client = Client(
            host=host,
            port=port,
            user=user,
            password=password
        )

    def query(self, sql: str) -> list[dict]:
        
        """
        Executes a query and returns a list of dicts.

        Args:
            sql (str): SQL query string.

        Returns:
            List[Dict]: List of rows as dictionaries.
        """
        try:
            df = self.client.query_dataframe(sql)
            return df.to_dict(orient="records")
        except Exception as e:
            raise RuntimeError(f"ClickHouse query failed: {e}")

    def query_dataframe(self, sql: str) -> pd.DataFrame:
        
        """
        Executes a query and returns a pandas DataFrame.

        Args:
            sql (str): SQL query string.

        Returns:
            pd.DataFrame: Resulting DataFrame.
        """
        try:
            return self.client.query_dataframe(sql)
        except Exception as e:
            raise RuntimeError(f"ClickHouse query failed: {e}")

    def execute(self, sql: str):
        
        """
        Executes a non-query SQL command (INSERT, etc.)

        Args:
            sql (str): SQL command.
        """
        try:
            #TODO Here if we want we can return True to indicate the insert
            self.client.execute(sql)
            logger.info("ClickHouse execution succeeded.")
        except Exception as e:
            logger.error(f"ClickHouse execution failed: {e}")
            raise
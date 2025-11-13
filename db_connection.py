"""Database connection and query execution module."""
import pyodbc
import pandas as pd
from typing import List, Dict, Optional, Any
from config import Config

class DatabaseConnection:
    """Handles MSSQL database connections and queries."""
    
    def __init__(self):
        self.connection_string = Config.get_connection_string()
        self.conn = None
    
    def connect(self) -> bool:
        """Establish connection to MSSQL database."""
        try:
            self.conn = pyodbc.connect(self.connection_string)
            return True
        except Exception as e:
            print(f"Database connection error: {e}")
            return False
    
    def disconnect(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()
            self.conn = None
    
    def execute_query(self, query: str) -> Optional[pd.DataFrame]:
        """Execute SQL query and return results as DataFrame."""
        if not self.conn:
            if not self.connect():
                return None
        
        try:
            df = pd.read_sql(query, self.conn)
            return df
        except Exception as e:
            print(f"Query execution error: {e}")
            return None
    
    def get_table_schema(self, table_name: str) -> List[Dict[str, Any]]:
        """Get column information for a specific table."""
        query = f"""
        SELECT 
            COLUMN_NAME,
            DATA_TYPE,
            IS_NULLABLE,
            CHARACTER_MAXIMUM_LENGTH
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_NAME = '{table_name}'
        ORDER BY ORDINAL_POSITION
        """
        
        result = self.execute_query(query)
        if result is not None:
            return result.to_dict('records')
        return []
    
    def get_foreign_keys(self, table_name: str) -> List[Dict[str, Any]]:
        """Get foreign key relationships for a table."""
        query = f"""
        SELECT 
            fk.name AS FK_NAME,
            OBJECT_NAME(fk.parent_object_id) AS TABLE_NAME,
            COL_NAME(fc.parent_object_id, fc.parent_column_id) AS COLUMN_NAME,
            OBJECT_NAME(fk.referenced_object_id) AS REFERENCED_TABLE,
            COL_NAME(fc.referenced_object_id, fc.referenced_column_id) AS REFERENCED_COLUMN
        FROM sys.foreign_keys AS fk
        INNER JOIN sys.foreign_key_columns AS fc
            ON fk.object_id = fc.constraint_object_id
        WHERE OBJECT_NAME(fk.parent_object_id) = '{table_name}'
        """
        
        result = self.execute_query(query)
        if result is not None:
            return result.to_dict('records')
        return []
    
    def get_all_tables(self) -> List[str]:
        """Get list of all tables in the database."""
        query = """
        SELECT TABLE_NAME 
        FROM INFORMATION_SCHEMA.TABLES
        WHERE TABLE_TYPE = 'BASE TABLE'
        ORDER BY TABLE_NAME
        """
        
        result = self.execute_query(query)
        if result is not None:
            return result['TABLE_NAME'].tolist()
        return []
    
    def get_referenced_foreign_keys(self, table_name: str) -> List[Dict[str, Any]]:
        """Get tables that reference this table via foreign keys."""
        query = f"""
        SELECT 
            fk.name AS FK_NAME,
            OBJECT_NAME(fk.parent_object_id) AS PARENT_TABLE,
            COL_NAME(fc.parent_object_id, fc.parent_column_id) AS PARENT_COLUMN,
            OBJECT_NAME(fk.referenced_object_id) AS REFERENCED_TABLE,
            COL_NAME(fc.referenced_object_id, fc.referenced_column_id) AS REFERENCED_COLUMN
        FROM sys.foreign_keys AS fk
        INNER JOIN sys.foreign_key_columns AS fc
            ON fk.object_id = fc.constraint_object_id
        WHERE OBJECT_NAME(fk.referenced_object_id) = '{table_name}'
        """
        
        result = self.execute_query(query)
        if result is not None:
            return result.to_dict('records')
        return []


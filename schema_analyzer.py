"""Schema analysis module to understand database structure and relationships."""
from typing import Dict, List, Any
from db_connection import DatabaseConnection

class SchemaAnalyzer:
    """Analyzes database schema including foreign key relationships."""
    
    def __init__(self, db: DatabaseConnection):
        self.db = db
        self.schema_cache: Dict[str, Any] = {}
    
    def analyze_schema(self) -> Dict[str, Any]:
        """Analyze complete database schema including tables, columns, and foreign keys."""
        if self.schema_cache:
            return self.schema_cache
        
        schema = {
            "tables": {},
            "foreign_keys": {}
        }
        
        # Get all tables
        tables = self.db.get_all_tables()
        
        for table in tables:
            # Get table columns
            columns = self.db.get_table_schema(table)
            schema["tables"][table] = {
                "columns": columns,
                "column_names": [col["COLUMN_NAME"] for col in columns]
            }
            
            # Get foreign keys (outgoing - this table references others)
            fks_out = self.db.get_foreign_keys(table)
            schema["foreign_keys"][table] = {
                "references": fks_out,
                "referenced_by": []
            }
            
            # Get foreign keys (incoming - other tables reference this)
            fks_in = self.db.get_referenced_foreign_keys(table)
            schema["foreign_keys"][table]["referenced_by"] = fks_in
        
        self.schema_cache = schema
        return schema
    
    def get_schema_description(self) -> str:
        """Generate a comprehensive schema description for LLM context."""
        schema = self.analyze_schema()
        
        description = "Database Schema Information:\n\n"
        
        for table_name, table_info in schema["tables"].items():
            description += f"Table: {table_name}\n"
            description += "Columns:\n"
            for col in table_info["columns"]:
                col_type = col["DATA_TYPE"]
                if col["CHARACTER_MAXIMUM_LENGTH"]:
                    col_type += f"({col['CHARACTER_MAXIMUM_LENGTH']})"
                nullable = "NULL" if col["IS_NULLABLE"] == "YES" else "NOT NULL"
                description += f"  - {col['COLUMN_NAME']}: {col_type} {nullable}\n"
            
            # Foreign keys this table references
            fks_out = schema["foreign_keys"][table_name]["references"]
            if fks_out:
                description += "Foreign Keys (this table references):\n"
                for fk in fks_out:
                    description += f"  - {fk['COLUMN_NAME']} -> {fk['REFERENCED_TABLE']}.{fk['REFERENCED_COLUMN']}\n"
            
            # Foreign keys that reference this table
            fks_in = schema["foreign_keys"][table_name]["referenced_by"]
            if fks_in:
                description += "Referenced By (other tables reference this):\n"
                for fk in fks_in:
                    description += f"  - {fk['PARENT_TABLE']}.{fk['PARENT_COLUMN']} -> {table_name}.{fk['REFERENCED_COLUMN']}\n"
            
            description += "\n"
        
        return description
    
    def get_table_info(self, table_name: str) -> Dict[str, Any]:
        """Get detailed information about a specific table."""
        schema = self.analyze_schema()
        return schema.get("tables", {}).get(table_name, {})


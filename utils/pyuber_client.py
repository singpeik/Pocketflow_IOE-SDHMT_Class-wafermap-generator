import os
import pandas as pd

try:
    import PyUber
except ImportError:
    PyUber = None
    print("Warning: PyUber not found. Running in mock mode.")

def execute_query(query: str, datasource: str) -> list:
    """
    Executes a SQL query against the specified PyUber datasource.
    Returns a list of dictionaries (records).
    """
    if PyUber is None:
        # Mock behavior for development/testing without PyUber installed
        print(f"[MOCK] Connecting to {datasource}")
        print(f"[MOCK] Executing: {query}")
        return [
            {"id": 1, "name": "Mock Data 1", "value": 100},
            {"id": 2, "name": "Mock Data 2", "value": 200}
        ]

    try:
        print(f"Connecting to {datasource}...")
        conn = PyUber.connect(datasource=datasource)
        cursor = conn.cursor()
        
        print(f"Executing query...")
        cursor.execute(query)
        
        # Fetch all results
        # Assuming cursor.description is available for column names
        columns = [col[0] for col in cursor.description]
        rows = cursor.fetchall()
        
        results = []
        for row in rows:
            results.append(dict(zip(columns, row)))
            
        conn.close()
        return results
        
    except Exception as e:
        print(f"Error executing query: {e}")
        raise e

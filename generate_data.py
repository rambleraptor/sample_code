import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import os

def generate_sample_data():
    data = {
        'id': range(1, 11),
        'name': [f'Item {i}' for i in range(1, 11)],
        'value': [i * 10 for i in range(1, 11)]
    }
    df = pd.DataFrame(data)
    
    # Ensure the data directory exists
    os.makedirs('data', exist_ok=True)
    
    # Save to parquet
    table = pa.Table.from_pandas(df)
    pq.write_table(table, 'data/sample.parquet')
    print("Sample data generated at data/sample.parquet")

if __name__ == "__main__":
    generate_sample_data()

# validate_and_load.py
import pandas as pd
from sqlalchemy import create_engine

from config import OUTPUT_DIR

# Replace with your PostgreSQL credentials
DATABASE_URL = "postgresql+psycopg2://postgres:your_password@localhost:5432/infrastructure_db"


def load_csv_to_postgresql(filename, table_name, engine):
    df = pd.read_csv(f"{OUTPUT_DIR}/{filename}")

    # Basic validation
    if df.empty:
        raise ValueError(f"{filename} contains no records.")

    df = df.drop_duplicates()

    df.to_sql(
        table_name,
        engine,
        if_exists="replace",
        index=False,
        chunksize=1000
    )

    print(f"Loaded {len(df)} records into table: {table_name}")


if __name__ == "__main__":
    engine = create_engine(DATABASE_URL)

    load_csv_to_postgresql("services.csv", "services", engine)
    load_csv_to_postgresql("assets.csv", "assets", engine)
    load_csv_to_postgresql("incidents.csv", "incidents", engine)
    load_csv_to_postgresql("service_tickets.csv", "service_tickets", engine)
    load_csv_to_postgresql("monitoring_logs.csv", "monitoring_logs", engine)
    load_csv_to_postgresql("availability.csv", "availability", engine)

    print("Synthetic data successfully loaded into PostgreSQL.")
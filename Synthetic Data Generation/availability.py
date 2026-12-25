# generate_availability.py
import random
import pandas as pd

from config import (
    RANDOM_SEED,
    START_DATE,
    END_DATE,
    NUM_ASSETS,
    NUM_AVAILABILITY_RECORDS,
    OUTPUT_DIR,
)

random.seed(RANDOM_SEED)


def random_datetime(start, end):
    delta = end - start
    random_seconds = random.randint(0, int(delta.total_seconds()))
    return start + pd.Timedelta(seconds=random_seconds)


def generate_availability():
    records = []

    for i in range(1, NUM_AVAILABILITY_RECORDS + 1):
        asset_id = f"AST-{random.randint(1, NUM_ASSETS):04d}"

        start_time = random_datetime(START_DATE, END_DATE)
        duration_minutes = random.choices(
            [5, 15, 30, 60, 120, 240],
            weights=[0.35, 0.25, 0.20, 0.10, 0.07, 0.03]
        )[0]

        end_time = start_time + pd.Timedelta(minutes=duration_minutes)

        status = random.choices(
            ["available", "degraded", "unavailable"],
            weights=[0.85, 0.10, 0.05]
        )[0]

        records.append({
            "availability_id": f"AVL-{i:06d}",
            "asset_id": asset_id,
            "start_time": start_time,
            "end_time": end_time,
            "duration_minutes": duration_minutes,
            "availability_status": status,
            "uptime_percentage": round(random.uniform(95, 100), 2)
            if status == "available"
            else round(random.uniform(70, 95), 2)
        })

    df = pd.DataFrame(records)
    df = df.sort_values("start_time").reset_index(drop=True)

    return df


if __name__ == "__main__":
    availability_df = generate_availability()
    availability_df.to_csv(f"{OUTPUT_DIR}/availability.csv", index=False)

    print(f"Generated {len(availability_df)} availability records.")
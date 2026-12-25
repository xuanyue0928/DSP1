# generate_logs.py
import random
import pandas as pd

from config import (
    RANDOM_SEED,
    START_DATE,
    END_DATE,
    NUM_ASSETS,
    NUM_LOGS,
    ABNORMAL_LOG_RATE,
    OUTPUT_DIR,
)

random.seed(RANDOM_SEED)

NORMAL_MESSAGES = [
    "Service health check completed successfully.",
    "CPU utilisation within acceptable threshold.",
    "Memory utilisation within acceptable threshold.",
    "Disk space utilisation within acceptable threshold.",
    "Network latency within acceptable threshold.",
    "Scheduled backup completed successfully.",
    "Application responded normally to health probe.",
    "Authentication service operating normally.",
    "Database connection pool healthy.",
    "Monitoring agent reported normal status."
]

ABNORMAL_MESSAGES = [
    "CPU utilisation exceeded critical threshold.",
    "Memory utilisation exceeded warning threshold.",
    "Disk space utilisation approaching capacity limit.",
    "Network latency increased beyond expected level.",
    "Application failed to respond to health probe.",
    "Authentication service returned repeated errors.",
    "Database connection pool exhausted.",
    "Multiple failed login attempts detected.",
    "Storage I/O latency increased significantly.",
    "Service restart initiated due to repeated failures."
]


def random_datetime(start, end):
    delta = end - start
    random_seconds = random.randint(0, int(delta.total_seconds()))
    return start + pd.Timedelta(seconds=random_seconds)


def generate_logs():
    logs = []

    for i in range(1, NUM_LOGS + 1):
        log_id = f"LOG-{i:06d}"
        asset_id = f"AST-{random.randint(1, NUM_ASSETS):04d}"

        is_abnormal = random.random() < ABNORMAL_LOG_RATE

        log_level = (
            random.choices(
                ["ERROR", "CRITICAL", "WARNING"],
                weights=[0.45, 0.25, 0.30]
            )[0]
            if is_abnormal
            else random.choices(
                ["INFO", "DEBUG", "WARNING"],
                weights=[0.70, 0.20, 0.10]
            )[0]
        )

        message = (
            random.choice(ABNORMAL_MESSAGES)
            if is_abnormal
            else random.choice(NORMAL_MESSAGES)
        )

        logs.append({
            "log_id": log_id,
            "asset_id": asset_id,
            "log_timestamp": random_datetime(START_DATE, END_DATE),
            "log_level": log_level,
            "log_source": random.choice([
                "system_monitor", "application_monitor",
                "network_monitor", "database_monitor"
            ]),
            "log_message": message,
            "is_abnormal": int(is_abnormal)
        })

    df = pd.DataFrame(logs)
    df = df.sort_values("log_timestamp").reset_index(drop=True)

    return df


if __name__ == "__main__":
    logs_df = generate_logs()
    logs_df.to_csv(f"{OUTPUT_DIR}/monitoring_logs.csv", index=False)

    print(f"Generated {len(logs_df)} monitoring log records.")
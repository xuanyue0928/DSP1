# config.py
import os
from datetime import datetime, timedelta

# Reproducibility
RANDOM_SEED = 42

# Synthetic data period
START_DATE = datetime(2024, 1, 1)
END_DATE = datetime(2024, 12, 31)

# Dataset size
NUM_ASSETS = 80
NUM_SERVICES = 20
NUM_INCIDENTS = 600
NUM_SERVICE_TICKETS = 1200
NUM_LOGS = 30000
NUM_AVAILABILITY_RECORDS = 20000

# Failure and abnormal scenario proportions
FAILURE_RATE = 0.08
ABNORMAL_LOG_RATE = 0.05

# Output folder
OUTPUT_DIR = "synthetic_data"

os.makedirs(OUTPUT_DIR, exist_ok=True)
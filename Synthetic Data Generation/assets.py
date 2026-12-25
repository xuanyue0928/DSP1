# generate_assets.py
import random
import pandas as pd

from config import (
    RANDOM_SEED,
    NUM_ASSETS,
    NUM_SERVICES,
    OUTPUT_DIR,
)

random.seed(RANDOM_SEED)

ASSET_TYPES = [
    "server", "virtual_machine", "network_device",
    "storage_system", "database_server"
]

CRITICALITY_LEVELS = ["critical", "high", "medium", "low"]

ENVIRONMENTS = ["production", "staging", "development"]

SERVICE_NAMES = [
    "Employee Portal", "Payroll System", "HR Information System",
    "Talent Development Portal", "Document Management System",
    "Email Service", "VPN Service", "Identity Access Management",
    "Business Intelligence Platform", "Cloud Storage Service",
    "Network Monitoring Service", "Backup Service",
    "Customer Relationship Management", "Learning Management System",
    "Recruitment Portal", "Performance Management System",
    "Knowledge Management System", "Finance System",
    "Procurement System", "Collaboration Platform"
]

def generate_assets():
    assets = []

    for i in range(1, NUM_ASSETS + 1):
        asset_id = f"AST-{i:04d}"
        asset_type = random.choice(ASSET_TYPES)
        service_id = f"SVC-{random.randint(1, NUM_SERVICES):03d}"

        assets.append({
            "asset_id": asset_id,
            "asset_name": f"{asset_type.replace('_', ' ').title()} {i}",
            "asset_type": asset_type,
            "service_id": service_id,
            "asset_environment": random.choice(ENVIRONMENTS),
            "asset_criticality": random.choices(
                CRITICALITY_LEVELS,
                weights=[0.15, 0.30, 0.35, 0.20]
            )[0],
            "asset_location": random.choice([
                "Kuala Lumpur", "Cyberjaya", "Putrajaya", "Cloud"
            ]),
            "asset_status": random.choices(
                ["active", "inactive"],
                weights=[0.95, 0.05]
            )[0],
            "asset_commissioned_date": f"20{random.randint(18, 23)}-"
                                 f"{random.randint(1, 12):02d}-"
                                 f"{random.randint(1, 28):02d}"
        })

    return pd.DataFrame(assets)


def generate_services():
    services = []

    for i in range(1, NUM_SERVICES + 1):
        service_id = f"SVC-{i:03d}"

        services.append({
            "service_id": service_id,
            "service_name": SERVICE_NAMES[i - 1],
            "service_owner": random.choice([
                "IT Operations", "Application Team", "Infrastructure Team",
                "Security Team", "Data Team"
            ]),
            "service_criticality": random.choices(
                CRITICALITY_LEVELS,
                weights=[0.20, 0.35, 0.30, 0.15]
            )[0],
            "business_unit": random.choice([
                "Corporate Services", "Human Capital", "Finance",
                "Digital Services", "Talent Development"
            ])
        })

    return pd.DataFrame(services)


if __name__ == "__main__":
    assets_df = generate_assets()
    services_df = generate_services()

    assets_df.to_csv(f"{OUTPUT_DIR}/assets.csv", index=False)
    services_df.to_csv(f"{OUTPUT_DIR}/services.csv", index=False)

    print(f"Generated {len(assets_df)} assets and {len(services_df)} services.")
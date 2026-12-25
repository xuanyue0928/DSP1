# generate_incidents.py
import random
import pandas as pd

from config import (
    RANDOM_SEED,
    START_DATE,
    END_DATE,
    NUM_ASSETS,
    NUM_SERVICES,
    NUM_INCIDENTS,
    NUM_SERVICE_TICKETS,
    FAILURE_RATE,
    OUTPUT_DIR,
)

random.seed(RANDOM_SEED)

CAUSES = [
    "hardware failure", "network connectivity issue",
    "application error", "database performance degradation",
    "storage capacity issue", "authentication failure",
    "configuration error", "scheduled maintenance issue",
    "monitoring alert", "security policy violation"
]

RESOLUTION_ACTIONS = [
    "Restarted affected service", "Replaced faulty component",
    "Applied configuration correction", "Cleared network issue",
    "Restored database performance", "Increased storage capacity",
    "Reset user credentials", "Rolled back recent change",
    "Updated monitoring configuration", "Escalated to vendor support"
]

SEVERITY_LEVELS = ["critical", "high", "medium", "low"]

def random_datetime(start, end):
    delta = end - start
    random_seconds = random.randint(0, int(delta.total_seconds()))
    return start + pd.Timedelta(seconds=random_seconds)


def generate_incidents():
    incidents = []

    for i in range(1, NUM_INCIDENTS + 1):
        incident_id = f"INC-{i:05d}"
        asset_id = f"AST-{random.randint(1, NUM_ASSETS):04d}"
        service_id = f"SVC-{random.randint(1, NUM_SERVICES):03d}"

        created_at = random_datetime(START_DATE, END_DATE)
        resolution_hours = random.choices(
            [1, 4, 8, 24, 48, 72],
            weights=[0.25, 0.30, 0.20, 0.15, 0.07, 0.03]
        )[0]

        resolved_at = created_at + pd.Timedelta(hours=resolution_hours)

        is_failure = random.random() < FAILURE_RATE
        severity = (
            random.choices(
                ["critical", "high", "medium", "low"],
                weights=[0.45, 0.30, 0.15, 0.10]
            )[0]
            if is_failure
            else random.choices(
                ["critical", "high", "medium", "low"],
                weights=[0.05, 0.20, 0.45, 0.30]
            )[0]
        )

        cause = random.choice(CAUSES)
        resolution = random.choice(RESOLUTION_ACTIONS)

        incidents.append({
            "incident_id": incident_id,
            "asset_id": asset_id,
            "service_id": service_id,
            "incident_title": f"{cause.title()} affecting {service_id}",
            "incident_description": (
                f"An incident was reported involving {cause}. "
                f"The issue affected service {service_id} and required "
                f"investigation by the infrastructure team."
            ),
            "severity": severity,
            "root_cause": cause,
            "resolution_note": (
                f"{resolution}. The incident was monitored until normal "
                f"service operation was confirmed."
            ),
            "incident_created_at": created_at,
            "incident_resolved_at": resolved_at,
            "incident_resolution_time_hours": resolution_hours,
            "incident_status": "resolved",
            "is_failure_event": int(is_failure)
        })

    return pd.DataFrame(incidents)


def generate_service_tickets(incidents_df):
    tickets = []

    for i in range(1, NUM_SERVICE_TICKETS + 1):
        ticket_id = f"TKT-{i:05d}"

        if random.random() < 0.70 and not incidents_df.empty:
            incident = incidents_df.sample(1).iloc[0]
            incident_id = incident["incident_id"]
            asset_id = incident["asset_id"]
            service_id = incident["service_id"]
            description = incident["incident_description"]
        else:
            incident_id = None
            asset_id = f"AST-{random.randint(1, NUM_ASSETS):04d}"
            service_id = f"SVC-{random.randint(1, NUM_SERVICES):03d}"
            description = random.choice([
                "User reported slow response when accessing the system.",
                "User unable to access a specific application module.",
                "User requested assistance with account access.",
                "User reported intermittent connection issues.",
                "User reported an application error during data submission."
            ])

        created_at = random_datetime(START_DATE, END_DATE)

        tickets.append({
            "ticket_id": ticket_id,
            "incident_id": incident_id,
            "asset_id": asset_id,
            "service_id": service_id,
            "ticket_description": description,
            "ticket_category": random.choice([
                "access issue", "performance issue", "connectivity issue",
                "application error", "general enquiry"
            ]),
            "priority": random.choice(["P1", "P2", "P3", "P4"]),
            "ticket_created_at": created_at,
            "ticket_status": random.choices(
                ["resolved", "closed", "in progress"],
                weights=[0.70, 0.20, 0.10]
            )[0]
        })

    return pd.DataFrame(tickets)


if __name__ == "__main__":
    incidents_df = generate_incidents()
    tickets_df = generate_service_tickets(incidents_df)

    incidents_df.to_csv(f"{OUTPUT_DIR}/incidents.csv", index=False)
    tickets_df.to_csv(f"{OUTPUT_DIR}/service_tickets.csv", index=False)

    print(f"Generated {len(incidents_df)} incidents and "
          f"{len(tickets_df)} service-desk tickets.")
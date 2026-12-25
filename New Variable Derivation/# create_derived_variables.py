# create_derived_variables.py

import os
import pandas as pd
import numpy as np


CLEANED_DATA_DIR = "cleaned_data"
DERIVED_DATA_DIR = "derived_data"

PREDICTION_HORIZON_DAYS = 7

os.makedirs(DERIVED_DATA_DIR, exist_ok=True)


def calculate_incident_variables(incidents_df):
    """
    Create incident-related derived variables for each asset.
    """
    incidents_df = incidents_df.copy()

    incidents_df["incident_created_at"] = pd.to_datetime(
        incidents_df["incident_created_at"],
        errors="coerce"
    )

    incidents_df["incident_resolved_at"] = pd.to_datetime(
        incidents_df["incident_resolved_at"],
        errors="coerce"
    )

    incidents_df["incident_resolution_time_hours"] = pd.to_numeric(
        incidents_df["incident_resolution_time_hours"],
        errors="coerce"
    )

    # Incident frequency
    incident_frequency = (
        incidents_df
        .groupby("asset_id")
        .size()
        .reset_index(name="incident_frequency")
    )

    # Incident severity score
    severity_mapping = {
        "low": 1,
        "medium": 2,
        "high": 3,
        "critical": 4
    }

    incidents_df["severity_score"] = (
        incidents_df["severity"]
        .str.lower()
        .map(severity_mapping)
        .fillna(1)
    )

    incident_severity = (
        incidents_df
        .groupby("asset_id")["severity_score"]
        .mean()
        .reset_index(name="incident_severity_score")
    )

    # Average resolution time
    resolution_time = (
        incidents_df
        .groupby("asset_id")["incident_resolution_time_hours"]
        .mean()
        .reset_index(name="average_resolution_time_hours")
    )

    # Failure-risk label based on prediction horizon
    latest_date = incidents_df["incident_created_at"].max()

    prediction_start_date = latest_date - pd.Timedelta(
        days=PREDICTION_HORIZON_DAYS
    )

    future_failures = incidents_df[
        incidents_df["incident_created_at"] >= prediction_start_date
    ]

    failure_assets = set(future_failures["asset_id"])

    incident_variables = incident_frequency.merge(
        incident_severity,
        on="asset_id",
        how="outer"
    ).merge(
        resolution_time,
        on="asset_id",
        how="outer"
    )

    incident_variables["failure_risk_label"] = (
        incident_variables["asset_id"]
        .isin(failure_assets)
        .astype(int)
    )

    return incident_variables


def calculate_monitoring_variables(monitoring_logs_df):
    """
    Create monitoring-log-related derived variables for each asset.
    """
    monitoring_logs_df = monitoring_logs_df.copy()

    monitoring_logs_df["log_timestamp"] = pd.to_datetime(
        monitoring_logs_df["log_timestamp"],
        errors="coerce"
    )

    monitoring_logs_df["is_abnormal"] = pd.to_numeric(
        monitoring_logs_df["is_abnormal"],
        errors="coerce"
    ).fillna(0).astype(int)

    # Abnormal log frequency
    abnormal_log_frequency = (
        monitoring_logs_df[
            monitoring_logs_df["is_abnormal"] == 1
        ]
        .groupby("asset_id")
        .size()
        .reset_index(name="abnormal_log_frequency")
    )

    # Error log frequency
    error_log_frequency = (
        monitoring_logs_df[
            monitoring_logs_df["log_level"].str.lower() == "error"
        ]
        .groupby("asset_id")
        .size()
        .reset_index(name="error_log_frequency")
    )

    # Critical log frequency
    critical_log_frequency = (
        monitoring_logs_df[
            monitoring_logs_df["log_level"].str.lower() == "critical"
        ]
        .groupby("asset_id")
        .size()
        .reset_index(name="critical_log_frequency")
    )

    # Error or critical log frequency
    error_critical_log_frequency = (
        monitoring_logs_df[
            monitoring_logs_df["log_level"]
            .str.lower()
            .isin(["error", "critical"])
        ]
        .groupby("asset_id")
        .size()
        .reset_index(name="error_critical_log_frequency")
    )

    monitoring_variables = abnormal_log_frequency.merge(
        error_log_frequency,
        on="asset_id",
        how="outer"
    ).merge(
        critical_log_frequency,
        on="asset_id",
        how="outer"
    ).merge(
        error_critical_log_frequency,
        on="asset_id",
        how="outer"
    )

    return monitoring_variables


def calculate_availability_variables(availability_df):
    """
    Create availability-related derived variables for each asset.
    """
    availability_df = availability_df.copy()

    availability_df["uptime_percentage"] = pd.to_numeric(
        availability_df["uptime_percentage"],
        errors="coerce"
    )

    availability_df["duration_minutes"] = pd.to_numeric(
        availability_df["duration_minutes"],
        errors="coerce"
    )

    # Average uptime percentage
    uptime_percentage = (
        availability_df
        .groupby("asset_id")["uptime_percentage"]
        .mean()
        .reset_index(name="average_uptime_percentage")
    )

    # Proportion of degraded or unavailable records
    availability_df["is_degraded_or_unavailable"] = (
        availability_df["availability_status"]
        .str.lower()
        .isin(["degraded", "unavailable"])
        .astype(int)
    )

    availability_status = (
        availability_df
        .groupby("asset_id")["is_degraded_or_unavailable"]
        .mean()
        .reset_index(name="degraded_unavailable_proportion")
    )

    availability_variables = uptime_percentage.merge(
        availability_status,
        on="asset_id",
        how="outer"
    )

    return availability_variables


def merge_derived_variables(
    assets_df,
    incident_variables,
    monitoring_variables,
    availability_variables
):
    """
    Merge all derived variables into one asset-level dataset.
    """
    derived_df = assets_df[
        [
            "asset_id",
            "asset_name",
            "asset_type",
            "asset_environment",
            "asset_criticality",
            "asset_status",
            "service_id"
        ]
    ].copy()

    derived_df = derived_df.merge(
        incident_variables,
        on="asset_id",
        how="left"
    )

    derived_df = derived_df.merge(
        monitoring_variables,
        on="asset_id",
        how="left"
    )

    derived_df = derived_df.merge(
        availability_variables,
        on="asset_id",
        how="left"
    )

    # Fill missing derived values with zero
    numeric_columns = [
        "incident_frequency",
        "incident_severity_score",
        "average_resolution_time_hours",
        "abnormal_log_frequency",
        "error_log_frequency",
        "critical_log_frequency",
        "error_critical_log_frequency",
        "average_uptime_percentage",
        "degraded_unavailable_proportion"
    ]

    for column in numeric_columns:
        if column in derived_df.columns:
            derived_df[column] = derived_df[column].fillna(0)

    # Fill missing failure-risk label with zero
    if "failure_risk_label" in derived_df.columns:
        derived_df["failure_risk_label"] = (
            derived_df["failure_risk_label"]
            .fillna(0)
            .astype(int)
        )

    return derived_df


def prepare_failure_risk_features(derived_df):
    """
    Prepare input variables for Logistic Regression and XGBoost.
    """
    derived_df = derived_df.copy()

    # Asset criticality score
    criticality_mapping = {
        "low": 1,
        "medium": 2,
        "high": 3,
        "critical": 4
    }

    derived_df["asset_criticality_score"] = (
        derived_df["asset_criticality"]
        .str.lower()
        .map(criticality_mapping)
        .fillna(1)
    )

    # Availability risk score
    derived_df["availability_risk_score"] = (
        derived_df["degraded_unavailable_proportion"]
    )

    # Uptime risk score
    derived_df["uptime_risk_score"] = (
        1 - (derived_df["average_uptime_percentage"] / 100)
    )

    # Total monitoring risk frequency
    derived_df["total_monitoring_risk_frequency"] = (
        derived_df["abnormal_log_frequency"]
        + derived_df["error_critical_log_frequency"]
    )

    return derived_df


def prepare_anomaly_detection_features(derived_df):
    """
    Prepare input variables for Isolation Forest.
    """
    derived_df = derived_df.copy()

    anomaly_features = [
        "incident_frequency",
        "incident_severity_score",
        "average_resolution_time_hours",
        "abnormal_log_frequency",
        "error_log_frequency",
        "critical_log_frequency",
        "error_critical_log_frequency",
        "degraded_unavailable_proportion",
        "average_uptime_percentage"
    ]

    for column in anomaly_features:
        if column not in derived_df.columns:
            derived_df[column] = 0

    derived_df["anomaly_input_features"] = (
        derived_df[anomaly_features].astype(str).agg(
            "|".join,
            axis=1
        )
    )

    return derived_df


def main():
    """
    Create and save the derived variables dataset.
    """
    # Load cleaned datasets
    assets_df = pd.read_csv(
        f"{CLEANED_DATA_DIR}/assets.csv"
    )

    incidents_df = pd.read_csv(
        f"{CLEANED_DATA_DIR}/incidents.csv"
    )

    monitoring_logs_df = pd.read_csv(
        f"{CLEANED_DATA_DIR}/monitoring_logs.csv"
    )

    availability_df = pd.read_csv(
        f"{CLEANED_DATA_DIR}/availability.csv"
    )

    # Calculate derived variables
    incident_variables = calculate_incident_variables(
        incidents_df
    )

    monitoring_variables = calculate_monitoring_variables(
        monitoring_logs_df
    )

    availability_variables = calculate_availability_variables(
        availability_df
    )

    # Merge derived variables
    derived_df = merge_derived_variables(
        assets_df,
        incident_variables,
        monitoring_variables,
        availability_variables
    )

    # Prepare model input variables
    derived_df = prepare_failure_risk_features(
        derived_df
    )

    derived_df = prepare_anomaly_detection_features(
        derived_df
    )

    # Save derived variables dataset
    output_path = f"{DERIVED_DATA_DIR}/derived_variables.csv"

    derived_df.to_csv(
        output_path,
        index=False
    )

    print(f"Derived variables dataset saved to: {output_path}")
    print(f"Total assets: {len(derived_df)}")
    print(f"Total derived variables: {len(derived_df.columns)}")


if __name__ == "__main__":
    main()
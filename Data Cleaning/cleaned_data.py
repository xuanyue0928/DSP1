# clean_data.py

import os
import pandas as pd
import numpy as np


RAW_DATA_DIR = "synthetic_data"
CLEANED_DATA_DIR = "cleaned_data"

os.makedirs(CLEANED_DATA_DIR, exist_ok=True)


def standardise_text(value):
    """
    Clean text values by removing extra spaces and
    replacing common missing-value labels with NaN.
    """
    if pd.isna(value):
        return np.nan

    value = str(value).strip()
    value = " ".join(value.split())

    if value.lower() in ["", "na", "n/a", "null", "none", "nan", "-"]:
        return np.nan

    return value


def clean_text_and_null_tokens(df):
    """
    Apply text whitespace normalisation and null-token conversion
    across all string columns before counting missing values.
    """
    df = df.copy()
    for column in df.select_dtypes(include=["object", "string"]).columns:
        df[column] = df[column].apply(standardise_text)
    return df


def clean_services(df):
    """
    Clean services dataset.
    """
    original_rows = len(df)
    df = clean_text_and_null_tokens(df)
    missing_before = int(df.isna().sum().sum())

    # Remove exact duplicates and duplicate service IDs
    before_dedup = len(df)
    df = df.drop_duplicates()
    df = df.drop_duplicates(subset=["service_id"])
    duplicates_removed = before_dedup - len(df)

    # Remove records without required service ID
    df = df.dropna(subset=["service_id"])

    # Fill non-critical text columns
    for column in ["service_name", "service_description", "service_owner", "business_unit"]:
        if column in df.columns:
            df[column] = df[column].fillna("Unknown")

    # Standardise service criticality
    if "service_criticality" in df.columns:
        df["service_criticality"] = df["service_criticality"].str.lower().fillna("unknown")

    summary = {
        "dataset": "services.csv",
        "original_rows": original_rows,
        "cleaned_rows": len(df),
        "missing_before": missing_before,
        "missing_after": int(df.isna().sum().sum()),
        "duplicates_removed": duplicates_removed,
        "invalid_fk_removed": 0,
    }

    return df.reset_index(drop=True), summary


def clean_assets(df, valid_service_ids):
    """
    Clean assets dataset.
    """
    original_rows = len(df)
    df = clean_text_and_null_tokens(df)
    missing_before = int(df.isna().sum().sum())

    # Remove exact duplicates and duplicate asset IDs
    before_dedup = len(df)
    df = df.drop_duplicates()
    df = df.drop_duplicates(subset=["asset_id"])
    duplicates_removed = before_dedup - len(df)

    # Remove records without required IDs
    df = df.dropna(subset=["asset_id", "service_id"])

    # Validate foreign-key relationship to services.csv
    before_fk = len(df)
    df = df[df["service_id"].isin(valid_service_ids)]
    invalid_fk_removed = before_fk - len(df)

    # Fill non-critical text columns
    for column in ["asset_name", "asset_location", "asset_owner"]:
        if column in df.columns:
            df[column] = df[column].fillna("Unknown")

    # Standardise categorical columns
    for column in ["asset_type", "asset_environment", "asset_criticality", "asset_status"]:
        if column in df.columns:
            df[column] = df[column].str.lower().fillna("unknown")

    # Parse commissioned date if present
    if "asset_commissioned_date" in df.columns:
        df["asset_commissioned_date"] = pd.to_datetime(
            df["asset_commissioned_date"], errors="coerce"
        ).dt.strftime("%Y-%m-%d")

    summary = {
        "dataset": "assets.csv",
        "original_rows": original_rows,
        "cleaned_rows": len(df),
        "missing_before": missing_before,
        "missing_after": int(df.isna().sum().sum()),
        "duplicates_removed": duplicates_removed,
        "invalid_fk_removed": invalid_fk_removed,
    }

    return df.reset_index(drop=True), summary


def clean_incidents(df, valid_asset_ids, valid_service_ids):
    """
    Clean incidents dataset.
    """
    original_rows = len(df)
    df = clean_text_and_null_tokens(df)
    missing_before = int(df.isna().sum().sum())

    # Remove exact duplicates and duplicate incident IDs
    before_dedup = len(df)
    df = df.drop_duplicates()
    df = df.drop_duplicates(subset=["incident_id"])
    duplicates_removed = before_dedup - len(df)

    # Remove records missing required identifiers
    df = df.dropna(subset=["incident_id", "asset_id", "service_id"])

    # Fill non-critical text columns (supports both schema naming conventions)
    text_columns = [
        "incident_title",
        "incident_description",
        "root_cause",
        "incident_root_cause",
        "incident_resolution_action",
        "resolution_note",
        "incident_resolution_note",
    ]
    for column in text_columns:
        if column in df.columns:
            df[column] = df[column].fillna("Not Recorded")

    # Standardise categorical columns (actual column is `severity`)
    for column in ["severity", "incident_severity", "incident_status"]:
        if column in df.columns:
            df[column] = df[column].str.lower().fillna("unknown")

    # Convert datetime columns
    for column in ["incident_created_at", "incident_resolved_at"]:
        if column in df.columns:
            df[column] = pd.to_datetime(df[column], errors="coerce")

    # Remove records with invalid creation datetime
    df = df.dropna(subset=["incident_created_at"])

    # Ensure resolution time is not earlier than creation time
    if "incident_resolved_at" in df.columns:
        invalid_time = (
            df["incident_resolved_at"].notna()
            & (df["incident_resolved_at"] < df["incident_created_at"])
        )
        df = df[~invalid_time]

    # Convert numeric columns
    if "incident_resolution_time_hours" in df.columns:
        df["incident_resolution_time_hours"] = pd.to_numeric(
            df["incident_resolution_time_hours"], errors="coerce"
        )
        # Recompute from timestamps if missing or negative
        if "incident_resolved_at" in df.columns:
            needs_calc = (
                df["incident_resolution_time_hours"].isna()
                | (df["incident_resolution_time_hours"] < 0)
            ) & df["incident_resolved_at"].notna()
            df.loc[needs_calc, "incident_resolution_time_hours"] = (
                (
                    df.loc[needs_calc, "incident_resolved_at"]
                    - df.loc[needs_calc, "incident_created_at"]
                ).dt.total_seconds()
                / 3600.0
            ).round(2)

        df = df[
            df["incident_resolution_time_hours"].isna()
            | (df["incident_resolution_time_hours"] >= 0)
        ]
        df["incident_resolution_time_hours"] = df["incident_resolution_time_hours"].fillna(
            df["incident_resolution_time_hours"].median()
        )

    if "is_failure_event" in df.columns:
        df["is_failure_event"] = (
            pd.to_numeric(df["is_failure_event"], errors="coerce").fillna(0).astype(int)
        )

    # Validate foreign-key relationships
    before_fk = len(df)
    df = df[
        df["asset_id"].isin(valid_asset_ids)
        & df["service_id"].isin(valid_service_ids)
    ]
    invalid_fk_removed = before_fk - len(df)

    # Format datetimes cleanly for CSV/PostgreSQL export
    for column in ["incident_created_at", "incident_resolved_at"]:
        if column in df.columns:
            df[column] = df[column].dt.strftime("%Y-%m-%d %H:%M:%S")

    summary = {
        "dataset": "incidents.csv",
        "original_rows": original_rows,
        "cleaned_rows": len(df),
        "missing_before": missing_before,
        "missing_after": int(df.isna().sum().sum()),
        "duplicates_removed": duplicates_removed,
        "invalid_fk_removed": invalid_fk_removed,
    }

    return df.reset_index(drop=True), summary


def clean_service_tickets(df, valid_asset_ids, valid_service_ids, valid_incident_ids):
    """
    Clean service-desk tickets dataset.
    """
    original_rows = len(df)
    df = clean_text_and_null_tokens(df)
    missing_before = int(df.isna().sum().sum())

    # Remove exact duplicates and duplicate ticket IDs
    before_dedup = len(df)
    df = df.drop_duplicates()
    df = df.drop_duplicates(subset=["ticket_id"])
    duplicates_removed = before_dedup - len(df)

    # Remove records missing required identifiers (`incident_id` is nullable)
    df = df.dropna(subset=["ticket_id", "asset_id", "service_id"])

    # Fill non-critical text columns
    if "ticket_description" in df.columns:
        df["ticket_description"] = df["ticket_description"].fillna("Not Recorded")

    # Standardise categorical columns (actual column is `priority`)
    for column in ["ticket_category", "priority", "ticket_priority", "ticket_status"]:
        if column in df.columns:
            df[column] = df[column].str.lower().fillna("unknown")

    # Convert datetime column (actual column is `ticket_created_at`)
    for column in ["ticket_created_at", "service_ticket_created_at"]:
        if column in df.columns:
            df[column] = pd.to_datetime(df[column], errors="coerce")
            df = df.dropna(subset=[column])
            df[column] = df[column].dt.strftime("%Y-%m-%d %H:%M:%S")

    # Validate foreign-key relationships
    before_fk = len(df)
    valid_incident_records = (
        df["incident_id"].isna() | df["incident_id"].isin(valid_incident_ids)
    )
    df = df[
        df["asset_id"].isin(valid_asset_ids)
        & df["service_id"].isin(valid_service_ids)
        & valid_incident_records
    ]
    invalid_fk_removed = before_fk - len(df)

    summary = {
        "dataset": "service_tickets.csv",
        "original_rows": original_rows,
        "cleaned_rows": len(df),
        "missing_before": missing_before,
        "missing_after": int(df.isna().sum().sum()),
        "duplicates_removed": duplicates_removed,
        "invalid_fk_removed": invalid_fk_removed,
    }

    return df.reset_index(drop=True), summary


def clean_monitoring_logs(df, valid_asset_ids, valid_service_ids):
    """
    Clean monitoring logs dataset.
    """
    original_rows = len(df)
    df = clean_text_and_null_tokens(df)
    missing_before = int(df.isna().sum().sum())

    # Remove exact duplicates and duplicate log IDs
    before_dedup = len(df)
    df = df.drop_duplicates()
    if "log_id" in df.columns:
        df = df.drop_duplicates(subset=["log_id"])
    duplicates_removed = before_dedup - len(df)

    # Remove records missing required IDs
    req_cols = [c for c in ["log_id", "asset_id"] if c in df.columns]
    df = df.dropna(subset=req_cols)

    # Fill non-critical text columns
    if "log_message" in df.columns:
        df["log_message"] = df["log_message"].fillna("Not Recorded")

    # Standardise categorical columns
    for column in ["log_level", "log_source"]:
        if column in df.columns:
            df[column] = df[column].str.lower().fillna("unknown")

    # Convert log timestamp
    if "log_timestamp" in df.columns:
        df["log_timestamp"] = pd.to_datetime(df["log_timestamp"], errors="coerce")
        df = df.dropna(subset=["log_timestamp"])
        df["log_timestamp"] = df["log_timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S")

    # Validate optional numeric telemetry columns if present
    for column in ["cpu_usage_percentage", "memory_usage_percentage"]:
        if column in df.columns:
            df[column] = pd.to_numeric(df[column], errors="coerce")
            df = df[(df[column] >= 0) & (df[column] <= 100)]

    if "response_time_ms" in df.columns:
        df["response_time_ms"] = pd.to_numeric(df["response_time_ms"], errors="coerce")
        df = df[df["response_time_ms"] >= 0]

    if "is_abnormal" in df.columns:
        df["is_abnormal"] = (
            pd.to_numeric(df["is_abnormal"], errors="coerce").fillna(0).astype(int)
        )

    # Validate foreign-key relationships
    before_fk = len(df)
    valid_mask = df["asset_id"].isin(valid_asset_ids)
    if "service_id" in df.columns:
        valid_mask &= df["service_id"].isin(valid_service_ids)
    df = df[valid_mask]
    invalid_fk_removed = before_fk - len(df)

    summary = {
        "dataset": "monitoring_logs.csv",
        "original_rows": original_rows,
        "cleaned_rows": len(df),
        "missing_before": missing_before,
        "missing_after": int(df.isna().sum().sum()),
        "duplicates_removed": duplicates_removed,
        "invalid_fk_removed": invalid_fk_removed,
    }

    return df.reset_index(drop=True), summary


def clean_availability(df, valid_asset_ids, valid_service_ids):
    """
    Clean availability dataset.
    """
    original_rows = len(df)
    df = clean_text_and_null_tokens(df)
    missing_before = int(df.isna().sum().sum())

    # Remove exact duplicates and duplicate availability IDs
    before_dedup = len(df)
    df = df.drop_duplicates()
    if "availability_id" in df.columns:
        df = df.drop_duplicates(subset=["availability_id"])
    duplicates_removed = before_dedup - len(df)

    # Remove records missing required IDs
    req_cols = [c for c in ["availability_id", "asset_id"] if c in df.columns]
    df = df.dropna(subset=req_cols)

    # Standardise availability status
    if "availability_status" in df.columns:
        df["availability_status"] = df["availability_status"].str.lower().fillna("unknown")

    # Actual columns are `start_time` and `end_time` (M/D/YYYY H:MM format)
    start_col = "start_time" if "start_time" in df.columns else "availability_start_time"
    end_col = "end_time" if "end_time" in df.columns else "availability_end_time"

    for column in [start_col, end_col]:
        df[column] = pd.to_datetime(df[column], errors="coerce", dayfirst=False)

    # Remove records with invalid datetime
    df = df.dropna(subset=[start_col, end_col])

    # Ensure end time is not earlier than start time
    df = df[df[end_col] >= df[start_col]]

    # Validate duration_minutes if present
    if "duration_minutes" in df.columns:
        df["duration_minutes"] = pd.to_numeric(df["duration_minutes"], errors="coerce")
        needs_calc = df["duration_minutes"].isna() | (df["duration_minutes"] < 0)
        df.loc[needs_calc, "duration_minutes"] = (
            (df.loc[needs_calc, end_col] - df.loc[needs_calc, start_col]).dt.total_seconds()
            / 60.0
        ).round(2)
        df = df[df["duration_minutes"] >= 0]

    # Convert and validate uptime percentage
    if "uptime_percentage" in df.columns:
        df["uptime_percentage"] = pd.to_numeric(df["uptime_percentage"], errors="coerce")
        df = df[(df["uptime_percentage"] >= 0) & (df["uptime_percentage"] <= 100)]

    # Validate foreign-key relationships
    before_fk = len(df)
    valid_mask = df["asset_id"].isin(valid_asset_ids)
    if "service_id" in df.columns:
        valid_mask &= df["service_id"].isin(valid_service_ids)
    df = df[valid_mask]
    invalid_fk_removed = before_fk - len(df)

    # Format timestamps cleanly
    df[start_col] = df[start_col].dt.strftime("%Y-%m-%d %H:%M:%S")
    df[end_col] = df[end_col].dt.strftime("%Y-%m-%d %H:%M:%S")

    summary = {
        "dataset": "availability.csv",
        "original_rows": original_rows,
        "cleaned_rows": len(df),
        "missing_before": missing_before,
        "missing_after": int(df.isna().sum().sum()),
        "duplicates_removed": duplicates_removed,
        "invalid_fk_removed": invalid_fk_removed,
    }

    return df.reset_index(drop=True), summary


def main():
    """
    Load, clean, validate, and save all synthetic datasets.
    """
    services_df = pd.read_csv(f"{RAW_DATA_DIR}/services.csv", dtype=str, keep_default_na=False)
    assets_df = pd.read_csv(f"{RAW_DATA_DIR}/assets.csv", dtype=str, keep_default_na=False)
    incidents_df = pd.read_csv(f"{RAW_DATA_DIR}/incidents.csv", dtype=str, keep_default_na=False)
    service_tickets_df = pd.read_csv(f"{RAW_DATA_DIR}/service_tickets.csv", dtype=str, keep_default_na=False)
    monitoring_logs_df = pd.read_csv(f"{RAW_DATA_DIR}/monitoring_logs.csv", dtype=str, keep_default_na=False)
    availability_df = pd.read_csv(f"{RAW_DATA_DIR}/availability.csv", dtype=str, keep_default_na=False)

    # Clean services and assets first
    services_cleaned, services_summary = clean_services(services_df)
    valid_service_ids = set(services_cleaned["service_id"])

    assets_cleaned, assets_summary = clean_assets(assets_df, valid_service_ids)
    valid_asset_ids = set(assets_cleaned["asset_id"])

    # Clean incidents next so valid incident IDs are available for service tickets
    incidents_cleaned, incidents_summary = clean_incidents(
        incidents_df, valid_asset_ids, valid_service_ids
    )
    valid_incident_ids = set(incidents_cleaned["incident_id"])

    # Clean remaining datasets
    service_tickets_cleaned, tickets_summary = clean_service_tickets(
        service_tickets_df, valid_asset_ids, valid_service_ids, valid_incident_ids
    )
    monitoring_logs_cleaned, logs_summary = clean_monitoring_logs(
        monitoring_logs_df, valid_asset_ids, valid_service_ids
    )
    availability_cleaned, availability_summary = clean_availability(
        availability_df, valid_asset_ids, valid_service_ids
    )

    # Save cleaned datasets
    services_cleaned.to_csv(f"{CLEANED_DATA_DIR}/services.csv", index=False)
    assets_cleaned.to_csv(f"{CLEANED_DATA_DIR}/assets.csv", index=False)
    incidents_cleaned.to_csv(f"{CLEANED_DATA_DIR}/incidents.csv", index=False)
    service_tickets_cleaned.to_csv(f"{CLEANED_DATA_DIR}/service_tickets.csv", index=False)
    monitoring_logs_cleaned.to_csv(f"{CLEANED_DATA_DIR}/monitoring_logs.csv", index=False)
    availability_cleaned.to_csv(f"{CLEANED_DATA_DIR}/availability.csv", index=False)

    # Print cleaning summary
    summary_df = pd.DataFrame([
        services_summary,
        assets_summary,
        incidents_summary,
        tickets_summary,
        logs_summary,
        availability_summary,
    ])

    print("\nData Cleaning Summary")
    print(summary_df.to_string(index=False))


if __name__ == "__main__":
    main()
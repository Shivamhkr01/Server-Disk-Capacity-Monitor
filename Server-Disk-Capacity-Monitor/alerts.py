import math
import csv
import json
import sys
from datetime import datetime


# Required CSV columns
REQUIRED_COLUMNS = [
    "date",
    "host",
    "used_gb",
    "total_gb",
    "inode_pct"
]



def load_csv(file_path):
    """Read and validate server disk usage data."""

    records = []
    seen_records = set()

    with open(file_path, "r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)

        if not reader.fieldnames:
            raise ValueError("CSV file is empty or has no header.")

        missing = set(REQUIRED_COLUMNS) - set(reader.fieldnames)

        if missing:
            raise ValueError(
                f"CSV is missing columns: {', '.join(sorted(missing))}"
            )

        for row_number, row in enumerate(reader, start=2):

            try:
                # Read and validate date
                date = datetime.strptime(
                    row["date"].strip(), "%Y-%m-%d"
                ).date()

                # Read and validate host
                host = row["host"].strip()

                if not host:
                    raise ValueError("Host cannot be empty.")

                # Convert numeric values
                used_gb = float(row["used_gb"])
                total_gb = float(row["total_gb"])
                inode_pct = float(row["inode_pct"])

                # Check numeric values are finite
                if not all(math.isfinite(value) for value in
                           [used_gb, total_gb, inode_pct]):
                    raise ValueError("Numeric values must be finite.")

                # Validate storage values
                if used_gb < 0:
                    raise ValueError("Used storage cannot be negative.")

                if total_gb <= 0:
                    raise ValueError("Total storage must be greater than zero.")

                if used_gb > total_gb:
                    raise ValueError("Used storage cannot exceed total storage.")

                # Validate inode percentage
                if not 0 <= inode_pct <= 100:
                    raise ValueError("Inode percentage must be between 0 and 100.")

                # Check duplicate host and date
                record_key = (date, host)

                if record_key in seen_records:
                    raise ValueError(
                        "Duplicate record for this host and date."
                    )

                seen_records.add(record_key)

                # Store validated record
                records.append({
                    "date": date,
                    "host": host,
                    "used_gb": used_gb,
                    "total_gb": total_gb,
                    "inode_pct": inode_pct
                })

            except (ValueError, TypeError, AttributeError) as error:
                raise ValueError(
                    f"Invalid data at CSV row {row_number}: {error}"
                ) from error

    if not records:
        raise ValueError("CSV contains no storage records.")

    # Sort chronologically
    records.sort(key=lambda row: (row["date"], row["host"]))

    return records


def group_by_host(records):
    """Group storage records by server hostname."""

    grouped_records = {}

    for record in records:
        host = record["host"]

        if host not in grouped_records:
            grouped_records[host] = []

        grouped_records[host].append(record)

    return grouped_records



def load_rules(file_path):
    with open(file_path, "r", encoding="utf-8") as file:
        rules = json.load(file)

    if not isinstance(rules, list):
        raise ValueError("Rules JSON must contain a list.")

    supported_types = {
        "utilization_pct": [
            "threshold_pct", "hysteresis_pct"
        ],
        "daily_growth_gb": [
            "min_delta_gb", "streak_days"
        ],
        "days_to_full": [
            "lookback_days", "max_days_left"
        ],
        "inode_divergence": [
            "min_gap_pct"
        ]
    }

    seen_ids = set()

    for index, rule in enumerate(rules):
        location = f"Rule at position {index + 1}"

        if not isinstance(rule, dict):
            raise ValueError(f"{location} must be a JSON object.")

        rule_id = rule.get("id")
        host = rule.get("host")
        rule_type = rule.get("type")

        if not isinstance(rule_id, str) or not rule_id.strip():
            raise ValueError(f"{location} needs a non-empty string ID.")

        if rule_id in seen_ids:
            raise ValueError(f"Duplicate rule ID: {rule_id}")

        seen_ids.add(rule_id)

        if not rule_id.isdigit():
            raise ValueError(f"Rule ID must contain digits only: {rule_id}")

        if not isinstance(host, str) or not host.strip():
            raise ValueError(f"Rule {rule_id}: host must be provided.")

        if rule_type not in supported_types:
            raise ValueError(
                f"Rule {rule_id}: unsupported rule type '{rule_type}'."
            )

        required_fields = supported_types[rule_type]

        for field in required_fields:
            if field not in rule:
                raise ValueError(
                    f"Rule {rule_id}: missing required field '{field}'."
                )

        for field in required_fields:
            value = rule[field]

            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(
                    f"Rule {rule_id}: '{field}' must be a number."
                )

            if not math.isfinite(value):
                raise ValueError(
                    f"Rule {rule_id}: '{field}' must be finite."
                )

        if rule_type == "utilization_pct":
            if not 0 < rule["threshold_pct"] <= 100:
                raise ValueError("threshold_pct must be between 0 and 100.")

            if not 0 <= rule["hysteresis_pct"] < rule["threshold_pct"]:
                raise ValueError(
                    "hysteresis_pct must be non-negative and less than threshold_pct."
                )

        elif rule_type == "daily_growth_gb":
            if rule["min_delta_gb"] < 0:
                raise ValueError("min_delta_gb cannot be negative.")

            if not isinstance(rule["streak_days"], int) or rule["streak_days"] < 1:
                raise ValueError("streak_days must be a positive integer.")

        elif rule_type == "days_to_full":
            if not isinstance(rule["lookback_days"], int) or rule["lookback_days"] < 1:
                raise ValueError("lookback_days must be a positive integer.")

            if rule["max_days_left"] < 0:
                raise ValueError("max_days_left cannot be negative.")

        elif rule_type == "inode_divergence":
            if not 0 <= rule["min_gap_pct"] <= 100:
                raise ValueError("min_gap_pct must be between 0 and 100.")

    return rules


def check_utilization_rule(host_records, rule):
    alerts = []

    threshold = float(rule["threshold_pct"])
    hysteresis = float(rule["hysteresis_pct"])
    reset_threshold = threshold - hysteresis

    alert_active = False

    for record in host_records:
        utilization = (
            record["used_gb"] / record["total_gb"]
        ) * 100

        if alert_active:
            if utilization < reset_threshold:
                alert_active = False

        elif utilization >= threshold:
            alerts.append({
                "date": record["date"],
                "rule_id": rule["id"],
                "host": rule["host"],
                "message": f"utilization_pct >= {threshold:g}%"
            })

            alert_active = True

    return alerts


def evaluate_utilization_rules(records, rules):
    grouped_records = group_by_host(records)
    alerts = []

    for rule in rules:
        if rule.get("type") == "utilization_pct":
            host_records = grouped_records.get(rule["host"], [])
            alerts.extend(check_utilization_rule(host_records, rule))

    return alerts

def check_daily_growth_rule(host_records, rule):
    alerts = []

    min_delta = float(rule["min_delta_gb"])
    required_streak = int(rule["streak_days"])

    streak = 0
    alert_active = False
    previous_record = None

    for record in host_records:

        # First record has no previous day to compare
        if previous_record is None:
            previous_record = record
            continue

        days_difference = (
            record["date"] - previous_record["date"]
        ).days

        # Only compare consecutive calendar days
        if days_difference != 1:
            streak = 0
            alert_active = False
            previous_record = record
            continue

        daily_growth = (
            record["used_gb"] - previous_record["used_gb"]
        )

        if daily_growth >= min_delta:
            streak += 1

            if streak >= required_streak and not alert_active:
                alerts.append({
                    "date": record["date"],
                    "rule_id": rule["id"],
                    "host": rule["host"],
                    "message": (
                        f"daily_growth_gb >= {min_delta:g}GB "
                        f"({required_streak}d)"
                    )
                })

                alert_active = True

        else:
            streak = 0
            alert_active = False

        previous_record = record

    return alerts


def evaluate_daily_growth_rules(records, rules):
    grouped_records = group_by_host(records)
    alerts = []

    for rule in rules:
        if rule.get("type") == "daily_growth_gb":
            host_records = grouped_records.get(rule["host"], [])
            alerts.extend(
                check_daily_growth_rule(host_records, rule)
            )

    return alerts

def check_days_to_full_rule(host_records, rule):
    alerts = []

    lookback_days = int(rule["lookback_days"])
    max_days_left = float(rule["max_days_left"])

    alert_active = False

    for i in range(lookback_days, len(host_records)):

        # Get the last N transitions
        recent_records = host_records[
            i - lookback_days : i + 1
        ]

        daily_growth_rates = []

        for j in range(1, len(recent_records)):
            previous = recent_records[j - 1]
            current = recent_records[j]

            days_difference = (
                current["date"] - previous["date"]
            ).days

            if days_difference <= 0:
                continue

            growth = current["used_gb"] - previous["used_gb"]

            daily_growth_rates.append(
                growth / days_difference
            )

        # Need all requested transitions
        if len(daily_growth_rates) != lookback_days:
            alert_active = False
            continue

        average_growth = (
            sum(daily_growth_rates) / lookback_days
        )

        current_record = host_records[i]

        remaining_gb = (
            current_record["total_gb"]
            - current_record["used_gb"]
        )

        if average_growth > 0:
            days_left = remaining_gb / average_growth

            if days_left <= max_days_left and not alert_active:
                alerts.append({
                    "date": current_record["date"],
                    "rule_id": rule["id"],
                    "host": rule["host"],
                    "message": (
                        f"days_to_full <= {max_days_left:g}d "
                        f"({lookback_days}d)"
                    )
                })

                alert_active = True

            elif days_left > max_days_left:
                alert_active = False

        else:
            alert_active = False

    return alerts


def evaluate_days_to_full_rules(records, rules):
    grouped_records = group_by_host(records)
    alerts = []

    for rule in rules:
        if rule.get("type") == "days_to_full":
            host_records = grouped_records.get(rule["host"], [])

            alerts.extend(
                check_days_to_full_rule(host_records, rule)
            )

    return alerts


def check_inode_divergence_rule(host_records, rule):
    alerts = []

    min_gap = float(rule["min_gap_pct"])

    previous_record = None
    previous_gap = None

    for record in host_records:

        # Calculate disk utilization
        disk_util_pct = (
            record["used_gb"] / record["total_gb"]
        ) * 100

        # Calculate difference between inode and disk usage
        current_gap = record["inode_pct"] - disk_util_pct

        if previous_record is not None:

            days_difference = (
                record["date"] - previous_record["date"]
            ).days

            # Compare only consecutive calendar days
            if days_difference == 1:

                # Alert only when the gap crosses the threshold
                if previous_gap < min_gap and current_gap >= min_gap:
                    alerts.append({
                        "date": record["date"],
                        "rule_id": rule["id"],
                        "host": rule["host"],
                        "message": (
                            f"inode_divergence >= {min_gap:g}%"
                        )
                    })

        previous_record = record
        previous_gap = current_gap

    return alerts


def evaluate_inode_divergence_rules(records, rules):
    grouped_records = group_by_host(records)
    alerts = []

    for rule in rules:
        if rule.get("type") == "inode_divergence":
            host_records = grouped_records.get(rule["host"], [])

            alerts.extend(
                check_inode_divergence_rule(host_records, rule)
            )

    return alerts


def main():
    if len(sys.argv) != 3:
        print("Usage: python alerts.py disk_usage.csv rules.json")
        sys.exit(1)

    csv_file = sys.argv[1]
    json_file = sys.argv[2]

    try:
        records = load_csv(csv_file)
        rules = load_rules(json_file)

        # Rule 1: Utilization
        alerts = evaluate_utilization_rules(records, rules)

        # Rule 2: Daily growth
        alerts.extend(evaluate_daily_growth_rules(records, rules))

        # Rule 3: Days to full
        alerts.extend(evaluate_days_to_full_rules(records, rules))
        
        # Rule 4: Inode divergence
        alerts.extend(evaluate_inode_divergence_rules(records, rules))

        # Sort alerts by date and rule ID
        alerts.sort(
            key=lambda alert: (alert["date"], int(alert["rule_id"]))
        )

        print("\nGenerated Alerts:")

        for alert in alerts:
            print(
                f'{alert["date"]}  '
                f'{alert["rule_id"]}  '
                f'{alert["host"]}  '
                f'{alert["message"]}'
            )

    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as error:
        print(f"Error: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()





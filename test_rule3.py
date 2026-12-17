
from datetime import date
from alerts import check_days_to_full_rule

rule3 = {
    "id": "3",
    "host": "db-prod-01",
    "lookback_days": 4,
    "max_days_left": 5
}

# Four daily transitions are needed before the first calculation.
records = [
    {"date": date(2026, 9, 1), "used_gb": 100, "total_gb": 180},
    {"date": date(2026, 9, 2), "used_gb": 110, "total_gb": 180},
    {"date": date(2026, 9, 3), "used_gb": 120, "total_gb": 180},
    {"date": date(2026, 9, 4), "used_gb": 130, "total_gb": 180},
    {"date": date(2026, 9, 5), "used_gb": 140, "total_gb": 180},
    {"date": date(2026, 9, 6), "used_gb": 130, "total_gb": 180},
    {"date": date(2026, 9, 7), "used_gb": 140, "total_gb": 180},
    {"date": date(2026, 9, 8), "used_gb": 160, "total_gb": 180}
]

alerts = check_days_to_full_rule(records, rule3)

print("Rule 3 Test Results:")

for alert in alerts:
    print(alert["date"], alert["message"])

assert len(alerts) == 2
assert alerts[0]["date"] == date(2026, 9, 5)
assert alerts[1]["date"] == date(2026, 9, 8)

print("\nAll Rule 3 tests passed!")

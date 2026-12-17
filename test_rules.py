
from datetime import date
from alerts import check_utilization_rule, check_daily_growth_rule

# -------------------------
# TEST RULE 1: UTILIZATION
# -------------------------

rule1 = {
    "id": "1",
    "host": "db-prod-01",
    "threshold_pct": 85,
    "hysteresis_pct": 3
}

records1 = [
    {"date": date(2026, 9, 1), "used_gb": 84, "total_gb": 100},
    {"date": date(2026, 9, 2), "used_gb": 85, "total_gb": 100},
    {"date": date(2026, 9, 3), "used_gb": 90, "total_gb": 100},
    {"date": date(2026, 9, 4), "used_gb": 82, "total_gb": 100},
    {"date": date(2026, 9, 5), "used_gb": 81, "total_gb": 100},
    {"date": date(2026, 9, 6), "used_gb": 85, "total_gb": 100}
]

alerts1 = check_utilization_rule(records1, rule1)

assert len(alerts1) == 2
assert alerts1[0]["date"] == date(2026, 9, 2)
assert alerts1[1]["date"] == date(2026, 9, 6)

print("Rule 1 tests passed!")


# -------------------------
# TEST RULE 2: DAILY GROWTH
# -------------------------

rule2 = {
    "id": "2",
    "host": "app-node-02",
    "min_delta_gb": 40,
    "streak_days": 2
}

records2 = [
    {"date": date(2026, 9, 1), "used_gb": 100},
    {"date": date(2026, 9, 2), "used_gb": 150},
    {"date": date(2026, 9, 3), "used_gb": 200},
    {"date": date(2026, 9, 4), "used_gb": 210},
    {"date": date(2026, 9, 5), "used_gb": 260},
    {"date": date(2026, 9, 6), "used_gb": 310}
]

alerts2 = check_daily_growth_rule(records2, rule2)

assert len(alerts2) == 2
assert alerts2[0]["date"] == date(2026, 9, 3)
assert alerts2[1]["date"] == date(2026, 9, 6)

print("Rule 2 tests passed!")

print("\nAll Rule 1 and Rule 2 tests passed!")


from datetime import date
from alerts import check_inode_divergence_rule

# Test data: disk utilization stays at 50%.
# Inode usage creates gaps of 20, 25, 30, 20, 25.
host_records = [
    {
        "date": date(2026, 9, 1),
        "host": "app-node-02",
        "used_gb": 50,
        "total_gb": 100,
        "inode_pct": 70
    },
    {
        "date": date(2026, 9, 2),
        "host": "app-node-02",
        "used_gb": 50,
        "total_gb": 100,
        "inode_pct": 75
    },
    {
        "date": date(2026, 9, 3),
        "host": "app-node-02",
        "used_gb": 50,
        "total_gb": 100,
        "inode_pct": 80
    },
    {
        "date": date(2026, 9, 4),
        "host": "app-node-02",
        "used_gb": 50,
        "total_gb": 100,
        "inode_pct": 70
    },
    {
        "date": date(2026, 9, 5),
        "host": "app-node-02",
        "used_gb": 50,
        "total_gb": 100,
        "inode_pct": 75
    }
]

rule = {
    "id": "4",
    "host": "app-node-02",
    "type": "inode_divergence",
    "min_gap_pct": 25
}

alerts = check_inode_divergence_rule(host_records, rule)

print("Rule 4 Test Results:")

for alert in alerts:
    print(alert["date"], alert["message"])

assert len(alerts) == 2
assert alerts[0]["date"] == date(2026, 9, 2)
assert alerts[1]["date"] == date(2026, 9, 5)

print("\nAll Rule 4 tests passed!")

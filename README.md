# Server Disk Capacity Monitor

## How to Run
**Requirement:** Python 3 (no external libraries required).

Keep `alerts.py`, `disk_usage.csv`, and `rules.json` in the same folder. 
Run:

python alerts.py disk_usage.csv rules.json


## Functionality
The program reads daily disk and inode usage from a CSV file and evaluates monitoring rules configured in JSON.

Four supported rule types:
1. `utilization_pct` – Detects when disk utilization reaches a threshold, using hysteresis to avoid repeated alerts.
2. `daily_growth_gb` – Detects high disk growth over consecutive days.
3. `days_to_full` – Estimates how many days remain before storage becomes full, based on average daily growth.
4. `inode_divergence` – Detects a significant difference between inode and disk utilization.

The JSON file can contain any number of rule entries. Additional rules can use different hosts and parameter values without modifying Python code, as long as they use one of the four supported types. A completely new rule type requires additional Python implementation.

## Testing
Tested with original and unfamiliar CSV data, including:
- Unsorted dates and multi-day gaps.
- Insufficient records for lookback calculations.
- Missing hosts, invalid values, and duplicate records.
- Rule thresholds, hysteresis, streaks, and alert re-triggering.

Test scripts: `test_rules.py`, `test_rule3.py`, and `test_rule4.py`.

## AI Assistant Usage

AI assistance was used to understand the project requirements, develop the Python code, debug errors, and create test cases.

**Example prompts used:**
- "Explain the complete project to me in simple terms using the project description PDF, including its objectives, requirements, rules, and expected output."
- "Explain the four monitoring rules from the project description and how each should work."
- "Help me implement a JSON-based rule system that supports multiple rules with different hosts and parameter values."
- "What should happen if the CSV contains fewer records than the required lookback period?"
- "How should the program handle missing dates and multi-day gaps?"
- "Create test cases for hysteresis, consecutive-day streaks, and alert re-triggering."
- "Check the program against invalid CSV data, duplicate records, and unsupported rule types."

**What the AI got wrong:**
1. Initially, the AI did not properly account for adding more rule entries with different hosts and parameter values while keeping the same four supported rule types. It treated the example configurations too rigidly.
2. Initially, the AI suggested that Rule 3 should require consecutive calendar days to calculate average growth. However, the project description specifies the last `lookback_days` transitions, which can include observations separated by multiple days.

**What was changed and why:**
1. The rule-loading and evaluation approach was checked to support multiple JSON rule entries. Each entry is evaluated using its own host and parameter values. This allows new configurations to be added without editing the Python code, provided the rule type is already supported. New rule types still need their own implementation.
2. Rule 3 was adjusted to calculate growth using the actual elapsed days between observations. For example, if two snapshots are three days apart, the storage increase is divided by three to calculate the average daily growth rate. This follows the transition-based requirement and avoids treating missing dates as normal one-day intervals.
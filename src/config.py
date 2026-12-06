"""Config and cleaning log; all paths are relative to repo root"""

import pandas as pd

RAW_DIR = "data/raw"
PROCESSED_DIR = "data/processed"
OUTPUT_DIR = "outputs"

# the 9 county Bay Area FIPS codes 
COUNTY_FIPS = ["001", "013", "041", "055", "075", "081", "085", "095", "097"]
# Bay Area CRS we used in class
CRS = 32610
AIRPORTS = ["SFO", "OAK", "SJC"]
# one non-holiday weekday in october 2026 for transit routing (from our proposal)
SERVICE_DATE = "2026-10-28"
# sunday scenario; skipped nov 1 since clocks change that day
SUNDAY_DATE = "2026-11-08"
# latest airport arrival we track, an hour after the last shift start
LAST_ARRIVAL_HOUR = 9
# shift starts we test (our assumption, LODES has no shift times); 9 am is the latest arrival we track, not a shift
SHIFT_HOURS = [4, 5, 6, 8]
# a trip only counts if it takes this long or less (midterm feedback: a 7 h trip isn't feasible)
MAX_TRIP_HOURS = 3

cleaning_log = []

# to document our cleaning process
def log_step(dataset, step, rows_before, rows_after, reason):
    cleaning_log.append({"dataset": dataset, "step": step, "rows_before": rows_before, "rows_after": rows_after, "reason": reason})
    print(f"[{dataset}] {step}: {rows_before:,} -> {rows_after:,} ({reason})")


def save_log():
    pd.DataFrame(cleaning_log).to_csv(f"{OUTPUT_DIR}/cleaning_log.csv", index=False)

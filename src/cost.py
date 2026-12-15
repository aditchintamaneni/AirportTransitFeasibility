"""Generalized cost C = M + VOT x T for each tract, airport, mode and day, and cost burden."""

import os

import numpy as np
import pandas as pd
import requests

from src.config import COUNTY_FIPS, OUTPUT_DIR, PROCESSED_DIR, RAW_DIR, SERVICE_DATE, SUNDAY_DATE, log_step
from src.fares import drive_cost, rate_card_fare

INCOME_PATH = f"{RAW_DIR}/acs_median_income_2023.csv"
# one-way transit fare per tract, airport and day, w/ the minutes of the trip it prices (made by src/transit_fares.py)
TRANSIT_FARES_PATH = f"{PROCESSED_DIR}/transit_fares.csv"
PREDICTED_FARES_PATH = f"{PROCESSED_DIR}/tract_airport_fares.csv"
COST_PATH = f"{PROCESSED_DIR}/generalized_cost.csv"

# the two VOT specifications from the proposal: a flat $20 an hour, and the USDOT 2016 guidance for local personal travel (50% of hourly median household income)
FLAT_VOT = 20.0
INCOME_VOT_SHARE = 0.5
WORK_HOURS_PER_YEAR = 2080
VOT_SPECS = {"flat": "$20 an hour", "income": "0.5 x hourly median household income"}

# cost burden is a year of commuting: a one-way trip there and back, every workday
TRIPS_PER_DAY = 2
WORKDAYS_PER_YEAR = 250
# yearly earnings for each LODES band: the top of the low band ($1,250/mo or less), the middle of the next ($1,251-3,333/mo) and the floor of the top band (over $3,333/mo)
BAND_EARNINGS = {"SE01": 15_000, "SE02": 27_500, "SE03": 40_000}


def load_income(key=None):
    """2023 ACS 5-year median household income (B19013) for every tract in the 9 counties; same year as LODES."""
    if not os.path.exists(INCOME_PATH):
        # the api needs a free key (https://api.census.gov/data/key_signup.html); w/o one it redirects to a 'missing key' page instead of returning data
        key = key or os.environ.get("CENSUS_API_KEY")
        if not key:
            raise ValueError("Set your Census API key first: export CENSUS_API_KEY=your_key (free at https://api.census.gov/data/key_signup.html)")
        params = {"get": "B19013_001E", "for": "tract:*", "in": ["state:06", f"county:{','.join(COUNTY_FIPS)}"], "key": key}
        response = requests.get("https://api.census.gov/data/2023/acs/acs5", params=params)
        response.raise_for_status()
        header, *rows = response.json()
        pd.DataFrame(rows, columns=header).to_csv(INCOME_PATH, index=False)

    raw = pd.read_csv(INCOME_PATH, dtype=str)
    income = pd.DataFrame({"GEOID": raw["state"] + raw["county"] + raw["tract"], "median_income": pd.to_numeric(raw["B19013_001E"])})
    # census codes missing estimates as large negatives (-666666666); top-coded tracts read 250001 and stay in
    before = len(income)
    income.loc[income["median_income"] <= 0, "median_income"] = np.nan
    log_step("income", "has median income", before, income["median_income"].notna().sum(), "ACS has no median household income estimate (too few households)")
    return income


def trip_inputs(first_3h, drive):
    """one row per tract, airport, mode and day w/ one-way money (M) and door-to-door minutes (T)"""
    # transit: the trip of 3 h or less that arrives earliest that day (same trip as the arrival maps), incl. walking and waiting
    transit = first_3h[["GEOID", "code", "day", "transit_min"]].rename(columns={"transit_min": "minutes"})
    if os.path.exists(TRANSIT_FARES_PATH):
        fares = pd.read_csv(TRANSIT_FARES_PATH, dtype={"GEOID": str})[["GEOID", "code", "day", "depart_hour", "transit_fare", "router_min"]]
        # the fare of the departure the arrival map picked (it left home at arrival minus trip time)
        transit["depart_hour"] = ((first_3h["arrival_min"] - first_3h["transit_min"]) / 60).round()
        transit = transit.merge(fares, on=["GEOID", "code", "day", "depart_hour"], how="left").rename(columns={"transit_fare": "money"}).drop(columns="depart_hour")
        # a priced trip uses the minutes of the trip its fare is for, so time and money describe the same trip
        priced = transit["money"].notna()
        transit.loc[priced, "minutes"] = transit.loc[priced, "router_min"]
        transit = transit.drop(columns="router_min")
    else:
        print(f"no {TRANSIT_FARES_PATH} yet, so transit money, full cost and burden stay blank")
        transit["money"] = np.nan
    transit["mode"] = "transit"

    # rideshare: regression fare once quotes are in, rate card until then; free-flow drive time, no pickup wait
    if os.path.exists(PREDICTED_FARES_PATH):
        ride = pd.read_csv(PREDICTED_FARES_PATH, dtype={"GEOID": str}).rename(columns={"predicted_fare": "money"})
    else:
        ride = rate_card_fare(drive).rename(columns={"rate_card_fare": "money"})
    ride = ride[["GEOID", "code", "drive_min", "money"]].rename(columns={"drive_min": "minutes"}).assign(mode="rideshare")

    # own car: gas plus bridge toll (src/fares.py drive_cost); employee parking assumed free
    car = drive_cost(drive)[["GEOID", "code", "drive_min", "drive_cost"]].rename(columns={"drive_min": "minutes", "drive_cost": "money"}).assign(mode="car")

    # early shift trips leave before the 6-10 am peak, so both days use free-flow drive times
    by_day = pd.concat([df.assign(day=day) for df in (ride, car) for day in (SERVICE_DATE, SUNDAY_DATE)])
    return pd.concat([transit, by_day], ignore_index=True)[["GEOID", "code", "mode", "day", "minutes", "money"]]


def generalized_cost(trips, income):
    """C = M + VOT x T under each VOT spec, the time part alone, and a year of commuting as a share of income"""
    df = trips.merge(income, on="GEOID", how="left")
    hours = df["minutes"] / 60
    df["vot_flat"] = FLAT_VOT
    df["vot_income"] = INCOME_VOT_SHARE * df["median_income"] / WORK_HOURS_PER_YEAR
    for spec in VOT_SPECS:
        # time cost is kept on its own so transit can still be compared before its fare exists
        df[f"time_cost_{spec}"] = df[f"vot_{spec}"] * hours
        df[f"cost_{spec}"] = df["money"] + df[f"time_cost_{spec}"]
    df["burden"] = df["money"] * TRIPS_PER_DAY * WORKDAYS_PER_YEAR / df["median_income"]

    # blanks stay in so tracts w/o a 3 h transit trip or an income estimate are counted, not dropped
    for column, reason in [("minutes", "no transit trip of 3 h or less arrives by 9 am"), ("median_income", "no ACS income estimate")]:
        log_step("generalized_cost", f"has {column}", len(df), df[column].notna().sum(), reason)
    df.to_csv(COST_PATH, index=False)
    return df


def same_tracts(costs):
    """keep every mode only where the transit trip exists and is priced, so the modes are compared on the same tracts (the tracts w/o transit are the far ones, which would make rideshare look pricier than transit by ~$6)"""
    key = ["GEOID", "code", "day"]
    priced = costs[(costs["mode"] == "transit") & costs["money"].notna()][key]
    return costs.merge(priced, on=key)


def worker_weighted(costs, workers, columns=("money", "minutes", "cost_flat", "cost_income", "burden")):
    """mean of each column over an airport's workers by mode and day, on the tracts w/ a priced transit trip"""
    df = same_tracts(costs).merge(workers[["GEOID", "code", "S000"]], on=["GEOID", "code"])
    out = {}
    for column in columns:
        known = df.dropna(subset=[column])
        weighted = (known[column] * known["S000"]).groupby([known["code"], known["mode"], known["day"]]).sum()
        out[column] = weighted / known.groupby(["code", "mode", "day"])["S000"].sum()
    return pd.DataFrame(out)


def burden_by_earnings(costs, workers, day=SERVICE_DATE):
    """a year of commuting by each mode as a share of a worker's own earnings, by LODES band, the worker's band rather than the tract's median income; each band's mean cost is weighted by that band's workers"""
    df = same_tracts(costs[costs["day"] == day]).merge(workers[["GEOID", "code", *BAND_EARNINGS]], on=["GEOID", "code"])
    yearly = df["money"] * TRIPS_PER_DAY * WORKDAYS_PER_YEAR
    rows = []
    for (code, mode), g in df.groupby(["code", "mode"]):
        for band, earnings in BAND_EARNINGS.items():
            cost = (yearly[g.index] * g[band]).sum() / g[band].sum()
            rows.append({"code": code, "mode": mode, "band": band, "workers": int(g[band].sum()), "yearly_cost": round(cost), "burden": cost / earnings})
    out = pd.DataFrame(rows)
    out.to_csv(f"{OUTPUT_DIR}/burden_by_earnings.csv", index=False)
    return out

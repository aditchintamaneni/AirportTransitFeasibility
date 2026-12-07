"""Transit fare from each tract to each airport at each of the arrival map's departure times: rebuild the trip's legs from the 511 timetable, then price them w/ the feed's fare tables (issue 21)."""

import os
import zipfile

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from src.config import CRS, MAX_TRIP_HOURS, PROCESSED_DIR, SERVICE_DATE, SUNDAY_DATE, log_step
from src.transit import OVERNIGHT_GTFS_PATH, hours, read_gtfs, services_on

TRANSIT_FARES_PATH = f"{PROCESSED_DIR}/transit_fares.csv"

# the rider we price: an adult paying w/ clipper, single rides (no passes); a daily commuter is very likely to carry clipper, so the clipper transfer credit applies
RIDER, MEDIA = "adult", "clipper"

# regional clipper transfer: up to $2.85 off the next agency's fare within 2 h of the last boarding (AC Transit transfers page, Next Generation Clipper);
# the 511 feed only has it for some agency pairs, so we apply it to every agency change ourselves
CLIPPER_TRANSFER_CREDIT = 2.85
CLIPPER_TRANSFER_WINDOW_MIN = 120
FEED_CREDIT_PRODUCT = "transfer:clipper-interagency"

# timetable search, set to match r5py: 3.6 km/h walking, 30 min walk cap, 1 min to board (r5's board slack)
WALK_MPS = 1.0
MAX_WALK_S = 30 * 60
BOARD_SLACK_S = 60
# straight-line walks x 1.3 matched r5py's minutes best (we tried 1.2, 1.3, 1.5)
WALK_DETOUR = 1.3
# longest walk between two stops to transfer
TRANSFER_M = 1000
# trips starting after this can't make a 9 am arrival, so they're left out of the search
LAST_START_H = 9.5

# short names for the route column; the rest use the feed's agency name
AGENCY_NAMES = {"BA": "BART", "AC": "AC Transit", "SF": "Muni", "SC": "VTA", "SM": "SamTrans", "CT": "Caltrain", "GG": "Golden Gate Transit",
                "AM": "Capitol Corridor", "CE": "ACE", "DE": "Dumbarton Express", "WH": "Wheels", "CC": "County Connection", "3D": "Tri Delta", "SI": "SFO AirTrain"}


def _seconds(times):
    parts = times.str.split(":", expand=True).astype(int)
    return parts[0] * 3600 + parts[1] * 60 + parts[2]


def load_timetable(gtfs_path=OVERNIGHT_GTFS_PATH, days=(SERVICE_DATE, SUNDAY_DATE)):
    """stops, walking links between them and each day's ride connections (one stop to the next on one trip), sorted by departure"""
    stops = read_gtfs("stops.txt", path=gtfs_path, usecols=["stop_id", "stop_lat", "stop_lon", "location_type"])
    stops = stops[stops["location_type"].fillna("0") == "0"].reset_index(drop=True)
    points = gpd.GeoSeries(gpd.points_from_xy(stops["stop_lon"].astype(float), stops["stop_lat"].astype(float)), crs=4326).to_crs(CRS)
    xy = np.c_[points.x, points.y]
    index = pd.Series(range(len(stops)), index=stops["stop_id"])
    tree = cKDTree(xy)

    # walking transfers between stops near each other
    pairs = tree.query_pairs(TRANSFER_M, output_type="ndarray")
    walk_s = (np.linalg.norm(xy[pairs[:, 0]] - xy[pairs[:, 1]], axis=1) * WALK_DETOUR / WALK_MPS).astype(int)
    footpaths = [[] for _ in range(len(stops))]
    for (a, b), w in zip(pairs, walk_s):
        footpaths[a].append((b, w))
        footpaths[b].append((a, w))

    trips = read_gtfs("trips.txt", path=gtfs_path, usecols=["trip_id", "route_id", "service_id"])
    running = {day: services_on(day) | {"overnight_" + day.replace("-", "")} for day in days}
    day_trips = set(trips.loc[trips["service_id"].isin(set().union(*running.values())), "trip_id"])
    # stop_times is ~200 MB, so read it in pieces and keep only these days' trips
    columns = ["trip_id", "stop_id", "stop_sequence", "arrival_time", "departure_time", "pickup_type", "drop_off_type"]
    with zipfile.ZipFile(gtfs_path) as feed, feed.open("stop_times.txt") as file:
        st = pd.concat(c[c["trip_id"].isin(day_trips)] for c in pd.read_csv(file, dtype=str, usecols=columns, chunksize=1_000_000))
    st = st.dropna(subset=["arrival_time", "departure_time"])
    st = st[st["stop_id"].isin(index.index)]
    st["seq"] = st["stop_sequence"].astype(int)
    st = st.sort_values(["trip_id", "seq"])
    st["arr"], st["dep"] = _seconds(st["arrival_time"]), _seconds(st["departure_time"])
    # a trip that starts after 9:30 am can't be part of a trip arriving by 9 am
    first_dep = st.groupby("trip_id")["dep"].transform("min")
    st = st[first_dep < LAST_START_H * 3600]
    st["s"] = st["stop_id"].map(index)
    after = st.groupby("trip_id").shift(-1)
    conn = pd.DataFrame({"trip_id": st["trip_id"], "from_s": st["s"], "dep": st["dep"], "to_s": after["s"], "arr": after["arr"],
                         "board_ok": st["pickup_type"].fillna("0") != "1", "alight_ok": after["drop_off_type"].fillna("0") != "1"}).dropna(subset=["to_s"])
    conn = conn.merge(trips, on="trip_id")

    by_day = {}
    for day in days:
        c = conn[conn["service_id"].isin(running[day])].sort_values(["dep", "arr"]).reset_index(drop=True)
        c["t"] = pd.factorize(c["trip_id"])[0]
        # plain lists make the scan loop about 10x faster than indexing arrays
        by_day[day] = {"df": c[["route_id", "from_s", "to_s", "dep"]], "dep": c["dep"].tolist(), "arr": c["arr"].astype(int).tolist(),
                       "from": c["from_s"].astype(int).tolist(), "to": c["to_s"].astype(int).tolist(), "trip": c["t"].tolist(),
                       "board": c["board_ok"].tolist(), "alight": c["alight_ok"].tolist(), "n_trips": int(c["t"].max()) + 1, "deps": c["dep"].to_numpy()}
    return {"stops": stops, "xy": xy, "index": index, "tree": tree, "footpaths": footpaths, "days": by_day}


def earliest_trip(timetable, day, origin_xy, start_s, targets, max_s):
    """connection scan: earliest arrival at any target stop leaving the origin at start_s; returns (stop_id, arrival_s, legs) or None"""
    D, xy, footpaths = timetable["days"][day], timetable["xy"], timetable["footpaths"]
    best = [10**9] * len(xy)
    came_by = [None] * len(xy)
    # walk from the tract centroid to every stop within the 30 min walk cap
    for k in timetable["tree"].query_ball_point(origin_xy, MAX_WALK_S * WALK_MPS / WALK_DETOUR):
        best[k] = start_s + int(np.linalg.norm(xy[k] - origin_xy) * WALK_DETOUR / WALK_MPS)
        came_by[k] = ("walk_from_home",)
    # a stop at the airport may be within walking distance of the tract
    target_best = min(best[k] for k in targets)
    boarded = [-1] * D["n_trips"]
    dep, arr, frm, to, trip, can_board, can_alight = D["dep"], D["arr"], D["from"], D["to"], D["trip"], D["board"], D["alight"]
    end = start_s + max_s
    i, n = int(np.searchsorted(D["deps"], start_s)), len(dep)
    while i < n:
        d = dep[i]
        if d > end or d >= target_best:
            break
        t = trip[i]
        if boarded[t] < 0 and can_board[i] and best[frm[i]] + BOARD_SLACK_S <= d:
            boarded[t] = i
        if boarded[t] >= 0 and can_alight[i]:
            a, s = arr[i], to[i]
            if a < best[s]:
                best[s], came_by[s] = a, ("ride", boarded[t], i)
                if s in targets:
                    target_best = min(target_best, a)
                for s2, w in footpaths[s]:
                    if a + w < best[s2]:
                        best[s2], came_by[s2] = a + w, ("walk", s)
                        if s2 in targets:
                            target_best = min(target_best, a + w)
        i += 1
    if target_best > end:
        return None

    # follow the trip back from the airport stop to the tract
    stop = min(targets, key=lambda k: best[k])
    legs, cur, df, stop_ids = [], stop, D["df"], timetable["stops"]["stop_id"]
    while came_by[cur][0] != "walk_from_home":
        how = came_by[cur]
        if how[0] == "walk":
            cur = how[1]
            continue
        board, alight = df.iloc[how[1]], df.iloc[how[2]]
        legs.append((board["route_id"], stop_ids[int(board["from_s"])], stop_ids[int(alight["to_s"])], int(board["dep"]) // 60))
        cur = int(board["from_s"])
    return stop_ids[stop], best[stop], legs[::-1]


def fastest_routes(feasible, centroids, stops, timetable):
    """one route per tract, airport, day and departure time: the trip that arrives first within 3 h of leaving (the trips in transit_feasible_3h.csv)"""
    trips = feasible.dropna(subset=["transit_min"]).copy()
    # the five departures of the arrival map: 3 h before each shift start (1, 2, 3, 5 am) and before 9 am (6 am)
    trips["depart_hour"] = trips["shift_hour"] - MAX_TRIP_HOURS
    trips["start_min"] = trips["depart_hour"] * 60
    origins = centroids.to_crs(CRS).set_index("GEOID").geometry
    index = timetable["index"]
    targets = {code: {int(index[s]) for s in group["stop_id"] if s in index.index} for code, group in stops.groupby("code")}
    found = []
    for row in trips.itertuples():
        point = origins[row.GEOID]
        start = int(row.start_min * 60)
        trip = earliest_trip(timetable, row.day, np.array([point.x, point.y]), start, targets[row.code], MAX_TRIP_HOURS * 3600)
        if trip is None:
            found.append((None, None))
            continue
        _, arrival, legs = trip
        # legs are written route|board stop|alight stop|boarding minute, in order; "walk" if the airport is within walking distance
        found.append((round((arrival - start) / 60), " > ".join(f"{r}|{a}|{b}|{m}" for r, a, b, m in legs) or "walk"))
    trips["router_min"], trips["legs"] = [f[0] for f in found], [f[1] for f in found]
    return trips.rename(columns={"transit_min": "r5py_min"})[["GEOID", "code", "day", "depart_hour", "legs", "router_min", "r5py_min"]]


def load_fare_tables(gtfs_path=OVERNIGHT_GTFS_PATH):
    """the feed's GTFS-Fares v2 tables, cut down to an adult's single rides; clipper price where the agency sells one, else its ticket price"""
    products = read_gtfs("fare_products.txt", path=gtfs_path)
    products = products[products["rider_category_id"].fillna(RIDER).eq(RIDER) & products["duration_amount"].isna()]
    # capitol corridor and ACE only publish ticket (cash) prices
    rank = products["fare_media_id"].fillna(MEDIA).map({MEDIA: 0, "contactless": 1, "cash": 2}).fillna(3)
    products = products.assign(amount=products["amount"].astype(float), rank=rank).sort_values(["rank", "amount"])
    amount = products.drop_duplicates("fare_product_id").set_index("fare_product_id")["amount"]
    leg_rules = read_gtfs("fare_leg_rules.txt", path=gtfs_path)
    leg_rules = leg_rules[leg_rules["fare_product_id"].isin(amount.index)].assign(amount=lambda d: d["fare_product_id"].map(amount))
    # specific areas (a BART station) beat 'any', since the feed sets no rule_priority
    leg_rules["specific"] = (leg_rules["from_area_id"] != "any").astype(int) + (leg_rules["to_area_id"] != "any").astype(int)
    transfers = read_gtfs("fare_transfer_rules.txt", path=gtfs_path)
    # we apply the regional clipper credit ourselves, the same for every agency pair
    transfers = transfers[transfers["fare_product_id"] != FEED_CREDIT_PRODUCT]
    routes = read_gtfs("routes.txt", path=gtfs_path, usecols=["route_id", "agency_id", "network_id"]).set_index("route_id")
    agencies = read_gtfs("agency.txt", path=gtfs_path, usecols=["agency_id", "agency_name"]).set_index("agency_id")["agency_name"]
    return {"amount": amount, "leg_rules": leg_rules.sort_values(["specific", "amount"], ascending=[False, True]),
            "areas": read_gtfs("stop_areas.txt", path=gtfs_path).groupby("stop_id")["area_id"].apply(set), "transfers": transfers,
            "joins": set(map(tuple, read_gtfs("fare_leg_join_rules.txt", path=gtfs_path)[["from_network_id", "to_network_id"]].values)),
            "network": routes["network_id"], "agency": routes["agency_id"], "agency_name": agencies}


def _price_trip(legs, tables):
    """(leg fares, feed transfer discounts, clipper credit, agencies in order) for one trip's legs; None if a leg has no fare rule"""
    if not legs:
        # walked to the airport
        return 0.0, 0.0, 0.0, ["walk"]
    # rides in a row on BART, Caltrain, Golden Gate, SMART or Capitol Corridor are one fare (fare_leg_join_rules)
    fare_legs = []
    for route, board, alight, minute in legs:
        network = tables["network"].get(route)
        if fare_legs and (fare_legs[-1]["network"], network) in tables["joins"]:
            fare_legs[-1]["alight"] = alight
        else:
            fare_legs.append({"network": network, "agency": tables["agency"].get(route), "board": board, "alight": alight, "minute": minute})

    leg_total = feed_discount = credit = 0.0
    prev = None
    for leg in fare_legs:
        rules = tables["leg_rules"]
        rules = rules[(rules["network_id"] == leg["network"]) & rules["from_area_id"].isin(tables["areas"].get(leg["board"], {"any"}))
                      & rules["to_area_id"].isin(tables["areas"].get(leg["alight"], {"any"}))]
        if rules.empty:
            return None
        fare, group = rules["amount"].iloc[0], rules["leg_group_id"].iloc[0]
        leg_total += fare
        paid = fare
        if prev is not None:
            # the feed's own transfer rules: free or cheaper rides on the same agency (type 0 replaces this fare, type 1 adds to it)
            t = tables["transfers"]
            t = t[(t["from_leg_group_id"] == prev["group"]) & (t["to_leg_group_id"] == group)]
            t = t[t["duration_limit"].isna() | (leg["minute"] - prev["chain_start"] <= t["duration_limit"].astype(float) / 60)]
            if len(t):
                rule = t.iloc[0]
                product = tables["amount"].get(rule["fare_product_id"], 0.0)
                paid = product if rule["fare_transfer_type"] == "0" else product + fare
                feed_discount += paid - fare
            # regional clipper credit on a change of agency, never taking the fare below $0
            if leg["agency"] != prev["agency"] and leg["minute"] - prev["minute"] <= CLIPPER_TRANSFER_WINDOW_MIN:
                take = min(CLIPPER_TRANSFER_CREDIT, max(paid, 0.0))
                credit -= take
                paid -= take
        # the feed's transfer window runs from the first ride of a transfer chain
        chained = prev is not None and len(t) > 0
        prev = {"group": group, "agency": leg["agency"], "minute": leg["minute"], "chain_start": prev["chain_start"] if chained else leg["minute"]}
    names = [AGENCY_NAMES.get(leg["agency"], tables["agency_name"].get(leg["agency"], leg["agency"])) for leg in fare_legs]
    # BART to BART at a line change is one name
    names = [n for k, n in enumerate(names) if k == 0 or n != names[k - 1]]
    return leg_total, feed_discount, credit, names


def transit_fare(routes, tables):
    """one-way adult clipper fare for each trip's legs, split into its parts: full fare of each ride, the feed's transfer discounts and the regional clipper credit"""
    routes = routes.copy()
    priced = []
    for legs in routes["legs"]:
        if pd.isna(legs):
            priced.append(None)
            continue
        parsed = [] if legs == "walk" else [(r, a, b, int(m)) for r, a, b, m in (leg.split("|") for leg in legs.split(" > "))]
        priced.append(_price_trip(parsed, tables))
    routes["leg_fares"] = [p[0] if p else np.nan for p in priced]
    routes["transfer_discount"] = [p[1] if p else np.nan for p in priced]
    routes["clipper_credit"] = [p[2] if p else np.nan for p in priced]
    routes["route"] = [" > ".join(p[3]) if p else None for p in priced]
    routes["transit_fare"] = routes[["leg_fares", "transfer_discount", "clipper_credit"]].sum(axis=1, min_count=3).round(2)
    return routes


def transit_fares(feasible, centroids, stops):
    """legs and fare of each tract's trip to each airport at each of the arrival map's departure times; cached, delete the file to recompute"""
    if os.path.exists(TRANSIT_FARES_PATH):
        fares = pd.read_csv(TRANSIT_FARES_PATH, dtype={"GEOID": str})
    else:
        routes = fastest_routes(feasible, centroids, stops, load_timetable())
        fares = transit_fare(routes, load_fare_tables())
        fares = fares[["GEOID", "code", "day", "depart_hour", "transit_fare", "route", "legs", "router_min", "r5py_min", "leg_fares", "transfer_discount", "clipper_credit"]]
        fares.to_csv(TRANSIT_FARES_PATH, index=False)
    # logged on every run, cached or not, so the cleaning log always has them
    found = fares["router_min"].notna()
    log_step("transit_fares", "timetable search finds the trip", len(fares), found.sum(),
             "our timetable search (straight-line walks) finds no trip of 3 h or less that r5py found; fare stays blank")
    log_step("transit_fares", "has a fare rule for every ride", found.sum(), fares["transit_fare"].notna().sum(), "a ride on a network w/ no adult single-ride fare in the feed")
    off = (fares["router_min"] - fares["r5py_min"]).abs() > 5
    print(f"{off.sum():,} of {found.sum():,} found trips differ from r5py by more than 5 min; their cost uses router_min so time and fare describe the same trip")
    return fares

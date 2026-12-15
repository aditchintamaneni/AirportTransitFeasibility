# Airport Transit Feasibility

Can Bay Area airport workers get to SFO, OAK and SJC by transit in time for early shifts, and what does the alternative cost?

CP101 Fall 2026, Track B, Group 21. Adit Chintamaneni, Matthew Lee, Brandon Rush, Matthew Takagi.

Report site: https://aditchintamaneni.github.io/AirportTransitFeasibility/

## How to run our analysis

All of the processed data is in `data/processed`, so the figures notebook (`visualizations.ipynb`) runs on its own:

```bash
pip install -r requirements.txt
jupyter notebook visualizations.ipynb   # we ran all our analysis in VSCode
```

To run our entire process end-to-end (LODES airport workers -> airport stops -> transit times w/ r5py -> drive times w/ osmnx -> rideshare fares -> transit fares -> generalized cost -> cleaning log -> figures and maps), `main.ipynb` runs the two notebooks in order:

```bash
export KEY_511=your_token              # get one at https://511.org/open-data/token
export CENSUS_API_KEY=your_key         # free at https://api.census.gov/data/key_signup.html
jupyter notebook main.ipynb            # data_processing.ipynb took about ~25 min, 5 GB RAM locally
```

Before running it, download the Geofabrik extract to `data/raw/norcal-latest.osm.pbf` and run `git lfs pull` to obtain `data/processed/bay_area_drive.graphml`. The notebook downloads the rest.

## Data provenance (raw data)

`data/raw` is git-ignored. Rows marked auto are downloaded by the code on first run; rows not marked auto are obtained manually.

| data | source | saved as |
|---|---|---|
| Jobs by home and work block, 2023 | [LODES 8 CA origin-destination](https://lehd.ces.census.gov/data/lodes/LODES8/ca/od/ca_od_main_JT00_2023.csv.gz) (auto) | `data/raw/ca_lodes_jobs_2023.csv.gz` |
| 2020 census blocks, CA | [TIGER 2020](https://www2.census.gov/geo/tiger/TIGER2020/TABBLOCK20/tl_2020_06_tabblock20.zip) (auto) | `data/raw/ca_blocks_2020.zip` |
| 2020 census tracts, CA (shoreline-clipped, for maps) | [TIGER 2020 cartographic](https://www2.census.gov/geo/tiger/GENZ2020/shp/cb_2020_06_tract_500k.zip) (auto) | `data/raw/ca_tracts_2020_cartographic.zip` |
| Airport polygons | [TIGER 2020 area landmarks](https://www2.census.gov/geo/tiger/TIGER2020/AREALM/tl_2020_06_arealm.zip) (auto, filtered to SFO, OAK, SJC) | `data/raw/ca_landmarks_2020.zip` |
| Transit schedules, every Bay Area agency | [511 regional GTFS](https://511.org/open-data/transit) (auto w/ a free API token) | `data/raw/511_regional_gtfs.zip` |
| Streets, for walking to stops | [Geofabrik Northern California](https://download.geofabrik.de/north-america/us/california/norcal.html) OSM extract (manual) | `data/raw/norcal-latest.osm.pbf` |
| Median household income by tract, 2023 | [ACS 5-year B19013](https://api.census.gov/data/2023/acs/acs5) via the Census API (auto w/ a free API key) | `data/raw/acs_median_income_2023.csv` |
| Drive network | the extract above clipped to the 9 counties w/ `osmium extract`, loaded w/ `ox.graph_from_xml` (built once in the terminal) | `data/processed/bay_area_drive.graphml` (git LFS) |

Entered by hand: the Lyft rate cards for Nov 2026 (Silicon Valley from a Lyft driver's app, San Francisco from [getridewise.com](https://getridewise.com/us/california/san-francisco)) and the airport rideshare fees (SFO, OAK, SJC FY 2026/27 schedules) into `src/fares.py`, the 2026 bridge tolls into `src/network.py`, and the fleet fuel economy (BTS, 22.9 mpg) and our \$5.00/gallon gas price into `src/fares.py`.

## Data description (processed data)

| file | what it holds | made by |
|---|---|---|
| `airport_workers_by_tract.csv` | how many of each airport's 2023 LODES workers live in each home tract | `src/lodes.py`, `src/spatial.py` |
| `tract_centroids.gpkg`, `tract_centroids_4326.gpkg` | one population-weighted center point per tract, in EPSG:32610 and in lon/lat | `src/spatial.py` |
| `transit_feasible_3h.csv` | for each tract, airport, day and shift start (4, 5, 6, 8 am, plus 9 am as the latest arrival tracked), the transit minutes when the trip leaves 3 hours before the shift at the earliest; blank if no trip of 3 hours or less makes the shift | `src/transit.py` |
| `transit_earliest_arrival_3h.csv` | for each tract, airport and day, the earliest arrival across those shift-timed trips; blank if no 3 hour trip arrives by 9 am. Used by every arrival figure | `src/transit.py` |
| `transit_trip_times.csv` | for each tract and airport, the median transit trip time for departures between 4 and 5 am and between 7 and 8 am | `src/transit.py` |
| `drive_times.csv` | for each tract and airport, free-flow drive minutes, route miles, the bridge toll paid and which bridges the route crosses | `src/network.py` |
| `transit_vs_drive.csv` | the transit and drive minutes above side by side, for the comparison charts | `data_processing.ipynb` |
| `quoted_fares.csv` | the 120 tracts sampled for app quotes, w/ the 119 UberX upfront prices collected on Saturday Dec 12, 2026 (4:57 to 5:37 pm) | `src/fares.py` |
| `tract_airport_fares.csv` | the rideshare fare for every tract and airport from the regression on those quotes (price net of airport fee and toll on miles, a Santa Clara per-mile term and the airport), w/ the rate card fare beside it; `outputs/fare_regression_summary.txt` has the fit | `src/fares.py` |
| `bay_area_drive.graphml` | the 9-county drive network (git LFS, 830 MB) | locally via CLI |
| `transit_fares.csv` | for each tract, airport, day and departure hour (1, 2, 3, 5, 6 am): the fastest timetable route of 3 h or less, its legs, and its adult Clipper fare from the 511 GTFS-Fares v2 tables w/ the regional Clipper transfer credit | `src/transit_fares.py` |
| `generalized_cost.csv` | for each tract, airport, mode (transit, rideshare, own car) and day: one-way money and minutes, generalized cost C = M + VOT x T valuing time at a flat $20 an hour and at 0.5 x hourly median household income, the time part alone, and a year of commuting as a share of median household income; transit money stays blank until `transit_fares.csv` exists | `src/cost.py` |
| `outputs/burden_by_earnings.csv` | a year of commuting by each mode as a share of a worker's own earnings, by airport and LODES earnings band (Wednesday) | `src/cost.py` |
| `outputs/cleaning_log.csv` | rows before and after every filter in the pipeline, w/ the reason | `src/config.py` |
| `outputs/maps/earliest_arrival.html` | one page w/ airport and day buttons that switches between the six maps below | `visualizations.ipynb` |
| `outputs/maps/earliest_arrival_<airport>_<day>.html` | interactive map per airport and day: tracts raised by the airport's workers, colored by the earliest transit arrival with a trip of 3 hours or less | `visualizations.ipynb` |
| `outputs/maps/shift_slider.html`, `shift_slider_<airport>.html` | interactive map per airport w/ a play button and slider over the 4, 5, 6 and 8 am shift starts: tracts w/ a transit trip of 3 hours or less that arrives by the shift | `visualizations.ipynb` |
| `outputs/maps/generalized_cost.html` | switcher page over `generalized_cost_<airport>_<flat|income>.html`: lonboard maps, tracts raised by the airport's workers and colored by transit's generalized cost minus the rideshare's (blue transit cheaper, orange rideshare cheaper) at a flat $20 an hour or half of tract median income, Wednesday | `visualizations.ipynb` |
| `outputs/transit_reach_within_minutes.csv` | share of tracts and workers w/ a transit trip of at most 30, 60 or 90 minutes, by airport and departure window | `visualizations.ipynb` |
| `511_gtfs_overnight.zip` | the 511 feed w/ the night before's after-midnight trips copied onto each day (git-ignored, rebuilt each run) | `src/transit.py` |

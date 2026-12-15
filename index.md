---
layout: default
title: Can You Get to the Airport by Transit?
subtitle: Across the nine-county San Francisco Bay Area, which census tracts allow airport workers to reach SFO, OAK and SJC by public transit at the hours airport shifts begin, and for the tracts that cannot, what does the alternative cost in both time and money?
authors: Adit Chintamaneni, Matthew Lee, Brandon Rush, Matthew Takagi
repo: https://github.com/aditchintamaneni/AirportTransitFeasibility
---

## 1. Project Introduction {#introduction}

In addition to the over 70 million passengers that travel through the three Bay Area airports yearly, over 22,000 people work at one of SFO, OAK, and SJC, with many of whom starting or ending their shifts before the first or after the last public transit services. Before Measure RTM passed in November 2026, BART was faced with the possibility of closing 15 stations, including the Oakland Airport Connector, a service responsible for transporting over 374,000 people in 2025. Because travelers and airport workers commute to three fixed places at hours when most of the Bay Area network is asleep, this page is for the planners and advocates needing to decide which parts of Bay Area public transit infrastructure should be prioritized in the off-peak and night hours. 

With this context in mind, the question and scope we formulated to guide our research is as follows:
**Across the nine-county San Francisco Bay Area, which census tracts allow airport workers to reach San Francisco International Airport (SFO), Oakland San Francisco Bay Airport (OAK) and San José Mineta International Airport (SJC) by public transit at the hours airport shifts begin and early morning flights depart, and for the tracts that cannot, what does the alternative cost in both time and money?**
- Geography: all 1,763 populated tracts in the nine counties.
- Population: the 18,630 airport workers that LODES places in those tracts. 
- Timeframe: one weekday (Wednesday, October 28, 2026) and one Sunday (November 8, 2026) on the current 511 regional schedule.

Before proceeding, it must be emphasized that this project focuses on feasibility more than accessibility: for each tract and airport, can you arrive by 4, 5, 6 or 8AM with a trip of 3 hours or less? Because LODES data contains no shift times, we've directed our analysis around four selected times: 4AM and 5AM for the security, ramp, catering and cleaning jobs that staff up before the first flight bank at 5:30-6AM, 6AM for the morning peak, and 8AM for the typical "9-5" hours. Our unit is the census tract, collapsed to one population-weighted point. Blocks would show more variation inside large suburban tracts; counties would hide the pre-dawn gap in averages. The shares below depend on that choice (the modifiable areal unit problem), so the maps show every tract.

## 2. Data Sources and Data Cleaning/EDA {#data}

The relevant totals from our data are 82 airport blocks, 18,630 workers, 47 airport stops and 1,763 tracts. Every step from our data cleaning and analysis has logged relevant counts from different stages to [`outputs/cleaning_log.csv`](outputs/cleaning_log.csv); the full list is there and in the README.

| Dataset | What we kept from the data |
|---|---|
| Census blocks and area landmarks, TIGER 2020 | 82,210 of 519,723 California blocks (the nine counties); the 3 airport polygons of 8,110 landmarks; the 82 blocks inside one, which define an airport job |
| LODES 2023 origin–destination | 19,631 of 16.2 million records with an airport workplace; 4,072 of 22,702 workers dropped as living outside the nine counties; 18,630 remain (11,646 SFO, 3,067 OAK, 3,917 SJC) |
| 511 regional GTFS | 19,802 boardable stops of 21,671; 47 airport stops after dropping 2 Caltrain platforms still a bus ride from SJC's terminal; 869 and 843 overnight trips copied onto each study day, since r5py runs one day's schedule |
| OpenStreetMap roads (Geofabrik) | 1,267,864 of 1,749,823 segments (public, drivable) and the largest strongly connected component, 539,070 of 729,478 nodes |
| Rideshare fares | Lyft rate cards available to drivers, airport fees and 2026 toll data; then 119 UberX app quotes for a 120-tract sample |
| Transit fares and income | the feed's GTFS-Fares v2 tables, adult Clipper: 18,868 of 19,056 routed trips priced; 2023 ACS 5-year median household income for 1,748 of 1,772 tracts, blanks kept |

**Dark data (and other limitations of our data):** 
- *Known missing* (DD-Type 1): LODES places about 13,700 jobs at SFO against the airport's own 30,000+. This  is because contractors are coded to their employer's address, so the subset of outsourced, low-wage workers isn't well-represented in our analysis. 
- *Missing what matters* (DD-Type 5): as mentioned previously, we do not have shift time data, and the 4, 5, 6 and 8AM times are our choices, so we cannot say how many workers are stranded, only where a worker with that start could live. If early starts are rarer than the grid implies, then our analysis overstates the problem's size; if they fall mostly on the lowest-paid jobs, as the job types suggest, then we understate the burden on them. 
- *Some cases only* (DD-Type 3): we only analyze two schedule days, during a very specific time of day.
- *Measurement* (DD-Type 10): we use timetable times reflected in the data, not observed trips. As such, we may overstate how well transit serves the workers who depend on it the most.

## 3. Our Methods {#methods}

Projected CRS: **EPSG:32610** (UTM zone 10N, metres). Every spatial join and centroid is computed in it; the nine counties sit inside zone 10, so distances are accurate to well under a percent. r5py and OSMnx only accept lon/lat (EPSG:4326), so centroids and airport stops are reprojected just before routing. `data_processing.ipynb` runs the steps below in order (about 25 minutes), `visualizations.ipynb` reads only the processed tables, and `main.ipynb` runs both.

1. **Airport Jobs:** We performed a spatial join (point in polygon, inner: 82,210 block points to 3 airport polygons, 82 matched) to get the airport blocks, then an attribute join of those block IDs to LODES workplace blocks. Then, we aggregated workers and earnings bands by airport and home tract. These joins are used in nearly every part of the steps that follow.
2. **Tract Centroids, Airport Stops:** This is a population-weighted mean of each tract's block points, so the origin sits where people live. We spatial joined boardable stops within the airport polygons (19,802 points to 3 polygons, 49 matched), except for the two Santa Clara points not in the immediate vicinity (walking distance) of SJC.
3. **Earliest Arrival:** r5py builds one network from the OSM streets and the GTFS feed with overnight trips added. r5py wraps Conveyal's R5 routing engine, used in transit accessibility research, reading the timetable and then finding the fastest trip from each point at a departure time, including the walk to the stop, the wait and transfers. We used it because most airport trips need a transfer, and checked it against a printed schedule (Downtown Berkeley BART to SFO, 58 minutes). For each study day and shift combination, we asked for the travel time from all 1,763 centroids to all 47 airport stops, leaving 3 hours before the shift, with a 30-minute walk cap and a 3-hour total travel time limit; a tract makes the shift if the trip arrives in time. Joined to the worker table, this gives a share of tracts and a share of workers per shift.
4. **Trip Length:** We calculated median travel time over a one-hour departure window (4–5AM and 7–8AM, Wednesday), since an earliest-arrival trip could possibly include a long wait.
5. **Drive Time, Distance, and Tolls:** We used OSMnx speeds on the cleaned graph, after performing one Dijkstra search from each terminal to give every tract's fastest free-flow route, its miles and its bridge crossings in the tolled direction. For the 7–8AM comparison, we scaled free-flow minutes by the 2024 Travel Time Index: 1.55 San Francisco–Oakland, 1.44 San José (2025 TTI Urban Mobility Report).
6. **Rideshare Fares:** We referenced both Lyft's rate cards (available privately to drivers) and collected 119 UberX prices, separating costs into base + per-mile + per-minute + service fee + airport fee + tolls. Then, we performed OLS on the quoted costs, net of airport fee and toll (R² 0.85, mean error $8.60). According to this model, time in minutes correlates 0.99 with miles and, as such, are left out. To an extent, the model takes into account surge pricing.
7. **Transit Fares:** Each trip is rebuilt from the timetable with our own connection scan (within 5 minutes of r5py on 89% of trips) and priced from the feed's fare tables, including BART station pairs, Caltrain zones, flat bus fares, transfer rules and the $2.85 Clipper transfer credit.
8. **Generalized Cost/Burden:** Cost = money + value of time × minutes for transit, rideshare and own car (gas mileage and prices standardized at 22.9 mpg and $5.00 a gallon plus tolls, excluding parking costs), valuing time at a flat $20 an hour and at half the tract's hourly median household income (USDOT guidance), the two definitions in our proposal. Burden is a year of commuting (2 × 250 trips) over income, against the tract's median and, as suggested in our midterm feedback, against the worker's own LODES earnings band ($15,000, $27,500, $40,000 a year).

## 4. Our Results {#results}

### Where Workers Live (Fig. 1) {#res-workers}

OAK and SJC workers live close to their respective workplaces (54% in Alameda County, 66% in Santa Clara County); SFO's workers are more spread out, with 20% in Alameda County, the one large flow that must cross the Bay. Only 6 to 12% earn $1,250 a month or less.

![Home county of each airport's workers](outputs/midterm_submission/airport_worker_home_counties.png)
**Figure 1.** Home county of each airport's Bay Area workers (LODES 2023); the airport's own county is highlighted. Here because it explains the rest: SFO's cross-Bay flow is why tolls and long trips land on SFO's workers.
{: .caption}

### Transit Before Dawn (Fig. 2, Maps A and B, Fig. 3) {#res-transit}

Weekday coverage is fine by 8AM, but it collapses before it. Our analysis shows that 69–75% of tracts (86–87% of workers) can get to work by 8AM, and for a 4AM start, SFO is reachable from 30% of tracts (48% of workers), OAK from 25% (43%) and SJC from 5% (14%). Waiting until 5AM barely helps: what runs at 4AM is merely the services that ran all night (MUNI Owl All-Nighter services, AC Transit's All Nighter service, SamTrans OWL services and VTA Route 22). There exists another gap on Sundays, where by 8AM, only 21–38% of tracts and 56–60% of workers can arrive. These are tract shares weighted by workers; in other words, someone in a blue tract may live at its far edge and miss the bus the centroid catches (the ecological fallacy).

![Earliest transit arrival by tract](outputs/midterm_submission/earliest_arrival_map.png)
**Figure 2.** Earliest transit arrival at each airport by tract with a trip of 3 hours or less, Wednesday Oct 28 and Sunday Nov 8, 2026 (511 GTFS, r5py). Gray tracts signify that there is no trip arriving by 9AM. Classes are the shift starts themselves, so a color means "makes this shift." 
{: .caption}

<div class="panel" markdown="1">
**Map A: Earliest arrival (interactive)** ([open in a new tab ↗](outputs/maps/earliest_arrival.html){: target="_blank" rel="noopener"}) Same data and classes as Figure 2, where height is the airport's workers in the tract. Hover for arrival time, trip length, drive times and fare. Use the buttons to switch the airport and day.

<iframe src="outputs/maps/earliest_arrival.html"></iframe>

**Map B: Who can make each shift.** ([open in a new tab ↗](outputs/maps/shift_slider.html){: target="_blank" rel="noopener"}) Press play to step through the 4, 5, 6 and 8AM start times. Blue tracts have a 3-hour-or-less trip arriving by the shift, and each frame states the share of workers who can make it and what changed. Use the buttons to switch the airport

<iframe src="outputs/maps/shift_slider.html"></iframe>
</div>

![Share of workers reaching each airport by hour](outputs/midterm_submission/reach_by_hour.png)
**Figure 3.** Share of each airport's workers whose home tract can reach it by transit by each shift start, Wednesday vs. Sunday (LODES 2023, 511 GTFS, r5py). 
{: .caption}

### How Fast is Transit? Does it Exist? (Fig. 4) {#res-time}

Under 3% of workers at any airport are within 30 minutes, 25–45% within 60, and the median trip leaving 7–8AM is 102–111 minutes, three times the 33–42 minute free-flow drive, or 2.1–2.3 times a rush-hour drive. Leaving between 4 and 5AM, just 30–37% of tracts have no trip within three hours.

![Transit vs drive time](outputs/midterm_submission/transit_vs_drive.png)
**Figure 4.** How many times longer the typical transit trip (median, over a one-hour departure window) takes than free-flow driving, for every tract, by airport and window. The gray text gives the share of tracts with no transit trip within three hours. 
{: .caption}

### Money, then Money and Time (Map C) {#res-cost}

The worker-weighted one-way rideshare fare is $59 to SFO, $56 to OAK and $44 to SJC before surge, and 36% of SFO's workers would cross a toll bridge. Transit money is $4–7, and the cheapest trips are the ones almost nobody can take: the all-nighter bus services at $2.50–2.85 before 3AM, $11.60–13.45 once the first BART and Caltrain services of the day depart.

Taking into consideration the cost of time has a significant impact on our analysis. On the same tracts, at $20 an hour, a one-way transit trip costs $41–46, compared to $45–60 by rideshare and $10–14 by own car; at half of median income, transit's long trips make it $64–75, noticeably more than a rideshare at $50–64. Transit beats a rideshare all-in in 90% of tracts at $20 an hour and 53% at half income. In burden terms, a year of rideshare commuting is 129–186% of earnings in the lowest LODES band and 49–66% in the top; transit is 14–24% and 5–9%, own car 12–25% and 4–8%. Against tract median income, rideshare is 15–25%, so the tract denominator understates the burden on exactly the workers without a car.

<div class="panel" markdown="1">
**Map C: Where transit beats rideshare.** ([open in a new tab ↗](outputs/maps/generalized_cost.html){: target="_blank" rel="noopener"}) Colors signify transit's generalized cost minus rideshare's. It is blue where transit is cheaper once its time is priced, orange where the rideshare is, and gray where no 3-hour trip exists. Height signifies workers, as it did in Map A. Flipping the value of time to half of income shows the orange spreading out from the airports. Fixed $20 classes, not quantiles, so both pages share one legend. Hover for every mode's fare, minutes, cost and burden.

<iframe src="outputs/maps/generalized_cost.html"></iframe>
</div>

## 5. Research Limitations, Future Work {#limitations}

Much of the following points have been discussed above, but are summarized cohesively here as a further word of caution.
- Our project does not fully consider accessibility. A tract that "makes" a 6AM shift may do so by one bus line and a two-hour trip. Similarly, shift ends are not analyzed or modeled.
- Our worker data is incomplete; since LODES misses contractors and has no shift times, the start times are ones we chose. Data from employee rosters or Clipper tap-in/out times at airport stations would fix this, but we had neither.
- We only analyzed transit schedules on two days, from one centroid per tract, ending at the airport stop; because of this, unexpected delays or the possibility of missed connections weren't taken into account. Furthermore, other travel times from methods such as SFO's AirTrain and the Oakland Airport Connector are not counted. 
- Estimates for driving costs are floors. Drive times are free-flow except where scaled, parking costs are omitted, and the fare regression is fit to a sample that we collected, so the level may differ while the distance slope should hold.
- Income is the tract's, not the worker's, in the generalized cost and Map C. The Equity Priority Communities split from our proposal was not incorporated into our work.
- **Future work:** incorporating observed vehicle positions, a latest-departure measure for shift ends, quotes collected at a wider collection of hours and days, and employer records of where contractors work. Perhaps more of an emphasis on travelers and tourists, where they come from and where they need to go.

## 6. AI Disclosure {#ai}

Large language models were used sparingly to assist with data cleaning and processing, with careful supervision and review at every important stage of the project. Additionally, artificial intelligence was used to automate the process of collecting rideshare estimates at different times and days of the week, inputting origin and destination locations into an open Uber or Lyft tab and writing the observed cost into a dataset. As per CP101 class guidelines, we made sure to understand every line of code that artificial intelligence wrote for us.

## 7. Reproducibility {#reproducibility}

`src/` holds one module per step (`config.py` for paths, CRS and the cleaning log; `lodes.py`, `spatial.py`, `transit.py`, `transit_fares.py`, `network.py`, `fares.py`, `cost.py`). `data_processing.ipynb` makes every table in `data/processed`; `visualizations.ipynb` makes every figure in `outputs` and every map in `outputs/maps`; `main.ipynb` runs both. `pip install -r requirements.txt` (pinned versions), set `KEY_511` and `CENSUS_API_KEY` (both free), then run `main.ipynb`. Raw data downloads itself except the Geofabrik Northern California extract (`data/raw/norcal-latest.osm.pbf`) and the 830 MB drive graph (`git lfs pull`). The README lists every raw source with its URL and every processed file with what it holds; all paths are relative to the repository root.

---
title: Home
---

# Airport Transit Feasibility

### Which Bay Area neighborhoods can reach SFO, OAK, and SJC, at which hours, and at what cost?

**Authors:** Adit Chintamaneni, Matthew Lee, Brandon Rush, Matthew Takagi

---

## Table of Contents

- [Research Question](#research-question)
- [Data Sources](#data-sources)
- [Methodology](#methodology)
- [Results](#results)
- [Discussion](#discussion)
- [Limitations](#limitations)
- [Conclusion](#conclusion)
- [Code and Data](#code-and-data)

---

## Research Question

Across the nine-county San Francisco Bay Area, which census tracts allow airport workers to reach San Francisco (SFO), San Jose (SJC), and Oakland (OAK) international airports by public transportation at the hours airport shifts begin?

For workers who cannot reach their airport by transit, what is the alternative cost in time and money?

We examine both weekday and Sunday transit schedules to understand how transportation feasibility changes throughout the week.

---

## Data Sources

| Dataset | Purpose |
|---|---|
| Census TIGER 2020 | Census blocks, tracts, and airport boundaries |
| LODES 2023 | Airport worker residential locations and earnings |
| 511 Regional GTFS | Public transit routes, stops, and schedules |
| OpenStreetMap | Driving and walking networks |
| Uber and Lyft | Lyft's two rate regions and 119 upfront quotes for the rideshare regression |
| Airport fee schedules and bridge tolls | Drop-off fees and tolled bridge crossings added back onto the predicted fare |
| Local Transit Fare Tables | Published adult Clipper fares |

### Data Cleaning

- Retained 82,210 census blocks within the nine-county Bay Area.
- Identified 82 census blocks located within airport boundaries.
- Identified 18,630 airport workers residing within the Bay Area.
- Retained 1,763 populated census tracts.
- Retained 19,802 boardable public transit stops.
- Identified 47 eligible airport transit stops.
- Selected Wednesday, October 28, and Sunday, November 8, 2026, as representative study days.

[View the data cleaning log](outputs/cleaning_log.csv)

---

## Methodology

### 1. Airport Worker Locations

We identified census blocks within airport boundaries and joined them with LODES employment data. Workers were aggregated by their residential census tract and destination airport, along with their earnings bands.

### 2. Census Tract Centroids

We calculated population-weighted centroids for each census tract to represent approximate worker residential locations.

Spatial operations were performed using EPSG:32610, with coordinates reprojected to EPSG:4326 for routing.

### 3. Public Transit Feasibility

Using r5py, OpenStreetMap, and regional GTFS schedules, we calculated the earliest possible airport arrival for workers departing at 2 AM.

We limited walking time to 30 minutes and total travel time to seven hours.

We examined four hypothetical shift start times:

- 4 AM
- 5 AM
- 6 AM
- 8 AM

A commute is considered feasible for a given shift if the modeled arrival time is no later than the shift start time.

### 4. Transit Travel Times

We calculated median transit travel times for two weekday departure windows:

- 4–5 AM
- 7–8 AM

This allows us to evaluate not only whether workers can reach an airport, but also how reasonable their commute is.

### 5. Driving Times and Costs

We used OSMnx and Dijkstra's algorithm to calculate the fastest free-flow driving routes from census tract centroids to each airport.

We calculated driving distances, travel times, and applicable bridge tolls.

Employee parking costs are excluded from the baseline analysis because some airport workers receive employer-provided parking, and parking arrangements vary by employer.

### 6. Rideshare Fares

We routed the fastest free-flow drive from each tract centroid to each terminal and recorded miles, minutes, and any bridge toll charged in the tolled direction. Airport drop-off fees are $6.00 at SFO, $3.70 at OAK, and $4.00 at SJC.

The reported fare comes from a rideshare regression that incorporates both Uber and Lyft. Lyft's two published rate regions, Santa Clara and the rest of the Bay, set the per-mile structure. The regression is fit to 119 upfront quotes, collected for the same weekday morning window as the transit and drive times. The sample is 40 tracts per airport, four from each distance decile, drawn in proportion to the number of that airport's workers living there. One sampled tract, on a trail in Dougherty Valley, had no quote and is filled in by the fit.

![Quote sample](outputs/quote_sample_map.png)

*The 120 tracts in the rideshare quote sample. One SJC tract is still open because the pickup would not snap.*

The rideshare regression is fit to the quoted price after subtracting the airport fee and the toll. Those two charges are added back after the prediction, so their coefficients are not estimated. Free-flow minutes are left out because they correlate 0.99 with miles. Santa Clara origins get their own per-mile rate, matching Lyft's two rate regions.

Outside Santa Clara the fit is about $1.60 per mile, from an Oakland intercept of about $19. Santa Clara origins start about $12 higher and rise about $1.25 per mile. San Jose trips are about $16 lower than Oakland trips of the same length. San Francisco is not distinguishable from Oakland once miles are accounted for. The model explains 85% of the variation in the 119 quotes (adjusted R² 0.84) and misses a quote by $9 on average.

![Quoted price minus fitted fare](outputs/fare_model_residuals.png)

*Rideshare quotes follow miles, with an average miss of $9. Airport fee and toll are added back after the regression. The largest misses are Marin pickups, above the line.*

### 7. Public Transit Fares

For each airport, we selected the ten census tracts with the largest airport worker populations among those with available transit during the 7–8 AM departure window.

We assigned published adult Clipper fares from the local transit agencies serving each airport to construct a simplified local-bus fare scenario.

These fares are not calculated from individual transit itineraries.

---

## Results

### Where Airport Workers Live

Oakland and San Jose airport workers tend to live relatively close to their respective airports, while San Francisco airport workers are more geographically dispersed.

| Airport | Main Residential Counties |
|---|---|
| OAK | Alameda County (54%) |
| SJC | Santa Clara County (66%) |
| SFO | San Mateo (35%), San Francisco (20%), Alameda (20%) |

The proportion of workers in the lowest monthly earnings band ($1,250 or less) also varies across airports.

| Airport | Workers Earning $1,250 or Less per Month |
|---|---:|
| SFO | 6% |
| OAK | 9% |
| SJC | 12% |

---

### Early Morning Transit Feasibility

Public transportation coverage is substantially weaker during early morning hours.

| Airport | Tracts Reaching Airport by 4 AM | Workers Reaching Airport by 4 AM |
|---|---:|---:|
| SFO | 18% | 38% |
| OAK | 13% | 28% |
| SJC | 2% | 3% |

![Earliest transit arrival by home tract](outputs/midterm_submission/earliest_arrival_map.png)

*Figure 1. Earliest modeled transit arrival by residential census tract.*

San Jose has particularly limited early morning transit feasibility, with only 3% of modeled workers able to arrive by 4 AM.

By 8 AM on weekdays, approximately 87–88% of modeled workers can reach their respective airports. On Sundays, this percentage decreases to approximately 62–64%.

![Share of airport workers reachable by transit](outputs/midterm_submission/reach_by_hour.png)

*Figure 2. Share of airport workers reachable by public transit across the modeled hours.*

Weekday and Sunday coverage differ relatively little before 6 AM, but the difference becomes much larger later in the morning.

These results demonstrate the importance of transit operating hours for airport employees.

---

### Transit Compared to Driving

Public transportation generally requires substantially more travel time than driving.

For departures between 4 AM and 5 AM:

- Median tract-level transit travel times range from 111 to 121 minutes.
- Median free-flow driving times range from 33 to 42 minutes.
- Transit takes approximately three to four times as long as driving.
- Approximately 30–37% of tracts have no modeled transit trip within three hours.

![Transit vs. driving time](outputs/midterm_submission/transit_vs_drive.png)

*Figure 3. Comparison of public transit and free-flow driving travel times.*

For departures between 7 AM and 8 AM:

| Airport | Workers Within 60 Minutes by Transit |
|---|---:|
| SFO | 45% |
| OAK | 33% |
| SJC | 25% |

Approximately 60% of modeled workers at each airport can reach their destination within 90 minutes during this departure window.

Even when public transportation is available, long travel times may make it an impractical option for some workers.

---

### Rideshare Costs

The predicted rideshare fare is what a worker would pay for a one-way trip from the home tract to the terminal, including the airport fee and any toll.

| Airport | Workers | Median one-way fare | Round trip above a low-wage day |
|---|---:|---:|---:|
| SFO | 11,646 | $45 | 92% |
| OAK | 3,067 | $53 | 98% |
| SJC | 3,917 | $33 | 70% |

The medians are weighted by 2023 LODES workers. A low-wage day is the bottom earnings band, $1,250 a month spread over 260 work days, about $58. A round trip costs more than that day when the one-way fare is above about $29. Worker-weighted means are higher than the medians, at $59 for SFO, $57 for OAK, and $46 for SJC, because long trips pull the average up.

![Share of workers by one-way fare](outputs/worker_fare_distribution.png)

*Figure 4. Share of each airport's workers by the one-way rideshare fare from their home tract.*

About 36% of SFO workers would cross a toll bridge. Almost no OAK or SJC workers would.

Across tracts, the median predicted fare is $77 to SFO, $72 to OAK, and $75 to SJC. A fare under $40 reaches about 10 miles from OAK and SFO, and about 20 miles from SJC. Napa and Sonoma tract medians are over $100.

![Predicted fare by tract](outputs/fare_maps.png)

*Figure 5. One-way rideshare fare from each tract centroid to the terminal. The star is the terminal.*

Workers who live next to their own airport average about $30 to $40 one way. Workers in Solano, Napa, and Sonoma average about $100 to $170.

![Mean fare by home county](outputs/fare_components_by_county.png)

*Figure 6. Worker-weighted mean predicted rideshare fare by home county.*

The fitted fare rises about $1.60 a mile. Santa Clara origins are fit at about $1.25 a mile, with a higher starting fare. The 119 quotes scatter around that line.

![Fare against distance](outputs/fare_vs_distance.png)

*Figure 7. Predicted rideshare fare against route distance. Crosses are the collected quotes.*

On trips of 10 miles or less, the airport fee and toll together are about 14% of the predicted fare. On trips of 40 miles or more, they are about 5%.

---

### Public Transit Fares

Under our simplified local-bus fare scenario:

| Airport | Transit Agency | One-Way Fare | Round-Trip Fare | Monthly Cost |
|---|---|---:|---:|---:|
| SFO | SamTrans | $2.05 | $4.10 | $90.20 |
| OAK | AC Transit | $2.75 | $5.50 | $121.00 |
| SJC | VTA | $2.50 | $5.00 | $110.00 |

Monthly costs assume 22 working days per month and equal outbound and return fares.

The following table compares that local-bus fare with the worker-weighted median from the rideshare regression.

| Airport | Local Bus Fare Scenario | Median rideshare fare |
|---|---:|---:|
| SFO | $2.05 | $45 |
| OAK | $2.75 | $53 |
| SJC | $2.50 | $33 |

These figures illustrate the potential monetary advantage of public transportation. However, the local-bus fares are scenario inputs and do not necessarily represent the actual fares or available itineraries for individual workers.

Although public transportation can be considerably less expensive than a rideshare trip, its affordability is only useful when workers can reach their airport in time.

**Fare Sources:**

- [AC Transit](https://www.actransit.org/fares)
- [SamTrans](https://www.samtrans.com/fares)
- [VTA](https://www.vta.org/go/fares)

---

## Discussion

Our findings highlight a trade-off between commuting time, transportation availability, and monetary cost.

Public transportation offers relatively inexpensive commuting options under the local-bus fare scenario. However, limited early morning service prevents many modeled airport workers from reaching their workplaces on time.

Driving offers shorter modeled travel times. For workers without a car, the predicted rideshare round trip costs more than a day of pay in the lowest earnings band for 92% of SFO workers, 98% of OAK workers, and 70% of SJC workers.

The differences between weekday and Sunday coverage also demonstrate the importance of considering operating schedules when evaluating transportation feasibility.

These findings suggest that transportation challenges for airport workers cannot be understood solely through geographic distance. Transit operating hours, service frequency, and financial costs must also be considered.

---

## Limitations

- LODES employment data does not capture the entire airport workforce.
- Actual employee shift times are unavailable, so hypothetical shift start times are used.
- Transit schedules are evaluated on one Wednesday and one Sunday and may not reflect other weekdays, weekends, or holidays.
- Population-weighted census tract centroids approximate residential locations rather than individual addresses.
- Transit feasibility assumes that workers can depart as early as 2 AM.
- Driving times assume free-flow traffic and do not account for congestion.
- Employee parking costs are excluded, potentially underestimating driving expenses for workers who pay for parking.
- Rideshare fares come from a regression fit to 119 upfront quotes, collected for the same weekday morning as the transit and drive times. The model incorporates Uber and Lyft. The linear miles fit misses Marin pickups by the most, and one sampled tract had no quote.
- Public transit fares represent a simplified local-bus scenario rather than itinerary-specific costs.
- The selected fare-sample tracts are not necessarily representative of the entire airport workforce.
- Our study focuses on transportation feasibility to specific destinations rather than broader accessibility.

---

## Conclusion

Public transportation feasibility for Bay Area airport workers varies substantially by airport, departure time, and day of the week.

Early morning workers face particularly limited transportation options, with San Jose experiencing the weakest modeled coverage for 4 AM shifts.

While local public transportation fares are relatively inexpensive, limited service and long travel times can make transit impractical. The rideshare alternative costs most workers more than a low-wage day for the round trip, and workers in Solano, Napa, and Sonoma average about $100 to $170 one way.

Our findings suggest that improving early morning and weekend transit service could benefit airport workers who depend on public transportation.

---

## Code and Data

Our analysis is available through the following notebooks and datasets.

### Notebooks

- [Data Processing Notebook](https://github.com/aditchintamaneni/AirportTransitFeasibility/blob/main/data_processing.ipynb)
- [Visualizations Notebook](https://github.com/aditchintamaneni/AirportTransitFeasibility/blob/main/visualizations.ipynb)
- [Rideshare Fare Model](fare_model.ipynb)
- [Rideshare Fare Figures](fare_visualizations.ipynb)

### Processed Data

- [Airport Worker Data](data/processed/airport_workers_by_tract.csv)
- [Transit Earliest Arrival](data/processed/transit_earliest_arrival.csv)
- [Transit Travel Times](data/processed/transit_trip_times.csv)
- [Driving Times](data/processed/drive_times.csv)
- [Transit vs. Driving](data/processed/transit_vs_drive.csv)
- [Rideshare Quotes](data/processed/fare_quotes.csv)
- [Predicted Rideshare Fares](data/processed/tract_airport_fares.csv)
- [Data Cleaning Log](outputs/cleaning_log.csv)

### Original Data Sources

- [U.S. Census TIGER/Line Shapefiles](https://www.census.gov/geographies/mapping-files/time-series/geo/tiger-line-file.html)
- [LODES Employment Data](https://lehd.ces.census.gov/data/)
- [511 Regional Transit Data](https://511.org/open-data/transit)
- [OpenStreetMap](https://www.openstreetmap.org/)
- [Geofabrik OpenStreetMap Downloads](https://download.geofabrik.de/)

---

[View the full GitHub repository](https://github.com/aditchintamaneni/AirportTransitFeasibility)

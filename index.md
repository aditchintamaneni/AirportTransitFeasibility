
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
| Lyft Rate Cards | Estimated rideshare fares |
| Local Transit Fare Tables | Published adult Clipper fares |

### Data Cleaning

- Retained 82,210 census blocks within the nine-county Bay Area.
- Identified 82 census blocks located within airport boundaries.
- Identified 18,630 airport workers residing within the Bay Area.
- Retained 1,763 populated census tracts.
- Identified 47 eligible airport transit stops.

[View the data cleaning log](outputs/cleaning_log.csv)

---

## Methodology

### 1. Airport Worker Locations

We identified census blocks within airport boundaries and joined them with LODES employment data. Workers were aggregated by their residential census tract and destination airport.

### 2. Census Tract Centroids

We calculated population-weighted centroids for each census tract to represent approximate worker residential locations.

### 3. Public Transit Feasibility

Using r5py, OpenStreetMap, and regional GTFS schedules, we calculated the earliest possible airport arrival for workers departing at 2 AM.

We limited walking time to 30 minutes and examined hypothetical shift start times of 4 AM, 5 AM, 6 AM, and 8 AM.

### 4. Transit Travel Times

We calculated median transit travel times for two weekday departure windows:

- 4–5 AM
- 7–8 AM

This allows us to evaluate not only whether workers can reach an airport, but also how reasonable their commute is.

### 5. Driving Times and Costs

We used OSMnx and Dijkstra's algorithm to calculate the fastest free-flow driving routes from census tract centroids to each airport.

We calculated driving distances, travel times, and applicable bridge tolls.

Employee parking costs are excluded from the baseline analysis because parking arrangements and employer-provided benefits vary.

### 6. Rideshare Fares

We estimated rideshare fares using the following components:

- Base fare
- Distance-based charges
- Time-based charges
- Service fees
- Airport fees
- Bridge tolls

These estimates are based on published rate cards and exclude surge pricing.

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

### Early Morning Transit Feasibility

Public transportation coverage is substantially weaker during early morning hours.

| Airport | Tracts Reaching Airport by 4 AM | Workers Reaching Airport by 4 AM |
|---|---:|---:|
| SFO | 18% | 38% |
| OAK | 13% | 28% |
| SJC | 2% | 3% |

By 8 AM on weekdays, approximately 87–88% of modeled workers can reach their respective airports.

On Sundays, this percentage decreases to approximately 62–64%.

These results demonstrate the importance of transit operating hours for airport employees.

### Transit Compared to Driving

For departures between 4 AM and 5 AM:

- Median tract-level transit travel times range from 111 to 121 minutes.
- Median free-flow driving times range from 33 to 42 minutes.
- Approximately 30–37% of census tracts have no modeled transit trip within three hours.

For departures between 7 AM and 8 AM:

| Airport | Workers Within 60 Minutes by Transit |
|---|---:|
| SFO | 45% |
| OAK | 33% |
| SJC | 25% |

### Rideshare Costs

Rideshare provides an alternative when public transportation is unavailable, but it can impose substantial financial costs.

| Airport | Estimated Average One-Way Lyft Fare |
|---|---:|
| SFO | $52 |
| OAK | $44 |
| SJC | $42 |

These are worker-weighted rate-card estimates before surge pricing.

Approximately 36% of SFO workers would cross a toll bridge when driving, compared with almost none at OAK and SJC.

### Public Transit Fares

Under our simplified local-bus fare scenario:

| Airport | Transit Agency | One-Way Fare | Monthly Cost |
|---|---|---:|---:|
| SFO | SamTrans | $2.05 | $90.20 |
| OAK | AC Transit | $2.75 | $121.00 |
| SJC | VTA | $2.50 | $110.00 |

Monthly costs assume 22 working days and equal outbound and return fares.

Although public transit can be considerably less expensive than rideshare, its affordability is only useful when workers can reach their airport in time.

Fare sources:

- [AC Transit](https://www.actransit.org/fares)
- [SamTrans](https://www.samtrans.com/fares)
- [VTA](https://www.vta.org/go/fares)

---

## Discussion

Our findings highlight a trade-off between commuting time, transportation availability, and monetary cost.

Public transportation offers relatively inexpensive commuting options under the local-bus fare scenario. However, limited early morning service prevents many modeled airport workers from reaching their workplaces on time.

Driving offers shorter modeled travel times, while rideshare provides an alternative for workers without access to a personal vehicle.

Workers who cannot rely on public transportation may therefore face greater financial burdens.

The differences between weekday and Sunday coverage also demonstrate the importance of considering operating schedules when evaluating transportation feasibility.

---

## Limitations

- LODES employment data does not capture the entire airport workforce.
- Actual employee shift times are unavailable, so hypothetical shift start times are used.
- Transit schedules are evaluated on one Wednesday and one Sunday.
- Population-weighted census tract centroids approximate residential locations rather than individual addresses.
- Driving times assume free-flow traffic and do not account for congestion.
- Employee parking costs are excluded, potentially underestimating driving expenses.
- Rideshare rate-card estimates exclude surge pricing.
- Public transit fares represent a simplified local-bus scenario rather than itinerary-specific costs.
- The selected fare-sample tracts are not necessarily representative of the entire airport workforce.

---

## Conclusion

Public transportation feasibility for Bay Area airport workers varies substantially by airport, departure time, and day of the week.

Early morning workers face particularly limited transportation options, with San Jose experiencing the weakest modeled coverage for 4 AM shifts.

While local public transportation fares are relatively inexpensive, limited service and long travel times can make transit impractical. Alternative transportation options may impose substantially greater financial costs.

Our findings suggest that improving early morning and weekend transit service could benefit airport workers who depend on public transportation.

---

## Code and Data

Our analysis is available through the following notebooks and datasets.

### Notebooks

- [Data Processing Notebook](https://github.com/aditchintamaneni/AirportTransitFeasibility/blob/main/data_processing.ipynb)
- [Visualizations Notebook](https://github.com/aditchintamaneni/AirportTransitFeasibility/blob/main/visualizations.ipynb)

### Processed Data

- [Airport Worker Data](data/processed/airport_workers_by_tract.csv)
- [Transit Earliest Arrival](data/processed/transit_earliest_arrival.csv)
- [Transit Travel Times](data/processed/transit_trip_times.csv)
- [Driving Times](data/processed/drive_times.csv)
- [Transit vs. Driving](data/processed/transit_vs_drive.csv)

[View the full GitHub repository](https://github.com/aditchintamaneni/AirportTransitFeasibility)

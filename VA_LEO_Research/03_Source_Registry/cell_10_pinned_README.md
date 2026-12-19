# [LEO-NET '26] A Cross-US View of Starlink's PoP and Satellite Assignment Strategy to Mobile Users

**Sizhe Wang**¹, **Jinwei Zhao**², **Yufei Feng**¹, **Zhekun Yu**¹, **Jianping Pan**², **Dimitrios Koutsonikolas**¹

¹ Northeastern University, Boston, USA · ² University of Victoria, Victoria, Canada

## Abstract

Starlink, a leading global broadband provider built on a Low-Earth-Orbit (LEO)  
satellite network, is rapidly expanding dedicated mobility plans for land, maritime,  
and aviation users. While several recent works have studied various aspects of the  
Starlink network, the policies governing how Starlink assigns Points of Presence  
(PoPs) and orbital satellites to mobile users remain largely unknown. In this paper,  
we present the first country-scale view of Starlink's PoP and satellite assignment  
strategy to mobile users in the US. Through a 6,100 km cross-country driving campaign  
from Boston to Los Angeles in August 2025 covering 7 Starlink PoPs, we curate a  
multifaceted dataset spanning TCP throughput, latency, user terminal telemetry,  
DNS-based PoP identification, and satellite ephemeris. We report three key findings.  
First, PoP-to-user assignment in the mainland US follows a Voronoi tessellation over  
available PoP locations, with principled adjustments for administrative boundaries,  
regional IXP capacity, content availability, and maritime support. Second, PoP-level  
performance shows substantial regional diversity, with median TCP downlink throughput  
varying nearly twofold across PoPs. Third, Starlink V2 and V1 satellite generations  
are uniformly assigned to our terminal, and marginal throughput and latency  
differences across the dominant generation–inclination combinations (V2@43° and  
V1@53°) indicate that per-beam load rather than satellite capability governs  
user-perceived performance.

## Dataset at a Glance

Two campaigns collected in July-August 2025:


| Campaign               | Contents                                                                                                                      |
| ---------------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| `cross_us_trip_202508` | PoP codes (used for the BOS→LAX route overlay), TCP downlink, gateway/VM ICMP RTT, satellite observations, satellite metadata |
| `lax_mia_trip_202507`  | PoP codes (used for the DFW→MIA route overlay)                                                                                |


Auxiliary inputs: Natural Earth state shapefiles, US 2024 census populations, and a
Starlink satellite catalog snapshot (`satcat.tsv`, from Jonathan McDowell's GCAT).

### Data Access

The parquet snapshots under `datasets/**/measurements/` are distributed via
**Git LFS**. After cloning:

```bash
git lfs install
git lfs pull
```

The figures read these files directly — no ClickHouse or credentials are needed.

### Dataset Details

All measurement parquets live under `datasets/<campaign>/measurements/`. Columns
flagged **(plot)** are consumed by the figures; the rest are extra context retained
so the files are reusable tables. Provenance: ClickHouse `nuwins_data_platform.*` hot
tables, filtered to non-transition, single-operator (Starlink) rows.

#### `cross_us_trip_202508/measurements/starlink_pop_codes.parquet` (also `lax_mia_trip_202507/…`)

Per-GPS-sample serving PoP. **(plot)** `pop_code`, `lat`, `lon`; plus `utc_ts`.

#### `cross_us_trip_202508/measurements/tcp_downlink.parquet`

TCP downlink throughput samples. **(plot)** `value` (Mbps), `starlink_pop_code`,
`utc_ts`, `run_id`, `operator`, `has_pop_transition`; plus `local_dt`, `retrans`,
`cwnd_kb`, `speed_mph`, `gps_lat`, `gps_lon`, `area_census`, `event_labels_str`.

#### `cross_us_trip_202508/measurements/icmp_ping_to_sl_gateway.parquet`

ICMP RTT to the Starlink gateway. **(plot)** `rtt_ms`, `starlink_pop_code`, `utc_ts`,
`run_id`, `measurement`, `has_pop_transition`; plus `local_dt`, `ping_session_id`,
`icmp_seq`, `jitter_ms`, `response_interval_ms`.

#### `cross_us_trip_202508/measurements/icmp_ping_to_vm.parquet`

End-to-end ICMP RTT to a cloud VM. **(plot)** `value` (ms), `starlink_pop_code`,
`utc_ts`, `run_id`, `has_pop_transition`; plus `local_dt`, `gps_lat`, `gps_lon`,
`speed_mph`, `area_census`, `event_labels_str`.

#### `cross_us_trip_202508/measurements/starlink_satellite.parquet`

Per-observation serving-satellite estimates during `tcp_downlink` runs. **(plot)**
`utc_ts`, `run_id`, `satellite_name`, `starlink_pop_code`, `measurement`; plus
`handover`, dish/computed frame coordinates (`frame_earth_*`, `calc_frame_earth_*`,
`pixel_diff_distance`), pointing angles (`obs_az`, `obs_el`, `calc_az`, `calc_el`,
`angular_sep`, `az_diff`, `el_diff`, `total_difference`), and sat position
(`latitude`, `longitude`, `altitude_meters`).

#### `cross_us_trip_202508/measurements/satellite_metadata_lookup.parquet`

Satellite dimension table, joined on `satellite_name`. **(plot)** `generation`,
`inclination_deg`; plus catalog fields `satcat_name`, `jcat`, `norad_id`, `type`,
`launch_date`, `descent_date`.

## Repository Structure

```
release/leonet26-pop-satellite-assignment/
├── datasets/                         # input data (parquet via Git LFS + aux files)
│   ├── cross_us_trip_202508/
│   │   ├── measurements/*.parquet    # the seven tables above
│   │   ├── others/…census_population_2024/
│   │   └── starlink/…/satcat.tsv
│   └── lax_mia_trip_202507/measurements/*.parquet
├── plotting/                         # one folder per artifact; run the script inside
│   ├── fig02_voronoi/                # PoP coverage map + Voronoi route overlay
│   ├── fig03_pop_tcp_dl_tput_rtt/    # throughput + RTT boxplots by PoP
│   ├── fig04_satellite_tcp_dl_by_pop/# TCP DL by PoP × satellite generation
│   ├── fig05_satellite_rtt_per_pop/  # gateway RTT by PoP × satellite generation
│   └── table01_satellite_count_per_pop/
├── scripts/                          # shared libraries + parquet loaders
├── utilities/                        # utils
└── README.md
```



## Figure Reproduction



### Prerequisites

- Python ≥ 3.12 and the packages in the repo-root `requirements.txt`
(`pandas`, `matplotlib`, `geopandas`, `geovoronoi`, `shapely`, `cartopy`, `folium`).
- Git LFS (`git lfs pull`) to fetch the parquet snapshots.

```bash
pip install -r requirements.txt
```



### Plotting

```bash
cd plotting/fig02_voronoi          && python plot_pop_coverage.py && python voronoi_dual_routes.py
cd ../fig03_pop_tcp_dl_tput_rtt    && python perf_by_pop.py
cd ../fig04_satellite_tcp_dl_by_pop && python tcp_dl_by_pop_and_gen.py
cd ../fig05_satellite_rtt_per_pop  && python gw_rtt_by_pop_and_gen.py
cd ../table01_satellite_count_per_pop && python satellite_dist_table.py
```



## Citation

```bibtex
@inproceedings{wang:leonet26,
author = {Wang, Sizhe and Zhao, Jinwei and Feng, Yufei and Yu, Zhekun and Pan, Jianping and Koutsonikolas, Dimitrios},
title = {A Cross-US View of Starlink's PoP and Satellite Assignment Strategy to Mobile Users},
year = {2026},
url = {https://doi.org/10.1145/3789240.3827596},
doi = {10.1145/3789240.3827596},
booktitle = {Proceedings of the ACM SIGCOMM 2026 Conference}
}
```



## License

- **Dataset** (everything under `datasets/`) — [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/). See [LICENSE-DATA](LICENSE-DATA).
- **Software** (everything under `scripts/`, `plotting/`, `utilities/`) — MIT License. See [LICENSE-CODE](LICENSE-CODE).



## Contact

Sizhe Wang (`wang.sizh@northeastern.edu`) - NUWiNS Lab, Northeastern University.
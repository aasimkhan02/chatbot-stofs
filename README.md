# STOFS Data Chatbot

A lightweight Python chatbot for querying NOAA STOFS-2D-Global ocean model data directly from S3. Supports natural language queries for water level analysis, visualization, and multi-station or multi-date comparisons.

## Setup

```bash
pip install -r requirements.txt
```

**Requirements:** Python 3.9+

## Running

**CLI:**
```bash
python main.py
```

**Web UI (Streamlit):**
```bash
streamlit run app.py
```

## Query Reference

### Single station

| Query | Description |
|---|---|
| `plot station 8 20260125` | Water level time series with rolling std panel |
| `summary station 8 20260125` | Mean, median, max, min, std |
| `skill station 8 20260125` | Variance, std dev, RMS, coefficient of variation |
| `trend station 8 20260125` | Linear trend direction and slope |
| `range station 8 20260125` | Peak, trough, amplitude |

### Multi-station comparison (one date)

```
compare station 8 and station 12 20260125
station 8 vs station 12 20260125
```

### Multi-date comparison (one station)

```
compare station 8 20260124 vs 20260125
```

### Date formats

All of the following are accepted:

```
20260125
january 25 2026
jan 25 2026
today
yesterday
2 days ago
```

### Named locations

Once a dataset is loaded, you can use station names from the file directly:

```
plot new york 20260125
summary battery 20260125
```

Type `stations` in the CLI to see all available station names for the loaded date.

### Help

```
help        show all commands
stations    list available station names
exit        quit
```

## Project Structure

```
main.py          CLI entry point
app.py           Streamlit web UI
data_loader.py   S3 file access (points file and fields file)
query_engine.py  Data extraction, statistics, caching, insight generation
nlp_engine.py    Query parsing — intent, date, station extraction
station_map.py   Runtime station name lookup built from the loaded dataset
visualizer.py    Matplotlib plots (single station, compare, multi-date)
requirements.txt Dependencies
```

## Data Source

NOAA STOFS-2D-Global data is publicly available on S3:

```
s3://noaa-gestofs-pds/stofs_2d_glo.{YYYYMMDD}/
```

This chatbot uses the **points file** by default:

```
stofs_2d_glo.t00z.points.cwl.nc
```

This is a ~5 MB NetCDF3 file containing pre-extracted time series for ~1688 named tide gauge stations. Queries run in seconds.

The fields file (`stofs_2d_glo.t00z.fields.cwl.nc`) contains the full 2D mesh (~9 million nodes, ~2-4 GB). Single-node queries on that file require downloading ~1.8 GB per chunk and are not suitable for interactive use.

## Output Example

```
Skill metrics — station 8 on 20260125:

  Variance: 0.011764
  Std Dev:  0.108460
  RMS:      0.318291
  CV:       0.7423

  low variability — small tidal fluctuations
  Insight: Tide-dominated signal — stable oscillations, no extreme events
```

### Demo Queries

These queries showcase the full capabilities of the chatbot:

Core functionality
```
plot station 8 20260125
summary station 8 20260125
skill station 8 20260125
trend station 8 20260125
range station 8 20260125
```

Natural language queries
```
show station 8 january 25 2026
give stats for station 8 on 20260125
is station 8 rising today
```

Multi-station comparison
```
compare station 8 and station 12 20260125
station 8 vs station 12 20260125
```

Multi-date comparison
```
compare station 8 20260124 vs 20260125
```

Insight & explanation
```
explain station 8 20260125
```

Anomaly detection
```
detect anomalies station 8 20260125
```

## Notes

- Results are cached in memory for the duration of the session. Repeating the same query is instant.
- The station name map is built automatically from the dataset on first load. No manual configuration needed.
- For dates where no STOFS data was published, the S3 fetch will fail with a clear error message.
import time
from data_loader import load_data
from query_engine import (get_point_data, compute_summary, compute_skill,
                          compute_trend, compute_range, compute_anomalies,
                          compute_multidate_summary, CACHE, get_cached_key)
from visualizer import plot_point, plot_compare, plot_multidate
from nlp_engine import (parse_query, HELP_TEXT, unknown_intent_message,
                        no_station_message, no_date_message,
                        compare_two_stations_message, compare_two_dates_message)
from station_map import load_station_map, print_stations
from validator import log_query, validate_summary, print_logs
import numpy as np

print("STOFS Chatbot — type 'help' for options, 'exit' to quit\n")

ds_cache = {}


def get_ds(date):
    if date not in ds_cache:
        print(f"  Loading data for {date}...")
        try:
            ds_cache[date] = load_data(date, use_points=True)
            n = ds_cache[date].sizes.get("station", "?")
            load_station_map(ds_cache[date])
            print(f"  Ready. {n} stations available.\n")
        except Exception as e:
            print(f"  Could not load data for {date}: {e}\n")
            return None
    return ds_cache[date]


while True:
    try:
        raw_query = input(">> ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\nGoodbye!")
        break

    if not raw_query:
        continue
    if raw_query.lower() in ("exit", "quit", "q"):
        print("Goodbye!")
        break
    if raw_query.lower() in ("stations", "list stations"):
        if not ds_cache:
            print("  Load a dataset first, e.g.: plot station 8 20260125")
        else:
            print_stations(next(iter(ds_cache.values())))
        continue
    if raw_query.lower() == "help":
        print(HELP_TEXT)
        continue
    if raw_query.lower() in ("logs", "history"):
        print_logs()
        continue

    t_start = time.time()

    parsed = parse_query(raw_query)
    intent = parsed["intent"]
    date   = parsed["date"]
    dates  = parsed["dates"]
    node   = parsed["node"]
    nodes  = parsed["nodes"]

    if intent == "help":
        print(HELP_TEXT)
        continue

    if not date:
        print(no_date_message())
        continue

    if intent == "multidate":
        if len(dates) < 2:
            print(compare_two_dates_message())
            continue
        ds_a = get_ds(dates[0])
        ds_b = get_ds(dates[1])
        if ds_a is None or ds_b is None:
            continue
        parsed = parse_query(raw_query, ds=ds_a)
        node = parsed["node"]
        if node is None:
            print(no_station_message())
            continue
        data_a, err_a = get_point_data(ds_a, node)
        data_b, err_b = get_point_data(ds_b, node)
        if data_a is None:
            print(f"  {err_a}")
            continue
        if data_b is None:
            print(f"  {err_b}")
            continue
        print(f"\nComparing station {node} — {dates[0]} vs {dates[1]}:\n")
        r = compute_multidate_summary(data_a, data_b, dates[0], dates[1], node)
        for d in (dates[0], dates[1]):
            s = r[d]
            print(f"  {d}:  mean={s['mean']:+.4f} m  max={s['max']:.4f}  min={s['min']:.4f}  std={s['std']:.4f}")
        print(f"\n  Change in mean:        {r['delta_mean']:+.4f} m")
        print(f"  Change in variability: {r['delta_std']:+.4f} m")
        print(f"\n  {r['interpretation']}")
        va = data_a["zeta"].isel(time=slice(0, 100)).values
        vb = data_b["zeta"].isel(time=slice(0, 100)).values
        log_query(raw_query, parsed, r, time.time() - t_start)
        plot_multidate({dates[0]: va, dates[1]: vb}, node)
        continue

    if intent == "compare":
        ds = get_ds(date)
        if ds is None:
            continue
        parsed = parse_query(raw_query, ds=ds)
        nodes = parsed["nodes"]
        if len(nodes) < 2:
            print(compare_two_stations_message())
            continue
        data_a, err_a = get_point_data(ds, nodes[0])
        data_b, err_b = get_point_data(ds, nodes[1])
        if data_a is None:
            print(f"  {err_a}")
            continue
        if data_b is None:
            print(f"  {err_b}")
            continue
        va = data_a["zeta"].isel(time=slice(0, 100)).values
        vb = data_b["zeta"].isel(time=slice(0, 100)).values
        mean_diff = abs(float(va.mean()) - float(vb.mean()))
        print(f"\nComparing station {nodes[0]} vs station {nodes[1]} on {date}:\n")
        print(f"  Station {nodes[0]}: mean={float(va.mean()):+.4f} m  std={float(va.std()):.4f}")
        print(f"  Station {nodes[1]}: mean={float(vb.mean()):+.4f} m  std={float(vb.std()):.4f}")
        print(f"  Mean difference: {mean_diff:.4f} m")
        if mean_diff < 0.02:
            print("  Stations are behaving very similarly on this date.")
        elif mean_diff < 0.15:
            print("  Minor difference — likely local bathymetric variation.")
        else:
            print("  Significant difference — stations may be in distinct tidal regimes.")
        log_query(raw_query, parsed, {"mean_diff": mean_diff}, time.time() - t_start)
        plot_compare({nodes[0]: va, nodes[1]: vb})
        continue

    ds = get_ds(date)
    if ds is None:
        continue

    parsed = parse_query(raw_query, ds=ds)
    intent = parsed["intent"]
    node   = parsed["node"]

    if node is None:
        print(no_station_message())
        continue

    data, err = get_point_data(ds, node)
    if data is None:
        print(f"  {err}")
        continue

    result = None

    if intent == "summary":
        print(f"\nSummary — station {node} on {date}:\n")
        r = compute_summary(data, date, node)
        result = r
        print(f"  Mean:   {r['mean']:+.4f} m")
        print(f"  Median: {r['median']:+.4f} m")
        print(f"  Max:    {r['max']:.4f} m")
        print(f"  Min:    {r['min']:.4f} m")
        print(f"  Std:    {r['std']:.4f} m")
        print(f"  Points: {r['count']}")
        print(f"\n  {r['explanation']}")
        print(f"  Insight: {r['insight']}")

    elif intent == "plot":
        key = get_cached_key(date, node, "plot")
        if key not in CACHE:
            print("  Fetching data...")
            CACHE[key] = data["zeta"].isel(time=slice(0, 100)).values
        plot_point({"zeta": CACHE[key]}, node)

    elif intent == "skill":
        print(f"\nSkill metrics — station {node} on {date}:\n")
        r = compute_skill(data, date, node)
        result = r
        print(f"  Variance: {r['variance']:.6f}")
        print(f"  Std Dev:  {r['std_dev']:.6f}")
        print(f"  RMS:      {r['rmse']:.6f}")
        print(f"  CV:       {r['cv']:.4f}")
        print(f"\n  {r['explanation']}")
        print(f"  Insight: {r['insight']}")

    elif intent == "trend":
        print(f"\nTrend — station {node} on {date}:\n")
        r = compute_trend(data, date, node)
        result = r
        print(f"  {r['description']}")
        print(f"  Start:      {r['start']:.4f} m")
        print(f"  End:        {r['end']:.4f} m")
        print(f"  Net change: {r['net_change']:+.4f} m")
        print(f"\n  {r['explanation']}")
        print(f"  Insight: {r['insight']}")

    elif intent == "range":
        print(f"\nRange — station {node} on {date}:\n")
        r = compute_range(data, date, node)
        result = r
        print(f"  Max:       {r['max']:.4f} m  (step {r['peak_idx']})")
        print(f"  Min:       {r['min']:.4f} m  (step {r['trough_idx']})")
        print(f"  Range:     {r['range']:.4f} m")
        print(f"  Amplitude: {r['amplitude']:.4f} m")
        print(f"\n  {r['explanation']}")
        print(f"  Insight: {r['insight']}")

    elif intent == "anomaly":
        print(f"\nAnomaly detection — station {node} on {date}:\n")
        r = compute_anomalies(data, date, node)
        result = r
        if r["found"]:
            print(f"  {r['count']} anomalies detected at steps: {r['indices'][:10]}")
            for i, idx in enumerate(r["indices"][:10]):
                print(f"    step {idx}: {r['values'][i]:+.4f} m  (mean={r['mean']:+.4f}, threshold={r['threshold']}*std)")
            print(f"\n  These time steps exceed {r['threshold']} standard deviations from the mean.")
            print(f"  Possible causes: storm surge, model instability, or tidal extremes.")
        else:
            print("  No significant anomalies detected.")
            print(f"  All values within {r['threshold']} standard deviations of mean ({r['mean']:+.4f} m).")

    elif intent == "explain":
        print(f"\nExplanation — station {node} on {date}:\n")
        r_sum = compute_summary(data, date, node)
        r_trend = compute_trend(data, date, node)
        r_range = compute_range(data, date, node)
        result = {"insight": r_trend["insight"]}
        print(f"  {r_trend['insight']}")
        print(f"\n  Mean water level: {r_sum['mean']:+.4f} m over {r_sum['count']} time steps.")
        print(f"  Trend: {r_trend['description']}")
        print(f"  Tidal range: {r_range['range']:.4f} m ({r_range['explanation']})")

    else:
        print(unknown_intent_message())

    log_query(raw_query, parsed, result, time.time() - t_start)
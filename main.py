from data_loader import load_data
from query_engine import (get_point_data, compute_summary, compute_skill,
compute_trend, compute_range, CACHE, get_cached_key)
from visualizer import plot_point, plot_compare
from nlp_engine import parse_query, HELP_TEXT

print("STOFS Chatbot — type 'help' for options, 'exit' to quit")

ds_cache = {}

def get_ds(date):
    if date not in ds_cache:
        print(f"Loading station file for {date}...")
        try:
            ds_cache[date] = load_data(date, use_points=True)
            n = ds_cache[date].sizes.get("station", "?")
            print(f"Loaded. {n} stations available.")
        except Exception as e:
            print(f"Failed to load: {e}")
            return None
    return ds_cache[date]


while True:
    try:
        query = input("\n>> ").strip()
    except (EOFError, KeyboardInterrupt):
        break

    if not query:
        continue
    if query.lower() in ("exit", "quit", "q"):
        break

    parsed = parse_query(query)
    intent = parsed["intent"]
    date   = parsed["date"]
    node   = parsed["node"]
    nodes  = parsed["nodes"]

    if intent == "help":
        print(HELP_TEXT)
        continue

    if not date:
        print("No date found. Include a date like 20260125 or 'january 25 2026'.")
        continue

    if intent == "compare":
        if len(nodes) < 2:
            print("Provide two stations: 'compare station 8 and station 12 date 20260125'")
            continue
        ds = get_ds(date)
        if ds is None:
            continue
        data_a = get_point_data(ds, nodes[0])
        data_b = get_point_data(ds, nodes[1])
        if data_a is None or data_b is None:
            continue
        print(f"Comparing station {nodes[0]} vs station {nodes[1]}...")
        va = data_a["zeta"].isel(time=slice(0, 100)).values
        vb = data_b["zeta"].isel(time=slice(0, 100)).values
        print(f"  Station {nodes[0]} mean: {float(va.mean()):.4f} m  std: {float(va.std()):.4f}")
        print(f"  Station {nodes[1]} mean: {float(vb.mean()):.4f} m  std: {float(vb.std()):.4f}")
        print(f"  Mean difference: {abs(float(va.mean()) - float(vb.mean())):.4f} m")
        plot_compare({nodes[0]: va, nodes[1]: vb})
        continue

    if node is None:
        print("No station found. Use 'station N' or a location name.")
        continue

    ds = get_ds(date)
    if ds is None:
        continue

    data = get_point_data(ds, node)
    if data is None:
        continue

    if intent == "summary":
        print("Computing summary...")
        r = compute_summary(data, date, node)
        print(f"  Mean:   {r['mean']:.4f} m")
        print(f"  Median: {r['median']:.4f} m")
        print(f"  Max:    {r['max']:.4f} m")
        print(f"  Min:    {r['min']:.4f} m")
        print(f"  Points: {r['count']}")

    elif intent == "plot":
        key = get_cached_key(date, node, "plot")
        if key not in CACHE:
            print("Fetching data...")
            CACHE[key] = data["zeta"].isel(time=slice(0, 100)).values
        plot_point({"zeta": CACHE[key]}, node)

    elif intent == "skill":
        print("Computing skill metrics...")
        r = compute_skill(data, date, node)
        print(f"  Variance: {r['variance']:.6f}")
        print(f"  Std Dev:  {r['std_dev']:.6f}")
        print(f"  RMS:      {r['rmse']:.6f}")
        print(f"  CV:       {r['cv']:.4f}")

    elif intent == "trend":
        print("Computing trend...")
        r = compute_trend(data, date, node)
        print(f"  {r['description']}")
        print(f"  Start:      {r['start']:.4f} m")
        print(f"  End:        {r['end']:.4f} m")
        print(f"  Net change: {r['net_change']:+.4f} m")

    elif intent == "range":
        print("Computing range...")
        r = compute_range(data, date, node)
        print(f"  Max:       {r['max']:.4f} m  (at step {r['peak_idx']})")
        print(f"  Min:       {r['min']:.4f} m  (at step {r['trough_idx']})")
        print(f"  Range:     {r['range']:.4f} m")
        print(f"  Amplitude: {r['amplitude']:.4f} m")

    else:
        print("Intent not recognized. Type 'help' to see options.")
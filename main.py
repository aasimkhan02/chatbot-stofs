from data_loader import load_data
from query_engine import get_point_data, compute_summary, compute_skill
from visualizer import plot_point
from nlp_engine import parse_query
from dask.diagnostics import ProgressBar
import dask

dask.config.set(scheduler="threads")

print("Chatbot ready")
print("Try: plot node 100 date 20260125")
print("Also try: skill node 100 date 20260125")

ds_cache = {}

while True:
    query = input(">> ")

    if "exit" in query.lower():
        break

    parsed = parse_query(query)

    intent = parsed["intent"]
    date = parsed["date"]
    node = parsed["node"]

    if not intent or not date or node is None:
        print("Invalid query")
        continue

    if date not in ds_cache:
        print(f"Loading metadata for {date}...")
        try:
            ds_cache[date] = load_data(date)
        except Exception as e:
            print("Failed:", e)
            continue

    ds = ds_cache[date]

    data = get_point_data(ds, node)

    if data is None:
        print("Invalid node")
        continue

    # =========================

    if intent == "summary":
        print("Computing summary...")

        with ProgressBar():
            summary = compute_summary(data, date, node)

        print(summary)

    elif intent == "plot":
        print("Fetching data & plotting...")

        with ProgressBar():
            zeta = data["zeta"].isel(time=slice(0, 100)).compute()

        plot_point({"zeta": zeta}, node)

    elif intent == "skill":
        print("Computing skill metrics...")

        with ProgressBar():
            skill = compute_skill(data, date, node)

        print(skill)
from performance_config import setup_performance
from data_loader import load_data
from query_engine import get_point_data, compute_summary
from visualizer import plot_point
from nlp_engine import parse_query

setup_performance()

print("Chatbot ready.")
print("Try:")
print("summary node 100 date 20260125")
print("plot station 200 for 20250125\n")

ds_cache = {}

while True:
    query = input(">> ")

    if "exit" in query.lower():
        break

    parsed = parse_query(query)

    intent = parsed["intent"]
    date = parsed["date"]
    node_idx = parsed["node"]

    if not intent or not date or node_idx is None:
        print("Could not understand. Try: plot node 100 date 20260125")
        continue

    if date not in ds_cache:
        print(f"Loading dataset for {date}...")
        try:
            ds_cache[date] = load_data(date)
        except Exception as e:
            print("Failed to load:", e)
            continue

    ds = ds_cache[date]

    data = get_point_data(ds, node_idx)

    if data is None:
        print("Invalid node index")
        continue

    if intent == "summary":
        summary = compute_summary(data)

        print(f"\nDate {date}, Node {node_idx}")
        print(f"Mean: {summary['mean']:.3f}")
        print(f"Max : {summary['max']:.3f}")
        print(f"Min : {summary['min']:.3f}\n")

    elif intent == "plot":
        plot_point(data, node_idx)
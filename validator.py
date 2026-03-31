import time
import json
import os
import numpy as np

LOGS = []
LOG_FILE = "query_log.json"


def validate_output(chatbot_result, autoval_result, tolerance=1e-5):
    try:
        return abs(float(chatbot_result) - float(autoval_result)) < tolerance
    except (TypeError, ValueError):
        return chatbot_result == autoval_result


def validate_summary(r, autoval):
    results = {}
    for key in ("mean", "max", "min", "std"):
        if key in autoval:
            results[key] = validate_output(r.get(key), autoval[key])
    return results


def log_query(query, parsed, result, latency):
    entry = {
        "query":   query,
        "intent":  parsed.get("intent"),
        "date":    parsed.get("date"),
        "node":    parsed.get("node"),
        "latency": round(latency, 4),
        "result":  _summarise_result(result),
    }
    LOGS.append(entry)
    _flush()


def _summarise_result(result):
    if result is None:
        return None
    if isinstance(result, dict):
        return {k: round(v, 6) if isinstance(v, float) else v
                for k, v in result.items()
                if not isinstance(v, (dict, list))}
    return str(result)


def _flush():
    try:
        with open(LOG_FILE, "w") as f:
            json.dump(LOGS, f, indent=2)
    except Exception:
        pass


def print_logs(n=10):
    recent = LOGS[-n:]
    for entry in recent:
        print(f"  [{entry['latency']}s] {entry['intent']} | station {entry['node']} | {entry['date']}")
        if entry["result"]:
            for k, v in entry["result"].items():
                print(f"    {k}: {v}")
        print()


def get_logs():
    return list(LOGS)
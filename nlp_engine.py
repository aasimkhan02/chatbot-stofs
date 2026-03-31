import re
from datetime import datetime, timedelta
from station_map import get_node_from_location


def extract_all_dates(text):
    dates = []

    for m in re.finditer(r"\b(\d{8})\b", text):
        dates.append(m.group(1))

    for m in re.finditer(r"\b(\d{4})-(\d{2})-(\d{2})\b", text):
        y, mth, d = m.groups()
        dates.append(f"{y}{mth}{d}")

    for m in re.finditer(r"\b(\d{2})/(\d{2})/(\d{4})\b", text):
        d, mth, y = m.groups()
        dates.append(f"{y}{mth}{d}")

    if dates:
        return dates

    formats = ["%B %d %Y", "%b %d %Y", "%d %B %Y", "%d %b %Y"]
    words = text.split()
    for size in range(2, 5):
        for i in range(len(words) - size + 1):
            chunk = " ".join(words[i:i + size])
            for fmt in formats:
                try:
                    d = datetime.strptime(chunk, fmt).strftime("%Y%m%d")
                    if d not in dates:
                        dates.append(d)
                except:
                    pass

    today = datetime.utcnow()
    if "today" in text:
        dates.append(today.strftime("%Y%m%d"))
    if "yesterday" in text:
        dates.append((today - timedelta(days=1)).strftime("%Y%m%d"))
    m = re.search(r"(\d+)\s+days?\s+ago", text)
    if m:
        dates.append((today - timedelta(days=int(m.group(1)))).strftime("%Y%m%d"))

    return dates


def extract_date(text):
    dates = extract_all_dates(text)
    return dates[0] if dates else None


def extract_nodes(text, ds=None):
    matches = re.findall(r"(?:node|station)\s*(\d+)", text)
    nodes = [int(m) for m in matches]
    if not nodes:
        loc = get_node_from_location(text, ds=ds)
        if loc is not None:
            nodes = [loc]
    return nodes


def extract_node(text, ds=None):
    nodes = extract_nodes(text, ds=ds)
    return nodes[0] if nodes else None


INTENT_MAP = {
    "plot":      ["plot", "graph", "show", "visualize", "draw", "chart", "display"],
    "summary":   ["summary", "stats", "statistics", "mean", "max", "min",
                  "average", "describe", "info", "information", "report"],
    "skill":     ["skill", "variance", "std", "standard deviation",
                  "spread", "variability", "performance"],
    "trend":     ["trend", "increasing", "decreasing", "rising", "falling",
                  "change", "drift", "over time"],
    "compare":   ["compare", "vs", "versus", "difference", "between",
                  "against", "both"],
    "range":     ["range", "high", "low", "amplitude", "peak", "trough", "extreme"],
    "help":      ["help", "what can you", "commands", "options", "examples",
                  "how do i", "how to"],
    "anomaly": ["anomaly", "anomalies", "outlier", "detect anomalies"],
    "explain": ["explain", "interpret", "insight"],
}


def detect_intent(text):
    dates = extract_all_dates(text)
    nodes = extract_nodes(text)

    if len(dates) >= 2 and len(nodes) <= 1 and (
        "vs" in text or "versus" in text or "compare" in text or "and" in text
    ):
        return "multidate"

    for intent, keywords in INTENT_MAP.items():
        if any(k in text for k in keywords):
            return intent
    return None


def parse_query(text, ds=None):
    lower = text.lower()
    nodes = extract_nodes(lower, ds=ds)
    dates = extract_all_dates(lower)

    return {
        "intent": detect_intent(lower),
        "date":   dates[0] if dates else None,
        "dates":  dates,
        "node":   nodes[0] if nodes else None,
        "nodes":  nodes,
        "raw":    text,
    }


SUGGESTIONS = [
    "  plot station 8 20260125",
    "  summary station 8 20260125",
    "  skill station 8 20260125",
    "  trend station 8 20260125",
    "  range station 8 20260125",
    "  compare station 8 and station 12 20260125",
    "  compare station 8 20260124 vs 20260125",
]


def unknown_intent_message():
    return (
        "I didn't understand that query.\n\n"
        "Here are some things you can ask:\n"
        + "\n".join(SUGGESTIONS)
        + "\n\nType 'help' for the full list."
    )


def no_station_message():
    return (
        "I couldn't find a station in your query.\n"
        "Try a station number like 'station 8', or a city name like 'new york' or 'miami'.\n"
        "Type 'stations' to list all available stations."
    )


def no_date_message():
    return (
        "I couldn't find a date in your query.\n"
        "Try '20260125', '2026-01-25', '25/01/2026', 'january 25 2026', 'today', or 'yesterday'."
    )


def compare_two_stations_message():
    return (
        "Comparison needs two station numbers.\n"
        "Try: 'compare station 8 and station 12 20260125'"
    )


def compare_two_dates_message():
    return (
        "Multi-date comparison needs two dates.\n"
        "Try: 'compare station 8 20260124 vs 20260125'"
    )


HELP_TEXT = """
Available queries:

  PLOT       plot station 8 20260125
             show new york 20260125

  SUMMARY    summary station 8 20260125
             stats / mean / info station 8 20260125

  SKILL      skill station 8 20260125
             variance station 8 20260125

  TREND      trend station 8 20260125
             rising station 8 20260125

  RANGE      range station 8 20260125

  COMPARE    compare station 8 and station 12 20260125
             station 8 vs station 12 20260125

  MULTI-DATE compare station 8 20260124 vs 20260125

  STATIONS   list all available station names

  DATES      20260125  |  january 25 2026  |  today  |  yesterday  |  N days ago

  exit       quit the chatbot
"""
import re
from datetime import datetime

INTENTS = ["summary", "plot"]

def extract_date(text):
    # formats: 20260125 OR "jan 25 2026"
    match = re.search(r"\d{8}", text)
    if match:
        return match.group(0)

    try:
        dt = datetime.strptime(text, "%b %d %Y")
        return dt.strftime("%Y%m%d")
    except:
        return None


def extract_node(text):
    match = re.search(r"(node|station)\s*(\d+)", text)
    if match:
        return int(match.group(2))
    return None


def detect_intent(text):
    text = text.lower()

    if any(word in text for word in ["plot", "graph", "visualize", "show graph"]):
        return "plot"

    if any(word in text for word in ["summary", "stats", "statistics", "mean"]):
        return "summary"

    return None


def parse_query(text):
    text = text.lower()

    intent = detect_intent(text)
    date = extract_date(text)
    node = extract_node(text)

    return {
        "intent": intent,
        "date": date,
        "node": node
    }
import re
from datetime import datetime
from station_map import get_node_from_location

def extract_date(text):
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

    return get_node_from_location(text)


def detect_intent(text):
    text = text.lower()

    if any(w in text for w in ["plot", "graph", "show", "visualize"]):
        return "plot"

    if any(w in text for w in ["summary", "stats", "mean", "max", "min"]):
        return "summary"

    if "skill" in text:
        return "skill"

    return None


def parse_query(text):
    text = text.lower()

    return {
        "intent": detect_intent(text),
        "date": extract_date(text),
        "node": extract_node(text)
    }
import re
from datetime import datetime, timedelta
from station_map import get_node_from_location

def extract_date(text):
    m = re.search(r"\b(\d{8})\b", text)
    if m:
        return m.group(1)

    formats = [
        "%B %d %Y", "%b %d %Y",
        "%d %B %Y", "%d %b %Y",
        "%B %d, %Y", "%b %d, %Y",
    ]
    clean = re.sub(r"[,]", " ", text)
    clean = re.sub(r"\s+", " ", clean).strip()
    for fmt in formats:
        for chunk in [clean[i:i+20] for i in range(0, max(1, len(clean)-19))]:
            try:
                dt = datetime.strptime(chunk.strip(), fmt)
                return dt.strftime("%Y%m%d")
            except:
                pass

    today = datetime.utcnow()
    if "today" in text:
        return today.strftime("%Y%m%d")
    if "yesterday" in text:
        return (today - timedelta(days=1)).strftime("%Y%m%d")
    m = re.search(r"(\d+)\s+days?\s+ago", text)
    if m:
        return (today - timedelta(days=int(m.group(1)))).strftime("%Y%m%d")

    return None


def extract_nodes(text):
    nodes = []
    matches = re.findall(r"(?:node|station)\s*(\d+)", text)
    nodes = [int(m) for m in matches]

    if not nodes:
        loc = get_node_from_location(text)
        if loc is not None:
            nodes = [loc]

    return nodes

def extract_node(text):
    nodes = extract_nodes(text)
    return nodes[0] if nodes else None

INTENT_MAP = {
    "plot":    ["plot", "graph", "show", "visualize", "draw", "chart", "display"],
    "summary": ["summary", "stats", "statistics", "mean", "max", "min",
                "average", "describe", "info", "information", "report"],
    "skill":   ["skill", "variance", "std", "standard deviation",
                "spread", "variability", "performance"],
    "trend":   ["trend", "increasing", "decreasing", "rising", "falling",
                "change", "drift", "over time"],
    "compare": ["compare", "vs", "versus", "difference", "between",
                "against", "both"],
    "range":   ["range", "between", "from", "high", "low", "amplitude",
                "peak", "trough", "extreme"],
    "help":    ["help", "what can you", "commands", "options", "examples",
                "how do i", "how to"],
}

def detect_intent(text):
    text = text.lower()
    for intent, keywords in INTENT_MAP.items():
        if any(k in text for k in keywords):
            return intent
    return None

def parse_query(text):
    lower = text.lower()
    nodes = extract_nodes(lower)

    return {
        "intent":  detect_intent(lower),
        "date":    extract_date(lower),
        "node":    nodes[0] if nodes else None,
        "nodes":   nodes,
        "raw":     text,
    }

HELP_TEXT = """
Available queries:

  PLOT       plot station 8 date 20260125
             show station 8 20260125

  SUMMARY    summary station 8 date 20260125
             stats station 8 20260125
             mean station 8 20260125

  SKILL      skill station 8 date 20260125
             variance station 8 20260125

  TREND      trend station 8 date 20260125
             is station 8 rising 20260125

  RANGE      range station 8 date 20260125
             high low station 8 20260125

  COMPARE    compare station 8 and station 12 date 20260125
             station 8 vs station 12 20260125

  DATES      Use YYYYMMDD, "january 25 2026", "today", "yesterday",
             or "2 days ago"

  Type 'exit' to quit.
"""
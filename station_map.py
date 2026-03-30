STATIONS = {
    "new york": 450000,
    "los angeles": 780000,
    "miami": 820000,
    "san francisco": 760000,
    "london": 300000,
    "paris": 310000,
    "amsterdam": 320000,
    "lisbon": 350000,
    "tokyo": 2000000,
    "shanghai": 2100000,
    "singapore": 2200000,
    "dubai": 1700000,
    "sydney": 2600000,
    "melbourne": 2650000,
    "cape town": 1500000,
    "lagos": 1400000,
    "rio": 1800000,
    "buenos aires": 1900000
    #will extend
}


def get_node_from_location(text):
    text = text.lower()

    for name, node in STATIONS.items():
        if name in text:
            return node

    return None
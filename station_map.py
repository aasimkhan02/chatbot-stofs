import re

_CACHE = {}

def _build_map(ds):
    result = {}

    name_candidates = [v for v in list(ds.data_vars) + list(ds.coords)
    if any(k in v.lower() for k in ("name", "station_name", "stationname"))]

    if not name_candidates:
        return result

    var = name_candidates[0]
    raw = ds[var].values

    for i, entry in enumerate(raw):
        try:
            if hasattr(entry, "__iter__") and not isinstance(entry, str):
                name = bytes(entry).decode("utf-8", errors="replace").strip().strip("\x00")
            else:
                name = str(entry).strip().strip("\x00")
        except Exception:
            continue

        if not name:
            continue

        name_lower = name.lower()
        result[name_lower] = i

        parts = re.split(r"[,\-/]", name_lower)
        for part in parts:
            part = part.strip()
            if len(part) > 3 and part not in result:
                result[part] = i

    return result


def load_station_map(ds):
    global _CACHE
    if not _CACHE:
        _CACHE = _build_map(ds)
    return _CACHE


def get_node_from_location(text, ds=None):
    text = text.lower().strip()

    if ds is not None and not _CACHE:
        load_station_map(ds)

    for name, idx in _CACHE.items():
        if name in text:
            return idx

    return None


def print_stations(ds):
    m = load_station_map(ds)
    print(f"{len(m)} station name entries loaded.")
    for name, idx in sorted(m.items(), key=lambda x: x[1])[:50]:
        print(f"  [{idx:4d}] {name}")
    if len(m) > 50:
        print(f"  ... and {len(m) - 50} more")
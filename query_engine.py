import numpy as np

CACHE = {}

def get_point_data(ds, node_idx):
    try:
        if "station" in ds.sizes:
            n = ds.sizes["station"]
            if node_idx >= n:
                print(f"Station {node_idx} out of range (file has {n} stations)")
                return None
            return ds.isel(station=node_idx)
        if "node" in ds.sizes:
            n = ds.sizes["node"]
            if node_idx >= n:
                print(f"Node {node_idx} out of range (dataset has {n} nodes)")
                return None
            return ds.isel(node=node_idx)
        print("No station/node dimension found")
        return None
    except Exception as e:
        print(f"Error: {e}")
        return None


def get_cached_key(date, node, intent):
    return f"{date}_{node}_{intent}"


def _fetch_values(data, n_timesteps=100):
    return data["zeta"].isel(time=slice(0, n_timesteps)).values


def compute_summary(data, date, node, n_timesteps=100):
    key = get_cached_key(date, node, "summary")
    if key in CACHE:
        return CACHE[key]
    v = _fetch_values(data, n_timesteps)
    result = {
        "mean":   float(np.nanmean(v)),
        "max":    float(np.nanmax(v)),
        "min":    float(np.nanmin(v)),
        "median": float(np.nanmedian(v)),
        "count":  int(np.count_nonzero(~np.isnan(v))),
    }
    CACHE[key] = result
    return result


def compute_skill(data, date, node, n_timesteps=100):
    key = get_cached_key(date, node, "skill")
    if key in CACHE:
        return CACHE[key]
    v = _fetch_values(data, n_timesteps)
    result = {
        "variance": float(np.nanvar(v)),
        "std_dev":  float(np.nanstd(v)),
        "rmse":     float(np.sqrt(np.nanmean(v**2))),
        "cv":       float(np.nanstd(v) / np.nanmean(np.abs(v))) if np.nanmean(np.abs(v)) > 0 else float("nan"),
    }
    CACHE[key] = result
    return result


def compute_trend(data, date, node, n_timesteps=100):
    key = get_cached_key(date, node, "trend")
    if key in CACHE:
        return CACHE[key]
    v = _fetch_values(data, n_timesteps)
    valid = v[~np.isnan(v)]
    x = np.arange(len(valid))
    if len(x) < 2:
        return {"direction": "unknown", "slope": 0.0, "description": "Not enough data"}
    slope = float(np.polyfit(x, valid, 1)[0])
    direction = "rising" if slope > 1e-5 else "falling" if slope < -1e-5 else "stable"
    result = {
        "slope":       slope,
        "direction":   direction,
        "start":       float(valid[0]),
        "end":         float(valid[-1]),
        "net_change":  float(valid[-1] - valid[0]),
        "description": f"Water level is {direction} ({slope:+.6f} m/step)",
    }
    CACHE[key] = result
    return result


def compute_range(data, date, node, n_timesteps=100):
    key = get_cached_key(date, node, "range")
    if key in CACHE:
        return CACHE[key]
    v = _fetch_values(data, n_timesteps)
    result = {
        "max":       float(np.nanmax(v)),
        "min":       float(np.nanmin(v)),
        "range":     float(np.nanmax(v) - np.nanmin(v)),
        "peak_idx":  int(np.nanargmax(v)),
        "trough_idx":int(np.nanargmin(v)),
        "amplitude": float((np.nanmax(v) - np.nanmin(v)) / 2),
    }
    CACHE[key] = result
    return result
import numpy as np

CACHE = {}


def get_point_data(ds, node_idx):
    try:
        if "station" in ds.sizes:
            n = ds.sizes["station"]
            if node_idx >= n:
                return None, f"Station {node_idx} is out of range — this file has {n} stations (0-{n-1})."
            return ds.isel(station=node_idx), None
        if "node" in ds.sizes:
            n = ds.sizes["node"]
            if node_idx >= n:
                return None, f"Node {node_idx} is out of range — dataset has {n} nodes."
            return ds.isel(node=node_idx), None
        return None, "Neither a 'station' nor 'node' dimension was found in the dataset."
    except Exception as e:
        return None, f"Error selecting station: {e}"


def get_cached_key(date, node, intent):
    return f"{date}_{node}_{intent}"


def _fetch_values(data, n_timesteps=100):
    return data["zeta"].isel(time=slice(0, n_timesteps)).values


def _interpret_variability(std):
    if std < 0.05:
        return "very low variability — water level is nearly flat"
    if std < 0.15:
        return "low variability — small tidal fluctuations"
    if std < 0.40:
        return "moderate variability — typical tidal range"
    if std < 0.80:
        return "high variability — significant tidal or surge activity"
    return "very high variability — possible storm surge or extreme event"


def _interpret_trend(slope, direction):
    mag = abs(slope)
    if direction == "stable":
        return "water level is stable with no significant trend"
    qualifier = "slowly" if mag < 1e-4 else "steadily" if mag < 1e-3 else "rapidly"
    return f"water level is {qualifier} {direction} over the period"


def _interpret_range(rng):
    if rng < 0.1:
        return "very small range — minimal tidal activity"
    if rng < 0.5:
        return "small range — moderate tidal regime"
    if rng < 1.5:
        return "moderate range — typical mid-latitude tides"
    if rng < 3.0:
        return "large range — macro-tidal or surge influence likely"
    return "very large range — extreme tidal or storm surge event"


def generate_insight(std, slope, rng):
    if std > 0.5:
        return "High variability — possible storm surge or extreme event"
    if abs(slope) > 1e-3:
        return "Rapid change — possible surge or strong tidal phase"
    if std < 0.15 and abs(slope) < 1e-4:
        return "Tide-dominated signal — stable oscillations, no extreme events"
    if rng < 0.2:
        return "Low activity — weak tidal movement"
    return "Normal tidal behavior"


def compute_summary(data, date, node, n_timesteps=100):
    key = get_cached_key(date, node, "summary")
    if key in CACHE:
        return CACHE[key]
    v = _fetch_values(data, n_timesteps)
    std = float(np.nanstd(v))
    rng = float(np.nanmax(v) - np.nanmin(v))
    result = {
        "mean":        float(np.nanmean(v)),
        "median":      float(np.nanmedian(v)),
        "max":         float(np.nanmax(v)),
        "min":         float(np.nanmin(v)),
        "std":         std,
        "count":       int(np.count_nonzero(~np.isnan(v))),
        "explanation": _interpret_variability(std),
        "insight":     generate_insight(std, 0.0, rng),
    }
    CACHE[key] = result
    return result


def compute_skill(data, date, node, n_timesteps=100):
    key = get_cached_key(date, node, "skill")
    if key in CACHE:
        return CACHE[key]
    v = _fetch_values(data, n_timesteps)
    std = float(np.nanstd(v))
    rng = float(np.nanmax(v) - np.nanmin(v))
    result = {
        "variance":    float(np.nanvar(v)),
        "std_dev":     std,
        "rmse":        float(np.sqrt(np.nanmean(v**2))),
        "cv":          float(std / np.nanmean(np.abs(v))) if np.nanmean(np.abs(v)) > 0 else float("nan"),
        "explanation": _interpret_variability(std),
        "insight":     generate_insight(std, 0.0, rng),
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
        return {
            "direction":   "unknown",
            "slope":       0.0,
            "description": "Not enough data points to determine a trend.",
            "explanation": "",
            "insight":     "",
        }
    slope = float(np.polyfit(x, valid, 1)[0])
    direction = "rising" if slope > 1e-5 else "falling" if slope < -1e-5 else "stable"
    rng = float(np.nanmax(v) - np.nanmin(v))
    std = float(np.nanstd(v))
    result = {
        "slope":       slope,
        "direction":   direction,
        "start":       float(valid[0]),
        "end":         float(valid[-1]),
        "net_change":  float(valid[-1] - valid[0]),
        "description": f"Water level is {direction} ({slope:+.6f} m/step)",
        "explanation": _interpret_trend(slope, direction),
        "insight":     generate_insight(std, slope, rng),
    }
    CACHE[key] = result
    return result


def compute_range(data, date, node, n_timesteps=100):
    key = get_cached_key(date, node, "range")
    if key in CACHE:
        return CACHE[key]
    v = _fetch_values(data, n_timesteps)
    rng = float(np.nanmax(v) - np.nanmin(v))
    std = float(np.nanstd(v))
    result = {
        "max":         float(np.nanmax(v)),
        "min":         float(np.nanmin(v)),
        "range":       rng,
        "peak_idx":    int(np.nanargmax(v)),
        "trough_idx":  int(np.nanargmin(v)),
        "amplitude":   rng / 2,
        "explanation": _interpret_range(rng),
        "insight":     generate_insight(std, 0.0, rng),
    }
    CACHE[key] = result
    return result


def compute_anomalies(data, date, node, n_timesteps=100, threshold=2.0):
    key = get_cached_key(date, node, "anomaly")
    if key in CACHE:
        return CACHE[key]
    v = _fetch_values(data, n_timesteps)
    mean = float(np.nanmean(v))
    std = float(np.nanstd(v))
    indices = [int(i) for i, x in enumerate(v) if abs(x - mean) > threshold * std]
    values_at = [float(v[i]) for i in indices]
    result = {
        "count":      len(indices),
        "indices":    indices,
        "values":     values_at,
        "mean":       mean,
        "std":        std,
        "threshold":  threshold,
        "found":      len(indices) > 0,
    }
    CACHE[key] = result
    return result


def compute_multidate_summary(data_a, data_b, date_a, date_b, node):
    r_a = compute_summary(data_a, date_a, node)
    r_b = compute_summary(data_b, date_b, node)
    delta_mean = r_b["mean"] - r_a["mean"]
    delta_std  = r_b["std"]  - r_a["std"]
    interpretation = []
    if abs(delta_mean) > 0.05:
        direction = "higher" if delta_mean > 0 else "lower"
        interpretation.append(f"Mean water level was {abs(delta_mean):.4f} m {direction} on {date_b}.")
    else:
        interpretation.append("Mean water level was nearly identical across both dates.")
    if abs(delta_std) > 0.02:
        more_or_less = "more" if delta_std > 0 else "less"
        interpretation.append(f"Variability was {more_or_less} pronounced on {date_b}.")
    return {
        date_a:           r_a,
        date_b:           r_b,
        "delta_mean":     delta_mean,
        "delta_std":      delta_std,
        "interpretation": " ".join(interpretation),
    }
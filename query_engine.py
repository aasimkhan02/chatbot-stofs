import dask

CACHE = {}

def get_point_data(ds, node_idx):
    try:
        if "node" not in ds.sizes:
            print("Dataset does not contain 'node'")
            return None

        if node_idx >= ds.sizes["node"]:
            print("Node out of range")
            return None

        point_data = ds.isel(node=node_idx)

        if "zeta" not in point_data:
            print("zeta not found")
            return None

        return point_data

    except Exception as e:
        print("Error:", e)
        return None


def get_cached_key(date, node, intent):
    return f"{date}_{node}_{intent}"


def compute_summary(data, date, node):
    key = get_cached_key(date, node, "summary")
    if key in CACHE:
        return CACHE[key]

    zeta = data["zeta"].isel(time=slice(0, 50))

    mean, max_, min_ = dask.compute(
        zeta.mean(skipna=True),
        zeta.max(skipna=True),
        zeta.min(skipna=True)
    )

    result = {"mean": float(mean), "max": float(max_), "min": float(min_)}
    CACHE[key] = result
    return result


def compute_skill(data, date, node):
    key = get_cached_key(date, node, "skill")
    if key in CACHE:
        return CACHE[key]

    zeta = data["zeta"].isel(time=slice(0, 50))

    var, std = dask.compute(
        zeta.var(skipna=True),
        zeta.std(skipna=True)
    )

    result = {"variance": float(var), "std_dev": float(std)}
    CACHE[key] = result
    return result
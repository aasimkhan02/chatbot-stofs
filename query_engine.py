import numpy as np

def get_point_data(ds, node_idx):
    try:
        if "node" not in ds.dims:
            print("Dataset does not contain 'node' dimension")
            return None

        if node_idx >= ds.dims["node"]:
            print("Node index out of range")
            return None

        point_data = ds.isel(node=node_idx)

        if "zeta" not in point_data:
            print("Variable 'zeta' not found in dataset")
            return None

        return point_data

    except Exception as e:
        print("Error extracting point data:", e)
        return None


def compute_summary(data):
    try:
        zeta = data["zeta"].values

        if zeta is None or len(zeta) == 0:
            return None

        return {
            "mean": float(np.nanmean(zeta)),
            "max": float(np.nanmax(zeta)),
            "min": float(np.nanmin(zeta))
        }

    except Exception as e:
        print("Error computing summary:", e)
        return None
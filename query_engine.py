import time
import numpy as np

def get_point_data(ds, node_idx):
    try:
        print(f"Node {node_idx}")
        return ds.isel(node=node_idx)
    except:
        return None


def compute_summary(data):
    start = time.time()

    zeta = data['zeta'].isel(time=slice(0, 100))
    values = zeta.values

    result = {
        "mean": float(np.mean(values)),
        "max": float(np.max(values)),
        "min": float(np.min(values))
    }

    print(f"Done in {time.time() - start:.2f}s")
    return result
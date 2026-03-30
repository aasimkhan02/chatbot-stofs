import matplotlib.pyplot as plt
import time

def plot_point(data, node_idx):
    print(f"Plotting node {node_idx}")

    start = time.time()

    zeta = data['zeta'].isel(time=slice(0, 50))
    values = zeta.values

    print(f"Data loaded in {time.time() - start:.2f}s")

    plt.figure(figsize=(10, 5))
    plt.plot(values)
    plt.title(f"Node {node_idx}")
    plt.xlabel("Time")
    plt.ylabel("Water level")
    plt.grid(True)

    plt.show()
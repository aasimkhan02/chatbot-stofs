import matplotlib.pyplot as plt
import numpy as np
import time

def plot_point(data, node_idx):
    start = time.time()

    zeta = data['zeta']
    if hasattr(zeta, 'isel'):
        values = zeta.isel(time=slice(0, 100)).values
    else:
        values = np.asarray(zeta)[:100]

    print(f"Data ready in {time.time() - start:.2f}s")

    fig, axes = plt.subplots(2, 1, figsize=(12, 7), height_ratios=[3, 1])

    ax = axes[0]
    ax.plot(values, color="#1f77b4", linewidth=1.5, label="Water Level")
    ax.fill_between(range(len(values)), values, alpha=0.15, color="#1f77b4")
    ax.axhline(np.nanmean(values), color="red", linewidth=1,
               linestyle="--", label=f"Mean ({np.nanmean(values):.3f} m)")
    ax.set_title(f"Water Level — Station {node_idx}", fontsize=14, fontweight="bold")
    ax.set_ylabel("Water Level (m)")
    ax.legend(fontsize=9)
    ax.grid(True, alpha=0.3)

    ax2 = axes[1]
    window = max(5, len(values) // 20)
    rolling_std = [np.std(values[max(0,i-window):i+1]) for i in range(len(values))]
    ax2.plot(rolling_std, color="orange", linewidth=1)
    ax2.set_ylabel("Rolling Std (m)", fontsize=9)
    ax2.set_xlabel("Time Step")
    ax2.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.show()


def plot_compare(station_data: dict):
    fig, ax = plt.subplots(figsize=(12, 5))

    colors = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728"]
    for i, (node, values) in enumerate(station_data.items()):
        color = colors[i % len(colors)]
        values = np.asarray(values)[:100]
        ax.plot(values, color=color, linewidth=1.5, label=f"Station {node}")
        ax.axhline(np.nanmean(values), color=color, linewidth=0.8,
                   linestyle="--", alpha=0.6)

    ax.set_title("Station Comparison", fontsize=14, fontweight="bold")
    ax.set_xlabel("Time Step")
    ax.set_ylabel("Water Level (m)")
    ax.legend()
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.show()
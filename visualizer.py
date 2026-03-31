import matplotlib.pyplot as plt
import numpy as np
import time

def _to_array(zeta, n=100):
    if hasattr(zeta, 'isel'):
        return zeta.isel(time=slice(0, n)).values
    return np.asarray(zeta)[:n]


def plot_point(data, node_idx):
    values = _to_array(data['zeta'])

    fig, axes = plt.subplots(2, 1, figsize=(12, 7), height_ratios=[3, 1])

    ax = axes[0]
    ax.plot(values, color="#1f77b4", linewidth=1.5, label="Water Level")
    ax.fill_between(range(len(values)), values, alpha=0.12, color="#1f77b4")
    mean_val = np.nanmean(values)
    ax.axhline(mean_val, color="red", linewidth=1, linestyle="--",
               label=f"Mean ({mean_val:.3f} m)")
    ax.set_title(f"Water Level — Station {node_idx}", fontsize=14, fontweight="bold")
    ax.set_ylabel("Water Level (m)")
    ax.legend(fontsize=9)
    ax.grid(True, alpha=0.3)

    ax2 = axes[1]
    window = max(5, len(values) // 20)
    rolling_std = [np.std(values[max(0, i - window):i + 1]) for i in range(len(values))]
    ax2.plot(rolling_std, color="orange", linewidth=1)
    ax2.set_ylabel("Rolling Std (m)", fontsize=9)
    ax2.set_xlabel("Time Step")
    ax2.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.show()


def plot_compare(station_data: dict):
    """Two stations, one date."""
    fig, axes = plt.subplots(2, 1, figsize=(12, 7), height_ratios=[3, 1])

    colors = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728"]
    all_values = {}
    for i, (node, values) in enumerate(station_data.items()):
        v = np.asarray(values)[:100]
        all_values[node] = v
        color = colors[i % len(colors)]
        axes[0].plot(v, color=color, linewidth=1.5, label=f"Station {node}")
        axes[0].axhline(np.nanmean(v), color=color, linewidth=0.8,
                        linestyle="--", alpha=0.7,
                        label=f"Mean {node} ({np.nanmean(v):.3f} m)")

    axes[0].set_title("Station Comparison", fontsize=14, fontweight="bold")
    axes[0].set_ylabel("Water Level (m)")
    axes[0].legend(fontsize=9)
    axes[0].grid(True, alpha=0.3)

    # Difference panel
    vals = list(all_values.values())
    if len(vals) == 2:
        diff = vals[0] - vals[1]
        axes[1].bar(range(len(diff)), diff,
                    color=["#d62728" if d > 0 else "#1f77b4" for d in diff],
                    alpha=0.6, width=1.0)
        nodes = list(all_values.keys())
        axes[1].set_ylabel(f"Δ (St.{nodes[0]} − St.{nodes[1]}) m", fontsize=9)
        axes[1].axhline(0, color="black", linewidth=0.8)
        axes[1].grid(True, alpha=0.3)

    axes[1].set_xlabel("Time Step")
    plt.tight_layout()
    plt.show()


def plot_multidate(date_data: dict, node_idx):
    """One station, two dates."""
    fig, axes = plt.subplots(2, 1, figsize=(12, 7), height_ratios=[3, 1])

    colors = ["#1f77b4", "#ff7f0e"]
    all_values = {}
    for i, (date, values) in enumerate(date_data.items()):
        v = np.asarray(values)[:100]
        all_values[date] = v
        color = colors[i % len(colors)]
        axes[0].plot(v, color=color, linewidth=1.5, label=f"{date}")
        axes[0].axhline(np.nanmean(v), color=color, linewidth=0.8,
                        linestyle="--", alpha=0.7,
                        label=f"Mean {date} ({np.nanmean(v):.3f} m)")

    axes[0].set_title(f"Station {node_idx} — Multi-Date Comparison",
                      fontsize=14, fontweight="bold")
    axes[0].set_ylabel("Water Level (m)")
    axes[0].legend(fontsize=9)
    axes[0].grid(True, alpha=0.3)

    # Difference panel
    vals = list(all_values.values())
    dates = list(all_values.keys())
    if len(vals) == 2:
        diff = vals[0] - vals[1]
        axes[1].bar(range(len(diff)), diff,
                    color=["#2ca02c" if d > 0 else "#d62728" for d in diff],
                    alpha=0.6, width=1.0)
        axes[1].set_ylabel(f"Δ ({dates[0]} − {dates[1]}) m", fontsize=9)
        axes[1].axhline(0, color="black", linewidth=0.8)
        axes[1].grid(True, alpha=0.3)

    axes[1].set_xlabel("Time Step")
    plt.tight_layout()
    plt.show()
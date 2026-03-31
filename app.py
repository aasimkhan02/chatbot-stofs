import streamlit as st
import matplotlib.pyplot as plt
import numpy as np

from data_loader import load_data
import time
from query_engine import (get_point_data, compute_summary, compute_skill,
                          compute_trend, compute_range, compute_anomalies,
                          compute_multidate_summary, CACHE, get_cached_key)
from validator import log_query
from nlp_engine import (parse_query, HELP_TEXT, unknown_intent_message,
                        no_station_message, no_date_message,
                        compare_two_stations_message, compare_two_dates_message)
from station_map import load_station_map

st.set_page_config(page_title="STOFS Chatbot", layout="wide")
st.title("STOFS Data Chatbot")
st.caption("Query NOAA STOFS-2D-Global ocean model data")

with st.sidebar:
    st.header("Example Queries")
    for ex in [
        "plot station 8 20260125",
        "summary station 8 20260125",
        "skill station 8 20260125",
        "trend station 8 20260125",
        "range station 8 20260125",
        "compare station 8 and station 12 20260125",
        "compare station 8 20260124 vs 20260125",
    ]:
        st.code(ex)
    with st.expander("All commands"):
        st.text(HELP_TEXT)


@st.cache_resource
def get_dataset(date):
    ds = load_data(date, use_points=True)
    load_station_map(ds)
    return ds


def warn(msg):
    st.warning(msg)
    st.stop()


t_start = time.time()

query = st.text_input("Ask a question about ocean water levels",
                      placeholder="e.g. trend station 8 20260125")

if not query:
    st.stop()

parsed = parse_query(query)
intent = parsed["intent"]
date   = parsed["date"]
dates  = parsed["dates"]

if intent == "help":
    st.text(HELP_TEXT)
    st.stop()

if not date:
    warn(no_date_message())

ds = get_dataset(date)

parsed = parse_query(query, ds=ds)
intent = parsed["intent"]
node   = parsed["node"]
nodes  = parsed["nodes"]

if intent == "multidate":
    if len(dates) < 2:
        warn(compare_two_dates_message())
    if node is None:
        warn(no_station_message())

    with st.status("Running multi-date comparison...", expanded=True) as status:
        ds_a = get_dataset(dates[0])
        ds_b = get_dataset(dates[1])
        parsed2 = parse_query(query, ds=ds_a)
        node = parsed2["node"]
        data_a, err_a = get_point_data(ds_a, node)
        data_b, err_b = get_point_data(ds_b, node)
        if data_a is None: warn(err_a)
        if data_b is None: warn(err_b)
        r = compute_multidate_summary(data_a, data_b, dates[0], dates[1], node)
        status.update(label="Done", state="complete")

    st.subheader(f"Station {node} — {dates[0]} vs {dates[1]}")
    col1, col2, col3 = st.columns(3)
    col1.metric(f"Mean {dates[0]}", f"{r[dates[0]]['mean']:+.4f} m")
    col2.metric(f"Mean {dates[1]}", f"{r[dates[1]]['mean']:+.4f} m",
                delta=f"{r['delta_mean']:+.4f} m")
    col3.metric("Std Change", f"{r['delta_std']:+.4f} m")
    st.info(r["interpretation"])

    va = data_a["zeta"].isel(time=slice(0, 100)).values
    vb = data_b["zeta"].isel(time=slice(0, 100)).values
    fig, axes = plt.subplots(2, 1, figsize=(11, 7), height_ratios=[3, 1])
    axes[0].plot(va, label=dates[0], linewidth=1.5)
    axes[0].plot(vb, label=dates[1], linewidth=1.5)
    axes[0].set_title(f"Station {node} — Multi-Date", fontweight="bold")
    axes[0].set_ylabel("Water Level (m)")
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)
    diff = va - vb
    axes[1].bar(range(len(diff)), diff,
                color=["#2ca02c" if d > 0 else "#d62728" for d in diff],
                alpha=0.6, width=1.0)
    axes[1].axhline(0, color="black", linewidth=0.8)
    axes[1].set_ylabel(f"({dates[0]} - {dates[1]}) m", fontsize=9)
    axes[1].set_xlabel("Time Step")
    axes[1].grid(True, alpha=0.3)
    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)
    st.stop()

if intent == "compare":
    if len(nodes) < 2:
        warn(compare_two_stations_message())

    with st.status("Comparing stations...", expanded=True) as status:
        data_a, err_a = get_point_data(ds, nodes[0])
        data_b, err_b = get_point_data(ds, nodes[1])
        if data_a is None: warn(err_a)
        if data_b is None: warn(err_b)
        va = data_a["zeta"].isel(time=slice(0, 100)).values
        vb = data_b["zeta"].isel(time=slice(0, 100)).values
        status.update(label="Done", state="complete")

    st.subheader(f"Station {nodes[0]} vs Station {nodes[1]} — {date}")
    mean_diff = abs(float(va.mean()) - float(vb.mean()))
    col1, col2, col3 = st.columns(3)
    col1.metric(f"Station {nodes[0]} mean", f"{float(va.mean()):+.4f} m")
    col2.metric(f"Station {nodes[1]} mean", f"{float(vb.mean()):+.4f} m")
    col3.metric("Difference", f"{mean_diff:.4f} m")

    if mean_diff < 0.02:
        st.info("Stations are behaving very similarly on this date.")
    elif mean_diff < 0.15:
        st.info("Minor difference — likely local bathymetric variation.")
    else:
        st.warning("Significant difference — stations may be in distinct tidal regimes.")

    fig, axes = plt.subplots(2, 1, figsize=(11, 7), height_ratios=[3, 1])
    axes[0].plot(va, label=f"Station {nodes[0]}", linewidth=1.5)
    axes[0].plot(vb, label=f"Station {nodes[1]}", linewidth=1.5)
    axes[0].set_ylabel("Water Level (m)")
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)
    diff = va - vb
    axes[1].bar(range(len(diff)), diff,
                color=["#d62728" if d > 0 else "#1f77b4" for d in diff],
                alpha=0.6, width=1.0)
    axes[1].axhline(0, color="black", linewidth=0.8)
    axes[1].set_ylabel(f"(St.{nodes[0]} - St.{nodes[1]}) m", fontsize=9)
    axes[1].set_xlabel("Time Step")
    axes[1].grid(True, alpha=0.3)
    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)
    st.stop()

if node is None:
    warn(no_station_message())

with st.status("Running query...", expanded=True) as status:
    data, err = get_point_data(ds, node)
    if data is None:
        status.update(label="Error", state="error")
        warn(err)

    st.subheader(f"Station {node} — {date}")

    if intent == "plot":
        key = get_cached_key(date, node, "plot")
        if key not in CACHE:
            CACHE[key] = data["zeta"].isel(time=slice(0, 100)).values
        values = CACHE[key]
        status.update(label="Done", state="complete")

        fig, axes = plt.subplots(2, 1, figsize=(11, 7), height_ratios=[3, 1])
        ax = axes[0]
        ax.plot(values, color="#1f77b4", linewidth=1.5)
        ax.fill_between(range(len(values)), values, alpha=0.12, color="#1f77b4")
        ax.axhline(np.nanmean(values), color="red", linewidth=1, linestyle="--",
                   label=f"Mean ({np.nanmean(values):.3f} m)")
        ax.set_title(f"Water Level — Station {node} ({date})", fontweight="bold")
        ax.set_ylabel("Water Level (m)")
        ax.legend()
        ax.grid(True, alpha=0.3)
        window = max(5, len(values) // 20)
        rolling_std = [np.std(values[max(0, i - window):i + 1]) for i in range(len(values))]
        axes[1].plot(rolling_std, color="orange", linewidth=1)
        axes[1].set_ylabel("Rolling Std (m)")
        axes[1].set_xlabel("Time Step")
        axes[1].grid(True, alpha=0.3)
        plt.tight_layout()
        st.pyplot(fig)
        plt.close(fig)

    elif intent == "summary":
        r = compute_summary(data, date, node)
        status.update(label="Done", state="complete")
        cols = st.columns(5)
        for col, (k, v) in zip(cols, list(r.items())[:5]):
            col.metric(k.replace("_", " ").title(), f"{v:.4f}" if k != "count" else str(v))
        st.info(r["explanation"])
        st.caption(f"Insight: {r['insight']}")

    elif intent == "skill":
        r = compute_skill(data, date, node)
        status.update(label="Done", state="complete")
        cols = st.columns(4)
        for col, (k, v) in zip(cols, list(r.items())[:4]):
            col.metric(k.replace("_", " ").title(), f"{v:.6f}")
        st.info(r["explanation"])
        st.caption(f"Insight: {r['insight']}")

    elif intent == "trend":
        r = compute_trend(data, date, node)
        status.update(label="Done", state="complete")
        arrow = "up" if r["direction"] == "rising" else "down" if r["direction"] == "falling" else "stable"
        st.markdown(f"**{arrow} — {r['description']}**")
        col1, col2, col3 = st.columns(3)
        col1.metric("Start", f"{r['start']:.4f} m")
        col2.metric("End", f"{r['end']:.4f} m")
        col3.metric("Net Change", f"{r['net_change']:+.4f} m")
        st.info(r["explanation"])
        st.caption(f"Insight: {r['insight']}")

    elif intent == "range":
        r = compute_range(data, date, node)
        status.update(label="Done", state="complete")
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Max", f"{r['max']:.4f} m", f"step {r['peak_idx']}")
        col2.metric("Min", f"{r['min']:.4f} m", f"step {r['trough_idx']}")
        col3.metric("Range", f"{r['range']:.4f} m")
        col4.metric("Amplitude", f"{r['amplitude']:.4f} m")
        st.info(r["explanation"])
        st.caption(f"Insight: {r['insight']}")

    elif intent == "anomaly":
        r = compute_anomalies(data, date, node)
        status.update(label="Done", state="complete")
        if r["found"]:
            st.warning(f"{r['count']} anomalies detected at steps: {r['indices'][:10]}")
            rows = [{"Step": idx, "Value (m)": round(val, 4)} for idx, val in zip(r["indices"][:10], r["values"][:10])]
            import pandas as pd
            st.dataframe(pd.DataFrame(rows), use_container_width=True)
            st.caption(f"Values exceed {r['threshold']} standard deviations from mean ({r['mean']:+.4f} m).")
        else:
            st.success(f"No anomalies detected. All values within {r['threshold']} std of mean.")

    elif intent == "explain":
        r_sum   = compute_summary(data, date, node)
        r_trend = compute_trend(data, date, node)
        r_range = compute_range(data, date, node)
        status.update(label="Done", state="complete")
        st.markdown(f"**{r_trend['insight']}**")
        st.write(f"Mean water level is **{r_sum['mean']:+.4f} m** over {r_sum['count']} time steps.")
        st.write(f"Trend: {r_trend['description']}")
        st.write(f"Tidal range: {r_range['range']:.4f} m — {r_range['explanation']}")

    else:
        status.update(label="Unrecognised", state="error")
        st.warning(unknown_intent_message())
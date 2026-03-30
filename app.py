import streamlit as st
import matplotlib.pyplot as plt
import numpy as np

from data_loader import load_data
from query_engine import (get_point_data, compute_summary, compute_skill,
                          compute_trend, compute_range, CACHE, get_cached_key)
from nlp_engine import parse_query, HELP_TEXT

st.set_page_config(page_title="STOFS Chatbot", layout="wide")
st.title("STOFS Data Chatbot")
st.caption("Query NOAA STOFS-2D-Global ocean model data")

with st.sidebar:
    st.header("Example Queries")
    for ex in [
        "plot station 8 date 20260125",
        "summary station 8 20260125",
        "skill station 8 20260125",
        "trend station 8 20260125",
        "range station 8 20260125",
        "compare station 8 and station 12 date 20260125",
    ]:
        st.code(ex)
    st.markdown("---")
    st.markdown("Named locations also work: `show new york 20260125`")
    with st.expander("All commands"):
        st.text(HELP_TEXT)

@st.cache_resource
def get_dataset(date):
    return load_data(date, use_points=True)

query = st.text_input("Ask a question about ocean water levels",
placeholder="e.g. trend station 8 date 20260125")

if query:
    parsed = parse_query(query)
    intent = parsed["intent"]
    date   = parsed["date"]
    node   = parsed["node"]
    nodes  = parsed["nodes"]

    if intent == "help":
        st.text(HELP_TEXT)
        st.stop()

    if not date:
        st.warning("No date found. Include a date like `20260125` or `january 25 2026`.")
        st.stop()

    if intent == "compare" and len(nodes) < 2:
        st.warning("Provide two stations: `compare station 8 and station 12 date 20260125`")
        st.stop()

    if intent not in ("compare",) and node is None:
        st.warning("No station found. Use `station N` or a location name.")
        st.stop()

    with st.status("Running query...", expanded=True) as status:
        ds = get_dataset(date)
        status.write(f"Dataset loaded — {ds.sizes.get('station','?')} stations available.")

        if intent == "compare":
            data_a = get_point_data(ds, nodes[0])
            data_b = get_point_data(ds, nodes[1])
            if data_a is None or data_b is None:
                status.update(label="Invalid station index", state="error")
                st.stop()
            va = data_a["zeta"].isel(time=slice(0, 100)).values
            vb = data_b["zeta"].isel(time=slice(0, 100)).values
            status.update(label="Done", state="complete")

            st.subheader(f"Station {nodes[0]} vs Station {nodes[1]} | {date}")
            col1, col2, col3 = st.columns(3)
            col1.metric(f"Station {nodes[0]} mean", f"{float(va.mean()):.4f} m")
            col2.metric(f"Station {nodes[1]} mean", f"{float(vb.mean()):.4f} m")
            col3.metric("Difference", f"{abs(float(va.mean())-float(vb.mean())):.4f} m")

            fig, ax = plt.subplots(figsize=(11, 4))
            ax.plot(va, label=f"Station {nodes[0]}", linewidth=1.5)
            ax.plot(vb, label=f"Station {nodes[1]}", linewidth=1.5)
            ax.set_xlabel("Time Step"); ax.set_ylabel("Water Level (m)")
            ax.legend(); ax.grid(True, alpha=0.3)
            st.pyplot(fig); plt.close(fig)

        else:
            data = get_point_data(ds, node)
            if data is None:
                status.update(label="Invalid station", state="error"); st.stop()

            st.subheader(f"Station {node} | {date}")

            if intent == "summary":
                r = compute_summary(data, date, node)
                status.update(label="Done", state="complete")
                cols = st.columns(5)
                for col, (k, v) in zip(cols, r.items()):
                    col.metric(k.capitalize(), f"{v:.4f}" if k != "count" else str(v))

            elif intent == "plot":
                key = get_cached_key(date, node, "plot")
                if key not in CACHE:
                    CACHE[key] = data["zeta"].isel(time=slice(0, 100)).values
                values = CACHE[key]
                status.update(label="Done", state="complete")

                fig, axes = plt.subplots(2, 1, figsize=(11, 6), height_ratios=[3, 1])
                ax = axes[0]
                ax.plot(values, color="#1f77b4", linewidth=1.5)
                ax.fill_between(range(len(values)), values, alpha=0.12, color="#1f77b4")
                ax.axhline(np.nanmean(values), color="red", linewidth=1, linestyle="--",
                           label=f"Mean ({np.nanmean(values):.3f} m)")
                ax.set_title(f"Water Level — Station {node} ({date})", fontweight="bold")
                ax.set_ylabel("Water Level (m)"); ax.legend(); ax.grid(True, alpha=0.3)
                window = max(5, len(values) // 20)
                rolling_std = [np.std(values[max(0,i-window):i+1]) for i in range(len(values))]
                axes[1].plot(rolling_std, color="orange", linewidth=1)
                axes[1].set_ylabel("Rolling Std (m)"); axes[1].set_xlabel("Time Step")
                axes[1].grid(True, alpha=0.3)
                plt.tight_layout()
                st.pyplot(fig); plt.close(fig)

            elif intent == "skill":
                r = compute_skill(data, date, node)
                status.update(label="Done", state="complete")
                cols = st.columns(4)
                for col, (k, v) in zip(cols, r.items()):
                    col.metric(k.replace("_", " ").title(), f"{v:.6f}")

            elif intent == "trend":
                r = compute_trend(data, date, node)
                status.update(label="Done", state="complete")
                arrow = "rise" if r["direction"] == "rising" else "down" if r["direction"] == "falling" else "➡️"
                st.markdown(f"### {arrow} {r['description']}")
                col1, col2, col3 = st.columns(3)
                col1.metric("Start", f"{r['start']:.4f} m")
                col2.metric("End", f"{r['end']:.4f} m")
                col3.metric("Net Change", f"{r['net_change']:+.4f} m")

            elif intent == "range":
                r = compute_range(data, date, node)
                status.update(label="Done", state="complete")
                col1, col2, col3, col4 = st.columns(4)
                col1.metric("Max", f"{r['max']:.4f} m", f"at step {r['peak_idx']}")
                col2.metric("Min", f"{r['min']:.4f} m", f"at step {r['trough_idx']}")
                col3.metric("Range", f"{r['range']:.4f} m")
                col4.metric("Amplitude", f"{r['amplitude']:.4f} m")

            else:
                status.update(label="Unknown intent", state="error")
                st.info("Type 'help' to see supported queries.")
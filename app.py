import streamlit as st
import matplotlib.pyplot as plt
from dask.diagnostics import ProgressBar
import dask

from data_loader import load_data
from query_engine import get_point_data
from nlp_engine import parse_query

dask.config.set(scheduler="threads")

st.set_page_config(page_title="STOFS Chatbot", layout="wide")

st.title("STOFS Data Chatbot")
st.caption("Query ocean model data")

with st.sidebar:
    st.header("Examples")
    st.write("plot node 100 date 20260125")
    st.write("summary station 200 20260125")
    st.write("skill node 100 date 20260125")

@st.cache_resource
def get_data(date):
    return load_data(date)

query = st.text_input("Enter your query")

if query:
    parsed = parse_query(query)

    intent = parsed["intent"]
    date = parsed["date"]
    node = parsed["node"]

    if not intent or not date or node is None:
        st.warning("Try: plot node 100 date 20260125")
        st.stop()

    status = st.status("Running query...", expanded=True)

    status.write("Loading dataset metadata from S3...")
    ds = get_data(date)

    status.write("Extracting node data...")
    data = get_point_data(ds, node)

    if data is None:
        status.update(label="Invalid node", state="error")
        st.stop()

    st.subheader(f"Node {node} | {date}")

    if intent == "summary":
        status.write("Downloading data and computing summary...")

        with ProgressBar():
            zeta = data["zeta"].isel(time=slice(0, 500)).compute()

        summary = {
            "mean": float(zeta.mean()),
            "max": float(zeta.max()),
            "min": float(zeta.min())
        }

        status.update(label="Completed", state="complete")

        col1, col2, col3 = st.columns(3)
        col1.metric("Mean", f"{summary['mean']:.3f}")
        col2.metric("Max", f"{summary['max']:.3f}")
        col3.metric("Min", f"{summary['min']:.3f}")

    elif intent == "plot":
        status.write("Downloading data for visualization...")

        with ProgressBar():
            zeta = data['zeta'].isel(time=slice(0, 100)).compute()

        status.write("Rendering plot...")

        fig, ax = plt.subplots()
        ax.plot(zeta.values)
        ax.set_title(f"Node {node}")
        ax.set_xlabel("Time")
        ax.set_ylabel("Water Level")

        st.pyplot(fig)

        status.update(label="Completed", state="complete")

    elif intent == "skill":
        status.write("Downloading data and computing skill metrics...")

        with ProgressBar():
            zeta = data["zeta"].isel(time=slice(0, 500)).compute()

        skill = {
            "variance": float(zeta.var()),
            "std_dev": float(zeta.std())
        }

        status.update(label="Completed", state="complete")

        col1, col2 = st.columns(2)
        col1.metric("Variance", f"{skill['variance']:.3f}")
        col2.metric("Std Dev", f"{skill['std_dev']:.3f}")
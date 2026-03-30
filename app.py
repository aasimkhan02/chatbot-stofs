import streamlit as st
from performance_config import setup_performance
from data_loader import load_data
from query_engine import get_point_data, compute_summary
from nlp_engine import parse_query
import matplotlib.pyplot as plt

setup_performance()

st.title("STOFS chatbot")

query = st.text_input("Ask something")

if 'ds_cache' not in st.session_state:
    st.session_state.ds_cache = {}

if query:
    parsed = parse_query(query)

    intent = parsed["intent"]
    date = parsed["date"]
    node_idx = parsed["node"]

    if not intent or not date or node_idx is None:
        st.error("Could not understand query")
    else:
        if date not in st.session_state.ds_cache:
            with st.spinner("Loading dataset..."):
                st.session_state.ds_cache[date] = load_data(date)

        ds = st.session_state.ds_cache[date]
        data = get_point_data(ds, node_idx)

        if intent == "summary":
            summary = compute_summary(data)
            st.write(summary)

        elif intent == "plot":
            zeta = data['zeta'].isel(time=slice(0, 50)).values

            fig, ax = plt.subplots()
            ax.plot(zeta)
            ax.set_title(f"Node {node_idx}")

            st.pyplot(fig)
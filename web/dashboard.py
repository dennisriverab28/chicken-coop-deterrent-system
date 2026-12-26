"""Streamlit dashboard for the coop's event log. Original version by Saheel Faisal.

Run from the project root: streamlit run web/dashboard.py
"""
import os
import sys

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from event_logger import COUNT_EVENT, MOTION_EVENT, fetch_events  # noqa: E402

st.set_page_config(page_title="Chicken Coop Dashboard", layout="wide")
st.title("🐔 Chicken Coop Dashboard")


def load(event):
    df = pd.DataFrame(fetch_events(event), columns=["timestamp", "context"])
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    return df


detections = load(MOTION_EVENT)
counts = load(COUNT_EVENT)

st.sidebar.subheader("🔍 Filter detections")
selected_date = st.sidebar.date_input("Date", pd.to_datetime("today"))

left, right = st.columns(2)

with left:
    st.subheader("📋 Motion detections")
    on_date = detections[detections["timestamp"].dt.date == selected_date]
    if on_date.empty:
        st.write("No detections on this date.")
    else:
        st.dataframe(on_date[["timestamp"]])

with right:
    st.subheader("📊 Detections by hour (all dates)")
    if detections.empty:
        st.write("No detections yet.")
    else:
        fig, ax = plt.subplots()
        detections.groupby(detections["timestamp"].dt.hour).size().plot(
            kind="bar", color="#FF4B4B", ax=ax)
        ax.set_xlabel("Hour of the day")
        ax.set_ylabel("Detections")
        st.pyplot(fig)

st.subheader("🐔 Chicken count over time")
if counts.empty:
    st.write("No chickens counted yet.")
else:
    fig, ax = plt.subplots()
    ax.plot(counts["timestamp"], counts["context"].astype(int), marker="o", color="#FFA500")
    ax.set_xlabel("Time")
    ax.set_ylabel("Chickens counted")
    st.pyplot(fig)

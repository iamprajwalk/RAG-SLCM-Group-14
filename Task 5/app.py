"""Standalone preview of the Task 5 frontend without backend setup."""

import streamlit as st
from ui import render_header, render_overview

st.set_page_config(page_title="Group 14 · Task 5 UI", layout="wide")
render_header()
render_overview(12, 4, 75)
st.info("This is the Task 5 interface preview. Run Integrated App/app.py for live document search, exam papers, quizzes and revision insights.")
st.tabs(["Ask", "Question paper", "MCQ quiz", "Study plan"])

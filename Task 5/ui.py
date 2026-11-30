"""Reusable Streamlit presentation for the Group 14 student app."""

from __future__ import annotations

import streamlit as st


STYLE = """
<style>
  .stApp { background: #101827; color: #eef3ff; }
  .block-container { max-width: 1180px; padding-top: 2.2rem; }
  [data-testid="stSidebar"] { background: #172338; }
  .hero { background: linear-gradient(125deg,#172b58,#344f9b 67%,#6378bf);
          color: white; border-radius: 22px; padding: 2rem 2.4rem; margin-bottom: 1.4rem; }
  .hero .eyebrow { text-transform: uppercase; letter-spacing: .14em; font-size: .78rem; opacity: .8; }
  .hero h1 { color: white; font-size: 2.35rem; margin: .5rem 0; }
  .hero p { color: #e9edff; margin: 0; max-width: 700px; }
  div[data-testid="stMetric"] { background: #1c2b43; padding: 1rem 1.2rem;
          border: 1px solid #344665; border-radius: 14px; }
  .flow { color: #b6c5e2; font-size: .93rem; margin: .6rem 0 1rem; }
</style>
"""


def render_header() -> None:
    st.markdown(STYLE, unsafe_allow_html=True)
    st.markdown("""<div class="hero"><div class="eyebrow">The Data Alchemists · Group 14</div>
    <h1>Study with evidence. Practice with purpose.</h1>
    <p>Turn your own notes into cited answers, realistic papers, quizzes and a focused revision plan.</p>
    </div>""", unsafe_allow_html=True)
    st.markdown('<div class="flow">1. Add material &nbsp; → &nbsp; 2. Ask and practice &nbsp; → &nbsp; 3. Review progress</div>', unsafe_allow_html=True)


def render_overview(study_count: int, pyq_count: int, quiz_score: float | None) -> None:
    columns = st.columns(3)
    columns[0].metric("Study passages", study_count)
    columns[1].metric("Past-paper passages", pyq_count)
    columns[2].metric("Latest quiz", "—" if quiz_score is None else f"{quiz_score:.0f}%")


def render_source(source: dict) -> None:
    with st.expander(f"{source['citation']} {source['source']} · {source['location']}"):
        st.write(source["excerpt"])


def render_quiz_dashboard(evaluation: dict, performance: dict, recommendations: list[str]) -> None:
    st.subheader("Your result")
    first, second = st.columns(2)
    first.metric("Score", f"{evaluation['score']:.0f}%")
    second.metric("Correct", f"{evaluation['correct']} / {evaluation['total']}")
    if performance:
        st.write("**Topic performance**")
        for topic, details in performance.items():
            st.write(f"{topic} · {details['status']} · {details['accuracy']:.0f}%")
            st.progress(max(0., min(1., details["accuracy"] / 100)))
    if recommendations:
        st.write("**What to revise next**")
        for recommendation in recommendations:
            st.write(f"• {recommendation}")

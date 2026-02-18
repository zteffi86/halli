"""
Hallar DSS v2 — Innviðareiknir
===============================
Multi-page decision support system for Hallar development.
Run: streamlit run hallar_app.py
"""
import streamlit as st

st.set_page_config(
    page_title="Hallar — Innviðareiknir",
    page_icon="🏗️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Session state defaults ──
defaults = {
    "opt_results": None,
    "opt_mix": None,
    "opt_nyt": None,
    "use_optimizer": False,
    "saved_scenarios": [],
    # Widget defaults (Aðalskipulag)
    "area_ha": 80.0,
    "nyt_v": 0.410,
    "br_price": 120000,
    "hagkvaemt_pct": 0,
    "mix_studio": 20,
    "mix_2bed": 30,
    "mix_3bed": 25,
    "mix_4bed": 10,
    "mix_radhus": 10,
    "mix_serbyli": 5,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ── Navigation (hidden from sidebar — shown horizontally on page) ──
pg = st.navigation([
    st.Page("pages/landing.py",          title="Yfirlit", icon="🏠", default=True),
    st.Page("pages/forsendur.py",        title="Forsendur", icon="🏗️"),
    st.Page("pages/aaetlun.py",          title="Áfangaskipting", icon="📅"),
    st.Page("pages/samningsgerd.py",     title="Fjárhagsgreining", icon="📋"),
    st.Page("pages/ardsemisgreining.py", title="Arðsemisgreining", icon="💰"),
    st.Page("pages/adilagreining.py",    title="Aðilagreining", icon="🏢"),
    st.Page("pages/prof.py",             title="Næmnigreining",  icon="🔍"),
], position="hidden")
pg.run()
"""
Page 3: Próf — Standast þetta skoðun?
Sensitivity analysis, breakeven boundaries, scenario comparison.
(Under construction)
"""
import streamlit as st
from hallar_engine import SHARED_CSS, render_nav

st.markdown(SHARED_CSS, unsafe_allow_html=True)

st.markdown('<h1 style="font-size:1.8rem; font-weight:700; margin:0 0 4px 0;">Innviðareiknir Halla</h1>',
            unsafe_allow_html=True)
render_nav("prof")

st.markdown("### Næmnigreining — Standast þetta skoðun?")

if "page1" not in st.session_state:
    st.warning("Stilltu forsendur fyrst á Forsendur-síðunni.")
else:
    st.info("Þessi síða er í vinnslu — næmnigreining (tornado), brotamörk og sviðsmyndir koma hér.")
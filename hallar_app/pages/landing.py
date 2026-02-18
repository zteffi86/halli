"""
Landing page — Innviðareiknir Halla
Explains the tool and the 3-step process before the user starts.
"""
import streamlit as st
from hallar_engine import SHARED_CSS

st.markdown(SHARED_CSS, unsafe_allow_html=True)

st.markdown('<h1 class="page-title">Innviðareiknir Halla</h1>',
            unsafe_allow_html=True)

st.markdown("""<div class="landing-hero">
<h2 style="font-size:1.3rem; font-weight:600; margin:0 0 8px; color:#1a202c;">
Hversu marga skóla þarf nýtt hverfi í Úlfarsárdal?</h2>
<p style="margin:0; color:#4a5568; font-size:0.95rem; line-height:1.6;">
Svarið fer eftir <strong>hvaða blöndu af íbúðum</strong> verður byggt — fleiri fjölskylduíbúðir
þýða fleiri börn og fleiri skóla. Þessi reiknir hjálpar þér að áætla innviðaþörf og kostnað
í þremur skrefum.</p>
</div>""", unsafe_allow_html=True)

# Three steps
c1, c2, c3 = st.columns(3)

with c1:
    st.markdown("""<div class="step-card">
    <div class="step-num">1</div>
    <div class="step-title">Forsendur</div>
    <div class="step-body">
    Veldu íbúðablöndun — handvirkt eða með bestunarvél sem finnur
    hagkvæmustu samsetninguna. Grafið sýnir hversu marga skóla þarf
    miðað við 100% innviðaþörf.</div>
    </div>""", unsafe_allow_html=True)

with c2:
    st.markdown("""<div class="step-card">
    <div class="step-num">2</div>
    <div class="step-title">Áfangaskipting</div>
    <div class="step-body">
    Ákveddu hversu mikið af innviðunum verður byggt og hvenær.
    Borðið sýnir kostnað og tekjur af byggingarrétti eftir
    áfanga — og hvort verkefnið gengur upp fjárhagslega.</div>
    </div>""", unsafe_allow_html=True)

with c3:
    st.markdown("""<div class="step-card">
    <div class="step-num">3</div>
    <div class="step-title">Næmnigreining</div>
    <div class="step-body">
    Prófaðu hvað gerist ef forsendur breytast — börn á íbúð, byggingarréttur,
    kostnaður skóla. Hvaða forsendur skipta mestu máli og hvar eru
    brotamörkin?</div>
    </div>""", unsafe_allow_html=True)

st.markdown("", unsafe_allow_html=True)

if st.button("Byrja →", type="primary", use_container_width=True, key="go_start"):
    st.switch_page("pages/forsendur.py")

st.markdown("""<div class="landing-note">
Reiknirinn byggir á opinberum forsendum úr verklýsingu Úlfarsárdals og
rauntölum frá Dalskóla. Allar forsendur eru breytanlegar og sýnilegar.
</div>""", unsafe_allow_html=True)

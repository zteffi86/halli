"""
Page 4: Arðsemisgreining — Er þetta arðbært?
=============================================
Byggingarkostnaður (slider á síðu 3) er heildarkostnaður á m² sem
inniheldur innviði og gatnagerð. Hér er honum skipt niður:
  net bygging + innviðir + gatnagerð + fjármögnun = heildarkostnaður.
Markaðsverð ákvarðar arðsemi.
"""
import streamlit as st
import plotly.graph_objects as go

from hallar_engine import SHARED_CSS, render_nav

st.markdown(SHARED_CSS, unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════
#  HEADER + GATE
# ═══════════════════════════════════════════════════════════════════

st.markdown('<h1 class="page-title">Arðsemisgreining</h1>',
            unsafe_allow_html=True)
render_nav("ardsemi")

if "page3" not in st.session_state:
    st.markdown("""<div class="intro-card">
    Kláraðu Fjárhagsgreiningu fyrst — þar er kostnaðargrunnur verkefnisins.
    </div>""", unsafe_allow_html=True)
    if st.button("← Fara á Fjárhagsgreiningu", type="primary"):
        st.switch_page("pages/samningsgerd.py")
    st.stop()

p3 = st.session_state["page3"]

phase_flows = p3["phase_flows"]
winner_apts = p3["winner_apts"]
total_yrs = p3["total_yrs"]
avg_sqm = p3["avg_sqm"]
constr_cost_ksqm = p3["constr_cost_ksqm"]
total_financing = p3["total_financing"]
total_constr = p3["total_constr"]     # NET (slider minus infra/gatn)
total_infra = p3["total_infra"]
total_gatn = p3["total_gatn"]
bank_pct = p3["bank_pct"]
bk_rate = p3["bk_rate"]
pf_rate = p3["pf_rate"]
crr_surcharge = p3["crr_surcharge"]
avg_blended = p3["avg_blended_rate"]
n_phases = p3["n_phases"]

winner_floor_area = winner_apts * avg_sqm

PROJECT_START_YR = 2028


# ═══════════════════════════════════════════════════════════════════
#  SLIDER: markaðsverð
# ═══════════════════════════════════════════════════════════════════

st.markdown("""<p class="preset-label" style="margin-top:16px;">
Markaðsverð íbúða</p>""", unsafe_allow_html=True)

market_price_ksqm = st.slider(
    "Markaðsverð (þ.kr/m²)",
    min_value=500, max_value=1500, value=900, step=25,
    key="market_price_ksqm",
    help="Söluverð íbúða. 700–900 hagkvæmt, 900–1100 meðal, 1100+ vandað.")

st.caption(
    f"Byggingarkostnaður {constr_cost_ksqm:,} þ.kr/m² (slider á síðu 3) "
    f"er heildarkostnaður sem inniheldur innviði og gatnagerð. "
    f"Fjármögnunarkostnaður ({avg_blended*100:.1f}% veginn vextir) "
    f"bætist við."
)


# ═══════════════════════════════════════════════════════════════════
#  TOTALS
# ═══════════════════════════════════════════════════════════════════

# total_constr is already NET (slider − infra − gatn)
# So: net_constr + infra + gatn = slider × floor area (no double count)
tot_build = total_constr + total_infra + total_gatn  # = slider × area
tot_cost = tot_build + total_financing
tot_revenue = winner_floor_area * market_price_ksqm * 1000 / 1e6
tot_profit = tot_revenue - tot_cost
tot_margin = tot_profit / tot_revenue * 100 if tot_revenue > 0 else 0

# Per-m²
constr_psm = total_constr * 1e6 / max(1, winner_floor_area) / 1000
infra_psm = total_infra * 1e6 / max(1, winner_floor_area) / 1000
gatn_psm = total_gatn * 1e6 / max(1, winner_floor_area) / 1000
fin_psm = total_financing * 1e6 / max(1, winner_floor_area) / 1000
cost_psm = (tot_cost * 1e6 / max(1, winner_floor_area) / 1000)
be_ksqm = cost_psm


# ═══════════════════════════════════════════════════════════════════
#  RESULTS BANNER
# ═══════════════════════════════════════════════════════════════════

margin_bg = ("rgba(34,197,94,0.25)" if tot_margin >= 0
             else "rgba(220,38,38,0.25)")

st.markdown(f"""<div class="results-hero" style="color:#fff;">
<span class="big-num" style="color:#fff;">
    {cost_psm:,.0f} þ.kr/m² heildarkostnaður</span>
<span class="detail" style="color:#fff;">
    Bygging {constr_psm:,.0f} + innviðir {infra_psm:,.0f} +
    gatnagerð {gatn_psm:,.0f} +
    fjármögnun {fin_psm:,.0f}</span>
<span class="school-count"
    style="color:#fff; background:{margin_bg};">
    Framlegð {tot_margin:+.1f}% · hagnaður {tot_profit:+,.0f} M
    við markaðsverð {market_price_ksqm:,} þ.kr/m²</span>
<span class="caveat" style="color:#cbd5e1;">
    {winner_apts:,} íbúðir · {avg_sqm:.0f} m² ·
    {total_yrs} ár · {n_phases} áfangar ·
    jafnvægisverð {be_ksqm:,.0f} þ.kr/m²
</span>
</div>""", unsafe_allow_html=True)

if market_price_ksqm < be_ksqm:
    st.markdown(f"""<div style="background:#fef2f2;
        border:1px solid #fecaca; border-radius:8px;
        padding:10px 16px; margin:6px 0;
        font-size:0.85rem; color:#991b1b !important;">
    <strong>Undir jafnvægisverði.</strong>
    Markaðsverð {market_price_ksqm:,} þ.kr/m² er undir
    jafnvægisverði {be_ksqm:,.0f} þ.kr/m².
    Verkefnið tapar {abs(tot_profit):,.0f} M.
    </div>""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════
#  COST STACK CHART
# ═══════════════════════════════════════════════════════════════════

st.markdown("""<p class="preset-label" style="margin-top:16px;">
Kostnaður á fermetra</p>""", unsafe_allow_html=True)

LAYERS = [
    ("Bygging",     constr_psm,  "#d97706"),
    ("Innviðir",    infra_psm,   "#dc2626"),
    ("Gatnagerð",   gatn_psm,    "#7c3aed"),
    ("Fjármögnun",  fin_psm,     "#be185d"),
]

fig = go.Figure()

cum = 0
for label, val, clr in LAYERS:
    fig.add_trace(go.Bar(
        name=label,
        x=[val], y=["Kostnaður"],
        orientation="h",
        marker=dict(color=clr, line=dict(width=0)),
        text=f"{label}: {val:,.0f}",
        textposition="inside",
        textfont=dict(color="white", size=12,
                      family="DM Sans, -apple-system, sans-serif"),
        insidetextanchor="middle",
        base=cum,
        hovertemplate=f"{label}: %{{x:,.0f}} þ.kr/m²<extra></extra>",
    ))
    cum += val

# Market price line
fig.add_vline(
    x=market_price_ksqm,
    line=dict(color="#059669", width=3, dash="dash"),
    annotation_text=f"Markaðsverð: {market_price_ksqm:,}",
    annotation_position="top",
    annotation_font=dict(size=12, color="#059669"),
)

fig.update_layout(
    height=120,
    margin=dict(l=10, r=20, t=30, b=10),
    barmode="stack",
    showlegend=False,
    xaxis=dict(
        tickformat=",", ticksuffix=" þ.kr",
        tickfont=dict(size=11, color="#4a5568"),
        gridcolor="#f0f0f0",
        range=[0, max(cum * 1.15, market_price_ksqm * 1.1)],
    ),
    yaxis=dict(visible=False),
    plot_bgcolor="#fafbfc", paper_bgcolor="white",
    font=dict(family="DM Sans, -apple-system, sans-serif"),
    hoverlabel=dict(bgcolor="#ffffff", bordercolor="#e2e5ea",
                    font=dict(size=12, color="#1a202c")),
)

st.plotly_chart(fig, use_container_width=True, key="cost_stack")

# Margin summary
margin_psm = market_price_ksqm - cost_psm
m_sign = "+" if margin_psm >= 0 else ""
m_clr = "#059669" if margin_psm >= 0 else "#dc2626"
m_lbl = "Framlegð" if margin_psm >= 0 else "Tap"

st.markdown(f"""<div style="display:flex; justify-content:center;
    gap:40px; margin:4px 0 16px; font-size:0.95rem;">
<span style="color:#4a5568;">Kostnaður:
    <strong>{cost_psm:,.0f}</strong> þ.kr/m²</span>
<span style="color:#059669;">Markaðsverð:
    <strong>{market_price_ksqm:,}</strong> þ.kr/m²</span>
<span style="color:{m_clr}; font-weight:700;">
    {m_lbl}: {m_sign}{margin_psm:,.0f} þ.kr/m²
    ({m_sign}{margin_psm/max(1,market_price_ksqm)*100:.1f}%)</span>
</div>""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════
#  PER-PHASE CARDS
# ═══════════════════════════════════════════════════════════════════

st.markdown("""<p class="preset-label" style="margin-top:16px;">
Arðsemi eftir áföngum</p>""", unsafe_allow_html=True)

for pf in phase_flows:
    w_apts = pf["winner_apts"]
    floor_area = w_apts * avg_sqm

    infra = pf["infra_cost"]
    gatn = pf["gatn_cost"]
    # Net construction (gross slider minus infra/gatn for this phase)
    gross_ph = w_apts * avg_sqm * constr_cost_ksqm * 1000 / 1e6
    constr = gross_ph - infra - gatn
    fin = pf["fin_cost"]

    total_ph = constr + infra + gatn + fin
    revenue = floor_area * market_price_ksqm * 1000 / 1e6
    profit = revenue - total_ph
    margin = profit / revenue * 100 if revenue > 0 else 0
    be = total_ph / max(1, floor_area) * 1e6 / 1000

    if margin >= 10:
        border_clr = "#059669"
    elif margin >= 0:
        border_clr = "#d97706"
    else:
        border_clr = "#dc2626"

    mc = "#059669" if margin >= 0 else "#dc2626"
    crr_badge = (" <span style='background:#fef3c7; color:#92400e; "
                 "padding:1px 8px; border-radius:4px; font-size:0.72rem;'>"
                 "CRR III</span>" if pf["crr_on"] else "")

    st.markdown(f"""<div style="background:#ffffff;
        border:1px solid #e8ebef; border-left:4px solid {border_clr};
        border-radius:8px; padding:14px 18px; margin:8px 0;
        box-shadow:0 1px 2px rgba(0,0,0,0.03);">
    <div style="display:flex; justify-content:space-between;
        align-items:baseline; flex-wrap:wrap;">
        <div>
            <strong style="color:#1a202c; font-size:1rem;">
                Áfangi {pf['phase']}</strong>
            <span style="color:#6b7280; font-size:0.85rem; margin-left:8px;">
                ár {pf['yr_start']}–{pf['yr_end']} ·
                {w_apts:,} íbúðir ·
                vextir {pf['blended_rate']*100:.1f}%{crr_badge}
            </span>
        </div>
        <span style="color:{mc}; font-weight:700; font-size:1.05rem;">
            {profit:+,.0f} M ({margin:+.1f}%)</span>
    </div>
    <div style="display:flex; gap:14px; margin-top:8px;
        font-size:0.82rem; color:#6b7280; flex-wrap:wrap;">
        <span>Tekjur: <strong style="color:#059669;">
            {revenue:,.0f} M</strong></span>
        <span>Bygging: <strong>{constr:,.0f}</strong></span>
        <span>Innviðir: <strong>{infra:,.0f}</strong></span>
        <span>Gatnagerð: <strong>{gatn:,.0f}</strong></span>
        <span>Fjármögnun: <strong style="color:#be185d;">
            {fin:,.0f} M</strong></span>
        <span>Jafnvægi: {be:,.0f} þ.kr/m²</span>
    </div>
    </div>""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════
#  SENSITIVITY: BREAK-EVEN vs BANK SHARE
# ═══════════════════════════════════════════════════════════════════

st.markdown("""<p class="preset-label" style="margin-top:16px;">
Jafnvægisverð eftir fjármögnunarblöndu</p>""", unsafe_allow_html=True)

st.caption(
    "Hvernig breytist jafnvægisverð eftir hlutfalli bankafjármögnunar? "
    "Meira frá lífeyrissjóði → lægra jafnvægisverð."
)

blend_range = list(range(0, 105, 5))
be_sweep = []

for test_bank in blend_range:
    test_bk_w = test_bank / 100
    test_pf_w = 1 - test_bk_w
    test_fin = 0.0
    for pf in phase_flows:
        build_years = pf["yr_end"] - pf["yr_start"] + 1
        cal_start = PROJECT_START_YR + pf["yr_start"] - 1
        crr_on = cal_start >= 2028
        eff_bk = bk_rate / 100 + (crr_surcharge / 100 if crr_on else 0)
        eff_pf = pf_rate / 100
        bl = test_bk_w * eff_bk + test_pf_w * eff_pf

        infra = pf["infra_cost"]
        gatn = pf["gatn_cost"]
        gross_ph = pf["winner_apts"] * avg_sqm * constr_cost_ksqm * 1000 / 1e6
        net_constr = gross_ph - infra - gatn

        fin_front = (infra + gatn) * build_years * bl
        fin_constr = net_constr * 0.5 * build_years * bl
        test_fin += fin_front + fin_constr

    test_cost = tot_build + test_fin  # build total doesn't change
    test_be = test_cost / max(1, winner_floor_area) * 1e6 / 1000
    be_sweep.append(test_be)

fig_be = go.Figure()

fig_be.add_trace(go.Scatter(
    x=blend_range, y=be_sweep,
    mode="lines",
    name="Jafnvægisverð",
    line=dict(color="#1e3a5f", width=3),
    fill="tozeroy",
    fillcolor="rgba(30,58,95,0.06)",
    hovertemplate=("Banki %{x}% → "
                   "Jafnvægi %{y:,.0f} þ.kr/m²<extra></extra>"),
))

fig_be.add_trace(go.Scatter(
    x=[bank_pct], y=[be_ksqm],
    mode="markers",
    name=f"Núverandi ({bank_pct}% banki)",
    marker=dict(size=12, color="#dc2626", symbol="diamond"),
    hovertemplate=f"{bank_pct}% banki → {be_ksqm:,.0f}<extra></extra>",
))

fig_be.add_hline(
    y=market_price_ksqm,
    line=dict(color="#059669", width=2, dash="dash"),
    annotation_text=f"Markaðsverð: {market_price_ksqm:,}",
    annotation_position="top left",
    annotation_font=dict(size=11, color="#059669"),
)

fig_be.add_hrect(
    y0=0, y1=market_price_ksqm,
    fillcolor="rgba(34,197,94,0.04)", line_width=0,
)

fig_be.update_layout(
    height=380,
    margin=dict(l=60, r=20, t=30, b=50),
    xaxis=dict(
        title="Hlutfall bankafjármögnunar (%)",
        title_font=dict(size=12, color="#4a5568"),
        ticksuffix="%",
        tickfont=dict(size=11, color="#4a5568"),
        gridcolor="#f0f0f0",
        range=[-2, 102],
    ),
    yaxis=dict(
        title="Jafnvægisverð (þ.kr/m²)",
        title_font=dict(size=12, color="#4a5568"),
        tickformat=",",
        tickfont=dict(size=11, color="#4a5568"),
        gridcolor="#f0f0f0",
    ),
    legend=dict(
        orientation="h", yanchor="bottom", y=1.04,
        xanchor="center", x=0.5,
        font=dict(size=11, color="#1a202c"),
    ),
    plot_bgcolor="#fafbfc", paper_bgcolor="white",
    font=dict(family="DM Sans, -apple-system, sans-serif"),
    hoverlabel=dict(bgcolor="#ffffff", bordercolor="#e2e5ea",
                    font=dict(size=12, color="#1a202c")),
)

st.plotly_chart(fig_be, use_container_width=True, key="breakeven_chart")


# ═══════════════════════════════════════════════════════════════════
#  INSIGHTS
# ═══════════════════════════════════════════════════════════════════

fin_per_apt = total_financing / max(1, winner_apts)
st.markdown(f"""<div style="background:#f0f4f8; border:1px solid #d0d5dd;
    border-radius:8px; padding:10px 16px; margin:6px 0;
    font-size:0.85rem; color:#374151;">
<strong>Fjármögnunarkostnaður:</strong>
{fin_psm:,.0f} þ.kr/m² ({fin_per_apt:,.1f} M á íbúð) við {bank_pct}%
bankafjármögnun og vegna vexti {avg_blended*100:.1f}%.
</div>""", unsafe_allow_html=True)

# Max affordable bank share
if be_sweep[0] < market_price_ksqm:
    max_bank = 100
    for i, be_val in enumerate(be_sweep):
        if be_val > market_price_ksqm:
            if i > 0:
                prev = be_sweep[i - 1]
                frac = (market_price_ksqm - prev) / max(1, be_val - prev)
                max_bank = blend_range[i - 1] + frac * 5
            else:
                max_bank = 0
            break
    if max_bank < 100:
        st.markdown(f"""<div style="background:#fffbeb;
        border:1px solid #fde68a; border-radius:8px;
        padding:10px 16px; margin:6px 0;
        font-size:0.85rem; color:#92400e !important;">
        <strong>Hámarks bankahlutfall:</strong>
        Við markaðsverð {market_price_ksqm:,} þ.kr/m² er verkefnið
        arðbært allt að ~{max_bank:.0f}% bankafjármögnun.
        </div>""", unsafe_allow_html=True)


# ── Save for downstream ──
st.session_state.page4 = dict(
    market_price_ksqm=market_price_ksqm,
    tot_revenue=tot_revenue,
    tot_cost=tot_cost,
    tot_profit=tot_profit,
    tot_margin=tot_margin,
    be_ksqm=be_ksqm,
)
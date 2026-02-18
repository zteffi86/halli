"""
Page 3: Fjárhagsgreining — Financial Analysis
===============================================
Full capital stack: infrastructure + apartment construction + financing.
BR releases after infrastructure completion per phase (bygg fyrst).
Phase detail cards → exposure chart → qualification requirements.
"""
import streamlit as st
import plotly.graph_objects as go

from hallar_engine import (
    KG_COST, PS_COST, COM_SHARE, BRC,
    GATN_FJOLBYLI, GATN_SERBYLI, GATN_ATVINNUH,
    SHARED_CSS, calc_phase_table, infra_key, render_nav,
)

st.markdown(SHARED_CSS, unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════
#  PAGE GATE
# ═══════════════════════════════════════════════════════════════════

st.markdown('<h1 class="page-title">Fjárhagsgreining</h1>',
            unsafe_allow_html=True)
render_nav("fjargreining")

if "page2" not in st.session_state:
    st.markdown("""<div class="intro-card">
    Ljúktu fyrst við Áfangaskiptingu (síðu 2) — þar ákvarðarðu
    áfanga, skólastaðsetningu og tímalínu sem þessi síða
    byggir á.
    </div>""", unsafe_allow_html=True)
    if st.button("← Fara á Áfangaskiptingu", type="primary"):
        st.switch_page("pages/aaetlun.py")
    st.stop()

p1 = st.session_state.page1
p2 = st.session_state.page2

PROJECT_START_YR = 2028

# ═══════════════════════════════════════════════════════════════════
#  SLIDERS — one clean row
# ═══════════════════════════════════════════════════════════════════

st.markdown("""<p class="preset-label" style="margin-top:16px;">
Forsendur fjárhagsgreiningar</p>""", unsafe_allow_html=True)

_c1, _c2, _c3, _c4 = st.columns(4)
with _c1:
    n_phases = st.select_slider(
        "Fjöldi áfanga",
        options=[1, 2, 3, 4, 5],
        value=3,
        key="n_phases",
        help="Fleiri áfangar = minni skuldbinding í einu.")
with _c2:
    constr_cost_ksqm = st.slider(
        "Byggingakostn. (þ.kr/m²)",
        min_value=350, max_value=700, value=500, step=25,
        key="constr_cost_ksqm",
        help="350–450 einföld, 450–550 meðal, 600+ vandað.")
with _c3:
    bank_pct = st.slider(
        "Bankahlutfall (%)",
        min_value=0, max_value=100, value=50, step=5,
        key="bank_pct",
        help="0% = alfarið lífeyrissjóður. 100% = alfarið banki.")
with _c4:
    bk_rate = st.slider(
        "Bankavextir (%)",
        min_value=7.0, max_value=16.0, value=11.5, step=0.25,
        format="%.1f%%",
        key="bk_rate",
        help="Framkvæmdalán: 10–13%.")

# Fixed assumptions
PF_RATE = 7.0     # Lífeyrissjóðsvextir — stable, less variable
CRR_SURCHARGE = 1.5  # CRR III álag — baked in post-2027
pf_rate = PF_RATE
crr_surcharge = CRR_SURCHARGE

bk_w = bank_pct / 100
pf_w = 1 - bk_w
_base_blended = bk_w * bk_rate + pf_w * pf_rate

st.caption(
    f"Veginn vextir: {bk_w:.0%} banki × {bk_rate:.1f}% + "
    f"{pf_w:.0%} lífeyrissjóður × {pf_rate:.1f}% "
    f"= **{_base_blended:.1f}%** "
    f"(+ CRR III {crr_surcharge:.1f}% á bankahlut eftir 2027)."
)


# ═══════════════════════════════════════════════════════════════════
#  PHASE COMPUTATION
# ═══════════════════════════════════════════════════════════════════

total_yrs = p2["total_yrs"]
_yrs_per_phase = total_yrs / n_phases
phase_pcts = [round(100 / n_phases)] * n_phases
phase_pcts[-1] = 100 - sum(phase_pcts[:-1])
phase_years = [round(_yrs_per_phase)] * n_phases
phase_years[-1] = total_yrs - sum(phase_years[:-1])

_r = {"apts": p2["apts"], "sqm": p1.get("sqm", 100)}
phases = calc_phase_table(
    _r, p2["brr"], p2["area"],
    phase_pcts, phase_years,
    p2["kg_years"], p2["ps_years"],
)
last = phases[-1]
avg_sqm = p1.get("sqm", 100)

# Weighted gatnagerð rate from housing mix
_mix = p1.get("mix", {})
_fjolbyli_types = {"studio", "2bed", "3bed", "4bed"}
_serbyli_types = {"radhus", "serbyli"}
_fjolbyli_share = sum(_mix.get(t, 0) for t in _fjolbyli_types) / max(1, sum(_mix.values()))
_serbyli_share = sum(_mix.get(t, 0) for t in _serbyli_types) / max(1, sum(_mix.values()))
_gatn_rate = round(_fjolbyli_share * GATN_FJOLBYLI + _serbyli_share * GATN_SERBYLI)

# Derive per-phase values
for ph in phases:
    ph["winner_apts"] = ph["added"]
    _br_per_apt = avg_sqm * p2["brr"] / 1e6 if p2["brr"] > 0 else 1
    ph["city_apts"] = max(0, int(ph["br_remaining"] / _br_per_apt))
    ph["gatn_cost"] = ph["added"] * avg_sqm * _gatn_rate / 1e6

_cum_gatn = 0
for ph in phases:
    _cum_gatn += ph["gatn_cost"]
    ph["cum_gatn"] = _cum_gatn

total_apts = sum(ph["added"] for ph in phases)
winner_apts = sum(ph["winner_apts"] for ph in phases)
city_apts = sum(ph["city_apts"] for ph in phases)
total_infra = last["cum_infra"]
total_gatn = last["cum_gatn"]
city_br_value = sum(ph["br_remaining"] for ph in phases)

# Gross construction = slider × floor area (this INCLUDES infra + gatn)
_gross_constr = winner_apts * avg_sqm * constr_cost_ksqm * 1000 / 1e6
# Net construction = gross minus infra and gatn (which are shown separately)
total_constr = _gross_constr - total_infra - total_gatn


# ═══════════════════════════════════════════════════════════════════
#  EXPOSURE + FINANCING CALCULATION
#  Model: "Bygg fyrst" — BR releases after infra completion
# ═══════════════════════════════════════════════════════════════════

release_sched = [0, 0, 0, 1.0]
milestones = ["Samningur", "Framkvæmdir hefjast",
              "Innviðir klárir", "Afhending → BR losnar"]
model_key = "A"
model_name = "Bygg fyrst"

phase_flows = []
total_financing = 0.0

for ph in phases:
    infra = ph["infra_cost"]
    br_for_infra = infra
    gatn_phase = ph["gatn_cost"]
    # Gross = slider × floor area; net = gross minus infra & gatn (shown separately)
    _gross_phase = ph["winner_apts"] * avg_sqm * constr_cost_ksqm * 1000 / 1e6
    constr_phase = _gross_phase - infra - gatn_phase

    build_years = ph["yr_end"] - ph["yr_start"] + 1

    # ── Financing cost ──
    cal_start = PROJECT_START_YR + ph["yr_start"] - 1
    crr_on = cal_start >= 2028
    eff_bk = bk_rate / 100 + (crr_surcharge / 100 if crr_on else 0)
    eff_pf = pf_rate / 100
    blended_rate = bk_w * eff_bk + pf_w * eff_pf

    # Front-loaded (infra + gatn): full exposure × duration
    fin_front = (infra + gatn_phase) * build_years * blended_rate
    # Construction: 50% average exposure × duration (linear drawdown)
    fin_constr = constr_phase * 0.5 * build_years * blended_rate
    fin_phase = fin_front + fin_constr
    total_financing += fin_phase

    # ── Milestone spending ──
    infra_spend = [0, infra * 0.30, infra * 0.40, infra * 0.30]
    gatn_spend = [0, gatn_phase, 0, 0]
    constr_spend = [0, constr_phase * 0.20, constr_phase * 0.40,
                    constr_phase * 0.40]
    br_release = [frac * br_for_infra for frac in release_sched]

    # Financing accrues proportionally across milestones
    fin_spend = [0, fin_phase * 0.20, fin_phase * 0.35, fin_phase * 0.45]

    cum_infra_sp = 0
    cum_constr_sp = 0
    cum_gatn_sp = 0
    cum_fin_sp = 0
    cum_release = 0
    exposure_points = []
    for step in range(4):
        cum_infra_sp += infra_spend[step]
        cum_constr_sp += constr_spend[step]
        cum_gatn_sp += gatn_spend[step]
        cum_fin_sp += fin_spend[step]
        cum_release += br_release[step]

        full_exposure = cum_infra_sp + cum_constr_sp + cum_gatn_sp + cum_fin_sp
        infra_exposure = cum_infra_sp - cum_release

        exposure_points.append({
            "milestone": milestones[step],
            "infra_spend": infra_spend[step],
            "constr_spend": constr_spend[step],
            "gatn_spend": gatn_spend[step],
            "fin_spend": fin_spend[step],
            "br_release": br_release[step],
            "cum_infra": cum_infra_sp,
            "cum_constr": cum_constr_sp,
            "cum_gatn": cum_gatn_sp,
            "cum_fin": cum_fin_sp,
            "cum_spend": full_exposure,
            "cum_release": cum_release,
            "infra_exposure": infra_exposure,
            "full_exposure": full_exposure,
        })

    phase_flows.append({
        "phase": ph["phase"],
        "yr_start": ph["yr_start"],
        "yr_end": ph["yr_end"],
        "added": ph["added"],
        "winner_apts": ph["winner_apts"],
        "city_apts": ph["city_apts"],
        "infra_cost": infra,
        "constr_cost": constr_phase,
        "gatn_cost": gatn_phase,
        "fin_cost": fin_phase,
        "total_cost": infra + constr_phase + gatn_phase + fin_phase,
        "build_years": build_years,
        "blended_rate": blended_rate,
        "crr_on": crr_on,
        "br_total": ph["br_total"],
        "br_for_winner": br_for_infra,
        "br_remaining": ph["br_remaining"],
        "exposure_points": exposure_points,
        "max_infra_exposure": max(
            ep["infra_exposure"] for ep in exposure_points),
        "max_full_exposure": max(
            ep["full_exposure"] for ep in exposure_points),
    })


# ═══════════════════════════════════════════════════════════════════
#  SUMMARY BANNER
# ═══════════════════════════════════════════════════════════════════

total_all = total_constr + total_infra + total_gatn + total_financing
avg_blended = (sum(pf["blended_rate"] for pf in phase_flows)
               / max(1, len(phase_flows)))

st.markdown(f"""<div class="results-hero" style="color:#fff;">
<span class="detail" style="color:#fff; font-weight:700; font-size:1.05rem;">
    {len(phases)} áfangar · {total_yrs} ár ·
    {total_apts:,} íbúðir samtals</span>
<span class="school-count" style="color:#fff;">
    {total_all:,.0f} M heildarverkefni</span>
<span class="caveat" style="color:#cbd5e1; width:100%;">
    Innviðir: {total_infra:,.0f} M
    ({p2['nk_obl']} leiksk. + {p2['np_obl']} grunnsk.) ·
    Gatnagerð: {total_gatn:,.0f} M ·
    Íbúðabyggingar: {total_constr:,.0f} M ·
    Fjármögnun: {total_financing:,.0f} M
    (vextir {avg_blended*100:.1f}%)</span>
<span class="caveat" style="color:#cbd5e1; width:100%;">
    Aðili: {winner_apts:,} íbúðir ({winner_apts/total_apts:.0%})
    · byggingarréttur {last['cum_infra']:,.0f} M ·
    Borg: afgangsbyggingarréttur {city_br_value:,.0f} M
    — jafngildir {city_apts:,} íbúðum til sölu sérstaklega</span>
</div>""", unsafe_allow_html=True)

st.markdown(f"""<div style="font-size:0.72rem; color:#94a3b8; margin-top:2px;
    line-height:1.4;">
Gatnagerð: vegið meðaltal {_gatn_rate:,.0f} kr/m² (A+B gjald).
Fjölbýli {GATN_FJOLBYLI:,} · sérbýli {GATN_SERBYLI:,} · atvinnuh. {GATN_ATVINNUH:,} kr/m².
Samþykkt 191/2025, sept. 2025. Aðili leggur götur sjálfur.
</div>""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════
#  PHASE DETAIL CARDS
# ═══════════════════════════════════════════════════════════════════

st.markdown("""<p class="preset-label" style="margin-top:16px;">
Fjárhagsyfirlit eftir áföngum</p>""", unsafe_allow_html=True)

st.caption(
    "Aðili fær byggingarrétt sem svarar til kostnaðar innviða í hverjum áfanga. "
    "Hann fjármagnar innviði, gatnagerð og byggingu sinna íbúða. "
    "Fjármögnunarkostnaður reiknast af vegnum vöxtum."
)

for pf in phase_flows:
    ph = phases[pf["phase"] - 1]
    _exp_clr = "#dc2626" if pf["max_full_exposure"] > 0 else "#059669"

    build_parts = []
    if ph["new_kg"] > 0:
        build_parts.append(
            f"{ph['new_kg']} leikskóli ({ph['new_kg'] * KG_COST:,} M)")
    if ph["new_ps"] > 0:
        build_parts.append(
            f"{ph['new_ps']} grunnskóli ({ph['new_ps'] * PS_COST:,} M)")
    build_str = (" + ".join(build_parts)
                 if build_parts else "enginn nýr skóli")

    crr_badge = (" <span style='background:#fef3c7; color:#92400e; "
                 "padding:1px 6px; border-radius:4px; "
                 "font-size:0.7rem;'>CRR III</span>"
                 if pf["crr_on"] else "")

    # Milestone table rows
    ms_rows = ""
    for ep in pf["exposure_points"]:
        infra_str = (f'<span style="color:#dc2626;">'
                     f'−{ep["infra_spend"]:,.0f}</span>'
                     if ep["infra_spend"] > 0 else "—")
        constr_str = (f'<span style="color:#c2410c;">'
                      f'−{ep["constr_spend"]:,.0f}</span>'
                      if ep["constr_spend"] > 0 else "—")
        gatn_str = (f'<span style="color:#7c3aed;">'
                    f'−{ep["gatn_spend"]:,.0f}</span>'
                    if ep["gatn_spend"] > 0 else "—")
        fin_str = (f'<span style="color:#be185d;">'
                   f'−{ep["fin_spend"]:,.0f}</span>'
                   if ep["fin_spend"] > 0 else "—")
        release_str = (f'<span style="color:#059669;">'
                       f'+{ep["br_release"]:,.0f}</span>'
                       if ep["br_release"] > 0 else "—")
        exp_clr = "#dc2626" if ep["full_exposure"] > 0 else "#059669"
        ms_rows += f"""<tr style="border-bottom:1px solid #f1f5f9;">
            <td style="padding:4px 8px; font-size:0.80rem;">
                {ep['milestone']}</td>
            <td style="padding:4px 8px; font-size:0.80rem;
                text-align:right;">{infra_str}</td>
            <td style="padding:4px 8px; font-size:0.80rem;
                text-align:right;">{constr_str}</td>
            <td style="padding:4px 8px; font-size:0.80rem;
                text-align:right;">{gatn_str}</td>
            <td style="padding:4px 8px; font-size:0.80rem;
                text-align:right;">{fin_str}</td>
            <td style="padding:4px 8px; font-size:0.80rem;
                text-align:right;">{release_str}</td>
            <td style="padding:4px 8px; font-size:0.80rem;
                text-align:right; color:{exp_clr};
                font-weight:500;">{ep['full_exposure']:,.0f}</td>
        </tr>"""

    st.markdown(f"""<div style="background:#ffffff;
        border:1px solid #e8ebef; border-radius:8px;
        padding:12px 16px; margin:6px 0;
        box-shadow:0 1px 2px rgba(0,0,0,0.03);">
    <div style="display:flex; justify-content:space-between;
        align-items:baseline; flex-wrap:wrap;">
        <div>
            <strong style="color:#1a202c; font-size:1rem;">
            Áfangi {pf['phase']}</strong>
            <span style="color:#6b7280; font-size:0.85rem;
                margin-left:8px;">
                ár {pf['yr_start']}–{pf['yr_end']} ·
                {ph['added']:,} íbúðir ·
                vextir {pf['blended_rate']*100:.1f}%{crr_badge}
            </span>
        </div>
        <div style="text-align:right;">
            <span style="color:{_exp_clr}; font-weight:600;
                font-size:0.95rem;">
                {pf['max_full_exposure']:,.0f} M</span>
            <span style="color:#94a3b8; font-size:0.8rem;
                margin-left:6px;">hámarks skuldbinding</span>
        </div>
    </div>
    <div style="display:flex; gap:14px; margin-top:6px;
        font-size:0.82rem; color:#6b7280; flex-wrap:wrap;">
        <span>Innviðir: <strong>{pf['infra_cost']:,.0f} M</strong>
            ({build_str})</span>
        <span>Byggingar: <strong style="color:#c2410c;">
            {pf['constr_cost']:,.0f} M</strong></span>
        <span>Gatnagerð: <strong style="color:#7c3aed;">
            {pf['gatn_cost']:,.0f} M</strong></span>
        <span>Fjármögnun: <strong style="color:#be185d;">
            {pf['fin_cost']:,.0f} M</strong></span>
        <span>BR aðila: <strong style="color:#059669;">
            {pf['br_for_winner']:,.0f} M</strong></span>
    </div>
    <table style="width:100%; margin-top:8px; border-collapse:collapse;">
        <thead>
            <tr style="border-bottom:2px solid #e2e8f0;">
                <th style="padding:4px 8px; font-size:0.75rem;
                    text-align:left; color:#94a3b8;">Áfangi</th>
                <th style="padding:4px 8px; font-size:0.75rem;
                    text-align:right; color:#94a3b8;">Innviðir</th>
                <th style="padding:4px 8px; font-size:0.75rem;
                    text-align:right; color:#94a3b8;">Byggingar</th>
                <th style="padding:4px 8px; font-size:0.75rem;
                    text-align:right; color:#94a3b8;">Gatnagerð</th>
                <th style="padding:4px 8px; font-size:0.75rem;
                    text-align:right; color:#94a3b8;">Fjármögnun</th>
                <th style="padding:4px 8px; font-size:0.75rem;
                    text-align:right; color:#94a3b8;">BR losnar</th>
                <th style="padding:4px 8px; font-size:0.75rem;
                    text-align:right; color:#94a3b8;">Skuldbinding</th>
            </tr>
        </thead>
        <tbody>{ms_rows}</tbody>
    </table>
    </div>""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════
#  CUMULATIVE EXPOSURE CHART
# ═══════════════════════════════════════════════════════════════════

st.markdown("""<p class="preset-label" style="margin-top:16px;">
Fjármögnunarþörf aðila yfir verkefnið</p>""", unsafe_allow_html=True)

st.caption(
    "Uppsöfnuð skuldbinding aðila innan hvers áfanga. "
    "Svæðin sýna kostnaðarlög (innviðir, byggingar, gatnagerð, fjármögnun). "
    "Blá lína = heildarskuldbinding. Byggingarréttur losnar við afhendingu."
)

MILESTONE_NAMES = ["Samningur", "Framkvæmdir", "Innv. klárir", "Afhending"]

wf_x = []
wf_full_exposure = []
wf_infra_cum = []
wf_constr_cum = []
wf_gatn_cum = []
wf_fin_cum = []
br_releases = []

for pf in phase_flows:
    for j, ep in enumerate(pf["exposure_points"]):
        label = f"Áf.{pf['phase']} {MILESTONE_NAMES[j]}"
        wf_x.append(label)
        wf_full_exposure.append(ep["full_exposure"])
        wf_infra_cum.append(ep["cum_infra"])
        wf_constr_cum.append(ep["cum_constr"])
        wf_gatn_cum.append(ep["cum_gatn"])
        wf_fin_cum.append(ep["cum_fin"])

        if j == 3 and ep["cum_release"] > 0:
            br_releases.append((
                len(wf_x) - 1, label, ep["cum_release"]))

peak_full_exposure = max(wf_full_exposure)
peak_total_idx = wf_full_exposure.index(peak_full_exposure)

# Stacked layers
wf_layer2 = [i + c for i, c in zip(wf_infra_cum, wf_constr_cum)]
wf_layer3 = [a + g for a, g in zip(wf_layer2, wf_gatn_cum)]
wf_layer4 = [a + f for a, f in zip(wf_layer3, wf_fin_cum)]
y_max = max(max(wf_layer4), peak_full_exposure)
y_pad = y_max * 0.18

fig_wf = go.Figure()

# Layer 1: Innviðir — red
fig_wf.add_trace(go.Scatter(
    name="Innviðir",
    x=wf_x, y=wf_infra_cum,
    mode="lines",
    line=dict(color="#dc2626", width=1.5),
    fill="tozeroy",
    fillcolor="rgba(220,38,38,0.30)",
    hovertemplate="Innviðir: %{y:,.0f} M<extra></extra>",
))

# Layer 2: Íbúðabyggingar — amber
fig_wf.add_trace(go.Scatter(
    name="Íbúðabyggingar",
    x=wf_x, y=wf_layer2,
    mode="lines",
    line=dict(color="#d97706", width=1.5),
    fill="tonexty",
    fillcolor="rgba(217,119,6,0.30)",
    hovertemplate="+ Byggingar: %{y:,.0f} M<extra></extra>",
))

# Layer 3: Gatnagerð — purple
fig_wf.add_trace(go.Scatter(
    name="Gatnagerð",
    x=wf_x, y=wf_layer3,
    mode="lines",
    line=dict(color="#7c3aed", width=1.5),
    fill="tonexty",
    fillcolor="rgba(124,58,237,0.25)",
    hovertemplate="+ Gatnagerð: %{y:,.0f} M<extra></extra>",
))

# Layer 4: Fjármögnun — pink
fig_wf.add_trace(go.Scatter(
    name="Fjármögnun",
    x=wf_x, y=wf_layer4,
    mode="lines",
    line=dict(color="#be185d", width=1.5),
    fill="tonexty",
    fillcolor="rgba(190,24,93,0.20)",
    hovertemplate="+ Fjármögnun: %{y:,.0f} M<extra></extra>",
))

# Key line: total exposure
fig_wf.add_trace(go.Scatter(
    name="Skuldbinding",
    x=wf_x, y=wf_full_exposure,
    mode="lines+markers",
    line=dict(color="#1e3a5f", width=3),
    marker=dict(size=6, color="#1e3a5f"),
    hovertemplate="Skuldbinding: %{y:,.0f} M<extra></extra>",
))

# Peak annotation
fig_wf.add_annotation(
    x=wf_x[peak_total_idx], y=peak_full_exposure,
    text=f"  Hámark: {peak_full_exposure:,.0f} M  ",
    showarrow=True, arrowhead=2, arrowcolor="#dc2626",
    ax=0, ay=-35,
    font=dict(size=12, color="#dc2626",
              family="DM Sans, -apple-system, sans-serif"),
    bgcolor="rgba(255,255,255,0.95)",
    bordercolor="#dc2626", borderwidth=1, borderpad=4,
)

# BR release annotations
for idx, label, br_val in br_releases:
    fig_wf.add_annotation(
        x=wf_x[idx], y=0, yref="y",
        text=f"BR +{br_val:,.0f} M",
        showarrow=True, arrowhead=0, arrowcolor="#059669",
        ax=0, ay=25,
        font=dict(size=10, color="#059669",
                  family="DM Sans, -apple-system, sans-serif"),
        bgcolor="rgba(240,253,244,0.95)", borderpad=3,
    )

# Phase boundary lines
cum_steps = 0
for pf in phase_flows:
    cum_steps += 4
    if pf["phase"] < len(phase_flows):
        fig_wf.add_vline(
            x=cum_steps - 0.5,
            line=dict(color="#94a3b8", width=1.5, dash="dot"),
        )

fig_wf.update_layout(
    height=440,
    margin=dict(l=65, r=20, t=55, b=90),
    legend=dict(
        orientation="h", yanchor="bottom", y=1.04,
        xanchor="center", x=0.5,
        font=dict(size=12, color="#1a202c",
                  family="DM Sans, -apple-system, sans-serif"),
        bgcolor="rgba(255,255,255,0.95)",
        bordercolor="#e2e8f0", borderwidth=1,
    ),
    yaxis=dict(
        title=dict(text="M kr.",
                   font=dict(size=12, color="#4a5568")),
        tickformat=",",
        tickfont=dict(size=11, color="#4a5568"),
        gridcolor="#f0f0f0",
        range=[0, y_max + y_pad],
    ),
    xaxis=dict(
        tickangle=-35,
        tickfont=dict(size=10, color="#4a5568",
                      family="DM Sans, -apple-system, sans-serif"),
    ),
    plot_bgcolor="#fafbfc", paper_bgcolor="white",
    font=dict(family="DM Sans, -apple-system, sans-serif"),
    hoverlabel=dict(
        bgcolor="#ffffff", bordercolor="#e2e5ea",
        font=dict(family="DM Sans, sans-serif",
                  size=12, color="#1a202c")),
)

st.plotly_chart(fig_wf, use_container_width=True, key="waterfall_chart")


# ═══════════════════════════════════════════════════════════════════
#  IMBALANCE WARNING
# ═══════════════════════════════════════════════════════════════════

max_phase_infra_exposure = max(
    pf["max_infra_exposure"] for pf in phase_flows)
max_phase_full_exposure = max(
    pf["max_full_exposure"] for pf in phase_flows)
heaviest_pf = max(phase_flows,
                  key=lambda pf: pf["max_full_exposure"])
total_constr_all = sum(pf["constr_cost"] for pf in phase_flows)
total_gatn_all = sum(pf["gatn_cost"] for pf in phase_flows)

phase_costs = [pf["total_cost"] for pf in phase_flows]
cost_cv = ((max(phase_costs) - min(phase_costs))
           / max(1, sum(phase_costs) / len(phase_costs)))

if cost_cv > 1.0:
    cheapest = min(phase_flows, key=lambda pf: pf["total_cost"])
    st.markdown(f"""<div style="background:#fffbeb;
        border:1px solid #fde68a; border-radius:8px;
        padding:10px 16px; margin:8px 0;
        font-size:0.85rem; color:#92400e !important;">
    <strong>Athugið — ójafn kostnaður:</strong>
    Áfangi {heaviest_pf['phase']} kostar
    {heaviest_pf['total_cost']:,.0f} M en áfangi {cheapest['phase']}
    kostar {cheapest['total_cost']:,.0f} M.
    Íhugaðu hvort hægt sé að jafna kostnaðinn betur yfir áfanga.
    </div>""", unsafe_allow_html=True)


# ── Save for downstream ──
st.session_state.page3 = dict(
    model_key=model_key,
    model_name=model_name,
    n_phases=n_phases,
    max_phase_exposure=max_phase_infra_exposure,
    max_phase_full_exposure=max_phase_full_exposure,
    total_infra=total_infra,
    total_constr=total_constr_all,
    total_gatn=total_gatn_all,
    total_financing=total_financing,
    constr_cost_ksqm=constr_cost_ksqm,
    avg_sqm=avg_sqm,
    phase_flows=phase_flows,
    phases=phases,
    total_yrs=total_yrs,
    total_apts=total_apts,
    winner_apts=winner_apts,
    city_apts=city_apts,
    city_br_value=city_br_value,
    bank_pct=bank_pct,
    pf_rate=pf_rate,
    bk_rate=bk_rate,
    crr_surcharge=crr_surcharge,
    avg_blended_rate=avg_blended,
)
"""
Page 2: Áfangaskipting — Hversu mikilli innviðaþörf á að mæta?

3-step narrative:
  1. Lýðfræðibylgja — pure demand curve with demographic sliders
  2. Innviðahlutfall — separate obligation for KG and GS
  3. Skólaáætlun — optimizer output with wave chart overlay
"""
import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import math

from hallar_engine import (
    APT_TYPES,
    SCHOOL_SIZES, school_cost, school_cost_by_size,
    SHARED_CSS,
    render_nav,
    SCHOOL_CONSTRAINTS, DISCOUNT_RATE, LEAD_TIME,
    optimize_school_plan, optimize_one_type,
    effective_min_util,
)
from cohort_model import (run_cohort_model,
                          calibrate_birth_rate, compute_equilibrium,
                          make_move_in_dist, DEFAULT_TURNOVER_RATE)

st.markdown(SHARED_CSS, unsafe_allow_html=True)


def gv(key, default):
    return st.session_state.get(key, default)


# ═══════════════════════════════════════════════════════════════════
#  CHART HELPERS
# ═══════════════════════════════════════════════════════════════════

def _expand_step(years, capacity, demand, resolution=20):
    if len(years) < 2:
        return list(years), list(demand), list(capacity)
    fx, fd, fc = [], [], []
    for i in range(len(years) - 1):
        x0, x1 = years[i], years[i + 1]
        d0, d1 = demand[i], demand[i + 1]
        c0 = capacity[i]
        for s in range(resolution):
            t = s / resolution
            fx.append(x0 + t * (x1 - x0))
            fd.append(d0 + t * (d1 - d0))
            fc.append(c0)
        if capacity[i] != capacity[i + 1]:
            fx.append(x1 - 0.001)
            fd.append(d1)
            fc.append(c0)
    fx.append(years[-1])
    fd.append(demand[-1])
    fc.append(capacity[-1])
    return fx, fd, fc


def _add_fill_areas(fig, row, years, demand, capacity):
    fx, fd, fc = _expand_step(years, capacity, demand)
    n = len(fx)
    # Red: demand > capacity
    i = 0
    while i < n:
        if fd[i] > fc[i] + 0.1:
            seg_start = i
            while i < n and fd[i] > fc[i] + 0.1:
                i += 1
            x_poly = fx[seg_start:i] + list(reversed(fx[seg_start:i]))
            y_poly = fd[seg_start:i] + list(reversed(fc[seg_start:i]))
            fig.add_trace(go.Scatter(
                x=x_poly, y=y_poly, fill='toself',
                fillcolor='rgba(220,38,38,0.15)', line=dict(width=0),
                showlegend=False, hoverinfo='skip'), row=row, col=1)
        else:
            i += 1
    # Green: capacity > demand
    i = 0
    while i < n:
        if fc[i] > fd[i] + 0.1:
            seg_start = i
            while i < n and fc[i] > fd[i] + 0.1:
                i += 1
            x_poly = fx[seg_start:i] + list(reversed(fx[seg_start:i]))
            y_poly = fc[seg_start:i] + list(reversed(fd[seg_start:i]))
            fig.add_trace(go.Scatter(
                x=x_poly, y=y_poly, fill='toself',
                fillcolor='rgba(34,197,94,0.08)', line=dict(width=0),
                showlegend=False, hoverinfo='skip'), row=row, col=1)
        else:
            i += 1


def _style_chart(fig, rows=2):
    fig.update_layout(
        font=dict(family="DM Sans, -apple-system, sans-serif", color="#3d4654", size=12),
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=1.06, xanchor="left", x=0,
                    font=dict(size=10), traceorder="normal"),
        plot_bgcolor='#fafbfc', paper_bgcolor='#fafbfc',
        hoverlabel=dict(bgcolor="#ffffff", bordercolor="#e2e5ea",
                        font=dict(family="DM Sans, sans-serif", size=12, color="#1a202c")))
    for row in range(1, rows + 1):
        fig.update_xaxes(gridcolor='#eaedf1', gridwidth=1,
                         tickfont=dict(color="#6b7280", size=11), row=row, col=1)
        fig.update_yaxes(gridcolor='#eaedf1', gridwidth=1,
                         tickfont=dict(color="#6b7280", size=11),
                         title_text="Börn", title_font=dict(color="#6b7280", size=10),
                         row=row, col=1)
    fig.update_xaxes(title_text="Ár", title_font=dict(color="#4a5568", size=12),
                     row=rows, col=1)
    for ann in fig.layout.annotations:
        if ann.text in ("Leikskólar", "Grunnskólar"):
            ann.font = dict(size=12, color="#4a5568", family="DM Sans, sans-serif")
    seen = set()
    for trace in fig.data:
        if trace.name and trace.name not in seen and trace.showlegend is not False:
            seen.add(trace.name)
        elif trace.name in seen:
            trace.showlegend = False


# ═══════════════════════════════════════════════════════════════════
#  PAGE START
# ═══════════════════════════════════════════════════════════════════

st.markdown('<h1 class="page-title">Hversu mikilli innviðaþörf á að mæta?</h1>',
            unsafe_allow_html=True)
render_nav("aaetlun")

if "page1" not in st.session_state:
    st.markdown("""<div class="intro-card">
    Stilltu forsendur fyrst á Forsendur-síðunni — íbúðablöndun,
    nýtingarhlutfall og byggingarrétt.
    </div>""", unsafe_allow_html=True)
    if st.button("← Fara á Forsendur", type="primary"):
        st.switch_page("pages/forsendur.py")
    st.stop()

p = st.session_state.page1
area = p["area"]
nyt = p["nyt"]
brr = p["brr"]
mx = p["mix"]
apts = p["apts"]
ch_per_apt = p["ch"]
total_ch = p["total_ch"]
total_res = p["total_res"]

st.markdown("""<div class="intro-card">
Hér er lýðfræðibylgja hverfisins reiknuð út — þörfin fyrir leik- og grunnskóla
ár frá ári. Þú velur hversu stóran hluta þeirrar þarfar á að mæta með
varanlegum skólum og færð áætlun um fjölda, stærð og tímasetningu.
</div>""", unsafe_allow_html=True)

_mx_str = " / ".join(f"{mx[t]}%" for t in APT_TYPES)
st.markdown(f"""<div class="ref-card">
<strong>Frá Forsendum:</strong> {apts:,} íbúðir ·
{total_ch:,.0f} börn · blöndun {_mx_str}
</div>""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════
#  STEP 1: LÝÐFRÆÐIBYLGJA
# ═══════════════════════════════════════════════════════════════════

st.markdown('<p class="preset-label" style="margin-top:20px;">1. Lýðfræðibylgja</p>',
            unsafe_allow_html=True)
st.caption("Nýtt hverfi framleiðir tímabundna bylgju — fyrst í leikskólum, síðan grunnskólum. "
           "Þörfin nær hámarki á uppbyggingartíma og fellur svo niður í jafnvægi.")

# ── 3 sliders in one row ──
c1, c2, c3 = st.columns(3)
with c1:
    total_yrs = st.select_slider("Uppbyggingarár", options=list(range(8, 21)), value=12,
                                 key="total_yrs",
                                 help="Fjöldi ára sem hverfið er í uppbyggingu. "
                                      "Lengri tími = dreifðari bylgja.")
with c2:
    turnover_pct = st.slider(
        "Íbúavelta", min_value=2, max_value=8, value=4, step=1,
        format="%d%%", key="turnover_pct",
        help="Hlutfall íbúða sem skiptir um fjölskyldu á ári. "
             "Lægri = stærri bylgja. Hærri = jafnvægi næst hraðar.")
with c3:
    kg_arrival_pct = st.slider(
        "Hlutfall leikskólabarna", min_value=35, max_value=55, value=46, step=1,
        format="%d%%", key="kg_arrival_pct",
        help="Hlutfall barna á leikskólaaldri (1–5 ára) við innflutning. "
             "Gögn Grafarholt 2002–06: 46%.")

# Uniform delivery: single phase over total_yrs
phase_pcts = [100]
phase_years = [total_yrs]

turnover_rate = turnover_pct / 100
move_in_dist = make_move_in_dist(kg_pct=kg_arrival_pct / 100)
horizon_long = total_yrs + 20  # Extended to show GS reaching equilibrium

# Compute equilibrium + cohort
eq = compute_equilibrium(
    apts, ch_per_apt, phase_pcts, phase_years,
    turnover_rate=turnover_rate, move_in_dist=move_in_dist, horizon=50)

birth_rate = eq["birth_rate"]

sched_long = run_cohort_model(
    apts, ch_per_apt, phase_pcts, phase_years,
    move_in_dist=move_in_dist, turnover_rate=turnover_rate,
    birth_rate=birth_rate, horizon=horizon_long)

buildout_yr = sched_long["buildout_years"]

# Peaks from the full-horizon model
kg_peak = max(sched_long["kg_demand"])
gs_peak = max(sched_long["gs_demand"])
kg_peak_yr = sched_long["kg_demand"].index(kg_peak) + 1
gs_peak_yr = sched_long["gs_demand"].index(gs_peak) + 1

# Equilibrium from compute_equilibrium (50-yr horizon, window 30–45)
kg_eq_demand = eq["kg_eq"]
gs_eq_demand = eq["gs_eq"]

eq_for_opt = dict(eq)
eq_for_opt.update(kg_peak=kg_peak, gs_peak=gs_peak,
                  kg_eq_pct=kg_eq_demand / kg_peak * 100 if kg_peak > 0 else 100,
                  gs_eq_pct=gs_eq_demand / gs_peak * 100 if gs_peak > 0 else 100)

# ── Draw pure demand curve ──
years_long = sched_long["years"]

fig_demand = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.10,
                           subplot_titles=("Leikskólar", "Grunnskólar"))

for row, (demand, label, eq_val, pk, pk_yr) in enumerate([
    (sched_long["kg_demand"], "Leikskóli", kg_eq_demand, kg_peak, kg_peak_yr),
    (sched_long["gs_demand"], "Grunnskóli", gs_eq_demand, gs_peak, gs_peak_yr),
], 1):
    fig_demand.add_trace(go.Scatter(
        x=years_long, y=demand, name=f"{label} þörf",
        line=dict(color='#1a202c', width=2.5), mode='lines',
        hovertemplate=f"Ár %{{x}}: {label} = <b>%{{y:.0f}} börn</b><extra></extra>",
    ), row=row, col=1)
    fig_demand.add_hline(y=eq_val, line=dict(color='#059669', width=1.5, dash='dash'),
                         row=row, col=1)
    fig_demand.add_annotation(
        x=horizon_long, y=eq_val, text=f"Jafnvægi: {eq_val:.0f}",
        showarrow=False, xanchor="right",
        font=dict(size=9, color="#059669"), bgcolor="rgba(255,255,255,0.9)",
        row=row, col=1)
    fig_demand.add_annotation(
        x=pk_yr, y=pk, text=f"Hámark: {pk:.0f} (ár {pk_yr})",
        showarrow=True, arrowhead=0, arrowcolor="#991b1b",
        ax=50, ay=-25, row=row, col=1,
        font=dict(size=9, color="#991b1b"), bgcolor="rgba(255,255,255,0.92)")

# Buildout marker — only on bottom panel to avoid clutter
fig_demand.add_vline(x=buildout_yr + 0.5,
                     line=dict(color='#94a3b8', width=1.5, dash='dot'),
                     row=2, col=1)
fig_demand.add_annotation(
    x=buildout_yr + 0.5, y=0, yref="y2", yanchor="top",
    text=f"Uppbygging lokið (ár {buildout_yr})", showarrow=False,
    font=dict(size=9, color="#64748b"), bgcolor="rgba(255,255,255,0.9)")

fig_demand.update_layout(height=480, margin=dict(l=50, r=20, t=35, b=10))
_style_chart(fig_demand)
st.plotly_chart(fig_demand, use_container_width=True, key="demand_curve",
                config={"displayModeBar": False})


# ═══════════════════════════════════════════════════════════════════
#  STEP 2: INNVIÐAHLUTFALL — SEPARATE LK / GS
# ═══════════════════════════════════════════════════════════════════

st.markdown('<p class="preset-label" style="margin-top:20px;">2. Innviðahlutfall</p>',
            unsafe_allow_html=True)
st.caption("Hversu hátt hlutfall af hámarksþörf verður mætt með varanlegum skólum? "
           "Ráðlagt er að miða við jafnvægi hverfisins.")

# Recommended defaults from equilibrium
kg_rec_raw = eq_for_opt["kg_eq_pct"]
gs_rec_raw = eq_for_opt["gs_eq_pct"]
kg_rec_pct = round(kg_rec_raw / 2.5) * 2.5
gs_rec_pct = round(gs_rec_raw / 2.5) * 2.5

_obl_options = [50 + i * 2.5 for i in range(21)]  # 50, 52.5, 55, ... 100

oc1, oc2 = st.columns(2)
with oc1:
    obl_kg = st.select_slider(
        "Leikskólar — innviðahlutfall",
        options=_obl_options,
        value=min(kg_rec_pct, 100),
        format_func=lambda x: f"{x:g}%",
        key="obl_kg")
with oc2:
    obl_gs = st.select_slider(
        "Grunnskólar — innviðahlutfall",
        options=_obl_options,
        value=min(gs_rec_pct, 100),
        format_func=lambda x: f"{x:g}%",
        key="obl_gs")

if obl_kg >= 100 or obl_gs >= 100:
    st.markdown("""<div style="background:#fffbeb;border:1px solid #fde68a;border-radius:8px;
        padding:10px 16px;margin:4px 0;font-size:0.82rem;color:#92400e;">
    <strong>100% = varanleg bygging fyrir tímabundna þörf.</strong>
    Umframrými myndast eftir að bylgjan rennur niður.
    </div>""", unsafe_allow_html=True)

st.markdown(f"""<div style="background:#eff6ff;border:1px solid #bfdbfe;
    border-radius:8px;padding:12px 16px;margin-bottom:8px;font-size:0.84rem;color:#1e40af;">
<span style="font-size:0.80rem;">
Leikskólar: jafnvægi {kg_eq_demand:.0f} / hámark {kg_peak:.0f}
→ <strong>{kg_rec_pct:g}%</strong><br>
Grunnskólar: jafnvægi {gs_eq_demand:.0f} / hámark {gs_peak:.0f}
→ <strong>{gs_rec_pct:g}%</strong>
</span></div>""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════
#  STEP 3: SKÓLAÁÆTLUN
# ═══════════════════════════════════════════════════════════════════

st.markdown('<p class="preset-label" style="margin-top:20px;">3. Skólaáætlun</p>',
            unsafe_allow_html=True)
st.caption("Bestun á fjölda, stærð og tímasetningu skóla.")

# ── Cost assumptions ──
_cc1, _cc2 = st.columns(2)
with _cc1:
    _esc_options = [0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0, 6.0, 7.0, 8.0, 10.0]
    escalation_pct = st.select_slider(
        "Raunhækkun byggingarkostnaðar",
        options=_esc_options,
        value=0.0,
        format_func=lambda x: f"{x:g}%",
        key="cost_escalation",
        help="Árleg hækkun byggingarkostnaðar UMFRAM verðlag. "
             "0% = kostnaður hækkar í takt við verðlag (sjálfgefið). "
             "Hærra = byggja fyrr verður hagkvæmara.")
with _cc2:
    _ops_options = [0, 10, 20, 30, 40, 60, 80, 100, 120, 150]
    fixed_ops = st.select_slider(
        "Fastur rekstrarkostnaður á skóla",
        options=_ops_options,
        value=0,
        format_func=lambda x: f"{x} M/ár",
        key="fixed_ops",
        help="Árlegur fastur rekstrarkostnaður á hvern skóla (skólastjóri, skrifstofa, "
             "eldhús, viðhald, hiti) óháð nemendafjölda. "
             "Reiknað yfir 30 ár. Hærra = færri, stærri skólar.")

escalation_rate = escalation_pct / 100
net_discount = (1 + DISCOUNT_RATE) / (1 + escalation_rate) - 1
_show_npv = abs(net_discount) > 0.001
_eff_util = effective_min_util(net_discount)

# Explain the regime
_ops_30yr = fixed_ops * 30
_ops_part = f" Rekstur: {fixed_ops} M/ár × 30 ár = {_ops_30yr:,} M á skóla." if fixed_ops > 0 else ""
if escalation_pct == 0:
    _timing_msg = (f"Byggingarkostnaður hækkar í takt við verðlag. "
                   f"Afsláttarhlutfall ({DISCOUNT_RATE:.1%}) gerir seinkun hagkvæmari."
                   f"{_ops_part}")
    _timing_color = "#059669"
elif abs(net_discount) < 0.001:
    _timing_msg = (f"Raunhækkun ({escalation_pct:g}%) jafngildir afsláttarhlutfalli — "
                   f"tímasetning hefur engin áhrif á raunkostnað."
                   f"{_ops_part}")
    _timing_color = "#6b7280"
elif net_discount > 0:
    _timing_msg = (f"Seinna er ódýrara — nettó afsláttur {net_discount:.1%}/ár."
                   f"{_ops_part}")
    _timing_color = "#059669"
else:
    _timing_msg = (f"Fyrr er ódýrara — nettó hækkun {-net_discount:.1%}/ár "
                   f"(lágmarksnýting við opnun: {_eff_util:.0%})."
                   f"{_ops_part}")
    _timing_color = "#dc2626"

st.markdown(f'<span style="font-size:0.78rem;color:{_timing_color};">{_timing_msg}</span>',
            unsafe_allow_html=True)

result = optimize_school_plan(sched_long, eq_for_opt, obl_kg, 110,
                              kg_obl=obl_kg, gs_obl=obl_gs,
                              net_discount=net_discount,
                              fixed_ops_per_school=fixed_ops)
kg_rec = result["kg"]["recommended"]
gs_rec = result["gs"]["recommended"]


if not kg_rec or not gs_rec:
    st.error("Engar lausnir fundust. Prófaðu annað innviðahlutfall.")
    st.stop()

# ── Wave chart data ──
kg_years = [s["year"] for s in kg_rec["schools"]]
ps_years = [s["year"] for s in gs_rec["schools"]]
kg_sizes = [s["size"] for s in kg_rec["schools"]]
gs_sizes = [s["size"] for s in gs_rec["schools"]]


# ═══════════════════════════════════════════════════════════════════
#  WAVE CHART — DEMAND VS CAPACITY
# ═══════════════════════════════════════════════════════════════════

st.markdown('<p class="preset-label" style="margin-top:16px;">'
            'Þörf vs. rými</p>', unsafe_allow_html=True)
st.caption("Grænt = skólarými. Svart = þörf. "
           "Rautt svæði = ófullnægt. Grænt svæði = umframrými. "
           "Fjólublátt ✕ = framkvæmdir hefjast.")

kg_lead = LEAD_TIME["kg"]
gs_lead = LEAD_TIME["gs"]

def _build_cap(yrs_arr, s_years, s_sizes):
    return [sum(sz for sz, sy in zip(s_sizes, s_years) if sy <= yr) for yr in yrs_arr]

# Prepend year 0 so the first capacity step (0 → first school) is visible
years_chart = [0] + list(years_long)
kg_dem_chart = [0.0] + list(sched_long["kg_demand"])
gs_dem_chart = [0.0] + list(sched_long["gs_demand"])
kg_cap_chart = [0] + _build_cap(years_long, kg_years, kg_sizes)
gs_cap_chart = [0] + _build_cap(years_long, ps_years, gs_sizes)

fig_wave = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.10,
                         subplot_titles=("Leikskólar", "Grunnskólar"))

# Get equilibrium values for reference lines
_kg_eq_val = eq_for_opt["kg_eq"]
_gs_eq_val = eq_for_opt["gs_eq"]

for row, (dem, cap, label, sy, sz, eq_val) in enumerate([
    (kg_dem_chart, kg_cap_chart, "Leikskóli", kg_years, kg_sizes, _kg_eq_val),
    (gs_dem_chart, gs_cap_chart, "Grunnskóli", ps_years, gs_sizes, _gs_eq_val),
], 1):
    fig_wave.add_trace(go.Scatter(
        x=years_chart, y=cap, name=f"{label} rými",
        line=dict(color='#059669', width=2.5), mode='lines', line_shape='hv',
        hovertemplate=f"Ár %{{x}}: rými = <b>%{{y:.0f}}</b><extra></extra>",
    ), row=row, col=1)
    fig_wave.add_trace(go.Scatter(
        x=years_chart, y=dem, name=f"{label} þörf",
        line=dict(color='#1a202c', width=2), mode='lines',
        hovertemplate=f"Ár %{{x}}: þörf = <b>%{{y:.0f}}</b><extra></extra>",
    ), row=row, col=1)
    _add_fill_areas(fig_wave, row, years_chart, dem, cap)

    # Equilibrium reference line (dashed)
    fig_wave.add_trace(go.Scatter(
        x=[0, years_chart[-1]], y=[eq_val, eq_val],
        mode='lines', line=dict(color='#6b7280', width=1, dash='dot'),
        showlegend=False,
        hovertemplate=f"Jafnvægi: <b>{eq_val:.0f}</b><extra></extra>",
    ), row=row, col=1)
    fig_wave.add_annotation(
        x=years_chart[-1], y=eq_val, text=f"jafnvægi {eq_val:.0f}",
        showarrow=False, xanchor='right', yanchor='bottom',
        font=dict(size=8, color='#6b7280'), row=row, col=1)

    # School opening annotations
    cum = 0
    for s_yr, s_sz in zip(sy, sz):
        cum += s_sz
        fig_wave.add_annotation(
            x=s_yr, y=cum, text=f"+{s_sz}",
            showarrow=True, arrowhead=0, arrowcolor="#059669",
            ax=30, ay=-20, row=row, col=1,
            font=dict(size=9, color="#059669"), bgcolor="rgba(255,255,255,0.92)")

    # Construction start markers (✕) — when building must begin
    lead = kg_lead if row == 1 else gs_lead
    for s_yr, s_sz in zip(sy, sz):
        start_yr = s_yr - lead
        if start_yr < 0:
            start_yr = 0
        # Place the marker at the demand level at the decision point
        yr_idx = max(0, min(int(start_yr), len(sched_long["kg_demand" if row == 1 else "gs_demand"]) - 1))
        y_val = sched_long["kg_demand" if row == 1 else "gs_demand"][yr_idx]
        fig_wave.add_trace(go.Scatter(
            x=[start_yr], y=[y_val],
            mode='markers+text',
            marker=dict(symbol='x', size=11, color='#9333ea', line=dict(width=2, color='#9333ea')),
            text=[f"bygg {s_sz}"], textposition='top center',
            textfont=dict(size=8, color='#9333ea'),
            showlegend=False,
            hovertemplate=(f"Framkvæmdir hefjast ár {start_yr:.1f}<br>"
                           f"Stærð: {s_sz}<br>"
                           f"Tilbúið ár {s_yr}<extra></extra>"),
        ), row=row, col=1)

fig_wave.update_layout(height=580, margin=dict(l=50, r=20, t=35, b=10))
_style_chart(fig_wave)
st.plotly_chart(fig_wave, use_container_width=True, key="wave_chart",
                config={"displayModeBar": False})

# Deficit summary (use original years_long, not chart arrays with year 0)
kg_cap = _build_cap(years_long, kg_years, kg_sizes)
gs_cap = _build_cap(years_long, ps_years, gs_sizes)
kg_def_yrs = sum(1 for d, c in zip(sched_long["kg_demand"], kg_cap) if d > c + 0.1)
gs_def_yrs = sum(1 for d, c in zip(sched_long["gs_demand"], gs_cap) if d > c + 0.1)
kg_max_gap = max((d - c for d, c in zip(sched_long["kg_demand"], kg_cap)), default=0)
gs_max_gap = max((d - c for d, c in zip(sched_long["gs_demand"], gs_cap)), default=0)

if kg_def_yrs > 0 or gs_def_yrs > 0:
    parts = []
    if kg_def_yrs > 0:
        parts.append(f"LK: {kg_def_yrs} ár, hám. {kg_max_gap:.0f} börn umfram rými")
    if gs_def_yrs > 0:
        parts.append(f"GS: {gs_def_yrs} ár, hám. {gs_max_gap:.0f} börn umfram rými")
    st.markdown(f"""<div style="background:#fef2f2;border:1px solid #fecaca;border-radius:8px;
        padding:10px 16px;margin:6px 0;font-size:0.85rem;color:#991b1b;">
    <strong>Tímabundið bil:</strong> {" · ".join(parts)}
    </div>""", unsafe_allow_html=True)

# Equilibrium convergence years
kg_eq_yr = None
for i in range(min(buildout_yr, len(years_long)), len(years_long)):
    if sched_long["kg_demand"][i] <= kg_cap[i]:
        kg_eq_yr = years_long[i]
        break
gs_eq_yr = None
for i in range(min(buildout_yr, len(years_long)), len(years_long)):
    if sched_long["gs_demand"][i] <= gs_cap[i]:
        gs_eq_yr = years_long[i]
        break

if kg_eq_yr or gs_eq_yr:
    eq_parts = []
    if kg_eq_yr:
        eq_parts.append(f"LK frá ári {kg_eq_yr}")
    if gs_eq_yr:
        eq_parts.append(f"GS frá ári {gs_eq_yr}")
    st.markdown(f"""<div style="background:#eff6ff;border:1px solid #bfdbfe;border-radius:8px;
        padding:10px 16px;margin:6px 0;font-size:0.85rem;color:#1e40af;">
    <strong>Rými nægir:</strong> {" · ".join(eq_parts)}
    </div>""", unsafe_allow_html=True)

# ── Recommendation card ──
def _plan_rows(schools, unit, show_npv):
    rows = []
    for s in schools:
        cost = s['cost_npv_m'] if show_npv else s['cost_m']
        rows.append(f"<tr><td style='padding:2px 10px 2px 0;'>Ár {s['year']}</td>"
                     f"<td style='padding:2px 10px;font-weight:600;'>{s['size']} {unit}</td>"
                     f"<td style='padding:2px 10px;color:#6b7280;'>{cost:,} M</td></tr>")
    return "".join(rows)

_show_npv = abs(net_discount) > 0.001
_has_ops = fixed_ops > 0
if _has_ops:
    _cost_line = (f"Bygging: {result['total_build']:,.0f} M "
                  f"+ rekstur: {result['total_ops']:,.0f} M "
                  f"= <strong>{result['total_cost']:,.0f} M ISK</strong>")
else:
    if _show_npv:
        _cost_line = (f"NPV: <strong>{result['total_cost_npv']:,.0f} M ISK</strong> "
                      f"(nafnverð: {result['total_cost']:,.0f} M)")
    else:
        _cost_line = f"Bygging: <strong>{result['total_cost']:,.0f} M ISK</strong>"

_kg_first_start = kg_rec['schools'][0]['year'] - LEAD_TIME['kg']
_gs_first_start = gs_rec['schools'][0]['year'] - LEAD_TIME['gs']
_earliest = min(_kg_first_start, _gs_first_start)
if _earliest <= 0:
    _lead_msg = (f"<span style='color:#dc2626;font-weight:600;'>⚠ Framkvæmdir þurfa að hefjast strax</span>"
                 f"<br>Byggingartími: LK {LEAD_TIME['kg']:.0f} ár, GS {LEAD_TIME['gs']:.0f} ár")
else:
    _lead_msg = (f"Fyrsta ákvörðun: ár {_earliest:.1f}<br>"
                 f"Byggingartími: LK {LEAD_TIME['kg']:.1f} ár, GS {LEAD_TIME['gs']:.1f} ár")

st.markdown(f"""<div style="background:#f0fdf4;border:1px solid #bbf7d0;border-radius:8px;
    padding:16px 20px;margin:8px 0;font-size:0.85rem;color:#166534;">
<div style="font-size:0.92rem;font-weight:700;margin-bottom:10px;">
    Ráðlögð áætlun <span style="font-weight:400;color:#15803d;">(LK {obl_kg:g}% / GS {obl_gs:g}%)</span>
</div>
<div style="display:flex;gap:24px;flex-wrap:wrap;margin-bottom:10px;">
    <div>
        <div style="font-weight:600;margin-bottom:4px;">Leikskólar ({kg_rec['n_schools']}) · rými {kg_rec['total_cap']}</div>
        <table style="font-size:0.82rem;">{_plan_rows(kg_rec['schools'], 'börn', _show_npv)}</table>
    </div>
    <div>
        <div style="font-weight:600;margin-bottom:4px;">Grunnskólar ({gs_rec['n_schools']}) · rými {gs_rec['total_cap']}</div>
        <table style="font-size:0.82rem;">{_plan_rows(gs_rec['schools'], 'nem.', _show_npv)}</table>
    </div>
</div>
<div style="border-top:1px solid #bbf7d0;padding-top:8px;font-size:0.82rem;display:flex;gap:24px;flex-wrap:wrap;">
    <div>{_cost_line}</div>
    <div style="color:#7c3aed;">{_lead_msg}</div>
</div>
</div>""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════
#  SAVE
# ═══════════════════════════════════════════════════════════════════

st.session_state.page2 = dict(
    apts=apts, ch_per_apt=ch_per_apt,
    total_ch=total_ch, total_res=total_res,
    brr=brr, area=area,
    phase_pcts=phase_pcts, phase_years=phase_years,
    kg_years=kg_years, ps_years=ps_years,
    kg_school_sizes=kg_sizes, gs_school_sizes=gs_sizes,
    kg_plan=kg_rec["schools"], gs_plan=gs_rec["schools"],
    obl_kg_pct=obl_kg, obl_gs_pct=obl_gs,
    turnover_rate=turnover_rate, birth_rate=birth_rate,
    nk_obl=len(kg_sizes), np_obl=len(gs_sizes),
    total_yrs=total_yrs,
    sizing_build_cost=result["total_cost"],
    sizing_build_cost_npv=result["total_cost_npv"],
    sizing_construction_only=result["total_build"],
    sizing_ops_only=result["total_ops"],
    cost_escalation_pct=escalation_pct,
    fixed_ops_per_school=fixed_ops,
    net_discount=net_discount,
)
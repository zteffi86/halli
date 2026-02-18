"""
Page 1: Forsendur — Hvað byggjum við?
Sidebar: land, density, dwelling mix
Main: scenario presets, KPI cards, per-type bar charts

Pure demand-side. Infrastructure and financials on page 2.

Calculation: largest-remainder allocation, bottom-up aggregation.
"""
import math
import streamlit as st
import plotly.graph_objects as go

from hallar_engine import (
    APT_TYPES, MIX_PRESETS, MIX_DEFAULTS, KG_SHARE,
    SNS, SHARED_CSS, SCHOOL_SIZES,
    compute_weighted, render_nav,
)

st.markdown(SHARED_CSS, unsafe_allow_html=True)

# ── State persistence guard ──
_WIDGET_DEFAULTS = {
    "area_ha": 80.0, "nyt_v": 0.410, "br_price": 120000,
    "hagkvaemt_pct": 0,
    **{f"mix_{t}": MIX_DEFAULTS[t] for t in APT_TYPES},
}
for _k, _v in _WIDGET_DEFAULTS.items():
    if _k not in st.session_state:
        st.session_state[_k] = _v


# ═══════════════════════════════════════════════════════════════════
#  HELPERS
# ═══════════════════════════════════════════════════════════════════

def gv(key, default):
    return st.session_state.get(key, default)


def allocate_by_type(total, mix):
    """Largest-remainder (Hamilton) allocation.
    Guarantees sum == total exactly."""
    raw = {t: total * mix[t] / 100 for t in mix}
    floored = {t: math.floor(raw[t]) for t in mix}
    remainder = total - sum(floored.values())
    fracs = {t: raw[t] - floored[t] for t in mix}
    for t in sorted(fracs, key=fracs.get, reverse=True)[:remainder]:
        floored[t] += 1
    return floored


def compute_demand(area, nyt, mx):
    """Bottom-up demand calculation from type-level allocation."""
    sqm, _, _ = compute_weighted(mx)
    floor = area * SNS * nyt * 10_000
    total_apts = int(floor / sqm) if sqm > 0 else 0

    by_type = allocate_by_type(total_apts, mx)

    total_ch = 0.0
    total_res = 0.0
    type_data = {}
    for t_id in APT_TYPES:
        t = APT_TYPES[t_id]
        n = by_type[t_id]
        ch = n * t["children"]
        res = n * t["residents"]
        total_ch += ch
        total_res += res
        type_data[t_id] = {"apts": n, "children": ch, "residents": res}

    ch_per = total_ch / total_apts if total_apts > 0 else 0

    return dict(
        apts=total_apts, sqm=sqm, ch=ch_per, floor=floor,
        total_ch=total_ch, total_res=total_res,
        by_type=type_data,
    )


def save_assumptions_to_state():
    area = gv("area_ha", 80.0)
    nyt  = gv("nyt_v", 0.410)
    brr  = gv("br_price", 120000)
    mx   = {t: gv(f"mix_{t}", MIX_DEFAULTS[t]) for t in APT_TYPES}
    st.session_state.page1 = dict(
        area=area, nyt=nyt, brr=brr, mix=dict(mx),
        hagkvaemt_pct=gv("hagkvaemt_pct", 0),
        sqm=compute_weighted(mx)[0],
    )


def load_mix_preset(preset_name):
    p = MIX_PRESETS[preset_name]
    for t, v in p["mix"].items():
        st.session_state[f"mix_{t}"] = v


# ═══════════════════════════════════════════════════════════════════
#  SIDEBAR
# ═══════════════════════════════════════════════════════════════════

_SLIDER_MAX = {
    "studio": 50, "2bed": 50, "3bed": 50, "4bed": 50,
    "radhus": 30, "serbyli": 30,
}

with st.sidebar:
    st.markdown('<p class="preset-label">Lóð og þéttleiki</p>',
                unsafe_allow_html=True)
    st.number_input("Svæði — ha *(aðalskipulag: 70–90)*",
                    min_value=40.0, max_value=120.0, step=5.0,
                    key="area_ha", format="%.1f")

    st.slider("Nýtingarhlutfall *(0.335–0.450)*",
              min_value=0.335, max_value=0.450, step=0.005,
              format="%.3f", key="nyt_v")

    st.markdown('<p class="preset-label" style="margin-top:12px;">Íbúðablöndun</p>',
                unsafe_allow_html=True)

    for t_id in APT_TYPES:
        t = APT_TYPES[t_id]
        st.markdown(
            f'<span title="{t["children"]:.2f} börn/íbúð · {t["residents"]:.1f} íbúar/íbúð" '
            f'style="font-size:0.85rem;color:#31333F;cursor:help;border-bottom:1px dotted #94a3b8;">'
            f'{t["name"]} — {t["sqm"]} m²</span>',
            unsafe_allow_html=True)
        st.slider(
            t["name"], min_value=0, max_value=_SLIDER_MAX[t_id], step=1,
            key=f"mix_{t_id}", label_visibility="collapsed",
        )

    bt = sum(gv(f"mix_{t}", 0) for t in APT_TYPES)
    if bt == 100:
        st.success("✓ 100%")
    else:
        st.error(f"⚠️ Samtals {bt}% — þarf að vera 100%")

    # ── Hagkvæmt húsnæði ──
    st.markdown("""<div style="margin-top:14px; padding-top:10px;
        border-top:1px solid #dde0e5;"></div>""", unsafe_allow_html=True)
    st.slider(
        "Hagkvæmt húsnæði",
        min_value=0, max_value=40, step=5, value=gv("hagkvaemt_pct", 0),
        key="hagkvaemt_pct", format="%d%%",
        help="Hlutfall íbúða á hagkvæmu verði. Reiknað inn á síðu 2."
    )

    # ── Byggingarréttur: stored for page 2, not shown ──
    _fmt_br = lambda v: f"{v:,}".replace(",", ".")
    st.markdown("""<div style="margin-top:10px; padding-top:10px;
        border-top:1px solid #dde0e5;"></div>""", unsafe_allow_html=True)
    st.select_slider("Byggingarréttur — ISK/m²",
                     options=list(range(50000, 200001, 5000)),
                     format_func=_fmt_br, key="br_price",
                     help="Verð byggingarréttar á fermetra. Reiknað inn á síðu 2.")


# ═══════════════════════════════════════════════════════════════════
#  PAGE LAYOUT
# ═══════════════════════════════════════════════════════════════════

st.markdown('<h1 class="page-title">Innviðareiknir Halla</h1>',
            unsafe_allow_html=True)
render_nav("forsendur")

st.markdown("""<div class="intro-card">
Blöndun íbúða ræður fjölda barna — og þar með innviðaþörf.
</div>""", unsafe_allow_html=True)

# ── Scenario presets ──
st.markdown('<p class="preset-label">Sviðsmyndir</p>',
            unsafe_allow_html=True)

_preset_names = list(MIX_PRESETS.keys())
_btn_cols = st.columns(len(_preset_names))

for _mc, _mpn in zip(_btn_cols, _preset_names):
    _mp = MIX_PRESETS[_mpn]
    _mc.button(_mpn, key=f"mixp_{_mpn}",
               use_container_width=True,
               on_click=load_mix_preset, args=(_mpn,),
               help=_mp["desc"])

# ── Compute demand ──
area = gv("area_ha", 80.0)
nyt  = gv("nyt_v", 0.410)
mx   = {t: gv(f"mix_{t}", MIX_DEFAULTS[t]) for t in APT_TYPES}
bt   = sum(mx.values())

if bt != 100:
    mx_calc = dict(MIX_DEFAULTS)
    st.warning(f"Íbúðablöndun er {bt}% — gröf sýna ekki þínar forsendur. "
               f"Samtals þarf að vera 100%.")
else:
    mx_calc = mx

r = compute_demand(area, nyt, mx_calc)

# ── Results banner with school estimate ──
_kg_cap = SCHOOL_SIZES["kg"]["M"]["children"]
_gs_cap = SCHOOL_SIZES["gs"]["M"]["children"]
_n_kg = max(1, math.ceil(r["total_ch"] * KG_SHARE / _kg_cap))
_n_gs = max(1, math.ceil(r["total_ch"] * (1 - KG_SHARE) / _gs_cap))
_kg_label = "leikskóli" if _n_kg == 1 else "leikskólar"
_gs_label = "grunnskóli" if _n_gs == 1 else "grunnskólar"

st.markdown(f"""<div class="results-hero">
<span class="big-num">{r['apts']:,}</span>
<span class="detail">íbúðir</span>
<span class="school-count">{_n_kg} {_kg_label} + {_n_gs} {_gs_label} við 100% innviðaþörf</span>
</div>""", unsafe_allow_html=True)

# ── KPI cards ──
def _kpi(value, label):
    return f"""<div style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;
        padding:10px 12px;text-align:center;">
        <div style="font-size:1.25rem;font-weight:700;color:#1e293b;">{value}</div>
        <div style="font-size:0.72rem;color:#64748b;margin-top:2px;">{label}</div>
    </div>"""


k1, k2, k3, k4 = st.columns(4)
k1.markdown(_kpi(f"{r['sqm']:.0f} m²", "m² á íbúð"), unsafe_allow_html=True)
k2.markdown(_kpi(f"{r['ch']:.2f}", "börn á íbúð"), unsafe_allow_html=True)
k3.markdown(_kpi(f"{r['total_ch']:,.0f}", "börn samtals"), unsafe_allow_html=True)
k4.markdown(_kpi(f"{r['total_res']:,.0f}", "íbúar samtals"), unsafe_allow_html=True)

# ── Per-type data ──
_COLORS = {
    "studio": "#94a3b8", "2bed": "#64748b", "3bed": "#3b82f6",
    "4bed": "#2563eb", "radhus": "#059669", "serbyli": "#0d9488",
}

_names = []
_apt_counts = []
_ch_counts = []
_colors = []
_ch_rates = []

for t_id in APT_TYPES:
    td = r["by_type"][t_id]
    _names.append(APT_TYPES[t_id]["name"])
    _apt_counts.append(td["apts"])
    _ch_counts.append(td["children"])
    _colors.append(_COLORS.get(t_id, "#6b7280"))
    _ch_rates.append(APT_TYPES[t_id]["children"])

# ── Chart styling ──
_CHART_STYLE = dict(
    height=300,
    margin=dict(l=0, r=0, t=8, b=0),
    plot_bgcolor='rgba(0,0,0,0)',
    paper_bgcolor='rgba(0,0,0,0)',
    font=dict(family="DM Sans, sans-serif", size=12, color="#1a202c"),
    showlegend=False,
    yaxis=dict(showgrid=True, gridcolor="#f1f5f9", gridwidth=1,
               zeroline=False, fixedrange=True,
               tickfont=dict(color="#1a202c")),
    xaxis=dict(showgrid=False, zeroline=False, fixedrange=True,
               tickfont=dict(color="#1a202c")),
    hoverlabel=dict(
        bgcolor="#fff", bordercolor="#e2e5ea",
        font=dict(family="DM Sans, sans-serif", size=12, color="#1a202c"),
    ),
)

# ── Two charts side by side ──
_col_l, _col_r = st.columns(2)

with _col_l:
    st.markdown('<p style="font-size:0.82rem;font-weight:600;color:#4a5568;'
                'margin-bottom:0;margin-top:14px;">Íbúðir eftir tegund</p>',
                unsafe_allow_html=True)

    _y_max_a = max(_apt_counts) * 1.22 if max(_apt_counts) > 0 else 100
    _pcts = [mx_calc.get(t, 0) for t in APT_TYPES]
    fig_a = go.Figure(go.Bar(
        x=_names, y=_apt_counts,
        marker_color=_colors,
        text=[f"{n:,} ({p}%)" for n, p in zip(_apt_counts, _pcts)],
        textposition='outside',
        textfont=dict(size=11, color="#1a202c"),
        hovertemplate=(
            "<b>%{x}</b><br>"
            "%{y:,} íbúðir (%{customdata:.0f}%)"
            "<extra></extra>"
        ),
        customdata=_pcts,
    ))
    fig_a.update_layout(**_CHART_STYLE, yaxis_range=[0, _y_max_a])
    st.plotly_chart(fig_a, use_container_width=True, key="chart_apts",
                    config={"displayModeBar": False})

with _col_r:
    st.markdown('<p style="font-size:0.82rem;font-weight:600;color:#4a5568;'
                'margin-bottom:0;margin-top:14px;">Börn eftir tegund</p>',
                unsafe_allow_html=True)

    _y_max_c = max(_ch_counts) * 1.22 if max(_ch_counts) > 0 else 100
    fig_c = go.Figure(go.Bar(
        x=_names, y=_ch_counts,
        marker_color=_colors,
        text=[f"{c:.0f}" for c in _ch_counts],
        textposition='outside',
        textfont=dict(size=11, color="#1a202c"),
        hovertemplate=(
            "<b>%{x}</b><br>"
            "%{y:.0f} börn<br>"
            "%{customdata:.2f} börn/íbúð"
            "<extra></extra>"
        ),
        customdata=_ch_rates,
    ))
    fig_c.update_layout(**_CHART_STYLE, yaxis_range=[0, _y_max_c])
    st.plotly_chart(fig_c, use_container_width=True, key="chart_children",
                    config={"displayModeBar": False})

# ── Save for other pages ──
save_assumptions_to_state()
st.session_state.page1.update(
    apts=r["apts"], ch=r["ch"],
    total_ch=r["total_ch"], total_res=r["total_res"],
)
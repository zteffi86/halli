"""
Page 4: Aðilagreining — Partner Analysis
=========================================
Decision funnel:
  1. Qualification gate (from Fjárhagsgreining)
  2. Partnership framework (11 scenarios, 9 categories, 6 goals)
  3. Interactive goal weighting
  4. Stress-tested recommendations
  5. Deep-dive methodology

Uses L1 modules: l1_constants, l1_ahp, l1_risks, l1_scenarios.
"""
import streamlit as st
import numpy as np
import plotly.graph_objects as go

from hallar_engine import SHARED_CSS, render_nav
from l1_constants import (
    SCENARIO_IDS, SCENARIO_NAMES, SCENARIO_DESCRIPTIONS,
    SCENARIO_GROUPS, CATEGORY_IDS, CATEGORY_NAMES,
    GOAL_IDS, RAW_SCORES,
)
from l1_ahp import (
    compute_base_scores, compute_category_goal_weights,
)
from l1_risks import run_simulation, STRUCTURAL_RISKS
from l1_scenarios import (
    BLENDED_PROFILES, weighted_scores,
    simulation_win_rates, degradation_analysis,
)

st.markdown(SHARED_CSS, unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════
#  PAGE GATE
# ═══════════════════════════════════════════════════════════════════

st.markdown('<h1 class="page-title">Aðilagreining</h1>',
            unsafe_allow_html=True)
render_nav("adili")

if "page3" not in st.session_state:
    st.markdown("""<div class="intro-card">
    Ljúktu fyrst við Fjárhagsgreiningu (síðu 3) — þar ákvarðarðu
    fjármögnunarþörf og samningslíkan sem þessi síða byggir á.
    </div>""", unsafe_allow_html=True)
    if st.button("← Fara á Fjárhagsgreiningu", type="primary"):
        st.switch_page("pages/samningsgerd.py")
    st.stop()

p3 = st.session_state.page3

# Financial thresholds from page 3
peak_full = p3["max_phase_full_exposure"]
peak_infra = p3["max_phase_exposure"]
constr_cost_ksqm = p3.get("constr_cost_ksqm", 500)


# ═══════════════════════════════════════════════════════════════════
#  ENTITY TYPES & OFFER TYPE CLASSIFICATION
# ═══════════════════════════════════════════════════════════════════

ENTITY_TYPES = {
    'large_alhlida': {
        'name': 'Stór alhliða (Ístak, ÞG)',
        'equity_M': 25_000, 'count': 3,
    },
    'pension_backed': {
        'name': 'Lífeyrissjóðstryggður aðili',
        'equity_M': 15_000, 'count': 4,
    },
    'infra_fund': {
        'name': 'Innviðasjóður',
        'equity_M': 8_000, 'count': 2,
    },
    'large_developer': {
        'name': 'Stór þróunaraðili',
        'equity_M': 5_000, 'count': 5,
    },
    'medium': {
        'name': 'Meðalstór fyrirtæki',
        'equity_M': 2_000, 'count': 8,
    },
}

# Which scenarios require full-scope vs infra-only vs either
SCENARIO_OFFER_TYPE = {
    'A1': 'either', 'A2': 'full', 'A3': 'full',
    'A4': 'full', 'A5': 'full',
    'B1': 'infra', 'B2': 'infra', 'B3': 'city', 'B4': 'infra',
    'C1': 'either', 'C2': 'either',
}

# Which entity backs each scenario
SCENARIO_BACKBONE = {
    'A1': 'pension_backed', 'A2': 'pension_backed',
    'A3': 'pension_backed', 'A4': 'large_alhlida',
    'A5': 'large_alhlida',
    'B1': 'pension_backed', 'B2': 'pension_backed',
    'B3': 'city', 'B4': 'large_developer',
    'C1': 'pension_backed', 'C2': 'pension_backed',
}


# ═══════════════════════════════════════════════════════════════════
#  SECTION 1: QUALIFICATION GATE
# ═══════════════════════════════════════════════════════════════════

st.markdown("""<p class="preset-label" style="margin-top:16px;">
Hæfnisskilyrði — hver getur boðið?</p>""", unsafe_allow_html=True)

st.caption(
    "Fjárhagsgreiningin ákvarðar lágmarks eiginfjárþörf. "
    "Aðili þarf 30% eigið fé af hámarks skuldbindingu í einum áfanga."
)

# Equity thresholds
equity_pct = 0.30
eq_full = peak_full * equity_pct
eq_infra = peak_infra * equity_pct

# Qualify entities
qualifications = {}
for eid, edef in ENTITY_TYPES.items():
    qualifications[eid] = {
        'name': edef['name'],
        'equity': edef['equity_M'],
        'count': edef['count'],
        'qual_full': edef['equity_M'] >= eq_full,
        'qual_infra': edef['equity_M'] >= eq_infra,
        'ratio_full': edef['equity_M'] / eq_full if eq_full > 0 else 99,
        'ratio_infra': edef['equity_M'] / eq_infra if eq_infra > 0 else 99,
    }

# Summary cards
q_full_count = sum(
    q['count'] for q in qualifications.values() if q['qual_full'])
q_infra_count = sum(
    q['count'] for q in qualifications.values() if q['qual_infra'])

gc1, gc2 = st.columns(2)
with gc1:
    st.markdown(f"""<div style="background:#1e3a5f !important;
        border-radius:8px; padding:14px 18px;">
    <div style="color:#93c5fd !important; font-size:0.80rem;
        text-transform:uppercase; letter-spacing:0.05em;">
        Heildarþjónusta (innviðir + byggingar)</div>
    <div style="color:#ffffff !important; font-size:1.6rem;
        font-weight:700; margin:4px 0;">{eq_full:,.0f} M</div>
    <div style="color:#cbd5e1 !important; font-size:0.82rem;">
        30% af {peak_full:,.0f} M · {q_full_count} aðilar uppfylla</div>
    </div>""", unsafe_allow_html=True)

with gc2:
    st.markdown(f"""<div style="background:#1e3a5f !important;
        border-radius:8px; padding:14px 18px;">
    <div style="color:#93c5fd !important; font-size:0.80rem;
        text-transform:uppercase; letter-spacing:0.05em;">
        Innviðir eingöngu</div>
    <div style="color:#ffffff !important; font-size:1.6rem;
        font-weight:700; margin:4px 0;">{eq_infra:,.0f} M</div>
    <div style="color:#cbd5e1 !important; font-size:0.82rem;">
        30% af {peak_infra:,.0f} M · {q_infra_count} aðilar uppfylla</div>
    </div>""", unsafe_allow_html=True)

# Entity qualification table
for eid, q in qualifications.items():
    if eid == 'medium' and not q['qual_infra']:
        continue
    # Determine badge text and color — plain strings, NOT HTML
    if q['qual_full']:
        badge_text, badge_clr = "✓ Báðar leiðir", "#059669"
    elif q['qual_infra']:
        badge_text, badge_clr = "✓ Innviðir", "#d97706"
    else:
        badge_text, badge_clr = "✗ Uppfyllir ekki", "#dc2626"

    st.markdown(
        '<div style="background:#ffffff; border:1px solid #e8ebef;'
        ' border-radius:8px; padding:12px 16px; margin:6px 0;'
        ' box-shadow:0 1px 2px rgba(0,0,0,0.03);">'
        '<div style="display:flex; justify-content:space-between;'
        ' align-items:baseline; flex-wrap:wrap;">'
        '<span style="font-weight:500; color:#1a202c !important;'
        f' font-size:0.90rem;">{q["name"]}</span>'
        f'<span style="color:{badge_clr} !important;'
        f' font-weight:600;">{badge_text}</span>'
        '</div>'
        '<div style="font-size:0.80rem; color:#64748b !important;'
        ' margin-top:3px;">'
        f'Eigið fé: {q["equity"]:,.0f} M · '
        f'{q["ratio_full"]:.1f}× heildar · '
        f'{q["ratio_infra"]:.1f}× innviðir · '
        f'{q["count"]} aðilar á markaði'
        '</div>'
        '</div>',
        unsafe_allow_html=True,
    )


# ═══════════════════════════════════════════════════════════════════
#  SECTION 2: THE 11 PARTNERSHIP SCENARIOS
# ═══════════════════════════════════════════════════════════════════

st.markdown("""<p class="preset-label" style="margin-top:20px;">
11 samstarfsform — yfirlit</p>""", unsafe_allow_html=True)

st.caption(
    "Hvert samstarfsform hefur mismunandi styrk og veikleika. "
)

GROUP_LABELS = {
    'A': ('Heildarþjónusta', 'Einn aðili sér um allt — innviði og byggingar'),
    'B': ('Aðskilin verkefni', 'Innviðir og íbúðauppbygging aðskilin'),
    'C': ('Samstarfsfélag með Rvk.borg', 'Borgin er meðeigandi'),
}

# Compute scenario viability
def _scenario_viable(sid):
    otype = SCENARIO_OFFER_TYPE[sid]
    bb = SCENARIO_BACKBONE[sid]
    if otype == 'city':
        return True
    q = qualifications.get(bb, {})
    if otype == 'full':
        return q.get('qual_full', False)
    elif otype == 'infra':
        return q.get('qual_infra', False)
    else:  # either
        return q.get('qual_full', False) or q.get('qual_infra', False)

viable_set = {s for s in SCENARIO_IDS if _scenario_viable(s)}

for group_id, sids in SCENARIO_GROUPS.items():
    label, desc = GROUP_LABELS[group_id]
    st.markdown(f"""<div style="margin-top:12px; margin-bottom:4px;">
    <span style="font-weight:600; color:#1a202c !important;
        font-size:0.92rem;">{group_id}: {label}</span>
    <span style="color:#64748b !important; font-size:0.82rem;
        margin-left:8px;">{desc}</span>
    </div>""", unsafe_allow_html=True)

    for sid in sids:
        is_viable = sid in viable_set
        otype = SCENARIO_OFFER_TYPE[sid]
        otype_label = {
            'full': 'Heildarþj.', 'infra': 'Innviðir',
            'either': 'Hvort sem er', 'city': 'Borgin',
        }[otype]
        otype_clr = {
            'full': '#7c3aed', 'infra': '#0891b2',
            'either': '#059669', 'city': '#059669',
        }[otype]

        # Plain-text values for badge
        sb_text = "✓ Hæfur" if is_viable else "✗ Útilokaður"
        sb_clr = "#059669" if is_viable else "#dc2626"
        opacity = "1.0" if is_viable else "0.55"
        desc_trunc = SCENARIO_DESCRIPTIONS[sid][:180]
        if len(SCENARIO_DESCRIPTIONS[sid]) > 180:
            desc_trunc += "…"

        st.markdown(
            '<div style="background:#ffffff; border:1px solid #e8ebef;'
            ' border-radius:8px; padding:12px 16px; margin:6px 0;'
            ' box-shadow:0 1px 2px rgba(0,0,0,0.03);">'
            f'<div style="opacity:{opacity};">'
            '<div style="display:flex; justify-content:space-between;'
            ' align-items:baseline; flex-wrap:wrap; gap:4px;">'
            '<span>'
            f'<strong style="color:#1a202c !important;">{sid}</strong>'
            f'<span style="color:#475569 !important; font-size:0.88rem;'
            f' margin-left:4px;">{SCENARIO_NAMES[sid]}</span>'
            '</span>'
            '<span style="display:flex; gap:8px; align-items:baseline;">'
            f'<span style="background:{otype_clr}; color:#fff !important;'
            ' padding:1px 8px; border-radius:10px;'
            f' font-size:0.72rem; font-weight:500;">{otype_label}</span>'
            f'<span style="color:{sb_clr} !important; font-weight:600;'
            f' font-size:0.78rem;">{sb_text}</span>'
            '</span>'
            '</div>'
            '<div style="font-size:0.78rem; color:#64748b !important;'
            ' margin-top:4px; line-height:1.4;">'
            f'{desc_trunc}'
            '</div>'
            '</div>'
            '</div>',
            unsafe_allow_html=True,
        )


# ═══════════════════════════════════════════════════════════════════
#  SECTION 3: GOAL WEIGHTING (INTERACTIVE)
# ═══════════════════════════════════════════════════════════════════

st.markdown("""<p class="preset-label" style="margin-top:20px;">
Markmið borgarinnar — hvað skiptir máli?</p>""", unsafe_allow_html=True)

st.caption(
    "Ekkert samstarfsform er best að öllu leyti. Röðunin veltur "
    "á pólitískum áherslum. Veldu forstillingu eða stilltu sjálf/ur "
    "vægi hvers markmiðs."
)

# Goal descriptions with Icelandic labels
GOAL_IS = {
    'G1': ('Hraði afhendingar', 'Hversu hratt fer húsnæði á markað?'),
    'G2': ('Hagkvæmni', 'Verður húsnæðið á viðráðanlegu verði?'),
    'G3': ('Félagsleg fjölbreytni', 'Verður hverfið fjölbreytt — tekjur, aldur, bakgrunnur?'),
    'G4': ('Byggingargæði', 'Verða einstök hús vel hönnuð, vel byggð og endingargóð?'),
    'G5': ('Gæði hverfisins', 'Verður hverfið í heild gott — götur, almenningsrými, samhæfing?'),
    'G6': ('Fjárhagsleg markmið borgar', 'Er borgin varin fyrir kostnaði, björgunaraðgerðum og skattavanda?'),
}

# Preset selector
PROFILE_IS = {
    'Jafnt vægi': 'Equal weights',
    'Hraði í fyrirrúmi': 'Speed priority',
    'Hagkvæmni í fyrirrúmi': 'Affordability',
    'Gæði í fyrirrúmi': 'Quality priority',
    'Stjórn Rvk.borgar': 'City control',
    'Félagslegt í fyrirrúmi': 'Social priority',
    'Raunhæft jafnvægi': 'Balanced pragmatic',
}

profile_choice = st.radio(
    "Forstilling",
    list(PROFILE_IS.keys()),
    horizontal=True,
    key="goal_profile",
    label_visibility="collapsed",
)

preset_key = PROFILE_IS[profile_choice]
preset_weights = BLENDED_PROFILES[preset_key]

# Sliders for fine-tuning
st.markdown("""<div style="font-size:0.82rem; color:#64748b !important;
    margin:8px 0 4px;">
    Stilltu vægi hvers markmiðs (0–100). Kerfið normalizerar sjálfkrafa.
</div>""", unsafe_allow_html=True)

raw_weights = []
cols = st.columns(3)
for i, gid in enumerate(GOAL_IDS):
    is_name, is_desc = GOAL_IS[gid]
    with cols[i % 3]:
        w = st.slider(
            f"{gid}: {is_name}",
            min_value=0, max_value=100,
            value=int(preset_weights[i] * 100),
            step=5,
            key=f"gw_{gid}",
            help=is_desc,
        )
        raw_weights.append(w)

# Normalize weights
total_w = sum(raw_weights)
if total_w == 0:
    goal_weights = [1/6] * 6
else:
    goal_weights = [w / total_w for w in raw_weights]


# ═══════════════════════════════════════════════════════════════════
#  SECTION 4: COMPUTATION + RESULTS
# ═══════════════════════════════════════════════════════════════════

st.markdown("""<p class="preset-label" style="margin-top:20px;">
Niðurstöður — röðun samstarfsforma</p>""", unsafe_allow_html=True)

st.caption(
    "AHP-greining með 50.000 Monte Carlo hermunum. "
    "Niðurstöður sýna bæði grunnskor og álagsprófað skor."
)

# Run AHP + Monte Carlo (cached)
cache_key = "ahp_sim_cache"
if cache_key not in st.session_state:
    base_scores, cg_weights, scenario_weights = compute_base_scores()
    sim_results, mean_stressed, stats = run_simulation(
        base_scores, params={'n_simulations': 5_000,
                             'n_periods': 7, 'seed': 42,
                             'state_thresholds': [0.30, 0.75]})
    st.session_state[cache_key] = {
        'base_scores': base_scores,
        'mean_stressed': mean_stressed,
        'sim_results': sim_results,
        'stats': stats,
        'cg_weights': cg_weights,
        'scenario_weights': scenario_weights,
    }

cached = st.session_state[cache_key]
base_scores = cached['base_scores']
mean_stressed = cached['mean_stressed']
sim_results = cached['sim_results']
stats = cached['stats']
cg_weights = cached['cg_weights']

# Compute weighted scores
w_base = weighted_scores(base_scores, goal_weights)
w_stressed = weighted_scores(mean_stressed, goal_weights)
win_rates = simulation_win_rates(sim_results, goal_weights)

# Rank by stressed scores
ranking = sorted(range(len(SCENARIO_IDS)),
                 key=lambda i: w_stressed[i], reverse=True)
leader_score = w_stressed[ranking[0]]

# ── Horizontal bar chart: stressed scores with viability overlay ──

bar_sids = [SCENARIO_IDS[i] for i in ranking]
bar_scores = [w_stressed[i] for i in ranking]
bar_pcts = [w_stressed[i] / leader_score * 100 for i in ranking]
bar_wins = [win_rates.get(SCENARIO_IDS[i], 0) for i in ranking]
bar_viable = [SCENARIO_IDS[i] in viable_set for i in ranking]
bar_colors = [
    "#1e3a5f" if v else "#d1d5db" for v in bar_viable
]

fig_rank = go.Figure()

fig_rank.add_trace(go.Bar(
    y=[f"{s} — {SCENARIO_NAMES[s]}" for s in bar_sids],
    x=bar_pcts,
    orientation='h',
    marker_color=bar_colors,
    text=[f"{p:.0f}%" for p in bar_pcts],
    textposition='outside',
    textfont=dict(size=10),
))

fig_rank.update_layout(
    height=max(380, len(bar_sids) * 36),
    margin=dict(l=220, r=60, t=10, b=30),
    xaxis=dict(title="% af besta", range=[0, 115],
               gridcolor="#f0f0f0"),
    yaxis=dict(autorange="reversed", tickfont=dict(size=10)),
    plot_bgcolor="white", paper_bgcolor="white",
)

st.plotly_chart(fig_rank, use_container_width=True, key="ranking_chart")

# ── Legend ──
st.markdown("""<div style="display:flex; gap:16px; font-size:0.78rem;
    color:#64748b !important; margin:-8px 0 8px;">
    <span>■ <span style="color:#1e3a5f !important;">Blátt</span> = uppfyllir hæfnisskilyrði</span>
    <span>■ <span style="color:#d1d5db !important;">Grátt</span> = uppfyllir ekki</span>
</div>""", unsafe_allow_html=True)


# ── Top 3 recommendation cards ──
for rank_pos in range(min(3, len(ranking))):
    idx = ranking[rank_pos]
    sid = SCENARIO_IDS[idx]
    is_viable = sid in viable_set
    pct = w_stressed[idx] / leader_score * 100
    wr = win_rates.get(sid, 0)

    # Plain-text values for badge
    vt_text = "Hæfur" if is_viable else "Útilokaður"
    vt_bg = "#059669" if is_viable else "#dc2626"
    border_clr = "#1e3a5f" if is_viable else "#e5e7eb"
    bg_clr = "#f8fafc" if rank_pos == 0 else "#ffffff"

    # Build goal bars as a single string using concatenation
    bars_html = ""
    for gi, gid in enumerate(GOAL_IDS):
        g_name_is = GOAL_IS[gid][0]
        g_score = mean_stressed[idx, gi]
        g_max = mean_stressed[:, gi].max()
        g_pct = g_score / g_max * 100 if g_max > 0 else 0
        bar_clr = ("#1e3a5f" if g_pct >= 80
                   else "#64748b" if g_pct >= 60
                   else "#d1d5db")
        bars_html += (
            '<div style="display:flex; align-items:center; gap:6px;'
            ' margin:2px 0;">'
            '<span style="width:110px; font-size:0.72rem;'
            ' color:#64748b !important; text-align:right;">'
            + g_name_is +
            '</span>'
            '<div style="flex:1; background:#f1f5f9;'
            ' height:10px; border-radius:4px; overflow:hidden;">'
            '<div style="width:' + f'{g_pct:.0f}' + '%; height:100%;'
            ' background:' + bar_clr + '; border-radius:4px;">'
            '</div></div>'
            '<span style="width:32px; font-size:0.70rem;'
            ' color:#64748b !important;">' + f'{g_pct:.0f}%' +
            '</span></div>'
        )

    # Single atomic st.markdown call — no HTML variables injected
    card_html = (
        '<div style="background:' + bg_clr + ';'
        ' border:2px solid ' + border_clr + '; border-radius:10px;'
        ' padding:14px 18px; margin:8px 0;'
        ' box-shadow:0 2px 4px rgba(0,0,0,0.04);">'
        '<div style="display:flex; justify-content:space-between;'
        ' align-items:baseline; flex-wrap:wrap;">'
        '<span>'
        '<span style="color:#94a3b8 !important; font-size:0.80rem;'
        ' font-weight:600;">#' + str(rank_pos + 1) + '</span>'
        '<strong style="color:#1a202c !important; font-size:1.0rem;'
        ' margin-left:6px;">' + sid + ': ' + SCENARIO_NAMES[sid] +
        '</strong>'
        '<span style="background:' + vt_bg + '; color:#fff !important;'
        ' padding:2px 8px; border-radius:10px; font-size:0.72rem;'
        ' margin-left:6px;">' + vt_text + '</span>'
        '</span>'
        '<span style="font-size:0.82rem; color:#64748b !important;">'
        + f'{pct:.0f}% · sigurhf. {wr:.0f}%' +
        '</span></div>'
        '<div style="margin-top:8px;">' + bars_html + '</div>'
        '<div style="font-size:0.78rem; color:#64748b !important;'
        ' margin-top:8px; line-height:1.4;">'
        + SCENARIO_DESCRIPTIONS[sid] +
        '</div></div>'
    )
    st.markdown(card_html, unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════
#  SECTION 5: HOW THE SCORING WORKS (expandable)
# ═══════════════════════════════════════════════════════════════════

st.markdown("""<p class="preset-label" style="margin-top:20px;">
Hvernig verkefnið metur samstarfsform</p>""", unsafe_allow_html=True)

st.caption(
    "AHP (Analytic Hierarchy Process) er alþjóðlegt matstæki "
    "sem notar parvísa samanburð til að raða valkostum. "
    "Hvert samstarfsform er metið á 9 eiginleikum sem renna "
    "inn í 6 markmið."
)

# ── Category → Goal mapping ──
with st.expander("📊 9 eiginleikar og hvernig þeir tengjast markmiðum", expanded=False):
    st.markdown("""<div style="font-size:0.82rem; color:#475569 !important;
        margin-bottom:8px; line-height:1.5;">
        Hvert markmið byggir á mismunandi eiginleikum.
        Til dæmis veltur <strong>hverfingargæði</strong> mest á
        <em>deiliskipulagssamfella</em> (C4) og <em>hönnunargæði</em> (C9),
        meðan <strong>hagkvæmni</strong> veltur á <em>fjármagnsskipan</em> (C1)
        og <em>hagsmunajöfnuð</em> (C3).
    </div>""", unsafe_allow_html=True)

    cg_w, _ = compute_category_goal_weights()

    # Build complete table as one string via concatenation
    tbl = ('<table style="width:100%; border-collapse:collapse;">'
           '<thead><tr style="border-bottom:2px solid #e2e8f0;">'
           "<th style='padding:4px 6px; font-size:0.72rem;"
           " color:#94a3b8 !important;'></th>")
    for gid in GOAL_IDS:
        tbl += ("<th style='padding:4px 6px; font-size:0.72rem;"
                " color:#94a3b8 !important; text-align:center;'>"
                + GOAL_IS[gid][0][:8] + "</th>")
    tbl += '</tr></thead><tbody>'

    for c_idx, cid in enumerate(CATEGORY_IDS):
        tbl += ("<tr style='border-bottom:1px solid #f1f5f9;'>"
                "<td style='padding:4px 6px; font-size:0.78rem;"
                " color:#1a202c !important; font-weight:500;'>"
                + cid + ": " + CATEGORY_NAMES[cid] + "</td>")
        for g_idx in range(len(GOAL_IDS)):
            w = cg_w[c_idx, g_idx]
            if w > 0:
                tbl += ("<td style='padding:4px 6px; text-align:center;"
                        " font-size:0.75rem;"
                        " color:rgba(30,58,95," + f'{w*2:.2f}' + ") !important;"
                        " font-weight:600;'>" + f'{w:.0%}' + "</td>")
            else:
                tbl += ("<td style='padding:4px 6px; text-align:center;"
                        " color:#e5e7eb !important;'>—</td>")
        tbl += '</tr>'

    tbl += '</tbody></table>'
    st.markdown(tbl, unsafe_allow_html=True)

# ── Raw category scores per scenario ──
with st.expander("📋 Grunnskor samstarfsforma (1–5 á hvern eiginleika)", expanded=False):
    st.markdown("""<div style="font-size:0.82rem; color:#475569 !important;
        margin-bottom:8px;">
        Hvert samstarfsform fær einkunn 1–5 á hvern eiginleika.
        5 = sterkast, 1 = veikast. Þessar einkunnir eru inntaksgildi
        AHP-reikningsins.
    </div>""", unsafe_allow_html=True)

    # Build complete table via concatenation
    tbl2 = ('<table style="width:100%; border-collapse:collapse;">'
            '<thead><tr style="border-bottom:2px solid #e2e8f0;">'
            "<th style='padding:3px 5px; font-size:0.70rem;"
            " color:#94a3b8 !important;'></th>")
    for cid in CATEGORY_IDS:
        tbl2 += ("<th style='padding:3px 5px; font-size:0.70rem;"
                 " color:#94a3b8 !important; text-align:center;'>"
                 + cid + "</th>")
    tbl2 += '</tr></thead><tbody>'

    for sid in SCENARIO_IDS:
        is_viable = sid in viable_set
        row_opacity = "1.0" if is_viable else "0.5"
        tbl2 += ("<tr style='border-bottom:1px solid #f1f5f9;"
                 " opacity:" + row_opacity + ";'>"
                 "<td style='padding:3px 5px; font-size:0.78rem;"
                 " font-weight:500; color:#1a202c !important;'>"
                 + sid + "</td>")
        for score in RAW_SCORES[sid]:
            clr = {5: "#059669", 4: "#34d399", 3: "#94a3b8",
                   2: "#f97316", 1: "#dc2626"}.get(score, "#64748b")
            tbl2 += ("<td style='padding:3px 5px; text-align:center;"
                     " font-size:0.78rem; color:" + clr + " !important;"
                     " font-weight:600;'>" + str(score) + "</td>")
        tbl2 += '</tr>'

    tbl2 += '</tbody></table>'
    st.markdown(tbl2, unsafe_allow_html=True)

# ── Risk factors ──
with st.expander("⚠️ Áhættuþættir (7 skipulagsáhættur)", expanded=False):
    st.markdown("""<div style="font-size:0.82rem; color:#475569 !important;
        margin-bottom:8px;">
        Hvert samstarfsform hefur mismunandi líkur á skipulagsáhættum.
        Monte Carlo hermunin prófar þessar áhættur yfir 7 tímabil.
    </div>""", unsafe_allow_html=True)

    for rid, rdef in STRUCTURAL_RISKS.items():
        probs = rdef['probs']
        # Show top 3 most vulnerable scenarios
        sorted_probs = sorted(probs.items(), key=lambda x: x[1], reverse=True)
        top_vuln = [f"{s}: {p:.0%}" for s, p in sorted_probs[:3] if p > 0]

        affected_goals = [GOAL_IS[GOAL_IDS[gi]][0] for gi in rdef['goal_indices']]

        st.markdown(f"""<div style="background:#ffffff;
            border:1px solid #e8ebef; border-radius:6px;
            padding:8px 14px; margin:4px 0;">
        <div style="display:flex; justify-content:space-between;
            align-items:baseline;">
            <span style="font-weight:500; color:#1a202c !important;
                font-size:0.85rem;">{rid}: {rdef['name']}</span>
            <span style="font-size:0.75rem; color:#94a3b8 !important;">
                Áhrif: {rdef['impact']:.0%}</span>
        </div>
        <div style="font-size:0.78rem; color:#64748b !important; margin-top:3px;">
            Markmið: {', '.join(affected_goals)} ·
            Viðkvæmast: {', '.join(top_vuln)}
        </div>
        </div>""", unsafe_allow_html=True)


# ── Degradation analysis ──
with st.expander("📉 Álagspróf — hvernig breytist röðun undir álagi?", expanded=False):
    degs = degradation_analysis(base_scores, mean_stressed)
    st.markdown("""<div style="font-size:0.82rem; color:#475569 !important;
        margin-bottom:8px;">
        Samanburður á grunnskori (án áhættu) og álagsprófuðu skori.
        Lágt rýrnunarhlutfall = seig uppbygging.
    </div>""", unsafe_allow_html=True)

    tbl3 = ('<table style="width:100%; border-collapse:collapse;">'
            '<thead><tr style="border-bottom:2px solid #e2e8f0;">'
            '<th style="padding:3px 6px; font-size:0.72rem; color:#94a3b8 !important;">Samstarfsform</th>'
            '<th style="padding:3px 6px; font-size:0.72rem; color:#94a3b8 !important; text-align:right;">Grunnskor</th>'
            '<th style="padding:3px 6px; font-size:0.72rem; color:#94a3b8 !important; text-align:right;">Álagsskor</th>'
            '<th style="padding:3px 6px; font-size:0.72rem; color:#94a3b8 !important; text-align:right;">Rýrnun</th>'
            '<th style="padding:3px 6px; font-size:0.72rem; color:#94a3b8 !important; text-align:center;">Röðun</th>'
            '</tr></thead><tbody>')

    for d in degs:
        deg_clr = ("#059669" if d['degradation_pct'] < 15
                   else "#d97706" if d['degradation_pct'] < 25
                   else "#dc2626")
        shift = d['shift']
        shift_str = ("↑" + str(shift) if shift > 0
                     else "↓" + str(abs(shift)) if shift < 0
                     else "=")
        shift_clr = ("#059669" if shift > 0
                     else "#dc2626" if shift < 0
                     else "#94a3b8")
        tbl3 += (
            '<tr style="border-bottom:1px solid #f1f5f9;">'
            '<td style="padding:3px 6px; font-size:0.80rem;'
            ' font-weight:500; color:#1a202c !important;">'
            + d['scenario'] + ': ' + SCENARIO_NAMES[d['scenario']] + '</td>'
            '<td style="padding:3px 6px; font-size:0.80rem;'
            ' text-align:right; color:#64748b !important;">'
            + f'{d["base_score"]:.4f}' + '</td>'
            '<td style="padding:3px 6px; font-size:0.80rem;'
            ' text-align:right; color:#64748b !important;">'
            + f'{d["stressed_score"]:.4f}' + '</td>'
            '<td style="padding:3px 6px; font-size:0.80rem;'
            ' text-align:right; color:' + deg_clr + ' !important;'
            ' font-weight:600;">−' + f'{d["degradation_pct"]:.1f}' + '%</td>'
            '<td style="padding:3px 6px; font-size:0.80rem;'
            ' text-align:center; color:' + shift_clr + ' !important;'
            ' font-weight:500;">'
            + str(d['base_rank']) + '→' + str(d['stressed_rank'])
            + ' ' + shift_str + '</td>'
            '</tr>'
        )

    tbl3 += '</tbody></table>'
    st.markdown(tbl3, unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════
#  SAVE FOR DOWNSTREAM
# ═══════════════════════════════════════════════════════════════════

st.session_state.page5 = dict(
    goal_weights=goal_weights,
    viable_set=list(viable_set),
    ranking=[(SCENARIO_IDS[i], w_stressed[i], win_rates.get(SCENARIO_IDS[i], 0))
             for i in ranking],
    eq_full=eq_full,
    eq_infra=eq_infra,
)
"""
Hallar DSS — Layer 1: Partnership Structure Comparison
SCENARIOS & SENSITIVITY MODULE

Goal weight profiles, win rates, pairwise comparisons, degradation, spectrum analysis.
No Streamlit dependency.
"""

import numpy as np
from l1_constants import SCENARIO_IDS, GOAL_IDS

# ============================================================
# GOAL WEIGHT PROFILES
# ============================================================

BLENDED_PROFILES = {
    'Equal weights':        [1/6]*6,
    'Speed priority':       [0.30, 0.15, 0.10, 0.10, 0.15, 0.20],
    'Affordability':        [0.10, 0.30, 0.20, 0.10, 0.10, 0.20],
    'Quality priority':     [0.10, 0.10, 0.10, 0.25, 0.30, 0.15],
    'City control':         [0.10, 0.15, 0.15, 0.10, 0.15, 0.35],
    'Social priority':      [0.10, 0.25, 0.30, 0.10, 0.15, 0.10],
    'Balanced pragmatic':   [0.20, 0.20, 0.15, 0.15, 0.15, 0.15],
}

PURE_PROFILES = {
    'Pure G1 (speed only)':     [1.0, 0.0, 0.0, 0.0, 0.0, 0.0],
    'Pure G2 (afford only)':    [0.0, 1.0, 0.0, 0.0, 0.0, 0.0],
    'Pure G3 (social only)':    [0.0, 0.0, 1.0, 0.0, 0.0, 0.0],
    'Pure G4 (bldg Q only)':    [0.0, 0.0, 0.0, 1.0, 0.0, 0.0],
    'Pure G5 (nbhd Q only)':    [0.0, 0.0, 0.0, 0.0, 1.0, 0.0],
    'Pure G6 (finance only)':   [0.0, 0.0, 0.0, 0.0, 0.0, 1.0],
}

SPECTRUM_PROFILES = {
    'speed': {
        'Pure speed':     [1.00, 0.00, 0.00, 0.00, 0.00, 0.00],
        'Heavy speed':    [0.50, 0.10, 0.05, 0.10, 0.10, 0.15],
        'Speed priority': [0.30, 0.15, 0.10, 0.10, 0.15, 0.20],
        'Balanced':       [1/6]*6,
    },
    'quality': {
        'Pure quality (G4+G5)': [0.00, 0.00, 0.00, 0.50, 0.50, 0.00],
        'Heavy quality':        [0.05, 0.05, 0.05, 0.30, 0.40, 0.15],
        'Quality priority':     [0.10, 0.10, 0.10, 0.25, 0.30, 0.15],
        'Balanced':             [1/6]*6,
    },
    'social': {
        'Pure social (G2+G3)':  [0.00, 0.50, 0.50, 0.00, 0.00, 0.00],
        'Heavy social':         [0.05, 0.30, 0.35, 0.05, 0.10, 0.15],
        'Social priority':      [0.10, 0.25, 0.30, 0.10, 0.15, 0.10],
        'Balanced':             [1/6]*6,
    },
}

# ============================================================
# SCORING FUNCTIONS
# ============================================================

def weighted_scores(goal_scores, weights):
    return goal_scores @ np.array(weights)

def rank_scenarios(goal_scores, weights):
    w_scores = weighted_scores(goal_scores, weights)
    ranking = sorted(range(len(SCENARIO_IDS)), key=lambda i: w_scores[i], reverse=True)
    leader = w_scores[ranking[0]]
    return [(r+1, SCENARIO_IDS[idx], w_scores[idx], w_scores[idx]/leader*100)
            for r, idx in enumerate(ranking)]

# ============================================================
# SIMULATION WIN RATES
# ============================================================

def simulation_win_rates(sim_results, weights):
    w = np.array(weights)
    n_sim = sim_results.shape[0]
    sim_w = np.einsum('ijk,k->ij', sim_results, w)
    wins = np.zeros(len(SCENARIO_IDS))
    for sim in range(n_sim):
        wins[np.argmax(sim_w[sim])] += 1
    return {SCENARIO_IDS[i]: wins[i]/n_sim*100 for i in range(len(SCENARIO_IDS))}

def pairwise_win_rates(sim_results, weights, contenders=None):
    if contenders is None:
        contenders = ['A1', 'A3', 'A4', 'C1', 'C2']
    w = np.array(weights)
    sim_w = np.einsum('ijk,k->ij', sim_results, w)
    c_indices = [SCENARIO_IDS.index(s) for s in contenders]
    results = {}
    for i, ci in enumerate(c_indices):
        for j, cj in enumerate(c_indices):
            if i >= j:
                continue
            wins_i = (sim_w[:, ci] > sim_w[:, cj]).sum()
            pct_i = wins_i / sim_w.shape[0] * 100
            results[(contenders[i], contenders[j])] = (pct_i, 100-pct_i)
    return results

# ============================================================
# DEGRADATION ANALYSIS
# ============================================================

def degradation_analysis(base_scores, stressed_scores):
    base_avg = base_scores.mean(axis=1)
    stress_avg = stressed_scores.mean(axis=1)
    base_ranking = sorted(range(len(SCENARIO_IDS)), key=lambda i: base_avg[i], reverse=True)
    stress_ranking = sorted(range(len(SCENARIO_IDS)), key=lambda i: stress_avg[i], reverse=True)
    br_map = {idx: r+1 for r, idx in enumerate(base_ranking)}
    sr_map = {idx: r+1 for r, idx in enumerate(stress_ranking)}
    results = []
    for s_idx, sid in enumerate(SCENARIO_IDS):
        deg = (base_avg[s_idx] - stress_avg[s_idx]) / base_avg[s_idx] * 100
        results.append({
            'scenario': sid,
            'base_score': base_avg[s_idx],
            'stressed_score': stress_avg[s_idx],
            'degradation_pct': deg,
            'base_rank': br_map[s_idx],
            'stressed_rank': sr_map[s_idx],
            'shift': br_map[s_idx] - sr_map[s_idx],
        })
    return sorted(results, key=lambda x: x['stressed_rank'])

# ============================================================
# SPECTRUM ANALYSIS
# ============================================================

def run_spectrum(stressed_scores, dimension='speed'):
    profiles = SPECTRUM_PROFILES.get(dimension, {})
    results = []
    for name, weights in profiles.items():
        w_scores = weighted_scores(stressed_scores, weights)
        ranking = sorted(range(len(SCENARIO_IDS)), key=lambda i: w_scores[i], reverse=True)
        leader = w_scores[ranking[0]]
        top3 = [(SCENARIO_IDS[ranking[i]], w_scores[ranking[i]]/leader*100) for i in range(3)]
        results.append((name, top3))
    return results


if __name__ == '__main__':
    from l1_ahp import compute_base_scores
    from l1_risks import run_simulation
    base, _, _ = compute_base_scores()
    sim_results, mean_stressed, _ = run_simulation(base)

    print("=== BLENDED PROFILES (stress-tested) ===\n")
    for name, weights in BLENDED_PROFILES.items():
        wins = simulation_win_rates(sim_results, weights)
        top = sorted(wins.items(), key=lambda x: x[1], reverse=True)
        parts = [f"{s}={p:.0f}%" for s, p in top if p > 1.0]
        print(f"  {name:25s}: {', '.join(parts)}")

    print("\n=== PURE PROFILES ===\n")
    for name, weights in PURE_PROFILES.items():
        wins = simulation_win_rates(sim_results, weights)
        top = sorted(wins.items(), key=lambda x: x[1], reverse=True)
        parts = [f"{s}={p:.0f}%" for s, p in top if p > 1.0]
        print(f"  {name:25s}: {', '.join(parts)}")

    print("\n=== DEGRADATION ===\n")
    for d in degradation_analysis(base, mean_stressed):
        s = d['shift']
        ss = f"+{s}" if s > 0 else f"{s}" if s < 0 else "="
        print(f"  {d['scenario']:4s}: {d['degradation_pct']:5.1f}%  "
              f"Rank {d['base_rank']}→{d['stressed_rank']} ({ss})")

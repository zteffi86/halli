"""
Hallar DSS — Layer 1: Partnership Structure Comparison
RISK & SIMULATION MODULE

Contains:
- Event risk definitions (E1-E6) with state-dependent probabilities
- Structural risk definitions (S1-S7) with per-scenario probabilities
- Vulnerability computation from category scores
- Monte Carlo simulation engine (50,000 runs, 7 periods)

No Streamlit dependency. Imports numpy and l1_constants.
"""

import numpy as np
from l1_constants import SCENARIO_IDS, RAW_SCORES


# ============================================================
# EVENT RISKS (external shocks, state-dependent)
# ============================================================
# Three economic states: boom (30%), normal (45%), downturn (25%)
# Probabilities per state: [boom, normal, downturn]

EVENT_RISKS = {
    'E1': {
        'name': 'Labor shortage / cost spike',
        'probs': [0.80, 0.20, 0.05],
        'impacts': [0.15, 0.10, 0.00, 0.08, 0.05, 0.00],
        'vuln_cats': ['C2'],
        'vuln_weights': None,
    },
    'E2': {
        'name': 'Demand collapse / market downturn',
        'probs': [0.05, 0.15, 0.80],
        'impacts': [0.12, 0.05, 0.00, 0.00, 0.00, 0.10],
        'vuln_cats': ['C3', 'C1'],
        'vuln_weights': [0.6, 0.4],
    },
    'E3': {
        'name': 'Capital market freeze',
        'probs': [0.15, 0.10, 0.40],
        'impacts': [0.05, 0.15, 0.00, 0.00, 0.00, 0.08],
        'vuln_cats': ['C1'],
        'vuln_weights': None,
    },
    'E4': {
        'name': 'Regulatory / planning disruption',
        'probs': [0.15, 0.15, 0.15],
        'impacts': [0.08, 0.05, 0.00, 0.03, 0.00, 0.00],
        'vuln_cats': ['C5'],
        'vuln_weights': None,
    },
    'E5': {
        'name': 'Key contractor / supplier failure',
        'probs': [0.12, 0.12, 0.12],
        'impacts': [0.10, 0.08, 0.00, 0.00, 0.00, 0.05],
        'vuln_cats': ['C2', 'C7'],
        'vuln_weights': [0.5, 0.5],
    },
    'E6': {
        'name': 'Material supply chain disruption',
        'probs': [0.40, 0.10, 0.20],
        'impacts': [0.10, 0.08, 0.00, 0.05, 0.00, 0.00],
        'vuln_cats': ['C2', 'C7'],
        'vuln_weights': [0.5, 0.5],
    },
}


# ============================================================
# STRUCTURAL RISKS (scenario-specific)
# ============================================================

STRUCTURAL_RISKS = {
    'S1': {
        'name': 'Partnership dissolution',
        'goal_indices': [0, 5],
        'impact': 0.9,
        'probs': {
            'A1': 0.05, 'A2': 0.05, 'A3': 0.03, 'A4': 0.15, 'A5': 0.02,
            'B1': 0.02, 'B2': 0.02, 'B3': 0.00, 'B4': 0.03,
            'C1': 0.20, 'C2': 0.30,
        },
    },
    'S2': {
        'name': 'Plan integrity collapse',
        'goal_indices': [0, 4],
        'impact': 0.9,
        'probs': {
            'A1': 0.02, 'A2': 0.08, 'A3': 0.08, 'A4': 0.02, 'A5': 0.02,
            'B1': 0.45, 'B2': 0.25, 'B3': 0.20, 'B4': 0.30,
            'C1': 0.12, 'C2': 0.08,
        },
    },
    'S3': {
        'name': 'Affordability failure',
        'goal_indices': [1, 2],
        'impact': 0.9,
        'probs': {
            'A1': 0.10, 'A2': 0.10, 'A3': 0.05, 'A4': 0.10, 'A5': 0.25,
            'B1': 0.50, 'B2': 0.20, 'B3': 0.20, 'B4': 0.40,
            'C1': 0.05, 'C2': 0.05,
        },
    },
    'S4': {
        'name': 'Social diversity erosion',
        'goal_indices': [2],
        'impact': 0.7,
        'probs': {
            'A1': 0.20, 'A2': 0.20, 'A3': 0.15, 'A4': 0.20, 'A5': 0.35,
            'B1': 0.60, 'B2': 0.25, 'B3': 0.25, 'B4': 0.45,
            'C1': 0.10, 'C2': 0.10,
        },
    },
    'S5': {
        'name': 'Quality degradation over time',
        'goal_indices': [3, 4],
        'impact': 0.6,
        'probs': {
            'A1': 0.05, 'A2': 0.15, 'A3': 0.15, 'A4': 0.05, 'A5': 0.05,
            'B1': 0.40, 'B2': 0.30, 'B3': 0.30, 'B4': 0.35,
            'C1': 0.20, 'C2': 0.15,
        },
    },
    'S6': {
        'name': 'City financial rescue required',
        'goal_indices': [5],
        'impact': 0.8,
        'probs': {
            'A1': 0.00, 'A2': 0.00, 'A3': 0.00, 'A4': 0.00, 'A5': 0.00,
            'B1': 0.00, 'B2': 0.00, 'B3': 0.00, 'B4': 0.00,
            'C1': 0.20, 'C2': 0.15,
        },
    },
    'S7': {
        'name': 'Contractual leverage decay',
        'goal_indices': [1, 2, 4],
        'impact': 0.7,
        'probs': {
            'A1': 0.20, 'A2': 0.20, 'A3': 0.20, 'A4': 0.20, 'A5': 0.25,
            'B1': 0.50, 'B2': 0.15, 'B3': 0.15, 'B4': 0.50,
            'C1': 0.25, 'C2': 0.25,
        },
    },
}


# ============================================================
# VULNERABILITY COMPUTATION
# ============================================================

def compute_vulnerability(scores_list, weights=None):
    """Vulnerability = (6 - score), normalized to mean 1.0."""
    scores = np.array(scores_list, dtype=float)
    if weights is not None and len(scores.shape) == 2:
        scores = np.average(scores, weights=weights, axis=1)
    vuln = 6.0 - scores
    vuln = vuln / vuln.mean()
    return vuln


def compute_event_vulnerabilities(raw_scores=None):
    if raw_scores is None:
        raw_scores = RAW_SCORES
    cat_index = {f'C{i+1}': i for i in range(9)}
    vulns = {}
    for eid, edef in EVENT_RISKS.items():
        cats = edef['vuln_cats']
        weights = edef['vuln_weights']
        if len(cats) == 1:
            scores = [raw_scores[s][cat_index[cats[0]]] for s in SCENARIO_IDS]
            vulns[eid] = compute_vulnerability(scores)
        else:
            score_matrix = np.array([
                [raw_scores[s][cat_index[c]] for c in cats]
                for s in SCENARIO_IDS
            ])
            vulns[eid] = compute_vulnerability(score_matrix, weights=weights)
    return vulns


# ============================================================
# MONTE CARLO ENGINE
# ============================================================

DEFAULT_PARAMS = {
    'n_simulations': 50_000,
    'n_periods': 7,
    'seed': 42,
    'state_thresholds': [0.30, 0.75],
}


def run_simulation(base_scores, raw_scores=None, params=None):
    """Run Monte Carlo stress test. Returns (results, mean_scores, stats)."""
    if raw_scores is None:
        raw_scores = RAW_SCORES
    if params is None:
        params = DEFAULT_PARAMS

    N_SIM = params['n_simulations']
    N_PERIODS = params['n_periods']
    THRESHOLDS = params['state_thresholds']
    np.random.seed(params['seed'])

    event_vulns = compute_event_vulnerabilities(raw_scores)
    n_s = len(SCENARIO_IDS)
    n_g = 6

    results = np.zeros((N_SIM, n_s, n_g))

    for sim in range(N_SIM):
        scores = base_scores.copy()

        for period in range(N_PERIODS):
            sd = np.random.random()
            si = 0 if sd < THRESHOLDS[0] else (1 if sd < THRESHOLDS[1] else 2)

            for eid, edef in EVENT_RISKS.items():
                if np.random.random() < edef['probs'][si]:
                    imp = edef['impacts']
                    vul = event_vulns[eid]
                    for g in range(n_g):
                        if imp[g] > 0:
                            for s in range(n_s):
                                sev = np.random.uniform(0.5, 1.0)
                                scores[s, g] -= imp[g] * sev * vul[s] * scores[s, g] / N_PERIODS

        for rid, rdef in STRUCTURAL_RISKS.items():
            for s_idx, sid in enumerate(SCENARIO_IDS):
                if np.random.random() < rdef['probs'][sid]:
                    sev = np.random.uniform(0.5, 1.0)
                    for g in rdef['goal_indices']:
                        scores[s_idx, g] -= rdef['impact'] * sev * scores[s_idx, g]

        results[sim] = np.maximum(scores, 0)

    mean_scores = results.mean(axis=0)

    sim_averages = results.mean(axis=2)
    stats = {}
    for s_idx, sid in enumerate(SCENARIO_IDS):
        vals = sim_averages[:, s_idx]
        stats[sid] = {
            'p5': np.percentile(vals, 5),
            'p25': np.percentile(vals, 25),
            'median': np.percentile(vals, 50),
            'p75': np.percentile(vals, 75),
            'p95': np.percentile(vals, 95),
            'iqr': np.percentile(vals, 75) - np.percentile(vals, 25),
        }

    return results, mean_scores, stats


if __name__ == '__main__':
    from l1_ahp import compute_base_scores
    base, _, _ = compute_base_scores()
    results, mean_scores, stats = run_simulation(base)
    avg = mean_scores.mean(axis=1)
    ranking = sorted(range(len(SCENARIO_IDS)), key=lambda i: avg[i], reverse=True)
    print(f"Stress-tested ranking ({DEFAULT_PARAMS['n_simulations']:,} simulations):")
    for rank, idx in enumerate(ranking, 1):
        sid = SCENARIO_IDS[idx]
        pct = avg[idx] / avg[ranking[0]] * 100
        print(f"  {rank:2d}. {sid:4s}: {avg[idx]:.4f} ({pct:.1f}%)")

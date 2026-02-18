"""
Hallar DSS — Layer 1: Partnership Structure Comparison
AHP MODULE

Contains:
- Generic AHP engine (eigenvector method)
- Score-to-matrix converter (1-5 scores → AHP pairwise matrices)
- All category-goal AHP matrices (locked)
- Functions to compute category weights, scenario weights, and goal scores

No Streamlit dependency. Imports only numpy and l1_constants.
"""

import numpy as np
from l1_constants import SCENARIO_IDS, CATEGORY_IDS, GOAL_IDS, RAW_SCORES


# ============================================================
# AHP ENGINE
# ============================================================

def ahp_weights(matrix):
    """Compute AHP priority weights via eigenvector method.
    
    Returns:
        weights: normalized priority vector
        cr: consistency ratio (must be < 0.10)
        max_eigenvalue: principal eigenvalue
    """
    n = matrix.shape[0]
    eigenvalues, eigenvectors = np.linalg.eig(matrix)
    max_idx = np.argmax(eigenvalues.real)
    max_eigenvalue = eigenvalues[max_idx].real
    weights = eigenvectors[:, max_idx].real
    weights = np.abs(weights)
    weights = weights / weights.sum()
    CI = (max_eigenvalue - n) / (n - 1) if n > 1 else 0
    RI_TABLE = {1: 0, 2: 0, 3: 0.58, 4: 0.90, 5: 1.12, 6: 1.24,
                7: 1.32, 8: 1.41, 9: 1.45, 10: 1.49, 11: 1.51}
    RI = RI_TABLE.get(n, 1.51)
    CR = CI / RI if RI > 0 else 0
    return weights, CR, max_eigenvalue


def scores_to_ahp_matrix(scores):
    """Convert 1-5 category scores to AHP pairwise comparison matrix.
    
    Score difference → AHP intensity:
        0 → 1 (equal)
        1 → 2 (moderate advantage)
        2 → 4 (strong advantage)
        3 → 6 (very strong advantage)
        4 → 8 (extreme advantage)
    """
    n = len(scores)
    matrix = np.ones((n, n))
    DIFF_TO_INTENSITY = {0: 1, 1: 2, 2: 4, 3: 6, 4: 8}
    for i in range(n):
        for j in range(n):
            diff = scores[i] - scores[j]
            if diff > 0:
                matrix[i, j] = DIFF_TO_INTENSITY[diff]
            elif diff < 0:
                matrix[i, j] = 1.0 / DIFF_TO_INTENSITY[-diff]
    return matrix


# ============================================================
# CATEGORY-GOAL AHP MATRICES (LOCKED)
# ============================================================
# Each matrix defines how categories contribute to a goal.
# Justifications in l1_ahp_justifications.md

# G1: DELIVERY SPEED — C1, C2, C4, C5, C7, C8
# C2 (execution) dominant. C5 (governance) second. C4/C1 moderate. C7/C8 minor.
G1_CATS = ['C1', 'C2', 'C4', 'C5', 'C7', 'C8']
G1_MATRIX = np.array([
    #  C1    C2    C4    C5    C7    C8
    [  1,   1/3,   1,   1/2,   2,    2  ],   # C1
    [  3,    1,    3,    2,    4,    3  ],   # C2
    [  1,   1/3,   1,   1/2,   2,    2  ],   # C4
    [  2,   1/2,   2,    1,    3,    2  ],   # C5
    [ 1/2,  1/4,  1/2,  1/3,   1,    1  ],   # C7
    [ 1/2,  1/3,  1/2,  1/2,   1,    1  ],   # C8
])

# G2: AFFORDABILITY — C1, C2, C3, C6, C7
# C1 (capital) dominant — cheapest capital = cheapest housing.
# C3 (alignment) and C6 (leverage) tied second.
G2_CATS = ['C1', 'C2', 'C3', 'C6', 'C7']
G2_MATRIX = np.array([
    #  C1    C2    C3    C6    C7
    [  1,    3,    2,    2,    4  ],   # C1
    [ 1/3,   1,   1/2,  1/2,   2  ],   # C2
    [ 1/2,   2,    1,    1,    3  ],   # C3
    [ 1/2,   2,    1,    1,    3  ],   # C6
    [ 1/4,  1/2,  1/3,  1/3,   1  ],   # C7
])

# G3: SOCIAL DIVERSITY — C3, C6
# C3 (alignment) dominant. C6 (leverage) secondary.
G3_CATS = ['C3', 'C6']
G3_MATRIX = np.array([
    [  1,    2  ],   # C3
    [ 1/2,   1  ],   # C6
])

# G4: BUILDING QUALITY — C2, C3, C9
# C3 (alignment) first — motivation matters most.
# C9 (design quality) second — plan quality shapes what's built.
# C2 (execution) third — builds what's designed.
G4_CATS = ['C2', 'C3', 'C9']
G4_MATRIX = np.array([
    #  C2    C3    C9
    [  1,   1/3,  1/2],   # C2
    [  3,    1,    2  ],   # C3
    [  2,   1/2,   1  ],   # C9
])

# G5: NEIGHBORHOOD QUALITY — C2, C3, C4, C6, C9
# C4 (continuity) first — plan coherence over 20 years.
# C3 (alignment) tied third with C9 (design quality).
# C2 (execution) fourth. C6 (leverage) fifth.
G5_CATS = ['C2', 'C3', 'C4', 'C6', 'C9']
G5_MATRIX = np.array([
    #  C2    C3    C4    C6    C9
    [  1,   1/2,  1/3,   2,   1/2],   # C2
    [  2,    1,   1/2,   3,    1  ],   # C3
    [  3,    2,    1,    4,    2  ],   # C4
    [ 1/2,  1/3,  1/4,   1,   1/3],   # C6
    [  2,    1,   1/2,   3,    1  ],   # C9
])

# G6: CITY FINANCIAL EXPOSURE — C1, C3, C5, C6, C7, C8
# C6 (leverage) and C7 (financial) dominant.
# C3 (alignment) and C8 (resilience) second tier.
# C1 (capital) and C5 (governance) minor.
G6_CATS = ['C1', 'C3', 'C5', 'C6', 'C7', 'C8']
G6_MATRIX = np.array([
    #  C1    C3    C5    C6    C7    C8
    [  1,   1/2,   2,   1/3,  1/3,  1/2],   # C1
    [  2,    1,    3,   1/2,  1/2,   1  ],   # C3
    [ 1/2,  1/3,   1,   1/4,  1/4,  1/3],   # C5
    [  3,    2,    4,    1,    1,    2  ],   # C6
    [  3,    2,    4,    1,    1,    2  ],   # C7
    [  2,    1,    3,   1/2,  1/2,   1  ],   # C8
])

# Collected for iteration
GOAL_DEFS = [
    ('G1', G1_CATS, G1_MATRIX),
    ('G2', G2_CATS, G2_MATRIX),
    ('G3', G3_CATS, G3_MATRIX),
    ('G4', G4_CATS, G4_MATRIX),
    ('G5', G5_CATS, G5_MATRIX),
    ('G6', G6_CATS, G6_MATRIX),
]


# ============================================================
# COMPUTED WEIGHTS
# ============================================================

def compute_category_goal_weights():
    """Compute the 9×6 category-goal weight matrix.
    
    Returns:
        cg_weights: np.array shape (9, 6). cg_weights[c, g] = weight of
                    category c in goal g. Zero if category doesn't feed goal.
        cr_values: dict of {goal_id: consistency_ratio}
    """
    cg_weights = np.zeros((len(CATEGORY_IDS), len(GOAL_IDS)))
    cr_values = {}
    
    for g_idx, (gid, g_cats, g_matrix) in enumerate(GOAL_DEFS):
        w, cr, _ = ahp_weights(g_matrix)
        cr_values[gid] = cr
        for i, cid in enumerate(g_cats):
            c_idx = CATEGORY_IDS.index(cid)
            cg_weights[c_idx, g_idx] = w[i]
    
    return cg_weights, cr_values


def compute_scenario_weights(raw_scores=None):
    """Compute AHP scenario weights for each category.
    
    For each category, converts the 11 scenario scores to a pairwise
    comparison matrix and extracts priority weights.
    
    Args:
        raw_scores: dict of {scenario_id: [scores]}. Defaults to RAW_SCORES.
    
    Returns:
        scenario_weights: dict of {category_id: np.array of 11 weights}
        cr_values: dict of {category_id: consistency_ratio}
    """
    if raw_scores is None:
        raw_scores = RAW_SCORES
    
    scenario_weights = {}
    cr_values = {}
    
    for c_idx, cid in enumerate(CATEGORY_IDS):
        scores = [raw_scores[s][c_idx] for s in SCENARIO_IDS]
        matrix = scores_to_ahp_matrix(scores)
        w, cr, _ = ahp_weights(matrix)
        scenario_weights[cid] = w
        cr_values[cid] = cr
    
    return scenario_weights, cr_values


def compute_base_scores(raw_scores=None):
    """Compute base goal scores for all scenarios (before risk).
    
    Returns:
        goal_scores: np.array shape (11, 6)
        cg_weights: the category-goal weight matrix used
        scenario_weights: dict of per-category scenario weights
    """
    if raw_scores is None:
        raw_scores = RAW_SCORES
    
    cg_weights, _ = compute_category_goal_weights()
    scenario_weights, _ = compute_scenario_weights(raw_scores)
    
    n_scenarios = len(SCENARIO_IDS)
    n_goals = len(GOAL_IDS)
    
    goal_scores = np.zeros((n_scenarios, n_goals))
    for g_idx in range(n_goals):
        for s_idx in range(n_scenarios):
            score = 0.0
            for c_idx in range(len(CATEGORY_IDS)):
                if cg_weights[c_idx, g_idx] > 0:
                    score += cg_weights[c_idx, g_idx] * scenario_weights[CATEGORY_IDS[c_idx]][s_idx]
            goal_scores[s_idx, g_idx] = score
    
    return goal_scores, cg_weights, scenario_weights


# ============================================================
# VALIDATION
# ============================================================

def validate_all():
    """Run all consistency checks. Returns list of issues (empty = all pass)."""
    issues = []
    
    # Check category-goal weights
    cg_weights, cg_crs = compute_category_goal_weights()
    for gid, cr in cg_crs.items():
        if cr >= 0.10:
            issues.append(f"Category-goal CR for {gid} = {cr:.4f} >= 0.10")
    
    # Check column sums
    for g_idx, gid in enumerate(GOAL_IDS):
        col_sum = cg_weights[:, g_idx].sum()
        if abs(col_sum - 1.0) > 0.001:
            issues.append(f"Column sum for {gid} = {col_sum:.4f}, expected 1.0")
    
    # Check scenario weights
    _, sc_crs = compute_scenario_weights()
    for cid, cr in sc_crs.items():
        if cr >= 0.10:
            issues.append(f"Scenario CR for {cid} = {cr:.4f} >= 0.10")
    
    return issues


if __name__ == '__main__':
    # Self-test
    issues = validate_all()
    if issues:
        print("VALIDATION FAILED:")
        for i in issues:
            print(f"  ✗ {i}")
    else:
        print("All AHP consistency checks passed ✓")
    
    # Print base scores
    scores, cg, sw = compute_base_scores()
    avg = scores.mean(axis=1)
    ranking = sorted(range(len(SCENARIO_IDS)), key=lambda i: avg[i], reverse=True)
    
    print(f"\nBase ranking:")
    for rank, idx in enumerate(ranking, 1):
        pct = avg[idx] / avg[ranking[0]] * 100
        print(f"  {rank:2d}. {SCENARIO_IDS[idx]:4s}: {avg[idx]:.4f} ({pct:.1f}%)")

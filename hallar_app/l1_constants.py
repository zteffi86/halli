"""
Hallar DSS — Layer 1: Partnership Structure Comparison
CONSTANTS MODULE

All identifiers, labels, descriptions, and raw category scores.
No calculations. No imports beyond stdlib.

Score justifications reference: l1_ahp_justifications.md
"""

# ============================================================
# SCENARIOS
# ============================================================

SCENARIO_IDS = ['A1', 'A2', 'A3', 'A4', 'A5',
                'B1', 'B2', 'B3', 'B4',
                'C1', 'C2']

SCENARIO_NAMES = {
    'A1': 'Alhliða + pension fund',
    'A2': 'Developer + pension fund',
    'A3': 'Fasteignafélag (property company)',
    'A4': 'Developer + alhliða JV',
    'A5': 'Bank-financed developer/builder',
    'B1': 'Fund builds infra → sells BR',
    'B2': 'Fund builds infra → city allocates BR',
    'B3': 'City builds infra → city allocates BR',
    'B4': 'Developer builds infra → sells BR',
    'C1': 'City + pension fund JV',
    'C2': 'City + pension fund + partner JV',
}

SCENARIO_DESCRIPTIONS = {
    'A1': (
        'An alhliða (full-service construction) company partners with pension fund(s). '
        'The alhliða company has internal workforce and equipment. It hires planners '
        'for the deiliskipulag but steers design toward buildability and profit. '
        'Fund provides patient capital. Entity builds infrastructure, receives '
        'byggingarrétt, builds housing, and sells units.'
    ),
    'A2': (
        'A development company (e.g. Klasi) partners with pension fund(s). '
        'The developer leads deiliskipulag creation — urban planning is its core '
        'competency. It hires contractors to build. Fund provides capital. '
        'Strong on planning, weaker on construction management.'
    ),
    'A3': (
        'A fasteignafélag (property company, e.g. Reitir, Reginn) with pension fund '
        'backing. Listed company with cheap capital access. Hires planners and '
        'contractors. Holds completed housing for 5-10 years as rental portfolio '
        'before handing to city, creating moderate-term alignment with quality. '
        'Does not own infrastructure — city takes ownership, may rent back for '
        'maintenance period to incentivize construction quality.'
    ),
    'A4': (
        'A developer and an alhliða company form a JV, backed by pension fund(s). '
        'Developer brings neighborhood design expertise (deiliskipulag quality). '
        'Alhliða company brings construction capability. Creative tension between '
        'design excellence and buildability produces the best plan. JV governance '
        'adds friction but the combination of skills is unique.'
    ),
    'A5': (
        'Developer or builder finances entirely through bank debt, no pension fund '
        'involvement. Higher cost of capital creates urgency pressure. Simpler '
        'governance but financial fragility if market turns. Strong internal '
        'governance (bank oversight). Entity exits quickly after sale.'
    ),
    'B1': (
        'Pension fund finances infrastructure construction (hires contractors and '
        'planners). After infrastructure completion, fund sells building rights on '
        'open market to recover investment. Housing builders inherit a deiliskipulag '
        'they did not design. Fund has zero alignment with housing outcomes. '
        'Plan integrity collapses as 10-20 BR buyers each request modifications. '
        'City loses leverage after BR sale. THE POLITICIAN\'S PREFERRED MODEL.'
    ),
    'B2': (
        'Pension fund finances and manages infrastructure delivery. Upon completion, '
        'city takes control of building rights allocation. City decides who builds, '
        'at what price, under what conditions. Better city control than B1 but '
        'housing builders still inherit a plan they did not create.'
    ),
    'B3': (
        'City directly manages infrastructure delivery (hires contractors, manages '
        'project). City then allocates building rights. Maximum city control but '
        'requires significant institutional capacity. City bears full delivery risk. '
        'Tax complications from city ownership of assets intended for market.'
    ),
    'B4': (
        'Developer leads infrastructure with own planning expertise but sells '
        'building rights after completion. Developer designs a good deiliskipulag '
        'but exits before housing — same plan integrity problem as B1. '
        'Slightly better than B1 because the plan is designed by a planning expert.'
    ),
    'C1': (
        'City and pension fund form a joint venture. City provides land and '
        'governance authority. Fund provides capital. JV hires planners and '
        'contractors. City has board seat — direct influence on decisions. '
        'Two-party governance is manageable. Tax complications from city '
        'co-ownership of revenue-generating assets.'
    ),
    'C2': (
        'City, pension fund, and operational partner (developer or contractor) '
        'form a three-party JV. City provides land and governance. Fund provides '
        'capital. Partner provides execution capability. Most complex governance '
        'but most complete capability set. Same tax complications as C1.'
    ),
}

SCENARIO_GROUPS = {
    'A': ['A1', 'A2', 'A3', 'A4', 'A5'],  # Full-scope counterparty
    'B': ['B1', 'B2', 'B3', 'B4'],          # Split-scope (infra/housing separated)
    'C': ['C1', 'C2'],                       # City co-ownership
}

# ============================================================
# CATEGORIES
# ============================================================

CATEGORY_IDS = ['C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7', 'C8', 'C9']

CATEGORY_NAMES = {
    'C1': 'Capital structure',
    'C2': 'Execution capability',
    'C3': 'Ownership alignment',
    'C4': 'Deiliskipulag continuity',
    'C5': 'Governance complexity',
    'C6': 'City leverage',
    'C7': 'Financial structure',
    'C8': 'Structural resilience',
    'C9': 'Design quality',
}

CATEGORY_DESCRIPTIONS = {
    'C1': 'Access to patient, low-cost capital. Pension fund capital is cheapest; bank debt most expensive.',
    'C2': 'Can the entity physically get things built? Internal workforce vs hired contractors.',
    'C3': 'Does the entity profit from the same outcomes the city wants? Hold period determines alignment depth.',
    'C4': 'Is the entity that designed the deiliskipulag the same one that builds to it?',
    'C5': 'How many parties must agree for decisions? Single entity fastest, three-party JV slowest.',
    'C6': 'What enforcement tools does the city have after contract signing? Board seat, BR control, or just contract.',
    'C7': 'Is the financial structure sound and sustainable? Tax complications from city ownership reduce this.',
    'C8': 'Can the project absorb component failures without stopping? Distributed structures recover faster.',
    'C9': 'How likely is the deiliskipulag to produce a high-quality neighborhood? Developer + builder creative tension scores highest.',
}

# ============================================================
# GOALS
# ============================================================

GOAL_IDS = ['G1', 'G2', 'G3', 'G4', 'G5', 'G6']

GOAL_NAMES = {
    'G1': 'Delivery speed',
    'G2': 'Affordability',
    'G3': 'Social diversity',
    'G4': 'Building quality',
    'G5': 'Neighborhood quality',
    'G6': 'City financial exposure',
}

GOAL_DESCRIPTIONS = {
    'G1': 'How quickly can housing be delivered to residents?',
    'G2': 'Can housing be delivered at or below affordability targets?',
    'G3': 'Will the neighborhood achieve genuine social and economic diversity?',
    'G4': 'Will individual buildings be well-designed, well-built, and durable?',
    'G5': 'Will the neighborhood as a whole function well — streets, public space, services, coherence?',
    'G6': 'Is the city protected from financial exposure, rescue costs, and tax complications?',
}

# ============================================================
# RAW CATEGORY SCORES (1-5 scale)
# ============================================================
# Order: C1, C2, C3, C4, C5, C6, C7, C8, C9
#
# Key scoring decisions:
#   C3: A3=4 (5-10yr hold), A1/A2/A4=3 (build-to-sell), C1/C2=4 (city alignment)
#   C5: C2=2 (three-party JV is slow, not broken)
#   C7: C1/C2=3 (tax complications from city ownership)
#   C8: A1=3 (pension fund provides recovery mechanism)
#   C9: A4=5 (developer+builder creative tension = best plan)

RAW_SCORES = {
    #         C1  C2  C3  C4  C5  C6  C7  C8  C9
    'A1':   [ 4,  5,  3,  5,  4,  3,  4,  3,  3],
    'A2':   [ 4,  3,  3,  4,  4,  3,  3,  3,  4],
    'A3':   [ 5,  3,  4,  4,  5,  3,  5,  3,  3],
    'A4':   [ 4,  5,  3,  5,  3,  3,  4,  3,  5],
    'A5':   [ 2,  4,  2,  5,  5,  3,  4,  2,  3],
    'B1':   [ 3,  2,  1,  1,  4,  1,  4,  3,  2],
    'B2':   [ 3,  2,  2,  2,  3,  4,  4,  4,  2],
    'B3':   [ 2,  2,  2,  2,  3,  4,  3,  4,  3],
    'B4':   [ 3,  3,  2,  2,  4,  1,  3,  3,  3],
    'C1':   [ 4,  3,  4,  3,  2,  5,  3,  3,  4],
    'C2':   [ 4,  4,  4,  4,  2,  5,  3,  3,  4],
}

# ============================================================
# TIERS (final classification)
# ============================================================

TIERS = {
    1: {'scenarios': ['A3', 'C2', 'A4'], 'label': 'Competitive leaders'},
    2: {'scenarios': ['C1', 'A1'],        'label': 'Viable but weaker'},
    3: {'scenarios': ['A2', 'A5', 'B2', 'B3'], 'label': 'Not recommended'},
    4: {'scenarios': ['B4', 'B1'],        'label': 'Structurally broken'},
}

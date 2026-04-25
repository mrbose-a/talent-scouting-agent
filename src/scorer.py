"""
Step 4: Final Scoring & Likert Rating

Combines initial scout scores (Step 2) with engagement signals (Step 3) to produce:
  - Final Match Score  (0–100): technical fit including conversation depth
  - Interest Score     (0–100): philosophy alignment + engagement + communication
  - Likert Rating              : SUPER_FIT / FIT / UNFIT
  - Detailed Justification     : recruiter-readable reasoning for every score

No Claude API calls.
"""

import sys
import textwrap
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

_PROJECT_ROOT = Path(__file__).parent.parent
_DEFAULT_CVS_PATH = _PROJECT_ROOT / "data" / "sample_cvs.json"

# ---------------------------------------------------------------------------
# Score lookup tables
# ---------------------------------------------------------------------------

_DEPTH_SCORES: dict[str, float] = {"Deep": 90.0, "Moderate": 70.0, "Surface": 40.0}

# Shared scale for High/Moderate/Low and Clear/Okay/Unclear
_LEVEL_SCORES: dict[str, float] = {
    "High": 90.0, "Moderate": 70.0, "Low": 40.0,
    "Clear": 90.0, "Okay": 70.0, "Unclear": 40.0,
    "Strong": 90.0, "Good": 70.0, "Weak": 40.0,
}

_RATING_ORDER: dict[str, int] = {"SUPER_FIT": 0, "FIT": 1, "UNFIT": 2}

_RATING_DISPLAY: dict[str, tuple[str, str]] = {
    "SUPER_FIT": ("SUPER FIT ⭐", "INTERVIEW IMMEDIATELY"),
    "FIT":       ("FIT ✓",        "SECONDARY PRIORITY"),
    "UNFIT":     ("UNFIT ✗",      "DO NOT CONTACT"),
}

_WIDTH = 54   # console output column width

# ---------------------------------------------------------------------------
# Core scoring functions
# ---------------------------------------------------------------------------

def calculate_match_score(initial_match_score: float, technical_depth: str) -> float:
    """Compute the final Match Score blending scout and engagement data.

    Formula (system prompt Step 4A):
        Match Score = (0.5 × initial_match) + (0.5 × depth_score)
        depth_score: Deep=90, Moderate=70, Surface=40

    Args:
        initial_match_score: The scout match score (0–100) from Step 2.
        technical_depth:     Engagement signal string — "Deep", "Moderate", or "Surface".

    Returns:
        Rounded float in [0, 100].
    """
    depth_score = _DEPTH_SCORES.get(technical_depth, _DEPTH_SCORES["Moderate"])
    raw = (0.5 * initial_match_score) + (0.5 * depth_score)
    return round(raw, 1)


def calculate_interest_score(signals: dict) -> float:
    """Compute the Interest Score from engagement signals.

    Formula (system prompt Step 4B):
        Interest Score = (0.4 × philosophy) + (0.35 × interest) + (0.25 × communication)
        Where each dimension maps: High/Clear=90, Moderate/Okay=70, Low/Unclear=40

    Args:
        signals: ``overall_signals`` dict from ``engagement.conduct_interview()``.
                 Expected keys: ``philosophy_alignment``, ``interest_level``,
                 ``communication``.

    Returns:
        Rounded float in [0, 100].
    """
    philosophy  = _LEVEL_SCORES.get(signals.get("philosophy_alignment", "Moderate"), 70.0)
    interest    = _LEVEL_SCORES.get(signals.get("interest_level",       "Moderate"), 70.0)
    comm        = _LEVEL_SCORES.get(signals.get("communication",        "Okay"),     70.0)

    raw = (0.4 * philosophy) + (0.35 * interest) + (0.25 * comm)
    return round(raw, 1)


def determine_likert_rating(match_score: float, interest_score: float) -> str:
    """Apply the three-tier Likert rating from the system prompt.

    Rules (in priority order):
        SUPER_FIT : Match ≥ 80  AND Interest ≥ 75
        FIT       : (Match ≥ 70 AND Interest ≥ 60) OR (Match ≥ 75 AND Interest ≥ 50)
        UNFIT     : Match < 70  OR  Interest < 50

    Args:
        match_score:    Final Match Score (0–100).
        interest_score: Interest Score (0–100).

    Returns:
        One of ``"SUPER_FIT"``, ``"FIT"``, or ``"UNFIT"``.
    """
    if match_score >= 80 and interest_score >= 75:
        return "SUPER_FIT"
    if (match_score >= 70 and interest_score >= 60) or \
       (match_score >= 75 and interest_score >= 50):
        return "FIT"
    return "UNFIT"


# ---------------------------------------------------------------------------
# Justification generator
# ---------------------------------------------------------------------------

def generate_justification(
    candidate_name: str,
    match_score: float,
    interest_score: float,
    initial_match: float,
    signals: dict,
    has_red_flags: bool,
) -> str:
    """Produce a three-paragraph recruiter justification for the scores.

    Covers: why this Match Score, why this Interest Score, why this rating.

    Args:
        candidate_name: Full name string.
        match_score:    Final Match Score.
        interest_score: Final Interest Score.
        initial_match:  Scout's initial match score (Step 2) for context.
        signals:        Dict that includes ``overall_signals`` fields plus
                        optional ``"strengths"`` and ``"gaps"`` lists merged
                        in by ``score_all_candidates``.
        has_red_flags:  Whether the engagement step flagged concerns.

    Returns:
        Multi-paragraph justification string.
    """
    first = candidate_name.split()[0]
    rating = determine_likert_rating(match_score, interest_score)

    tech_depth   = signals.get("technical_depth",      "Moderate")
    philosophy   = signals.get("philosophy_alignment", "Moderate")
    interest_lvl = signals.get("interest_level",       "Moderate")
    communication = signals.get("communication",       "Okay")
    red_flags    = signals.get("red_flags", [])
    strengths    = signals.get("strengths", [])
    gaps         = signals.get("gaps", [])

    # ── Paragraph 1: Match Score ──────────────────────────────────────────
    p1_parts: list[str] = [f"Match Score {match_score:.0f}:"]

    # Positive framing from strengths
    skill_strength = next((s for s in strengths if "skill" in s.lower()), None)
    exp_strength   = next((s for s in strengths if "yr" in s.lower() or "year" in s.lower()), None)

    if skill_strength and exp_strength:
        p1_parts.append(
            f"{first} covers the core required skills and brings {exp_strength.lower()}."
        )
    elif skill_strength:
        p1_parts.append(f"{first} covers the core required skills.")
    elif exp_strength:
        p1_parts.append(f"{first} brings {exp_strength.lower()} of relevant experience.")
    else:
        p1_parts.append(f"{first} has limited overlap with the role requirements.")

    # Technical depth from engagement
    if tech_depth == "Deep":
        p1_parts.append(
            "Conversation confirmed deep technical knowledge with specific examples "
            "and clear trade-off reasoning."
        )
    elif tech_depth == "Moderate":
        p1_parts.append(
            f"Technical depth in conversation was only moderate — answers were competent "
            f"but lacked specificity (pulled the initial scout score of {initial_match:.0f} "
            f"down to {match_score:.0f})."
        )
    else:
        p1_parts.append(
            "Conversation revealed surface-level technical knowledge; generic answers "
            "with no concrete examples or methodology."
        )

    # Gaps
    gap_items = []
    for g in gaps:
        if "Missing" in g:
            gap_items.append(g.replace("Missing required skills: ", "missing: "))
        elif "Only" in g:
            gap_items.append(g.lower())
    if gap_items:
        p1_parts.append(f"Key gaps — {'; '.join(gap_items)}.")

    paragraph_1 = " ".join(p1_parts)

    # ── Paragraph 2: Interest Score ───────────────────────────────────────
    p2_parts: list[str] = [f"Interest Score {interest_score:.0f}:"]

    if interest_score >= 80:
        p2_parts.append(f"{first} shows genuine enthusiasm for the role.")
    elif interest_score >= 60:
        p2_parts.append(f"{first} shows moderate interest.")
    else:
        p2_parts.append(f"{first} shows limited genuine interest.")

    if philosophy == "High":
        p2_parts.append(
            "Philosophy alignment is strong — background and values map closely "
            "to what the team is looking for."
        )
    elif philosophy == "Moderate":
        p2_parts.append(
            "Philosophy alignment is partial — some shared values, "
            "but the cultural signal is not clear-cut."
        )
    else:
        p2_parts.append(
            "Philosophy misalignment is a concern — stated values and working style "
            "differ from the team's culture."
        )

    if communication == "Clear":
        p2_parts.append("Communication was structured and articulate throughout.")
    elif communication == "Okay":
        p2_parts.append("Communication was adequate but at times unfocused.")
    else:
        p2_parts.append("Communication was unclear or evasive in places.")

    if has_red_flags and red_flags:
        flag_str = "; ".join(red_flags)
        p2_parts.append(f"Red flag: {flag_str}.")
    else:
        p2_parts.append("No red flags observed.")

    paragraph_2 = " ".join(p2_parts)

    # ── Paragraph 3: Likert verdict ───────────────────────────────────────
    if rating == "SUPER_FIT":
        paragraph_3 = (
            f"SUPER FIT: {first} is an exceptional match — strong technical skills "
            f"confirmed in conversation, genuine enthusiasm for the role, and clear "
            f"philosophy alignment. Interview immediately."
        )
    elif rating == "FIT":
        if match_score >= 75 and interest_score < 65:
            paragraph_3 = (
                f"FIT: {first} is technically solid but shows only moderate engagement. "
                f"Worth interviewing — explore motivation and long-term interest in the "
                f"role before advancing."
            )
        elif match_score < 75:
            paragraph_3 = (
                f"FIT: {first} meets the baseline bar with a reasonable cultural match. "
                f"Consider after stronger candidates; some technical gaps may need "
                f"on-the-job development."
            )
        else:
            paragraph_3 = (
                f"FIT: {first} is a solid all-round candidate. No standout weaknesses, "
                f"though not a top-tier match. Secondary priority for interviews."
            )
    else:  # UNFIT
        if match_score < 70 and interest_score < 50:
            paragraph_3 = (
                f"UNFIT: {first} falls below threshold on both technical fit and interest. "
                f"Not the right candidate for this specific role at this time."
            )
        elif match_score < 70:
            paragraph_3 = (
                f"UNFIT: {first} does not clear the technical bar for this role. "
                + (
                    "Philosophy misalignment adds further concern."
                    if philosophy == "Low"
                    else "Some cultural fit present, but skills are not sufficient."
                )
            )
        else:
            paragraph_3 = (
                f"UNFIT: {first}'s interest and philosophy alignment fall below "
                f"threshold. "
                + (
                    f"Process-first mindset ({'; '.join(red_flags)}) is likely to "
                    f"clash with the startup's pace and culture."
                    if has_red_flags and red_flags
                    else "Engagement and cultural fit concerns outweigh technical ability."
                )
            )

    return "\n\n".join([paragraph_1, paragraph_2, paragraph_3])


# ---------------------------------------------------------------------------
# Pipeline orchestration
# ---------------------------------------------------------------------------

def score_all_candidates(all_results: dict) -> list:
    """Score every candidate and return a ranked list.

    Args:
        all_results: Dict with keys:
            ``"parsed_jd"``     – output of ``jd_parser.parse_jd()``
            ``"scout_results"`` – output of ``candidate_scout.scout_candidates()``
            ``"interviews"``    – list of ``engagement.conduct_interview()`` outputs

    Returns:
        List of dicts sorted SUPER_FIT → FIT → UNFIT, then by match_score
        descending within each tier. Each dict contains:
        ``candidate_name``, ``match_score``, ``interest_score``,
        ``likert_rating``, ``justification``.
    """
    scout_results: list[dict] = all_results["scout_results"]
    interviews:    list[dict] = all_results["interviews"]

    interview_by_name = {r["candidate_name"]: r for r in interviews}

    scored: list[dict] = []
    for scout in scout_results:
        name = scout["candidate_name"]
        interview = interview_by_name.get(name)
        if interview is None:
            continue

        overall_signals = interview["overall_signals"]
        has_red_flags = bool(overall_signals.get("red_flags"))

        # Enrich signals with scout strengths/gaps for justification
        enriched = {
            **overall_signals,
            "strengths": scout.get("strengths", []),
            "gaps":      scout.get("gaps", []),
        }

        initial_match  = scout["match_score"]
        tech_depth     = overall_signals.get("technical_depth", "Moderate")

        final_match    = calculate_match_score(initial_match, tech_depth)
        interest       = calculate_interest_score(overall_signals)
        rating         = determine_likert_rating(final_match, interest)
        justification  = generate_justification(
            name, final_match, interest, initial_match, enriched, has_red_flags
        )

        scored.append({
            "candidate_name": name,
            "match_score":    final_match,
            "interest_score": interest,
            "likert_rating":  rating,
            "justification":  justification,
        })

    scored.sort(key=lambda x: (_RATING_ORDER[x["likert_rating"]], -x["match_score"]))
    return scored


# ---------------------------------------------------------------------------
# Formatted output
# ---------------------------------------------------------------------------

_ORDINALS = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣"]


def _print_ranking(scored: list) -> None:
    """Print the final ranked candidate list in recruiter-readable format."""
    print("\nFINAL CANDIDATE RANKING")
    print("═" * _WIDTH)

    for i, result in enumerate(scored):
        rating = result["likert_rating"]
        label, action = _RATING_DISPLAY[rating]
        ordinal = _ORDINALS[i] if i < len(_ORDINALS) else f"{i + 1}."

        print(f"\n{ordinal}  {label} — {action}")
        print("─" * _WIDTH)
        print(f"  Candidate:      {result['candidate_name']}")
        print(f"  Match Score:    {result['match_score']:.0f}/100")
        print(f"  Interest Score: {result['interest_score']:.0f}/100")
        print(f"\n  Justification:")

        for para in result["justification"].split("\n\n"):
            wrapped = textwrap.fill(para, width=_WIDTH - 2,
                                    initial_indent="    ",
                                    subsequent_indent="    ")
            print(wrapped)
            print()


# ---------------------------------------------------------------------------
# Demo
# ---------------------------------------------------------------------------

_SAMPLE_JD = """\
Senior Python Engineer — FinTech Startup (Remote, Series B)

We're a fast-moving Series B fintech building real-time payment infrastructure.
You'll own backend systems end-to-end, from API design to production deployment.

Requirements:
- 5+ years of Python experience (FastAPI or Django preferred)
- Strong grasp of system design and distributed systems
- Experience with Docker, Kubernetes, and CI/CD pipelines
- PostgreSQL / Redis proficiency
- Prior startup experience strongly preferred

About us:
We move fast, ship weekly, and expect engineers who take full ownership. We value
problem solvers who wear many hats and learn on the fly. If you've founded
something or thrived pre-PMF, you'll feel right at home.
"""


def main() -> None:
    """Run the full Steps 1–4 pipeline and print the final ranked output."""
    from jd_parser import parse_jd
    from candidate_scout import load_candidates, scout_candidates
    from engagement import conduct_interview

    print("Step 1 — Parsing job description via Claude...\n")
    try:
        parsed_jd = parse_jd(_SAMPLE_JD)
    except Exception as exc:
        print(f"Error parsing JD: {exc}", file=sys.stderr)
        sys.exit(1)
    print(f"  Role: {parsed_jd.get('title', 'Unknown')}\n")

    print("Step 2 — Scouting candidates...")
    try:
        candidates    = load_candidates(str(_DEFAULT_CVS_PATH))
        scout_results = scout_candidates(parsed_jd, candidates)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
    print(f"  Scored {len(scout_results)} candidates.\n")

    print("Step 3 — Conducting interviews...")
    by_name = {c.get("name"): c for c in candidates}
    interviews = []
    for entry in scout_results:
        candidate = by_name.get(entry["candidate_name"])
        if candidate:
            interviews.append(conduct_interview(parsed_jd, candidate))
    print(f"  Interviewed {len(interviews)} candidates.\n")

    print("Step 4 — Computing final scores & ratings...")
    all_results = {
        "parsed_jd":     parsed_jd,
        "scout_results": scout_results,
        "interviews":    interviews,
    }
    scored = score_all_candidates(all_results)

    _print_ranking(scored)


if __name__ == "__main__":
    main()

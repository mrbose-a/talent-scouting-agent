"""
Step 2: Candidate Scout & Initial Matching

Scores candidates against a parsed job description using the weighted formula:
  Match Score = (0.5 × Skill Match%) + (0.3 × Experience Match%) + (0.2 × Philosophy Alignment%)

No Claude API calls — pure logic and data processing.
"""

import json
import sys
from pathlib import Path

# Allow sibling imports when run directly (python src/candidate_scout.py)
sys.path.insert(0, str(Path(__file__).parent))

_PROJECT_ROOT = Path(__file__).parent.parent
_DEFAULT_CVS_PATH = _PROJECT_ROOT / "data" / "sample_cvs.json"
_STOP_WORDS = {"a", "an", "the", "and", "or", "of", "in", "at", "to", "for",
               "with", "on", "is", "are", "was", "who", "at", "by", "from"}


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------

def load_candidates(filepath: str) -> list:
    """Load candidates from a JSON file.

    Accepts either a bare list or ``{"candidates": [...]}`` wrapper.

    Args:
        filepath: Path to the candidates JSON file.

    Returns:
        List of candidate dicts.

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If the file structure is unrecognised.
    """
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"Candidates file not found: {path}")

    with path.open(encoding="utf-8") as fh:
        data = json.load(fh)

    if isinstance(data, list):
        return data
    if isinstance(data, dict) and "candidates" in data:
        return data["candidates"]

    raise ValueError(
        f"Unrecognised structure in {filepath}. "
        "Expected a JSON array or an object with a 'candidates' key."
    )


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _normalise(skills: list) -> set:
    """Return a lowercase set of skill strings."""
    return {s.lower().strip() for s in skills if isinstance(s, str)}


def _tokens(text: str) -> set:
    """Return significant word tokens from a string, excluding stop words."""
    return {w for w in text.lower().split() if w not in _STOP_WORDS and len(w) > 2}


def _signal_matches(expected_signal: str, candidate_signals: list) -> bool:
    """Return True if *any* candidate signal shares key tokens with the expected signal."""
    expected_tokens = _tokens(expected_signal)
    if not expected_tokens:
        return False
    for signal in candidate_signals:
        if expected_tokens & _tokens(signal):
            return True
    return False


def _candidate_signals(candidate: dict) -> list:
    """
    Return a list of philosophy signal strings for a candidate.

    Uses the explicit ``philosophy_signals`` field when present; otherwise
    falls back to splitting the ``background`` text into sentences.
    """
    if "philosophy_signals" in candidate:
        return [str(s) for s in candidate["philosophy_signals"]]
    background = candidate.get("background", "")
    # Treat comma-separated background clauses as rough signal tokens
    return [clause.strip() for clause in background.split(",") if clause.strip()]


def _identify_strengths_and_gaps(parsed_jd: dict, candidate: dict) -> tuple:
    """Return (strengths, gaps) lists for a candidate relative to the JD."""
    required = list(parsed_jd.get("required_skills", []))
    required_lower = _normalise(required)
    candidate_lower = _normalise(candidate.get("skills", []))

    matched = [s for s in required if s.lower().strip() in candidate_lower]
    missing = [s for s in required if s.lower().strip() not in candidate_lower]

    strengths, gaps = [], []

    if matched:
        strengths.append(f"Has required skills: {', '.join(matched)}")

    required_years = parsed_jd.get("experience_years", 0)
    candidate_years = candidate.get("experience_years", 0)
    if required_years and candidate_years >= required_years:
        strengths.append(
            f"{candidate_years} yrs experience "
            f"({'exceeds' if candidate_years > required_years else 'meets'} "
            f"{required_years}-yr requirement)"
        )
    elif required_years:
        gaps.append(
            f"Only {candidate_years} yrs experience (requires {required_years})"
        )

    if missing:
        gaps.append(f"Missing required skills: {', '.join(missing)}")

    return strengths, gaps


def _philosophy_fit_summary(parsed_jd: dict, candidate: dict) -> str:
    """Return a human-readable philosophy fit summary string."""
    expected = parsed_jd.get("recruiter_philosophy", {}).get("signals", [])
    candidate_sigs = _candidate_signals(candidate)

    if not expected:
        return "No philosophy signals defined in JD"

    matched = [sig for sig in expected if _signal_matches(sig, candidate_sigs)]
    ratio = len(matched) / len(expected)

    level = "High" if ratio >= 0.67 else "Moderate" if ratio >= 0.33 else "Low"
    matched_str = ", ".join(matched) if matched else "none"
    return (
        f"{level} — {len(matched)}/{len(expected)} signals matched "
        f"(matched: {matched_str})"
    )


# ---------------------------------------------------------------------------
# Core scoring
# ---------------------------------------------------------------------------

def calculate_match_score(parsed_jd: dict, candidate: dict) -> float:
    """Calculate the initial match score (0–100) for a single candidate.

    Formula (from system prompt Step 2):
        Match Score = (0.5 × Skill Match%) + (0.3 × Experience Match%) + (0.2 × Philosophy%)

    Args:
        parsed_jd: Structured JD dict as returned by ``jd_parser.parse_jd()``.
        candidate: Candidate dict loaded from the CVs file.

    Returns:
        Rounded float in [0, 100].
    """
    required_lower = _normalise(parsed_jd.get("required_skills", []))
    candidate_lower = _normalise(candidate.get("skills", []))

    # Skill Match %
    if required_lower:
        skill_match = len(required_lower & candidate_lower) / len(required_lower) * 100
    else:
        skill_match = 100.0

    # Experience Match %
    required_years = parsed_jd.get("experience_years") or 0
    candidate_years = candidate.get("experience_years") or 0
    if required_years > 0:
        exp_match = min(candidate_years / required_years, 1.0) * 100
    else:
        exp_match = 100.0

    # Philosophy Alignment %
    expected_signals = parsed_jd.get("recruiter_philosophy", {}).get("signals", [])
    candidate_sigs = _candidate_signals(candidate)
    if expected_signals:
        matched_count = sum(
            1 for sig in expected_signals if _signal_matches(sig, candidate_sigs)
        )
        philosophy_match = matched_count / len(expected_signals) * 100
    else:
        philosophy_match = 100.0

    score = (0.5 * skill_match) + (0.3 * exp_match) + (0.2 * philosophy_match)
    return round(score, 1)


# ---------------------------------------------------------------------------
# Scouting
# ---------------------------------------------------------------------------

def scout_candidates(parsed_jd: dict, candidates: list) -> list:
    """Score all candidates and return them ranked highest-first.

    Args:
        parsed_jd: Structured JD dict from ``jd_parser.parse_jd()``.
        candidates: List of candidate dicts from ``load_candidates()``.

    Returns:
        List of result dicts, each containing:
        ``candidate_name``, ``match_score``, ``strengths``, ``gaps``,
        ``philosophy_fit``.
    """
    if not candidates:
        raise ValueError("candidates list is empty.")
    if not parsed_jd:
        raise ValueError("parsed_jd is empty or None.")

    results = []
    for candidate in candidates:
        score = calculate_match_score(parsed_jd, candidate)
        strengths, gaps = _identify_strengths_and_gaps(parsed_jd, candidate)
        results.append({
            "candidate_name": candidate.get("name", "Unknown"),
            "match_score": score,
            "strengths": strengths,
            "gaps": gaps,
            "philosophy_fit": _philosophy_fit_summary(parsed_jd, candidate),
        })

    results.sort(key=lambda x: x["match_score"], reverse=True)
    return results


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
We move fast, ship weekly, and expect engineers who take ownership. We value
problem solvers who wear many hats and learn on the fly. If you've founded
something or thrived pre-PMF, you'll feel right at home.
"""


def main() -> None:
    """Parse a sample JD, load candidates, score them, and print top 3."""
    from jd_parser import parse_jd  # local import — keeps module API-free at import time

    print("Step 1 — Parsing job description via Claude...\n")
    try:
        parsed_jd = parse_jd(_SAMPLE_JD)
    except Exception as exc:
        print(f"Error parsing JD: {exc}", file=sys.stderr)
        sys.exit(1)

    print(f"JD parsed: {parsed_jd.get('title', 'Unknown role')}\n")
    print("Step 2 — Scouting candidates...\n")

    try:
        candidates = load_candidates(str(_DEFAULT_CVS_PATH))
        results = scout_candidates(parsed_jd, candidates)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    top3 = results[:3]
    print(f"Top {len(top3)} candidates (out of {len(results)} total):\n")
    print(json.dumps(top3, indent=2))


if __name__ == "__main__":
    main()

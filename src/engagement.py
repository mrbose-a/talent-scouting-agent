"""
Step 3: Conversational Engagement & Skill Assessment

Simulates a 4-round recruiter interview with each candidate to assess real skill
depth and interest. Responses are generated from candidate CV data using
profile-based templates — no Claude API calls.

Profiles
--------
senior_startup   : 6+ yrs, strong founder/startup signals
senior_corporate : 7+ yrs, enterprise/FAANG background
mid              : 4–6 yrs, startup background but less seniority
junior           : <4 yrs or corporate background without seniority
"""

import json
import sys
import textwrap
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

_PROJECT_ROOT = Path(__file__).parent.parent
_DEFAULT_CVS_PATH = _PROJECT_ROOT / "data" / "sample_cvs.json"

# ---------------------------------------------------------------------------
# Candidate profiling
# ---------------------------------------------------------------------------

_STRONG_STARTUP_KEYWORDS = {"found", "founding", "co-found", "sole engineer", "mvp"}
_STARTUP_KEYWORDS = {"startup", "founder", "founding", "early-stage", "pre-pmf"}
_CORPORATE_KEYWORDS = {"enterprise", "faang", "banking", "corporate", "large team", "big tech"}


def _profile(candidate: dict) -> str:
    """Classify a candidate into one of four interview response profiles."""
    years = candidate.get("experience_years", 0)
    sigs = " ".join(candidate.get("philosophy_signals", [])).lower()
    bg = candidate.get("background", "").lower()
    combined = sigs + " " + bg

    has_strong_startup = any(kw in combined for kw in _STRONG_STARTUP_KEYWORDS)
    has_startup = has_strong_startup or any(kw in combined for kw in _STARTUP_KEYWORDS)
    has_corporate = any(kw in combined for kw in _CORPORATE_KEYWORDS)

    if years >= 6 and has_strong_startup:
        return "senior_startup"
    if years >= 7 and (has_corporate or not has_startup):
        return "senior_corporate"
    if years >= 4 and has_startup:
        return "mid"
    return "junior"


# ---------------------------------------------------------------------------
# Response templates
# ---------------------------------------------------------------------------
# Each profile has 4 template strings (rounds 1–4).
# Placeholders: {skill}, {years}, {role}, {value}

_TEMPLATES = {
    "senior_startup": [
        # Round 1 – Warmup: experience with primary skill
        (
            "Definitely — at my last company I was the sole backend engineer running our "
            "{skill} service that handled real-time events at significant load. We were a "
            "small team moving fast, so I owned everything from schema design to production "
            "deployment. The hardest part was managing async job queues without blocking the "
            "web workers under spike traffic — I introduced Redis-backed workers and we cut "
            "p99 latency by about 80%. Happy to go deeper on any of that."
        ),
        # Round 2 – Technical depth: walk through a challenge
        (
            "When we first hit our scaling wall I did a quick profiling pass and found 80% "
            "of DB load came from three hot queries hitting un-indexed foreign keys. I added "
            "composite indexes, moved analytics to read replicas, and introduced connection "
            "pooling — that bought us six months of headroom. I always try to solve for the "
            "next order of magnitude without over-engineering. Premature architecture is "
            "expensive when you're pre-PMF. Longer term I introduced async workers for "
            "anything non-critical to the request path."
        ),
        # Round 3 – Philosophy: alignment with recruiter values
        (
            "Ownership is just how I think about work. At my last startup we had a payment "
            "webhook handler silently dropping events on a Friday evening — a race condition "
            "I had introduced. I stayed until 2 a.m., wrote the postmortem, and shipped a "
            "fix with integration tests by Saturday morning. No one asked me to; it was my "
            "code, my responsibility. The velocity aspect also resonates — we shipped weekly "
            "from day one and used feature flags to decouple deploy from release."
        ),
        # Round 4 – Interest & concerns
        (
            "Real-time payment infrastructure is a space I've been circling for a while — "
            "the consistency and idempotency challenges at that scale are genuinely "
            "interesting. A couple of questions: how does the team handle oncall rotation "
            "right now, and what does your deploy cadence look like today? I'd also love to "
            "understand the biggest technical debt items on the roadmap — that usually tells "
            "me a lot about how the team operates."
        ),
    ],

    "senior_corporate": [
        # Round 1
        (
            "Python is in my toolkit, though my primary languages at my current role are "
            "Java and Go for our distributed systems work. The most recent Python project I "
            "owned was a monitoring aggregator — it collected metrics across our "
            "microservices fleet and fed into our alerting pipeline. Solid project, though "
            "at my level a lot of my time goes to architecture reviews and mentoring rather "
            "than day-to-day coding."
        ),
        # Round 2
        (
            "My approach is to first characterise the bottleneck — network, compute, or "
            "storage — then model the failure modes before deciding on a solution. At my "
            "current company we have dedicated SREs for the operational work, so I'd define "
            "the architecture and work with the team to implement. Horizontally scaling "
            "stateless services is usually the right first move; stateful systems need more "
            "careful thought around consistency boundaries."
        ),
        # Round 3
        (
            "I value rigorous engineering — strong code review, comprehensive test coverage, "
            "clear ownership of services. I've shipped in fast environments but I'm more "
            "comfortable when there's a structured release process and defined quality gates. "
            "I'm sure I could adapt, but I'd want to understand how decisions get made here "
            "before committing to a pace that compromises quality."
        ),
        # Round 4
        (
            "I'm evaluating a few opportunities and this one caught my attention because of "
            "the distributed systems challenge. I do have some concerns about startup pace — "
            "I've seen technical debt accumulate quickly when teams move too fast without "
            "adequate process. What's your approach to code quality, testing standards, and "
            "incident management? Those tell me a lot about long-term engineering culture."
        ),
    ],

    "mid": [
        # Round 1
        (
            "Yeah, I've worked with {skill} quite a bit — it was the primary framework at "
            "both startups I've been at. I built out the core REST APIs and owned a few "
            "background job pipelines for heavier processing. The main challenge was keeping "
            "long-running jobs from timing out on the web workers, which I solved by moving "
            "them to async Celery tasks. Pretty standard setup but it worked well for our "
            "scale."
        ),
        # Round 2
        (
            "When we started seeing slowdowns I added pagination to our bulk query endpoints "
            "and offloaded some processing to background tasks. That helped a lot. I haven't "
            "personally architected a system from scratch for very high scale, but I've "
            "contributed to scaling work and I understand the concepts — read replicas, "
            "caching layers, queue-based decoupling. I'd be keen to get more hands-on "
            "experience with that here."
        ),
        # Round 3
        (
            "I like moving fast — at my last company we were pushing code daily most weeks. "
            "I'm comfortable picking up a task and shipping without much hand-holding. If "
            "I'm honest, sometimes I wish there had been a bit more structure, but I've "
            "adapted well. I can give you a specific example: when our lead engineer left "
            "mid-sprint I stepped up to own the backend release and kept us on track."
        ),
        # Round 4
        (
            "The role sounds solid and I like the remote setup. I guess I'm curious about "
            "team size and what the onboarding looks like — what would the first 90 days "
            "look like in practice? And is there a defined tech stack or is there still "
            "flexibility there?"
        ),
    ],

    "junior": [
        # Round 1
        (
            "I know {skill} and I've used it for a couple of projects. My most recent one "
            "was building some API endpoints for a user authentication flow — it was fairly "
            "straightforward. I'm still getting exposure to more advanced patterns like "
            "async processing and caching but I pick things up quickly."
        ),
        # Round 2
        (
            "Honestly I haven't had to deal with scaling issues yet since the apps I've "
            "worked on haven't had that kind of traffic. I know the concepts from reading "
            "and courses — caching, load balancers, database indexing — and I'd be excited "
            "to apply them in practice. It's definitely something I want to learn more "
            "about."
        ),
        # Round 3
        (
            "I like learning quickly and I think I can adapt to a fast-paced environment. "
            "I've worked at a startup before so I know it's different from a big company. "
            "I'm the kind of person who'll stay late to figure something out rather than "
            "leaving it for the next day."
        ),
        # Round 4
        (
            "I'm excited about the opportunity to work on real infrastructure and learn from "
            "experienced engineers. It would be great to grow in this kind of role. I don't "
            "have any specific concerns right now."
        ),
    ],
}

# ---------------------------------------------------------------------------
# Per-round signal rules keyed by profile
# ---------------------------------------------------------------------------

_ROUND_SIGNALS = {
    #                  round1 (depth)   round2 (solving)  round3 (philosophy)  round4 (interest)
    "senior_startup":  ["Deep",         "Strong",         "High",              "High"],
    "senior_corporate":["Moderate",     "Strong",         "Low",               "Moderate"],
    "mid":             ["Moderate",     "Good",           "Moderate",          "Moderate"],
    "junior":          ["Surface",      "Weak",           "Moderate",          "High"],
}

_ROUND_SIGNAL_KEYS = [
    "technical_depth",
    "problem_solving",
    "philosophy_alignment",
    "interest_level",
]

_COMMUNICATION_MAP = {
    "senior_startup": "Clear",
    "senior_corporate": "Clear",
    "mid": "Okay",
    "junior": "Okay",
}

_RED_FLAGS = {
    "senior_startup": [],
    "senior_corporate": ["Process-first mindset may clash with startup pace"],
    "mid": [],
    "junior": ["No practical experience with scaling or production systems"],
}

# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate_questions(parsed_jd: dict, candidate: dict) -> list:
    """Generate 4 targeted interview questions for this candidate.

    Questions follow the system prompt's 4-round structure:
    - Round 1 (Warmup):    experience with the primary required skill
    - Round 2 (Depth):     walk through a specific technical challenge
    - Round 3 (Philosophy): demonstrate alignment with recruiter values
    - Round 4 (Interest):  what excites them; any concerns

    Args:
        parsed_jd: Parsed job description dict from ``jd_parser.parse_jd()``.
        candidate:  Candidate dict from the CVs file.

    Returns:
        List of 4 question strings, in round order.
    """
    skills = parsed_jd.get("required_skills", [])
    primary = skills[0] if skills else "Python"
    secondary = skills[1] if len(skills) > 1 else "system design"
    values = parsed_jd.get("recruiter_philosophy", {}).get("values", [])
    value_str = values[0] if values else "ownership and shipping velocity"

    return [
        (
            f"Thanks for taking the time to chat. To start — can you tell me about your "
            f"most recent project where you worked heavily with {primary}? "
            f"What was the biggest challenge you faced and how did you solve it?"
        ),
        (
            f"That's helpful context. Let me go a bit deeper on the technical side. "
            f"Walk me through how you approached {secondary} in that project — "
            f"what tools or patterns did you choose and why? "
            f"What trade-offs did you have to make?"
        ),
        (
            f"Our team strongly values {value_str}. "
            f"Can you share a specific experience where you demonstrated this? "
            f"Walk me through the situation and what you did."
        ),
        (
            f"Last question — what excites you about this particular opportunity? "
            f"And are there any concerns or open questions you have about the role "
            f"or the company that we should address?"
        ),
    ]


def simulate_candidate_response(candidate: dict, question: str, context: dict) -> str:
    """Generate a realistic interview response from the candidate.

    Uses profile-based templates filled with candidate-specific data.
    No Claude API is called.

    Args:
        candidate: Candidate dict (must include ``experience_years``, ``skills``,
                   ``philosophy_signals``/``background``).
        question:  The interview question string (used for logging; template is
                   selected by round number in ``context``).
        context:   Dict with at minimum ``{"round": int, "primary_skill": str}``.
                   ``round`` is 1-indexed.

    Returns:
        A response string appropriate for the candidate's profile.
    """
    round_idx = context.get("round", 1) - 1  # 0-indexed into templates
    primary_skill = context.get("primary_skill", "Python")
    value = context.get("jd_value", "ownership and velocity")

    profile = _profile(candidate)
    templates = _TEMPLATES.get(profile, _TEMPLATES["junior"])
    # Clamp in case of unexpected round index
    template = templates[min(round_idx, len(templates) - 1)]

    return template.format(
        skill=primary_skill,
        years=candidate.get("experience_years", "several"),
        role=candidate.get("current_title", "engineer"),
        value=value,
    )


def _extract_round_signals(round_num: int, profile: str) -> dict:
    """Return signal dict for a single conversation round."""
    signals = _ROUND_SIGNALS.get(profile, _ROUND_SIGNALS["junior"])
    key = _ROUND_SIGNAL_KEYS[round_num - 1]
    return {key: signals[round_num - 1]}


def conduct_interview(parsed_jd: dict, candidate: dict) -> dict:
    """Run a full 4-round simulated interview with a candidate.

    Args:
        parsed_jd: Parsed JD dict from ``jd_parser.parse_jd()``.
        candidate: Candidate dict from the CVs file.

    Returns:
        Dict with keys ``candidate_name``, ``conversation`` (list of per-round
        dicts), and ``overall_signals``.
    """
    name = candidate.get("name", "Unknown")
    profile = _profile(candidate)
    skills = parsed_jd.get("required_skills", [])
    primary_skill = skills[0] if skills else "Python"
    values = parsed_jd.get("recruiter_philosophy", {}).get("values", [])
    jd_value = values[0] if values else "ownership and velocity"

    questions = generate_questions(parsed_jd, candidate)

    context_base = {
        "primary_skill": primary_skill,
        "jd_value": jd_value,
    }

    conversation = []
    for i, question in enumerate(questions, start=1):
        ctx = {**context_base, "round": i}
        response = simulate_candidate_response(candidate, question, ctx)
        signals = _extract_round_signals(i, profile)
        conversation.append({
            "round": i,
            "question": question,
            "response": response,
            "signals": signals,
        })

    signal_values = _ROUND_SIGNALS.get(profile, _ROUND_SIGNALS["junior"])
    overall_signals = {
        "technical_depth": signal_values[0],
        "problem_solving": signal_values[1],
        "philosophy_alignment": signal_values[2],
        "interest_level": signal_values[3],
        "communication": _COMMUNICATION_MAP.get(profile, "Okay"),
        "red_flags": _RED_FLAGS.get(profile, []),
    }

    return {
        "candidate_name": name,
        "conversation": conversation,
        "overall_signals": overall_signals,
    }


# ---------------------------------------------------------------------------
# Formatted output helper
# ---------------------------------------------------------------------------

_SIGNAL_LABELS = {
    "technical_depth": "Technical depth",
    "problem_solving": "Problem-solving",
    "philosophy_alignment": "Philosophy alignment",
    "interest_level": "Interest level",
}

_WIDTH = 60


def _print_interview(result: dict) -> None:
    """Print a single interview result in the recruiter-readable format."""
    name = result["candidate_name"]
    print(f"\nCANDIDATE: {name}")
    print("═" * _WIDTH)

    for turn in result["conversation"]:
        rnd = turn["round"]
        q = textwrap.fill(turn["question"], width=_WIDTH, subsequent_indent="   ")
        print(f"\nQ{rnd}: {q}")

        # Wrap response with indent
        response_lines = textwrap.wrap(turn["response"], width=_WIDTH - 4)
        print(f"A:  {response_lines[0]}")
        for line in response_lines[1:]:
            print(f"    {line}")

        # Per-round signal
        for k, v in turn["signals"].items():
            label = _SIGNAL_LABELS.get(k, k.replace("_", " ").title())
            print(f"    → {label}: {v}")

    print(f"\n{'─' * _WIDTH}")
    print("OVERALL SIGNALS:")
    overall = result["overall_signals"]
    for key in ["technical_depth", "problem_solving", "philosophy_alignment", "interest_level"]:
        label = _SIGNAL_LABELS.get(key, key)
        print(f"  - {label.ljust(22)}: {overall[key]}")
    print(f"  - {'Communication'.ljust(22)}: {overall['communication']}")
    flags = overall.get("red_flags", [])
    flag_str = "; ".join(flags) if flags else "None"
    print(f"  - {'Red flags'.ljust(22)}: {flag_str}")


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
    """Parse sample JD, scout candidates, interview the top 3, print results."""
    from jd_parser import parse_jd
    from candidate_scout import load_candidates, scout_candidates

    print("Step 1 — Parsing job description via Claude...\n")
    try:
        parsed_jd = parse_jd(_SAMPLE_JD)
    except Exception as exc:
        print(f"Error parsing JD: {exc}", file=sys.stderr)
        sys.exit(1)

    print(f"Role: {parsed_jd.get('title', 'Unknown')}\n")

    try:
        candidates = load_candidates(str(_DEFAULT_CVS_PATH))
        ranked = scout_candidates(parsed_jd, candidates)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error loading candidates: {exc}", file=sys.stderr)
        sys.exit(1)

    top3 = ranked[:3]
    print(f"Step 3 — Interviewing top {len(top3)} candidates...\n")

    # Build a name→candidate lookup so we can pass the full candidate dict
    by_name = {c.get("name"): c for c in candidates}

    for entry in top3:
        candidate = by_name.get(entry["candidate_name"])
        if candidate is None:
            continue
        result = conduct_interview(parsed_jd, candidate)
        _print_interview(result)

    print()


if __name__ == "__main__":
    main()

# ── ADD THIS near the top with other imports ──
import argparse

"""
Step 5: Reporting & Output Generation

Takes scored candidates from Step 4 and produces:
  - Prioritised action items
  - output/report_readable.txt  (full human-readable report)
  - output/report.json          (structured JSON export)
  - output/summary.txt          (one-page executive summary)

No Claude API calls.
"""

import json
import sys
import textwrap
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

_PROJECT_ROOT   = Path(__file__).parent.parent
_DEFAULT_CVS    = _PROJECT_ROOT / "data" / "sample_cvs.json"
_DEFAULT_OUTPUT = _PROJECT_ROOT / "output"
_WIDTH          = 56

# ---------------------------------------------------------------------------
# Rating display config (mirrors scorer.py so we stay in sync)
# ---------------------------------------------------------------------------

_RATING_DISPLAY = {
    "SUPER_FIT": ("SUPER FIT ⭐", "INTERVIEW IMMEDIATELY"),
    "FIT":       ("FIT ✓",        "SECONDARY PRIORITY"),
    "UNFIT":     ("UNFIT ✗",      "DO NOT CONTACT"),
}

_ORDINALS = ["1️⃣ ", "2️⃣ ", "3️⃣ ", "4️⃣ ", "5️⃣ "]

# ---------------------------------------------------------------------------
# Action items
# ---------------------------------------------------------------------------

def generate_action_items(scored_candidates: list) -> list:
    """Build a prioritised list of recruiter actions from the scored candidates.

    Priority rules:
        1   — SUPER_FIT  → "Schedule technical interview"
        2   — FIT        → "Add to pipeline"
        999 — UNFIT      → "Archive"

    When multiple candidates share a priority tier they are ordered by their
    position in ``scored_candidates`` (already sorted by match score).

    Args:
        scored_candidates: Output of ``scorer.score_all_candidates()``.

    Returns:
        List of dicts: ``{priority, action, candidate, reason}``.
    """
    items = []
    fit_counter = 2       # FIT candidates get priority 2, 3, 4 … if >1

    for entry in scored_candidates:
        rating = entry["likert_rating"]
        name   = entry["candidate_name"]
        match  = entry["match_score"]
        interest = entry["interest_score"]

        if rating == "SUPER_FIT":
            items.append({
                "priority":  1,
                "action":    "Schedule technical interview",
                "candidate": name,
                "reason":    "SUPER FIT — interview immediately",
            })

        elif rating == "FIT":
            items.append({
                "priority":  fit_counter,
                "action":    "Add to pipeline",
                "candidate": name,
                "reason":    "FIT — secondary priority",
            })
            fit_counter += 1

        else:  # UNFIT
            if match < 70 and interest < 50:
                reason = "Below threshold on both technical fit and interest"
            elif match < 70:
                reason = "Insufficient technical skills match"
            else:
                reason = "Philosophy misalignment / low interest"

            items.append({
                "priority":  999,
                "action":    "Archive",
                "candidate": name,
                "reason":    reason,
            })

    items.sort(key=lambda x: (x["priority"], x["candidate"]))
    return items


# ---------------------------------------------------------------------------
# Report builders
# ---------------------------------------------------------------------------

def _render_readable(scored_candidates: list, action_items: list,
                     role: str, generated_at: str) -> str:
    """Return the full human-readable report as a string."""
    lines: list[str] = []

    def hr(char="═"): lines.append(char * _WIDTH)
    def blank(): lines.append("")

    # Header
    hr()
    lines.append("  TALENT SCOUTING REPORT")
    lines.append(f"  Role      : {role}")
    lines.append(f"  Generated : {generated_at}")
    lines.append(f"  Candidates: {len(scored_candidates)}")
    hr()
    blank()

    # Candidate ranking
    lines.append("FINAL CANDIDATE RANKING")
    hr()

    for i, entry in enumerate(scored_candidates):
        rating = entry["likert_rating"]
        label, action = _RATING_DISPLAY[rating]
        ordinal = _ORDINALS[i] if i < len(_ORDINALS) else f"{i + 1}. "

        blank()
        lines.append(f"{ordinal} {label} — {action}")
        lines.append("─" * _WIDTH)
        lines.append(f"  Candidate:      {entry['candidate_name']}")
        lines.append(f"  Match Score:    {entry['match_score']:.0f}/100")
        lines.append(f"  Interest Score: {entry['interest_score']:.0f}/100")
        blank()
        lines.append("  Justification:")

        for para in entry["justification"].split("\n\n"):
            wrapped = textwrap.fill(para, width=_WIDTH - 4,
                                    initial_indent="    ",
                                    subsequent_indent="    ")
            lines.append(wrapped)
            blank()

    # Action items
    hr()
    lines.append("ACTION ITEMS")
    hr()
    blank()

    for item in action_items:
        pri = item["priority"]
        pri_label = f"[{pri}]" if pri != 999 else "[!]"
        lines.append(f"  {pri_label} {item['action']}")
        lines.append(f"       Candidate : {item['candidate']}")
        lines.append(f"       Reason    : {item['reason']}")
        blank()

    return "\n".join(lines)


def _render_summary(scored_candidates: list, action_items: list,
                    role: str, generated_at: str) -> str:
    """Return a concise one-page executive summary."""
    lines: list[str] = []

    def hr(char="─"): lines.append(char * _WIDTH)

    lines.append("EXECUTIVE SUMMARY")
    hr("═")
    lines.append(f"Role      : {role}")
    lines.append(f"Generated : {generated_at}")
    lines.append(f"Evaluated : {len(scored_candidates)} candidate(s)")
    hr()

    super_fits = [c for c in scored_candidates if c["likert_rating"] == "SUPER_FIT"]
    fits       = [c for c in scored_candidates if c["likert_rating"] == "FIT"]
    unfits     = [c for c in scored_candidates if c["likert_rating"] == "UNFIT"]

    if super_fits:
        top = super_fits[0]
        lines.append(f"\nTOP RECOMMENDATION ⭐  {top['candidate_name']}")
        hr()
        lines.append(f"  Match Score    : {top['match_score']:.0f}/100")
        lines.append(f"  Interest Score : {top['interest_score']:.0f}/100")
        lines.append(f"  Rating         : SUPER FIT")
        lines.append(f"  Next step      : Schedule technical interview immediately")
        if len(super_fits) > 1:
            others = ", ".join(c["candidate_name"] for c in super_fits[1:])
            lines.append(f"  Also SUPER FIT : {others}")
    else:
        lines.append("\nNo SUPER FIT candidates identified.")

    if fits:
        lines.append(f"\nPIPELINE  ({len(fits)} candidate(s))")
        hr()
        for c in fits:
            lines.append(
                f"  {c['candidate_name']:<20} "
                f"Match {c['match_score']:.0f}  Interest {c['interest_score']:.0f}"
            )

    if unfits:
        lines.append(f"\nDO NOT CONTACT  ({len(unfits)} candidate(s))")
        hr()
        for c in unfits:
            matching_item = next(
                (i for i in action_items if i["candidate"] == c["candidate_name"]), {}
            )
            reason = matching_item.get("reason", "UNFIT")
            lines.append(f"  {c['candidate_name']:<20} {reason}")

    lines.append(f"\nPRIORITY ACTION ITEMS")
    hr()
    for item in action_items:
        if item["priority"] != 999:
            lines.append(f"  [{item['priority']}] {item['action']} → {item['candidate']}")
    for item in action_items:
        if item["priority"] == 999:
            lines.append(f"  [!] Archive → {item['candidate']} ({item['reason']})")

    return "\n".join(lines)


def _render_json(scored_candidates: list, action_items: list,
                 role: str, generated_at: str) -> str:
    """Return JSON string for the structured export."""
    payload = {
        "generated_at": generated_at,
        "role": role,
        "candidate_count": len(scored_candidates),
        "candidates": scored_candidates,
        "action_items": action_items,
        "summary": {
            "super_fit": [c["candidate_name"] for c in scored_candidates
                          if c["likert_rating"] == "SUPER_FIT"],
            "fit":       [c["candidate_name"] for c in scored_candidates
                          if c["likert_rating"] == "FIT"],
            "unfit":     [c["candidate_name"] for c in scored_candidates
                          if c["likert_rating"] == "UNFIT"],
        },
    }
    return json.dumps(payload, indent=2)


# ---------------------------------------------------------------------------
# File I/O
# ---------------------------------------------------------------------------

def save_outputs(scored_candidates: list, output_dir: str = "output/") -> dict:
    """Render and save all three report formats to disk.

    Creates ``output_dir`` if it does not already exist.

    Args:
        scored_candidates: Output of ``scorer.score_all_candidates()``.
        output_dir:        Directory path for output files.

    Returns:
        Dict with keys ``readable_path``, ``json_path``, ``summary_path``,
        each containing the absolute path string of the saved file.
    """
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    # Try to infer role from justification or fall back to a placeholder
    role = "Senior Engineer Role"
    if scored_candidates:
        jd_title_hint = scored_candidates[0].get("_role", None)
        if jd_title_hint:
            role = jd_title_hint

    action_items = generate_action_items(scored_candidates)

    readable_content = _render_readable(scored_candidates, action_items, role, generated_at)
    summary_content  = _render_summary(scored_candidates, action_items, role, generated_at)
    json_content     = _render_json(scored_candidates, action_items, role, generated_at)

    readable_path = out / "report_readable.txt"
    json_path     = out / "report.json"
    summary_path  = out / "summary.txt"

    readable_path.write_text(readable_content, encoding="utf-8")
    json_path.write_text(json_content, encoding="utf-8")
    summary_path.write_text(summary_content, encoding="utf-8")

    return {
        "readable_path": str(readable_path.resolve()),
        "json_path":     str(json_path.resolve()),
        "summary_path":  str(summary_path.resolve()),
    }


# ---------------------------------------------------------------------------
# Console printer
# ---------------------------------------------------------------------------

def print_report(scored_candidates: list, action_items: list, role: str) -> None:
    """Print the full ranked report, summary, and action items to stdout."""
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M")

    print(_render_readable(scored_candidates, action_items, role, generated_at))

    print("\n" + "═" * _WIDTH)
    print(_render_summary(scored_candidates, action_items, role, generated_at))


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
def agent_main() -> None:
    """Run the agentic loop instead of the fixed pipeline."""
    from agent_loop import run_agent

    print("🤖 Running in AGENT mode...\n")
    print("=" * _WIDTH)

    # run_agent() returns a dict — not a string
    result = run_agent(_SAMPLE_JD)

    scored  = result.get("ranked_candidates", [])
    flagged = result.get("flagged_for_review", [])
    summary = result.get("agent_summary", "")
    role    = result.get("role", "Senior Engineer Role")

    # Print agent's own summary text
    if summary:
        print("\nAGENT SUMMARY")
        print("─" * _WIDTH)
        print(summary)

    # Print any human-review flags
    if flagged:
        print("\n" + "═" * _WIDTH)
        print("FLAGGED FOR HUMAN REVIEW")
        print("─" * _WIDTH)
        for flag in flagged:
            print(f"  ⚠️  {flag['candidate_name']}")
            print(f"      {flag['reason']}")
            print()

    # Generate and save reports if we have scored candidates
    if scored:
        for entry in scored:
            entry["_role"] = role
            entry.setdefault("justification", entry.get("reasoning", "See agent output"))

        action_items = generate_action_items(scored)
        saved        = save_outputs(scored, str(_DEFAULT_OUTPUT))

        print("\n" + "═" * _WIDTH)
        print_report(scored, action_items, role)

        print("\n" + "═" * _WIDTH)
        print("FILES SAVED")
        print("─" * _WIDTH)
        for label, path in [
            ("Readable report", saved["readable_path"]),
            ("JSON export    ", saved["json_path"]),
            ("Summary        ", saved["summary_path"]),
        ]:
            print(f"  {label} : {path}")
        print()
    else:
        print("\nNo candidates were scored (all may have been flagged for review).")

def main() -> None:
    """Run the complete Steps 1–5 pipeline and save all report formats."""
    from jd_parser import parse_jd
    from candidate_scout import load_candidates, scout_candidates
    from engagement import conduct_interview
    from scorer import score_all_candidates

    # ── Step 1 ──────────────────────────────────────────────────────────
    print("Step 1 — Parsing job description via Claude...\n")
    try:
        parsed_jd = parse_jd(_SAMPLE_JD)
    except Exception as exc:
        print(f"Error parsing JD: {exc}", file=sys.stderr)
        sys.exit(1)

    role = parsed_jd.get("title", "Senior Engineer Role")
    print(f"  Role: {role}\n")

    # ── Step 2 ──────────────────────────────────────────────────────────
    print("Step 2 — Scouting candidates...")
    try:
        candidates    = load_candidates(str(_DEFAULT_CVS))
        scout_results = scout_candidates(parsed_jd, candidates)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
    print(f"  Scored {len(scout_results)} candidates.\n")

    # ── Step 3 ──────────────────────────────────────────────────────────
    print("Step 3 — Conducting interviews...")
    by_name    = {c.get("name"): c for c in candidates}
    interviews = [
        conduct_interview(parsed_jd, by_name[e["candidate_name"]])
        for e in scout_results
        if e["candidate_name"] in by_name
    ]
    print(f"  Interviewed {len(interviews)} candidates.\n")

    # ── Step 4 ──────────────────────────────────────────────────────────
    print("Step 4 — Computing final scores & Likert ratings...")
    all_results = {
        "parsed_jd":     parsed_jd,
        "scout_results": scout_results,
        "interviews":    interviews,
    }
    scored = score_all_candidates(all_results)
    for entry in scored:
        entry["_role"] = role
    print(f"  Scored {len(scored)} candidates.\n")

    # ── Step 5 ──────────────────────────────────────────────────────────
    print("Step 5 — Generating reports...\n")
    action_items = generate_action_items(scored)
    saved        = save_outputs(scored, str(_DEFAULT_OUTPUT))

    print_report(scored, action_items, role)

    print("\n" + "═" * _WIDTH)
    print("FILES SAVED")
    print("─" * _WIDTH)
    for label, path in [
        ("Readable report", saved["readable_path"]),
        ("JSON export    ", saved["json_path"]),
        ("Summary        ", saved["summary_path"]),
    ]:
        print(f"  {label} : {path}")
    print()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Talent Scouting Agent")
    parser.add_argument(
        "--agent",
        action="store_true",
        help="Run in agentic mode (tool-calling loop) instead of fixed pipeline"
    )
    args = parser.parse_args()

    if args.agent:
        agent_main()
    else:
        main()


def main() -> None:
    """Run the complete Steps 1–5 pipeline and save all report formats."""
    from jd_parser import parse_jd
    from candidate_scout import load_candidates, scout_candidates
    from engagement import conduct_interview
    from scorer import score_all_candidates

    # ── Step 1: Parse JD ────────────────────────────────────────────────
    print("Step 1 — Parsing job description via Claude...\n")
    try:
        parsed_jd = parse_jd(_SAMPLE_JD)
    except Exception as exc:
        print(f"Error parsing JD: {exc}", file=sys.stderr)
        sys.exit(1)

    role = parsed_jd.get("title", "Senior Engineer Role")
    print(f"  Role: {role}\n")

    # ── Step 2: Scout ───────────────────────────────────────────────────
    print("Step 2 — Scouting candidates...")
    try:
        candidates    = load_candidates(str(_DEFAULT_CVS))
        scout_results = scout_candidates(parsed_jd, candidates)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
    print(f"  Scored {len(scout_results)} candidates.\n")

    # ── Step 3: Interview ───────────────────────────────────────────────
    print("Step 3 — Conducting interviews...")
    by_name    = {c.get("name"): c for c in candidates}
    interviews = [
        conduct_interview(parsed_jd, by_name[e["candidate_name"]])
        for e in scout_results
        if e["candidate_name"] in by_name
    ]
    print(f"  Interviewed {len(interviews)} candidates.\n")

    # ── Step 4: Score ───────────────────────────────────────────────────
    print("Step 4 — Computing final scores & Likert ratings...")
    all_results = {
        "parsed_jd":     parsed_jd,
        "scout_results": scout_results,
        "interviews":    interviews,
    }
    scored = score_all_candidates(all_results)
    # Embed role name for save_outputs to pick up
    for entry in scored:
        entry["_role"] = role
    print(f"  Scored {len(scored)} candidates.\n")

    # ── Step 5: Report ──────────────────────────────────────────────────
    print("Step 5 — Generating reports...\n")
    action_items = generate_action_items(scored)
    saved        = save_outputs(scored, str(_DEFAULT_OUTPUT))

    # Console output
    print_report(scored, action_items, role)

    # File locations
    print("\n" + "═" * _WIDTH)
    print("FILES SAVED")
    print("─" * _WIDTH)
    for label, path in [
        ("Readable report", saved["readable_path"]),
        ("JSON export    ", saved["json_path"]),
        ("Summary        ", saved["summary_path"]),
    ]:
        print(f"  {label} : {path}")
    print()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Talent Scouting Agent")
    parser.add_argument(
        "--agent",
        action="store_true",
        help="Run in agentic mode (tool-calling loop) instead of fixed pipeline"
    )
    args = parser.parse_args()

    if args.agent:
        agent_main()
    else:
        main()
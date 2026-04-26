"""
agent_loop.py — Agentic loop for the Talent Scouting & Engagement Agent.

Drop this file into:
    D:\\agents\\Talent Scouting & Engagement Agent\\src\\agent_loop.py

It wraps your existing four modules (jd_parser, candidate_scout,
engagement, scorer) as Claude tools and runs them inside a tool-calling
loop.  Claude decides the order, can call tools multiple times, and can
flag ambiguous candidates for human review — none of which the fixed
pipeline can do.

Run via reporter.py:
    python src/reporter.py          # original pipeline (unchanged)
    python src/reporter.py --agent  # agentic loop
"""

import json
import os
import sys
from pathlib import Path

import anthropic
from dotenv import load_dotenv

load_dotenv()

# ── Make sibling modules importable when run from any working directory ───────
sys.path.insert(0, str(Path(__file__).parent))

from jd_parser       import parse_jd
from candidate_scout import load_candidates, scout_candidates
from engagement      import conduct_interview
from scorer          import score_all_candidates

_PROJECT_ROOT   = Path(__file__).parent.parent
_DEFAULT_CVS    = _PROJECT_ROOT / "data" / "sample_cvs.json"

client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

# ── In-memory state shared across tool calls in one agent run ─────────────────
# The agent builds these up incrementally as it calls tools.
_state: dict = {
    "parsed_jd":     None,   # filled by parse_job_description
    "candidates":    [],     # filled by get_candidates
    "scout_results": [],     # filled by scout_candidates (called inside get_candidates)
    "interviews":    {},     # name -> interview dict, filled by simulate_conversation
    "human_flags":   [],     # filled by flag_for_human_review
}


# ── TOOL DEFINITIONS (what Claude sees) ──────────────────────────────────────

TOOLS = [
    {
        "name": "parse_job_description",
        "description": (
            "Parse a raw job description and extract structured requirements: "
            "required skills, experience years, seniority, work environment, "
            "and recruiter philosophy (values, signals, non-negotiables). "
            "Call this FIRST before any other tool."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "job_description": {
                    "type": "string",
                    "description": "The raw job description text."
                }
            },
            "required": ["job_description"]
        }
    },
    {
        "name": "get_candidates",
        "description": (
            "Load all candidates from the talent pool and run initial matching "
            "against the parsed JD. Returns a ranked list of candidates with "
            "their initial match scores, strengths, gaps, and philosophy fit. "
            "Call this AFTER parse_job_description."
        ),
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": []
        }
    },
    {
        "name": "simulate_conversation",
        "description": (
            "Run a full 4-round simulated interview with a specific candidate. "
            "Extracts real technical depth, problem-solving ability, philosophy "
            "alignment, and genuine interest signals from their profile. "
            "Call this for EVERY candidate before scoring any of them. "
            "If a candidate's signals seem contradictory after this, use "
            "flag_for_human_review instead of forcing a score."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "candidate_name": {
                    "type": "string",
                    "description": "Exact name of the candidate to interview."
                }
            },
            "required": ["candidate_name"]
        }
    },
    {
        "name": "score_all_candidates",
        "description": (
            "Calculate final Match Score, Interest Score, and Likert rating "
            "(SUPER_FIT / FIT / UNFIT) for ALL candidates who have been "
            "interviewed. Returns a ranked shortlist with recruiter justifications. "
            "Only call this AFTER simulate_conversation has been called for "
            "every candidate."
        ),
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": []
        }
    },
    {
        "name": "flag_for_human_review",
        "description": (
            "Flag a candidate for human review when their signals are ambiguous "
            "or contradictory — e.g. strong CV but shallow conversation answers, "
            "or high interest but missing critical skills. Use this instead of "
            "forcing an uncertain score. The recruiter will review these manually."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "candidate_name": {
                    "type": "string",
                    "description": "Name of the candidate to flag."
                },
                "reason": {
                    "type": "string",
                    "description": (
                        "Clear explanation of what is contradictory or ambiguous "
                        "and why a human should review this candidate."
                    )
                }
            },
            "required": ["candidate_name", "reason"]
        }
    }
]


# ── TOOL IMPLEMENTATIONS (your real modules, not stubs) ───────────────────────

def _tool_parse_job_description(job_description: str) -> dict:
    """Calls jd_parser.parse_jd() and caches result in _state."""
    print("  -> Calling jd_parser.parse_jd()...")
    result = parse_jd(job_description)
    _state["parsed_jd"] = result
    return result


def _tool_get_candidates() -> list:
    """
    Loads candidates from sample_cvs.json and runs candidate_scout.scout_candidates().
    Caches both in _state so simulate_conversation can look candidates up by name.
    """
    if _state["parsed_jd"] is None:
        return {"error": "parse_job_description must be called before get_candidates."}

    print("  -> Calling candidate_scout.load_candidates()...")
    candidates = load_candidates(str(_DEFAULT_CVS))
    _state["candidates"] = candidates

    print("  -> Calling candidate_scout.scout_candidates()...")
    scout_results = scout_candidates(_state["parsed_jd"], candidates)
    _state["scout_results"] = scout_results

    # Return a clean summary — full data lives in _state
    return [
        {
            "candidate_name": r["candidate_name"],
            "initial_match":  r["match_score"],
            "philosophy_fit": r["philosophy_fit"],
            "strengths":      r["strengths"],
            "gaps":           r["gaps"],
        }
        for r in scout_results
    ]


def _tool_simulate_conversation(candidate_name: str) -> dict:
    """
    Calls engagement.conduct_interview() for one candidate.
    Looks the candidate up from the already-loaded pool and caches the result.
    """
    if not _state["candidates"]:
        return {"error": "get_candidates must be called before simulate_conversation."}

    by_name   = {c.get("name"): c for c in _state["candidates"]}
    candidate = by_name.get(candidate_name)

    if candidate is None:
        return {
            "error":           f"Candidate '{candidate_name}' not found.",
            "available_names": list(by_name.keys()),
        }

    print(f"  -> Calling engagement.conduct_interview() for {candidate_name}...")
    interview = conduct_interview(_state["parsed_jd"], candidate)
    _state["interviews"][candidate_name] = interview

    # Return a concise signal summary — Claude uses this to decide the next step
    overall = interview["overall_signals"]
    return {
        "candidate_name":       candidate_name,
        "technical_depth":      overall.get("technical_depth"),
        "problem_solving":      overall.get("problem_solving"),
        "philosophy_alignment": overall.get("philosophy_alignment"),
        "interest_level":       overall.get("interest_level"),
        "communication":        overall.get("communication"),
        "red_flags":            overall.get("red_flags", []),
    }


def _tool_score_all_candidates() -> dict:
    """
    Calls scorer.score_all_candidates() using all interviews collected so far.
    Candidates flagged for human review are excluded from automated scoring.
    """
    if not _state["scout_results"]:
        return {"error": "get_candidates must be called before score_all_candidates."}
    if not _state["interviews"]:
        return {"error": "simulate_conversation must be called for at least one candidate."}

    flagged_names     = {f["candidate_name"] for f in _state["human_flags"]}
    interviews_to_use = [
        iv for name, iv in _state["interviews"].items()
        if name not in flagged_names
    ]
    scored_names      = {iv["candidate_name"] for iv in interviews_to_use}
    scout_to_use      = [
        r for r in _state["scout_results"]
        if r["candidate_name"] in scored_names
    ]

    if not scout_to_use:
        return {"error": "No candidates available to score (all may be flagged)."}

    print("  -> Calling scorer.score_all_candidates()...")
    scored = score_all_candidates({
        "parsed_jd":     _state["parsed_jd"],
        "scout_results": scout_to_use,
        "interviews":    interviews_to_use,
    })

    return {
        "ranked_candidates":  scored,
        "flagged_for_review": _state["human_flags"],
    }


def _tool_flag_for_human_review(candidate_name: str, reason: str) -> dict:
    """Records a human review flag in _state and notifies the console."""
    flag = {"candidate_name": candidate_name, "reason": reason}
    _state["human_flags"].append(flag)
    print(f"\n  WARNING: HUMAN REVIEW FLAGGED: {candidate_name}")
    print(f"     Reason: {reason}")
    return {"flagged": True, "candidate_name": candidate_name, "reason": reason}


# ── TOOL DISPATCHER ───────────────────────────────────────────────────────────

def _execute_tool(tool_name: str, tool_input: dict) -> str:
    """Route a tool call from Claude to the correct implementation."""
    try:
        if tool_name == "parse_job_description":
            result = _tool_parse_job_description(tool_input["job_description"])

        elif tool_name == "get_candidates":
            result = _tool_get_candidates()

        elif tool_name == "simulate_conversation":
            result = _tool_simulate_conversation(tool_input["candidate_name"])

        elif tool_name == "score_all_candidates":
            result = _tool_score_all_candidates()

        elif tool_name == "flag_for_human_review":
            result = _tool_flag_for_human_review(
                tool_input["candidate_name"],
                tool_input["reason"],
            )

        else:
            result = {"error": f"Unknown tool: {tool_name}"}

    except Exception as exc:
        result = {"error": f"Tool '{tool_name}' raised an exception: {exc}"}

    return json.dumps(result, default=str)


# ── AGENT SYSTEM PROMPT ───────────────────────────────────────────────────────

_AGENT_SYSTEM_PROMPT = """\
You are a Talent Scouting Agent. Your goal is to evaluate candidates for a job and
produce a ranked shortlist with transparent scores and justifications.

Your exact sequence:
1. Call parse_job_description to understand the role.
2. Call get_candidates to load and initially rank all candidates.
3. Call simulate_conversation for EVERY candidate returned — one call per candidate,
   using the exact name string from the get_candidates output.
4. After ALL conversations are complete, review the signals:
   - If any candidate's signals are ambiguous or contradictory (e.g. strong CV but
     shallow answers, or high interest but missing core skills), call
     flag_for_human_review for that candidate with a clear explanation.
5. Call score_all_candidates once to generate final Match Scores, Interest Scores,
   and Likert ratings for all non-flagged candidates.
6. Return a concise plain-text summary of the ranked shortlist, any human-review
   flags, and the recommended next steps for the recruiter.

Rules:
- Never skip simulate_conversation for any candidate.
- Never score a candidate you have not interviewed.
- Never call score_all_candidates before all interviews are done.
- If a tool returns an error key, read the message and fix your approach before retrying.
- Keep your final text output concise — the recruiter needs to act on it immediately.
"""


# ── THE AGENT LOOP ────────────────────────────────────────────────────────────

def run_agent(job_description: str, max_iterations: int = 30) -> dict:
    """
    Run the agentic tool-calling loop for a given job description.

    Returns a dict with:
        "ranked_candidates"  - list compatible with reporter.save_outputs()
        "flagged_for_review" - list of human-review flag dicts
        "agent_summary"      - the agent's final plain-text output
        "role"               - parsed role title (for reporter.py headers)

    Args:
        job_description: Raw JD text (same string you pass to parse_jd).
        max_iterations:  Safety cap on the number of Claude API round-trips.
    """
    # Reset shared state so each run is independent
    _state.update({
        "parsed_jd":     None,
        "candidates":    [],
        "scout_results": [],
        "interviews":    {},
        "human_flags":   [],
    })

    messages = [
        {
            "role": "user",
            "content": (
                "Process this job description and produce a final ranked shortlist "
                "of candidates.\n\n"
                f"Job Description:\n{job_description}"
            ),
        }
    ]

    print("Agent started...\n")
    iterations    = 0
    agent_summary = ""

    while iterations < max_iterations:
        iterations += 1
        print(f"-- Iteration {iterations} ", end="", flush=True)

        response = client.messages.create(
            model="claude-opus-4-6",
            max_tokens=4096,
            system=_AGENT_SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )

        tool_calls  = [b for b in response.content if b.type == "tool_use"]
        text_blocks = [b for b in response.content if b.type == "text"]

        for block in text_blocks:
            txt = block.text.strip()
            if txt:
                print(f"\nAgent: {txt[:200]}{'...' if len(txt) > 200 else ''}")

        # ── Agent is done ─────────────────────────────────────────────────────
        if response.stop_reason == "end_turn" or not tool_calls:
            print("\n\nAgent finished.\n")
            agent_summary = " ".join(b.text for b in text_blocks if b.type == "text")
            break

        print(f"({len(tool_calls)} tool call(s))")

        # ── Execute tool calls and collect results ────────────────────────────
        tool_results = []
        for call in tool_calls:
            print(f"TOOL: {call.name}({json.dumps(call.input)[:120]})")
            result_str = _execute_tool(call.name, call.input)
            preview    = result_str[:160]
            print(f"   -> {preview}{'...' if len(result_str) > 160 else ''}")

            tool_results.append({
                "type":        "tool_result",
                "tool_use_id": call.id,
                "content":     result_str,
            })

        # Feed results back to Claude for the next iteration
        messages.append({"role": "assistant", "content": response.content})
        messages.append({"role": "user",      "content": tool_results})

    else:
        print(f"\nWARNING: Agent hit max_iterations ({max_iterations}) without finishing.")
        agent_summary = "Agent did not complete within the iteration limit."

    # ── Build the structured return for reporter.py ───────────────────────────
    # Pull whatever the scorer produced; gracefully handle incomplete runs.
    final_scored = []
    if _state["scout_results"] and _state["interviews"]:
        try:
            raw    = _tool_score_all_candidates()
            scored = raw.get("ranked_candidates", []) if isinstance(raw, dict) else []
            final_scored = scored
        except Exception:
            pass  # reporter.py handles an empty list gracefully

    role = (
        _state["parsed_jd"].get("title", "Senior Engineer Role")
        if _state["parsed_jd"]
        else "Senior Engineer Role"
    )

    return {
        "ranked_candidates":  final_scored,
        "flagged_for_review": _state["human_flags"],
        "agent_summary":      agent_summary,
        "role":               role,
    }
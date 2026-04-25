import json
import os
import sys
from pathlib import Path

import anthropic
from dotenv import load_dotenv

load_dotenv()

MODEL = "claude-opus-4-6"
SYSTEM_PROMPT_PATH = Path(__file__).parent.parent / "SYSTEM_PROMPT.md"

_USER_MESSAGE_TEMPLATE = """\
You are Step 1 of the pipeline: Job Understanding & Recruiter Philosophy Extraction.

Given the job description below, extract structured data and return it as JSON.

Return ONLY valid JSON. No markdown. No explanation. No extra text.

Expected schema:
{{
  "title": "string",
  "required_skills": ["string"],
  "experience_years": integer,
  "seniority_level": "junior|mid|senior|lead",
  "work_environment": "startup|scale-up|enterprise|hybrid",
  "communication_style": "string",
  "recruiter_philosophy": {{
    "values": ["string"],
    "signals": ["string"],
    "non_negotiables": ["string"]
  }}
}}

Job Description:
{job_description}
"""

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

Nice to have:
- GraphQL, Kafka, or AWS familiarity
- Open-source contributions

About us:
We move fast, ship weekly, and expect engineers who take ownership. We value
problem solvers who can wear many hats and learn on the fly. No politics —
just impact. If you've founded something or thrived in a pre-PMF environment,
you'll feel right at home.
"""


def load_system_prompt() -> str:
    if not SYSTEM_PROMPT_PATH.exists():
        raise FileNotFoundError(
            f"SYSTEM_PROMPT.md not found at {SYSTEM_PROMPT_PATH}. "
            "Ensure you are running from the project root."
        )
    return SYSTEM_PROMPT_PATH.read_text(encoding="utf-8")


def _strip_markdown_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        # drop opening fence (```json or ```)
        lines = lines[1:]
        # drop closing fence
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines)
    return text.strip()


def parse_jd(job_description: str) -> dict:
    if not isinstance(job_description, str) or not job_description.strip():
        raise ValueError("job_description must be a non-empty string.")

    system_prompt = load_system_prompt()
    user_message = _USER_MESSAGE_TEMPLATE.format(job_description=job_description.strip())

    client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=1024,
            system=system_prompt,
            messages=[{"role": "user", "content": user_message}],
        )
    except anthropic.APIError as exc:
        raise RuntimeError(f"Claude API error: {exc}") from exc

    raw_text = response.content[0].text
    clean_text = _strip_markdown_fences(raw_text)

    try:
        result = json.loads(clean_text)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Claude returned non-JSON output. Raw response:\n{raw_text}"
        ) from exc

    return result


def main() -> None:
    print("Parsing sample job description...\n")
    try:
        result = parse_jd(_SAMPLE_JD)
        print(json.dumps(result, indent=2))
    except (ValueError, RuntimeError, FileNotFoundError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

# Talent Scouting & Engagement Agent: Architecture Document

## Executive Summary

The **Talent Scouting & Engagement Agent** is an AI-powered recruitment decision-support system that automates candidate evaluation through intelligent pattern matching, conversational assessment, and transparent scoring. Given a job description, the agent scouts candidates, engages them in realistic interviews, and outputs a ranked shortlist with clear justifications for recruiter decision-making.

**Core Value**: Replaces time-consuming manual CV screening with a multi-signal evaluation system that considers skills, experience, philosophy alignment, and genuine interest.

---

## 5-Step Pipeline Architecture

```
INPUT: Job Description + Candidate CVs
         ↓
    ┌─────────────────────────────────────────────────┐
    │ STEP 1: JD PARSER & RECRUITER PHILOSOPHY        │
    │ Extract structured requirements                 │
    │ • Required skills, experience level             │
    │ • Recruiter values & philosophy signals         │
    │ • Non-negotiables & red flags                   │
    └─────────────────────────────────────────────────┘
         ↓
    ┌─────────────────────────────────────────────────┐
    │ STEP 2: CANDIDATE SCOUT & INITIAL MATCHING      │
    │ Calculate Match Score (0-100)                   │
    │ • Skill alignment: 50% weight                   │
    │ • Experience: 30% weight                        │
    │ • Philosophy fit: 20% weight                    │
    │ Result: Top 5 candidates ranked                 │
    └─────────────────────────────────────────────────┘
         ↓
    ┌─────────────────────────────────────────────────┐
    │ STEP 3: CONVERSATIONAL ENGAGEMENT               │
    │ Simulate 4-round professional interviews        │
    │ • Round 1: Warm-up (background context)         │
    │ • Round 2: Technical depth (project examples)   │
    │ • Round 3: Philosophy fit (value alignment)     │
    │ • Round 4: Interest gauge (questions asked)     │
    │ Extract signals: depth, problem-solving, fit    │
    └─────────────────────────────────────────────────┘
         ↓
    ┌─────────────────────────────────────────────────┐
    │ STEP 4: SCORING & LIKERT RATING                 │
    │ Calculate two independent scores:               │
    │ • Match Score = (0.5 × initial) + (0.5 × depth)│
    │ • Interest Score = (0.4 × philosophy) +         │
    │                    (0.35 × engagement) +        │
    │                    (0.25 × understanding)       │
    │ Determine rating: SUPER_FIT / FIT / UNFIT       │
    └─────────────────────────────────────────────────┘
         ↓
    ┌─────────────────────────────────────────────────┐
    │ STEP 5: RANKED OUTPUT & JUSTIFICATION           │
    │ Generate multiple formats:                      │
    │ • Readable report (human-friendly)              │
    │ • JSON export (structured data)                 │
    │ • Summary sheet (one-page overview)             │
    │ • Action items (priority-ordered)               │
    └─────────────────────────────────────────────────┘
         ↓
OUTPUT: Ranked candidates with transparent scores & justifications
```

---

## Scoring Algorithms

### Match Score (Technical Fit) — 0–100

**Formula:**
```
Match Score = (0.5 × Initial Match from Step 2) + (0.5 × Conversation Technical Depth)
```

**Interpretation:**
- 80–100: Has all/most required skills + demonstrated depth in conversation
- 70–79: Has core skills, minor gaps, adequate depth
- 50–69: Significant skill gaps or weak depth indicators
- Below 50: Missing key requirements

### Interest Score (Genuine Interest + Philosophy Alignment) — 0–100

**Formula:**
```
Interest Score = (0.4 × Philosophy Alignment) + (0.35 × Engagement Level) + (0.25 × Role Understanding)

Where:
  • Philosophy Alignment: Do their values match recruiter's? (0–100)
  • Engagement Level: Questions asked, excitement shown (0–100)
  • Role Understanding: Clarity on what role entails (0–100)
```

**Interpretation:**
- 75–100: High interest, strong philosophy fit, clear understanding
- 60–74: Moderate-to-good interest with some concerns
- 50–59: Polite interest but lacking genuine enthusiasm
- Below 50: Low interest or misalignment

### Likert Scale Rating Decision Logic

| Match Score | Interest Score | Rating | Interpretation |
|-------------|----------------|--------|-----------------|
| ≥80 | ≥75 | **SUPER_FIT** | Interview immediately. Has skills AND wants role. |
| 70–79 | 60–74 | **FIT** | Strong candidate. Consider after SUPER_FIT tier. |
| 75–79 | 50–59 | **FIT** | Great skills, moderate interest. Monitor concern. |
| <70 | Any | **UNFIT** | Significant skill gap. Not ready for this role. |
| Any | <50 | **UNFIT** | Low interest or major misalignment. |

---

## Key Innovations

### 1. **Recruiter Philosophy Matching**
Unlike simple keyword matching, the agent extracts recruiter values (e.g., "startup mindset", "rapid learning", "problem solver") and evaluates candidates against these signals throughout the interview.

### 2. **Conversational Assessment**
Instead of static CV review, the agent simulates realistic interview conversations to assess:
- Real skill depth (specific examples vs. generic claims)
- Problem-solving methodology
- Communication clarity
- Genuine interest level

### 3. **Dual-Dimension Scoring**
Separates technical fit (Match Score) from cultural/interest fit (Interest Score). A candidate can be technically strong but uninterested, or interested but under-skilled. Both dimensions matter.

### 4. **Transparent Justification**
Every score includes 3-paragraph justification explaining:
1. Why this Match Score (skills present/missing, experience fit)
2. Why this Interest Score (engagement signals, philosophy alignment)
3. Why this Likert Rating (trade-offs, recruiter watch-list items)

### 5. **Profile-Based Determinism**
Conversation responses are deterministic based on candidate profile (senior_startup, senior_corporate, mid, junior), ensuring:
- No randomness → reproducible results
- Fast execution → no API costs per conversation
- Realistic responses → reflects likely behavior

---

## Implementation Stack

**Backend:** Python + Claude API (Opus 4.6)
- **Step 1**: Claude API parses JD using large language model
- **Steps 2–4**: Pure Python algorithms (no API calls) for deterministic scoring
- **Step 5**: Python orchestration + multi-format output generation

**Data Storage:** Local JSON
- `data/sample_cvs.json`: 5 sample candidates
- Output files: JSON, readable text, summary sheet

**Dependencies:**
- `anthropic>=0.40.0` (Claude API integration)
- `python-dotenv>=1.0.0` (Environment configuration)

---

## How It Works: End-to-End Example

**Input JD:**
```
Senior Python Engineer | 5+ years | Startup experience preferred
Key Skills: Python, System Design, API Dev, Docker, SQL
Recruiter Philosophy: "We value problem solvers who move fast"
```

**Processing:**
1. **Parse**: Extract required skills, philosophy signals
2. **Scout**: Compare 5 CVs against requirements → rank by Match Score
3. **Engage**: Simulate conversations with top candidates
4. **Score**: Calculate Match + Interest → determine Likert rating
5. **Output**: Ranked list with justifications

**Sample Output:**
```
SUPER_FIT: Alice Chen
  Match: 87 | Interest: 82
  Why: 7 years Python (exceeds 5), founded 2 startups (philosophy fit),
       answered technical questions with specific examples, asked
       thoughtful questions about team structure.

FIT: Bob Kumar
  Match: 75 | Interest: 72
  Why: 6 years Python (meets requirement), worked at 2 startups,
       decent depth but less enthusiasm shown, moderate questions.
       Watch: Only moderate interest level.

UNFIT: Charlie Patel
  Match: 65 | Interest: 45
  Why: 4 years experience (1 year short), corporate background only
       (no startup signals), low engagement, missing 3 required skills.
       Not ready for this role.
```

---

## File Structure

```
D:\agents\Talent Scouting & Engagement Agent\
├── src/
│   ├── jd_parser.py          (Step 1: JD parsing)
│   ├── candidate_scout.py    (Step 2: Initial matching)
│   ├── engagement.py         (Step 3: Conversations)
│   ├── scorer.py             (Step 4: Scoring)
│   └── reporter.py           (Step 5: Output generation)
├── data/
│   └── sample_cvs.json       (5 sample candidates)
├── output/
│   ├── ranked_candidates.txt (Human-readable report)
│   ├── candidates.json       (Structured JSON export)
│   └── summary_sheet.txt     (One-page overview)
├── SYSTEM_PROMPT.md          (Agent instruction set)
├── ARCHITECTURE.md           (This document)
├── requirements.txt          (Python dependencies)
├── .env                      (API key — do NOT commit)
└── .gitignore               (Secure sensitive files)
```

---

## Success Metrics (Why This Works)

✅ **Explainability** — Every score has clear justification (no black-box decisions)  
✅ **Product Thinking** — Solves real recruiter pain (time-consuming CV screening)  
✅ **Systems Design** — Multi-step workflow with clear state transitions  
✅ **Innovation** — Likert ratings + philosophy matching + conversation-based assessment  
✅ **Completeness** — Full end-to-end pipeline in 5 modular steps  
✅ **Actionability** — Recruiter knows immediately who to interview and why  

---

## How to Run

```bash
# Install dependencies
python -m pip install -r requirements.txt

# Run full pipeline (JD → candidates → interviews → scores → output)
python src/reporter.py

# Check outputs
cat output/ranked_candidates.txt
cat output/summary_sheet.txt
```

---

## Technical Highlights

- **No hallucination**: Only evaluates skills explicitly mentioned in CVs
- **Deterministic conversations**: Responses based on profile, not random
- **Efficient scoring**: Pure Python algorithms, minimal API calls
- **Multi-format output**: Serves different stakeholder needs (text, JSON, summary)
- **Transparent trade-offs**: Clear explanation of candidate strengths and gaps

---

**Document Generated:** April 25, 2026  
**Agent Version:** 1.0 (Deccan AI Catalyst Hackathon)  
**Architecture Pattern:** Multi-step agentic pipeline with modular separation of concerns

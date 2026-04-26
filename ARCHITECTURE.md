# Architecture: Talent Scouting & Engagement Agent

> **AI-Powered Recruitment Decision Support System**  
> This document explains the system architecture, scoring logic, and how the agentic loop works.

---

## 🏗️ System Overview

The Talent Scouting & Engagement Agent evaluates candidates through a **5-step pipeline** that can run in two modes:

### Mode 1: Fixed Pipeline (Fast, Reproducible)
```
jd_parser → candidate_scout → engagement → scorer → reporter
```
Linear execution. Every candidate goes through the same steps in the same order.

### Mode 2: Agentic Loop (Flexible, Reasoning-Based)
```
Claude decides what to do next → calls the right tool → reviews results → decides the next step
```
Claude runs in a tool-calling loop. It can:
- Skip ahead if it has enough information
- Flag ambiguous candidates for human review instead of forcing a score
- Ask follow-up questions (simulated) if needed
- Make nuanced decisions about which candidates are ready to score

**Both modes produce identical output formats**, so reports look the same regardless of which path generated them.

---

## 🔄 The 5-Step Pipeline (Both Modes)

### **Step 1: Job Description Parser**
*Input:* Raw job description text  
*Output:* Structured requirements dict

The parser extracts:
- **Required skills** — explicit list (e.g. "Python", "System Design")
- **Experience years** — minimum years needed (e.g. 5)
- **Seniority level** — junior / mid / senior / lead
- **Work environment** — startup / scale-up / enterprise / hybrid
- **Recruiter philosophy** — values, signals, non-negotiables (e.g. "problem solver", "startup mindset", "rapid iteration")

**Tech:** Uses Claude API to understand natural language JD and extract structured JSON.

---

### **Step 2: Candidate Scout & Initial Matching**
*Input:* Parsed JD + candidate CVs  
*Output:* Ranked candidates with initial Match Scores

For each candidate, calculates:
```
Initial Match Score = (0.5 × Skill Match %)
                    + (0.3 × Experience Match %)
                    + (0.2 × Philosophy Alignment %)

Where:
  Skill Match % = (skills they have / required skills) × 100
  Experience Match % = min(their years / required years, 1.0) × 100
  Philosophy Alignment % = (philosophy signals detected / expected) × 100
```

**Example:**
```
Alice has: Python ✓, Docker ✓, API Design ✓, System Design ✓ (4/5 required)
Alice has: 7 years (exceeds 5 required)
Alice signals: Founded 2 startups (matches "startup mindset")

Skill Match = 4/5 = 80%
Experience Match = min(7/5, 1.0) = 100%
Philosophy = 100% (strong startup signal)

Initial Match = (0.5 × 80) + (0.3 × 100) + (0.2 × 100) = 90
```

Candidates are ranked highest-first by this initial score.

**Tech:** Pure Python. No API calls. Fast and deterministic.

---

### **Step 3: Conversational Engagement & Skill Assessment**
*Input:* Parsed JD + candidate profile  
*Output:* Simulated interview transcript + extracted signals

The system runs a 4-round simulated interview:

#### Round 1: Warm-up
> "Tell me about your most recent project using [primary skill]. What was the biggest challenge?"

#### Round 2: Technical Depth
> "Walk me through your approach to [specific technical challenge]. What tools did you use and why?"

#### Round 3: Philosophy Fit
> "We value [recruiter philosophy]. Can you share a time you demonstrated this?"

#### Round 4: Interest & Concerns
> "What excites you about this opportunity? Any concerns or questions?"

The interview is **deterministic** — responses are generated from the candidate's profile using templates, not random or API-driven. This means:
- **Same candidate, same answers** (reproducible)
- **No API calls** during interview (cost-efficient)
- **Profile-based realism** — senior startup founders give different answers than junior corporate employees

**Signals extracted from the conversation:**
- **Technical Depth** — Deep / Moderate / Surface
- **Problem-Solving** — Strong / Good / Weak
- **Philosophy Alignment** — High / Moderate / Low
- **Interest Level** — High / Moderate / Low
- **Communication** — Clear / Okay / Unclear
- **Red Flags** — Process-first mindset, no production experience, etc.

**Tech:** Profile-based deterministic response generation. Pure Python.

---

### **Step 4: Final Scoring & Likert Rating**
*Input:* Initial Match Score + conversation signals  
*Output:* Final Match Score, Interest Score, Likert Rating (SUPER_FIT / FIT / UNFIT), Justification

#### Match Score (Technical Fit)
```
Final Match Score = (0.5 × Initial Match from Step 2)
                  + (0.5 × Conversation Technical Depth)

Where conversation depth maps:
  Deep = 90, Moderate = 70, Surface = 40

Example:
  Initial Match: 80 (has most skills)
  Conversation Depth: 85 (answered with specific examples)
  Final Match = (0.5 × 80) + (0.5 × 85) = 82.5 → 83
```

#### Interest Score (Genuine Interest + Philosophy Fit)
```
Interest Score = (0.4 × Philosophy Alignment)
               + (0.35 × Engagement Level)
               + (0.25 × Communication)

Where each dimension is 0–100:
  High / Clear = 90, Moderate / Okay = 70, Low / Unclear = 40

Example:
  Philosophy: 85 (strong startup alignment)
  Engagement: 80 (asked 3 thoughtful questions)
  Communication: 90 (articulate, structured)
  Interest Score = (0.4 × 85) + (0.35 × 80) + (0.25 × 90) = 82.5 → 83
```

#### Likert Rating (Final Recommendation)
```
SUPER_FIT:  Match ≥ 80  AND  Interest ≥ 75
            → "Interview immediately. Has skills AND wants the role."

FIT:        (Match ≥ 70 AND Interest ≥ 60)  OR  (Match ≥ 75 AND Interest ≥ 50)
            → "Solid candidate with tradeoffs. Secondary priority."

UNFIT:      Match < 70  OR  Interest < 50
            → "Below threshold. Not recommended for this role."
```

#### Justification (3 Paragraphs)
Every candidate gets a recruiter-readable explanation:
1. **Why this Match Score?** (Skills present/missing, experience level, technical depth from conversation)
2. **Why this Interest Score?** (Engagement signals, philosophy alignment, communication quality)
3. **Why this Likert Rating?** (Trade-offs, watch-list items, culture fit concerns)

**Tech:** Pure Python. No API calls. Deterministic scoring based on signal values.

---

### **Step 5: Reporting & Output Generation**
*Input:* Scored candidates + action items  
*Output:* Three report formats

**Readable Report** (`report_readable.txt`)
- Full candidate rankings with justifications
- Action items (interview, pipeline, archive)
- Recruiter-friendly formatting

**JSON Export** (`report.json`)
- Structured data for ATS integration
- Includes all scores, ratings, and metadata
- Machine-readable for downstream systems

**Executive Summary** (`summary.txt`)
- One-page overview
- Top recommendations
- Quick action items

**Tech:** Python formatting. No API calls.

---

## 🤖 The Agentic Loop (New!)

The agent wraps all five steps as Claude **tools**. Claude decides:
- What to call first (always parse JD)
- Whether to get all candidates or filter first
- Which candidates to interview (always all, but can flag ambiguous ones)
- Whether to score or escalate ambiguous cases to humans

### Tools Available to Claude

1. **parse_job_description** — Call jd_parser.parse_jd()
2. **get_candidates** — Call load_candidates() + scout_candidates()
3. **simulate_conversation** — Call conduct_interview() for one candidate
4. **score_all_candidates** — Call scorer.score_all_candidates()
5. **flag_for_human_review** — Escalate candidate to recruiter for manual assessment (NEW!)

### Example Agent Run

```
Iteration 1:
Claude: "Let me parse the JD first."
→ Tool: parse_job_description()
→ Result: {"title": "Senior Python Engineer", "required_skills": [...]}

Iteration 2:
Claude: "Now load candidates and scout them."
→ Tool: get_candidates()
→ Result: [{"candidate": "Alice", "initial_match": 80}, ...]

Iteration 3:
Claude: "I need to interview all 5 candidates before scoring."
→ Tool: simulate_conversation("Alice")
→ Tool: simulate_conversation("Bob")
→ Tool: simulate_conversation("Carol")
... (all 5 in one iteration)
→ Results: [{"candidate": "Alice", "technical_depth": "Deep", ...}, ...]

Iteration 4:
Claude: "Alice's CV is strong but her interview answers were shallow.
That's contradictory. Let me flag her for human review instead of scoring her."
→ Tool: flag_for_human_review("Alice", reason="Strong CV but surface-level conversation")
→ Result: Alice marked as needing human review

Iteration 5:
Claude: "Now score the remaining candidates (Bob, Carol, Dave)."
→ Tool: score_all_candidates()
→ Result: [{"candidate": "Bob", "match_score": 75, ...}, ...]

Iteration 6:
Claude: "Done. Here's my final summary."
→ Stop. Return ranked shortlist + human-review flags.
```

### Why This Matters

The agent can:
- **Detect contradictions** — strong CV but weak conversation? Flag it instead of forcing a score.
- **Ask clarifying questions** — if a candidate's response is ambiguous, the agent could ask a follow-up (in the next iteration).
- **Make trade-off decisions** — e.g. "this candidate has the skills but low interest; is that worth escalating?"
- **Adapt to new information** — if a candidate's signals reveal something unexpected, the agent adjusts.

The pipeline has none of these capabilities. It just runs all five steps deterministically.

---

## 📊 Scoring Walkthrough (Real Example)

**Job Description:** Senior Python Engineer, FinTech Startup

### Candidate: Alice Chen

#### Step 1: Parse JD
```json
{
  "title": "Senior Python Engineer",
  "required_skills": ["Python", "System Design", "Docker", "SQL"],
  "experience_years": 5,
  "seniority": "senior",
  "recruiter_philosophy": {
    "values": ["problem solver", "rapid iteration", "startup mindset"],
    "signals": ["founded company", "shipped weekly", "wore many hats"]
  }
}
```

#### Step 2: Scout & Initial Match
```
Alice's CV:
  - Skills: Python ✓, System Design ✓, Docker ✓, SQL ✓ (4/4 required)
  - Experience: 7 years (exceeds 5)
  - Background: Founded 2 startups, shipped features weekly

Calculation:
  Skill Match = 4/4 = 100%
  Experience Match = min(7/5, 1.0) = 100%
  Philosophy = 100% (clear startup founder signal)
  
  Initial Match = (0.5 × 100) + (0.3 × 100) + (0.2 × 100) = 100
```

#### Step 3: Interview Signals
```
Round 1 (Warmup):
Q: "Tell me about your most recent Python project."
A: [Profile-based response from "senior_startup" template]
   "At my last company I built the backend API service handling 
    real-time events. I owned schema to production deployment..."
Signal: Technical Depth = Deep ✓

Round 2 (Technical):
Q: "Walk me through how you handle scaling challenges."
A: [Detailed methodology with trade-offs]
Signal: Problem-Solving = Strong ✓

Round 3 (Philosophy):
Q: "We value rapid iteration. Share an example."
A: [Story about shipping weekly in a startup]
Signal: Philosophy Alignment = High ✓

Round 4 (Interest):
Q: "What excites you about this role?"
A: [Specific questions about team structure, deployment cadence]
Signal: Interest Level = High ✓
Communication = Clear ✓
Red Flags = None
```

#### Step 4: Final Score & Rating
```
Technical Depth from conversation = "Deep" → 90 points
Final Match = (0.5 × 100) + (0.5 × 90) = 95

Philosophy Alignment = "High" → 90 points
Engagement = "High" (asked 3+ questions) → 90 points
Communication = "Clear" → 90 points
Interest Score = (0.4 × 90) + (0.35 × 90) + (0.25 × 90) = 90

Rating Decision:
  Match 95 ≥ 80? ✓
  Interest 90 ≥ 75? ✓
  → SUPER_FIT

Justification:
  "Alice has all 4 required skills plus 2 years extra experience.
   Conversation confirmed deep technical knowledge with specific
   examples and clear trade-off reasoning. Strong problem-solving
   demonstrated across all rounds. No skill gaps. Philosophy alignment
   is perfect — she has founded 2 startups and demonstrated the
   'rapid iteration' value the team is looking for. High genuine
   interest shown through specific, thoughtful questions about the
   role, team structure, and deployment practices. Clear communication
   throughout. SUPER_FIT: Has the skills AND wants the role.
   Interview immediately."
```

#### Step 5: Report Output
```
RANK 1: Alice Chen
Match Score: 95
Interest Score: 90
Likert Rating: SUPER_FIT
Recommendation: INTERVIEW IMMEDIATELY

[Full justification as above]
```

---

## 🎯 Key Design Decisions

### 1. **Dual Scoring (Match + Interest)**
- **Match Score** measures technical fit (skills, experience, depth)
- **Interest Score** measures cultural fit and genuine interest
- Both must be high for SUPER_FIT — you need skills AND interest

### 2. **Explicit Recruiter Philosophy Matching**
Instead of just keyword matching, we extract what the recruiter **values** and look for **signals** of those values in candidates:
- Value: "Problem solver" → Signal: "Discussed trade-offs in conversation"
- Value: "Startup mindset" → Signal: "Founder experience or weekly shipping"

### 3. **Profile-Based Deterministic Interviews**
Conversations are simulated using profile-based templates, not random or API-driven. This means:
- **Reproducible** — same candidate always gives the same answers
- **Cost-efficient** — no API calls during interviews
- **Realistic** — different profiles (senior_startup, junior, corporate) give different quality answers

### 4. **Three Likert Tiers (SUPER_FIT / FIT / UNFIT)**
Clear decision framework for recruiters:
- SUPER_FIT: Interview immediately
- FIT: Add to pipeline, interview after SUPER_FIT candidates
- UNFIT: Don't contact (or consider for different role)

### 5. **Human Review Escalation (Agent Mode Only)**
The agentic loop can flag candidates with contradictory signals instead of forcing a score. Example:
- "Strong CV but surface-level conversation answers" → flag for human judgment
- "High interest but missing core skills" → flag to assess potential

---

## 📈 Performance & Cost

### Speed
- **Pipeline mode:** ~30 seconds end-to-end (5 candidates)
  - Step 1 (JD parse): 2–3 sec (Claude API call)
  - Steps 2–5: ~0.1 sec (pure Python)
- **Agentic mode:** ~60–90 seconds end-to-end
  - Same work, but more round-trips to Claude (6 iterations typical)
  - Trade-off: flexibility + reasoning for a bit more latency

### Cost
- **Per run:** ~$0.02–0.05
  - Step 1 (JD parse): ~$0.01 (Claude API)
  - Agentic loop (6 iterations, 4K tokens avg): ~$0.04
  - Steps 2–5: free (pure Python)

### Scaling
- **Linear with candidates:** Add 100 candidates? Takes ~3× longer (more interviews to simulate).
- **Non-linear with agents:** Add agents? Each runs independently; can parallelize.

---

## 🔌 Integration Points

### Inputs
- **Raw job description** (plain text or structured JSON)
- **Candidate CVs** (JSON file with profiles)
- **Sample JD** built into the code for demo purposes

### Outputs
- **report_readable.txt** — Human-readable ranking with justifications
- **report.json** — Structured data for ATS integration
- **summary.txt** — One-page executive summary

### Future Integrations
- **LinkedIn API** → pull candidate profiles directly
- **Greenhouse / Lever API** → fetch real candidate data
- **Email** → send summaries to recruiters automatically
- **Slack** → post rankings to hiring channel
- **Vector DB** → scale candidate discovery from 5 to thousands

---

## 🛠️ Tech Stack

- **Language:** Python 3.9+
- **LLM:** Claude API (Opus 4.6 for JD parsing)
- **Libraries:** `anthropic`, `python-dotenv`
- **Data:** JSON (sample CVs, candidate profiles)
- **Execution:** Local Python + Claude API calls

---

## 📚 Files

```
src/
├── jd_parser.py           # Step 1: Parse JD via Claude
├── candidate_scout.py     # Step 2: Match candidates (pure Python)
├── engagement.py          # Step 3: Simulate interviews (pure Python)
├── scorer.py              # Step 4: Score & rate (pure Python)
├── reporter.py            # Step 5: Generate reports + CLI entry point
└── agent_loop.py          # NEW: Agentic loop wrapper (Claude tool-calling)

data/
└── sample_cvs.json        # Sample candidate profiles

output/
├── report_readable.txt    # Generated: Full report
├── report.json            # Generated: Structured export
└── summary.txt            # Generated: One-page summary
```

---

## 🚀 Running the System

### Pipeline Mode (Fast, Deterministic)
```bash
python src/reporter.py
```
Runs all 5 steps in fixed order. Same results every time.

### Agentic Mode (Flexible, Reasoning-Based)
```bash
python src/reporter.py --agent
```
Claude decides what to do. Can flag ambiguous candidates. More flexible.

---

## 🎓 What We Learned: Pipeline vs Agent

| Dimension | Pipeline | Agent |
|-----------|----------|-------|
| **Speed** | 30 sec | 60–90 sec |
| **Reasoning** | None (fixed steps) | Full (Claude decides) |
| **Flexibility** | Rigid (all steps) | Flexible (skip/flag) |
| **Human Review** | Manual after | Integrated (can flag) |
| **Cost** | $0.02 | $0.05 |
| **Confidence** | Deterministic | Adaptive |

**When to use Pipeline:** Speed is critical, you trust the fixed process.  
**When to use Agent:** Reasoning and flexibility matter, human review is important.

---

**Built for Deccan AI Catalyst Hackathon (April 2026)**
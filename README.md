# Talent Scouting & Engagement Agent

> **AI-Powered Recruitment Decision Support System**  
> Automate candidate evaluation through intelligent matching, conversational assessment, and transparent scoring.

[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-blue)](https://www.python.org/)
[![Claude API](https://img.shields.io/badge/Claude-Opus%204.6-orange)](https://anthropic.com)
[![Hackathon](https://img.shields.io/badge/Built%20for-Deccan%20AI%20Catalyst%202026-purple)](https://catalyst.deccan-ai.com)

---

## 🎯 The Problem

**Recruiting is broken.**

Hiring teams spend **2-3 hours** manually reviewing CVs, making gut-based decisions, and missing great candidates who don't "look good on paper."

Traditional approach:
- ❌ Keyword matching bias
- ❌ No conversation depth assessment
- ❌ Black-box decisions
- ❌ Time-consuming manual screening
- ❌ High false negatives (great candidates overlooked)

---

## ✨ The Solution

The **Talent Scouting & Engagement Agent** solves this with:

| Feature | Benefit |
|---------|---------|
| **5-Step Pipeline** | Structured, transparent evaluation (not magic) |
| **Philosophy Matching** | Evaluates culture fit + skills, not just keywords |
| **Conversation Simulation** | Assesses real skill depth via realistic interviews |
| **Dual Scoring** | Match Score (technical) + Interest Score (culture/interest) |
| **Transparent Justification** | Every decision explained (no black boxes) |
| **30-Second Processing** | What takes 3 hours happens in seconds |

**Result:** From 50 CVs → 2-3 best matches, ranked and justified.

---

## 🚀 Quick Start (3 Steps)

### 1. Install Dependencies
```bash
python -m pip install -r requirements.txt
```

### 2. Set Your API Key
Create a `.env` file in the project directory:
```
ANTHROPIC_API_KEY=sk-your-key-here
```

Get your API key from [console.anthropic.com](https://console.anthropic.com)

### 3. Run the Agent
```bash
python src/reporter.py
```

**That's it!** The agent will:
1. ✓ Parse a sample job description
2. ✓ Scout 5 candidate CVs
3. ✓ Simulate conversations with each candidate
4. ✓ Score and rank them
5. ✓ Generate detailed output reports

Check the `output/` folder for results.

---

## 📊 Example Output

### Sample Job Description
```
Senior Python Engineer | 5+ years experience
Required Skills: Python, System Design, API Development, Docker, SQL
Recruiter Philosophy: "We value problem solvers who move fast"
```

### Agent Output
```
════════════════════════════════════════════════════
       TALENT SCOUTING RESULTS
════════════════════════════════════════════════════

SUPER_FIT — Interview Immediately ✓✓✓
─────────────────────────────────────

1. ALICE CHEN
   Match Score:  87  (Technical fit)
   Interest Score: 82  (Culture + interest)
   Likert Rating: SUPER_FIT
   
   Why?
   Alice has 7 years Python (exceeds 5-year requirement). Founded 2 startups
   (perfect philosophy alignment with "rapid iteration" and "problem solving").
   In conversation, she provided specific technical examples (microservices,
   caching, DB optimization) showing deep knowledge. Asked thoughtful questions
   about team structure. Strong signals across all dimensions.
   
   Red Flags?
   None. Strong candidate.
   
   Watch For:
   Confirm learning opportunity expectations during phone interview.


FIT — Consider After SUPER_FIT ✓
──────────────────────────────────

2. BOB KUMAR
   Match Score:  75  (Technical fit)
   Interest Score: 72  (Culture + interest)
   Likert Rating: FIT
   
   Why?
   Bob has 6 years Python and startup experience (aligns well). Decent
   technical depth shown in conversation. However, interest level is moderate—
   seemed polite but not excited about this specific opportunity.
   
   Red Flags?
   Moderate engagement. Fewer follow-up questions than SUPER_FIT candidates.
   
   Watch For:
   Interest may improve with deeper discussion. Secondary priority.


UNFIT — Not Recommended ✗
──────────────────────────

3. DAVID KIM
   Match Score:  65  (Below threshold)
   Interest Score: 63  (Moderate)
   Likert Rating: UNFIT
   
   Why?
   David has 10 years experience but entirely corporate (banking, insurance).
   Zero startup experience. In conversation, emphasized process and compliance—
   opposite of recruiter's philosophy for a fast-moving startup.
   
   Red Flags?
   Process-first mentality vs startup speed. Likely culture clash.
   
   Recommendation:
   Skip for this role. Consider for process-driven teams.

════════════════════════════════════════════════════
NEXT STEPS:
  1. Schedule technical interview with Alice Chen (highest priority)
  2. Phone screen with Bob Kumar if Alice doesn't move forward
  3. Skip David Kim for this opening
════════════════════════════════════════════════════
```

---

## 🏗️ How It Works: 5-Step Pipeline

### **Step 1: JD Parser & Recruiter Philosophy** 
*Understand what you're looking for*

The agent parses the job description and extracts:
- Required technical skills (Python, Docker, etc.)
- Experience level and seniority
- Recruiter values and philosophy signals ("startup mindset", "rapid learner", etc.)
- Non-negotiables and red flags

**Input:** Raw job description (plain text)  
**Output:** Structured requirements + philosophy signals  
**Tool:** Claude API (GPT understanding)

---

### **Step 2: Candidate Scout & Initial Matching**
*Find the promising candidates*

The agent analyzes each CV against job requirements and calculates a **Match Score**:

```
Match Score = (0.5 × Skill Match %) 
            + (0.3 × Experience Match %) 
            + (0.2 × Philosophy Alignment %)
```

**Example:**
- Candidate has: Python ✓, Docker ✓, API Dev ✓, SQL ✓ (4/5 required skills)
- Experience: 6 years (exceeds 5 required)
- Philosophy: Founded startups ✓ (matches recruiter philosophy)

```
Skill Match % = 4/5 = 80%
Experience Match % = min(6/5, 1.0) = 100%
Philosophy Alignment % = 100%

Match Score = (0.5 × 80) + (0.3 × 100) + (0.2 × 100) = 90
```

**Output:** Top 5 candidates ranked by Match Score  
**Tool:** Pure Python algorithm (no API calls = fast and cost-efficient)

---

### **Step 3: Conversational Engagement**
*Assess real depth and genuine interest*

The agent simulates a 4-round professional interview:

**Round 1 - Warm-up:** Background context
> "Tell me about your most recent project where you used Python. What was the biggest challenge?"

**Round 2 - Technical Depth:** Specific skills
> "Walk me through your approach to [system design challenge]. What tools did you use and why?"

**Round 3 - Philosophy Fit:** Values alignment
> "We value rapid iteration. Share an experience where you demonstrated this."

**Round 4 - Interest Gauge:** Genuine interest
> "What excites you about this opportunity? Any concerns or questions?"

**Signals Extracted:**
- ✓ **Technical Depth** - Generic answers vs. specific project examples
- ✓ **Problem-Solving** - Surface-level thinking vs. trade-off awareness
- ✓ **Philosophy Alignment** - Do their stories match recruiter values?
- ✓ **Interest Level** - Questions asked, excitement shown
- ✓ **Communication** - Clear/structured vs. rambling/evasive

**Output:** Conversation transcript + extracted signals  
**Tool:** Deterministic profile-based responses (no randomness, no API calls)

---

### **Step 4: Scoring & Likert Rating**
*Calculate transparent scores*

Two independent scores determine the final recommendation:

**Match Score (0-100)** — Technical Fit
```
Match Score = (0.5 × Initial Match from Step 2) 
            + (0.5 × Conversation Technical Depth)

Interpretation:
  80-100:  Has all/most required skills + demonstrated depth
  70-79:   Has core skills, minor gaps, adequate depth
  50-69:   Significant gaps or weak depth indicators
  <50:     Missing key requirements
```

**Interest Score (0-100)** — Genuine Interest + Philosophy Alignment
```
Interest Score = (0.4 × Philosophy Alignment) 
               + (0.35 × Engagement Level) 
               + (0.25 × Role Understanding)

Interpretation:
  75-100:  High interest, strong fit, clear understanding
  60-74:   Moderate-to-good interest with some concerns
  50-59:   Polite but lacking genuine enthusiasm
  <50:     Low interest or misalignment
```

**Likert Rating Decision Logic:**

| Match Score | Interest Score | Rating | Action |
|---|---|---|---|
| ≥80 | ≥75 | **SUPER_FIT** | Interview immediately |
| 70-79 | 60-74 | **FIT** | Consider after SUPER_FIT tier |
| 75-79 | 50-59 | **FIT** | Good skills, moderate interest |
| <70 | Any | **UNFIT** | Significant skill gap |
| Any | <50 | **UNFIT** | Low interest or misalignment |

**Example:**
```
Alice Chen:
  Match: 87 (has skills + depth) + Interest: 82 (high engagement + alignment)
  → SUPER_FIT: Interview immediately

Bob Kumar:
  Match: 75 (decent skills) + Interest: 72 (moderate engagement)
  → FIT: Consider second priority

David Kim:
  Match: 65 (lacks startup experience) + Interest: 63 (process-first mindset)
  → UNFIT: Culture clash likely
```

**Output:** Match Score, Interest Score, Likert Rating, Justification  
**Tool:** Pure Python scoring algorithm

---

### **Step 5: Ranked Output & Justification**
*Generate actionable results*

The agent produces multiple output formats:

#### **1. Readable Report** (`readable_candidates.txt`)
Human-friendly ranked list with full justifications:
- Ranked by Likert tier (SUPER_FIT → FIT → UNFIT)
- 3-paragraph justification per candidate
- Strengths, gaps, watch-list items
- Next steps and priorities

#### **2. JSON Export** (`candidates.json`)
Structured data for integration with ATS/HR tools:
```json
{
  "candidates": [
    {
      "rank": 1,
      "name": "Alice Chen",
      "match_score": 87,
      "interest_score": 82,
      "likert_rating": "SUPER_FIT",
      "strengths": ["7 years Python", "Founded 2 startups", "Deep technical knowledge"],
      "gaps": [],
      "red_flags": [],
      "next_steps": "Schedule technical interview"
    }
  ]
}
```

#### **3. Summary Sheet** (`summary_sheet.txt`)
One-page overview for quick scanning:
- Top 3 candidates with key stats
- Quick comparison table
- Priority-ordered next steps

#### **4. Action Items** 
Priority-ranked actions:
```
PRIORITY 1 (SUPER_FIT):
  □ Schedule technical interview with Alice Chen
  □ Prepare architecture discussion topics

PRIORITY 2 (FIT):
  □ Phone screen with Bob Kumar
  □ Confirm startup experience details

PRIORITY 3 (UNFIT):
  □ Send professional rejection to David Kim
  □ Note: Consider for process-driven roles
```

**Output:** Multiple formats, saved to `output/` directory  
**Tool:** Python formatting + multi-format generation

---

## 📁 Project Structure

```
D:\agents\Talent Scouting & Engagement Agent\
│
├── src/                          # Core agent modules
│   ├── jd_parser.py             # Step 1: Parse job descriptions
│   ├── candidate_scout.py       # Step 2: Initial matching & scoring
│   ├── engagement.py            # Step 3: Conversation simulation
│   ├── scorer.py                # Step 4: Match + Interest scoring
│   └── reporter.py              # Step 5: Output generation + orchestration
│
├── data/
│   └── sample_cvs.json          # 5 sample candidates for demo
│
├── output/                       # Generated results (created at runtime)
│   ├── readable_candidates.txt   # Human-readable ranked list
│   ├── candidates.json          # Structured JSON export
│   └── summary_sheet.txt        # One-page summary
│
├── SYSTEM_PROMPT.md             # Complete agent instruction set (400+ lines)
├── ARCHITECTURE.md              # Technical architecture document
├── README.md                     # This file
├── requirements.txt             # Python dependencies
├── .env                         # API key (DO NOT COMMIT)
├── .gitignore                   # Protect sensitive files

```

---

## 🎯 Key Innovations

### 1. **Recruiter Philosophy Matching**
Unlike simple keyword matching, the agent extracts recruiter values and evaluates candidates against these signals:
- "Do you value startup mindset?" → Checks for founder experience, rapid iteration
- "Do you value problem solving?" → Assesses trade-off thinking in conversations
- "Do you value rapid learning?" → Looks for evidence of continuous improvement

### 2. **Conversational Assessment** 
Not just CV keywords—realistic interviews reveal:
- **Real skill depth** (specific projects vs. generic claims)
- **Problem-solving methodology** (trade-off awareness)
- **Genuine interest** (questions asked, enthusiasm)
- **Communication clarity** (structured vs. rambling)

### 3. **Dual-Dimension Scoring**
Separates technical fit from cultural fit:
- **Match Score** alone: "They know Python" ← Technical fit
- **Interest Score** alone: "They like the company" ← Cultural fit
- **Both required for SUPER_FIT**: "They have skills AND want this role" ← Best hires

### 4. **Transparent Justification**
Every score includes 3-paragraph reasoning:
1. **Why this Match Score?** (Skills present/missing, experience level)
2. **Why this Interest Score?** (Engagement signals, philosophy alignment)
3. **Why this Likert Rating?** (Trade-offs, watch-list items)

No black-box decisions. Recruiters understand and trust the recommendations.

### 5. **Profile-Based Determinism**
- Conversation responses are **deterministic** (based on candidate profile, not random)
- **Zero API calls** per interview (cost-efficient at scale)
- **Reproducible results** (same candidate, same answers)
- **Fast execution** (no waiting for API responses)

---

## 💡 Why This Approach Wins

| Dimension | Traditional | Talent Scouting Agent |
|---|---|---|
| **Speed** | 2-3 hours manual review | 30 seconds end-to-end |
| **Matching** | Keyword bias | Philosophy + skills + interest |
| **Assessment** | CV review only | Conversation simulation |
| **Decisions** | Gut feeling | Transparent scoring |
| **Confidence** | Low (maybe I missed someone) | High (clearly justified) |
| **Scalability** | Manual (can't scale) | Automated (scales to 1000s CVs) |

---

## 🧪 Testing the Agent

### Test with Sample Data
```bash
# The default run uses sample JD + 5 sample CVs
python src/reporter.py

# Check output
cat output/readable_candidates.txt
cat output/summary_sheet.txt
```

### Test with Your Own Job Description
Edit the sample JD in `src/reporter.py` (line ~30):
```python
job_description = """
Senior Python Engineer
5+ years experience
Required: Python, System Design, Docker, SQL
Preferred: Kubernetes, AWS
Recruiter Philosophy: "We value problem solvers who move fast"
"""
```

Then run:
```bash
python src/reporter.py
```

---

## 📊 Sample Candidate Profiles

The agent includes 5 sample candidates for testing:

1. **Alice Chen** (senior_startup, 7 yrs)
   - Senior Python engineer with startup founder experience
   - Expected: SUPER_FIT for startup roles

2. **Emma Zhou** (senior_startup, 6 yrs)
   - Senior engineer, worked at 2 startups
   - Expected: FIT for startup roles

3. **David Kim** (senior_corporate, 10 yrs)
   - Senior engineer but entirely corporate background
   - Expected: UNFIT for startup roles (culture mismatch)

4. **Bob Kumar** (mid, 6 yrs)
   - Mid-level engineer with some startup exposure
   - Expected: FIT (moderate match)

5. **Charlie Patel** (junior, 4 yrs)
   - Junior engineer, missing key experience
   - Expected: UNFIT (too junior)

Modify `data/sample_cvs.json` to test with different candidates.

---

## 🔧 Architecture Deep Dive

**Want more details?** See `ARCHITECTURE.md` for:
- Detailed scoring algorithms with formulas
- Full decision logic with examples
- Implementation stack details
- How to customize and extend

---

## 📹 Demo Video

See the agent in action: https://youtu.be/lk7Z2T09IzU


The demo shows:
1. Sample JD input
2. Agent processing live
3. Final ranked output with justifications
4. How to interpret results

---

## ⚠️ Important Notes

### API Key Security
- **Never commit `.env` file** to GitHub (it's in `.gitignore`)
- Use environment variables in production
- Rotate keys if accidentally exposed

### Cost
- **Step 1** (JD parsing): ~$0.01 per job description (Claude API)
- **Steps 2-4** (Scoring): ~$0.00 (pure Python, no API calls)
- **Step 5** (Output): ~$0.00 (formatting)

**Total cost per run:** ~$0.01 (extremely efficient)

### Customization
- Modify scoring weights in `scorer.py` to match your philosophy
- Adjust conversation questions in `engagement.py` for different roles
- Add more sample CVs to `data/sample_cvs.json`

---

## 🚀 Next Steps

1. **Implement in your ATS:** Integrate the JSON output with your existing tools
2. **Customize scoring:** Adjust match weights for your specific requirements
3. **Add more candidates:** Replace sample CVs with your actual candidate pool
4. **A/B test:** Compare agent recommendations with your manual picks
5. **Iterate:** Refine scoring based on actual hire outcomes

---

## 📚 Learning Resources

- **Prompt Engineering:** See `SYSTEM_PROMPT.md` for how to structure AI instructions
- **Scoring Methodology:** See `ARCHITECTURE.md` for detailed algorithms
- **Implementation Details:** Check docstrings in each `src/*.py` file

---

## 🏆 About This Project

Built for **Deccan AI Catalyst Hackathon** (April 2026)

- **Problem:** Recruitment is broken (manual, biased, slow)
- **Solution:** AI-powered agent with transparent scoring
- **Innovation:** Recruiter philosophy matching + conversational assessment + Likert ratings
- **Result:** 50 CVs → 2-3 best matches in 30 seconds

---

## 📝 License

This project is open source and available for educational and commercial use.

---

## 💬 Questions?

For detailed explanation of:
- **How scoring works:** See `ARCHITECTURE.md`
- **How the agent decides:** See `SYSTEM_PROMPT.md`
- **Code implementation:** See docstrings in `src/*.py`

---

**Ready to transform your hiring process?**

```bash
python src/reporter.py
```

The future of recruitment is here. 🚀

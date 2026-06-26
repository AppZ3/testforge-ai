# UiPath AgentHack -- Strategy

**Prize pool:** $50k | **Deadline:** June 29, 2026 11:45 PM EDT (6 days)
**Track:** Test Cloud (AI-driven testing -- best fit for Claude API expertise)
**Grand Prize:** $8k | Test Cloud Winner: $5k | Bonus: Claude Code integration (+scoring)

## Project: TestForge AI

**One-line pitch:** Natural language -> executable UiPath test suites via Claude API.

**Problem it solves:** Writing UiPath test cases is time-consuming and requires XAML/Studio knowledge.
TestForge AI lets QA engineers describe what to test in plain English, then generates, executes,
and analyzes full test suites automatically.

**Why we win:**
- Claude Code integration (bonus scoring)
- Unique angle: most submissions automate business processes; ours tests processes
- AI-native from end to end: Claude generates, Test Cloud executes, Claude analyzes
- Demo shows genuine business value (QA teams, regression testing)

## Architecture

```
User (natural language test description)
    -> Python backend (FastAPI)
    -> Claude API (claude-sonnet-4-6) generates test cases as structured JSON
    -> UiPath Test Cloud API -- creates + runs tests
    -> Results returned to Claude for analysis
    -> Report generated with pass/fail summary + remediation suggestions
```

## Components

1. **TestForge core** (`src/testforge.py`) -- Claude API integration
   - `generate_test_cases(workflow_description: str) -> List[TestCase]`
   - `analyze_results(test_results: List[TestResult]) -> TestReport`

2. **UiPath Cloud connector** (`src/uipath_connector.py`) -- Test Cloud API wrapper
   - Create test sets, trigger execution, poll results

3. **Claude Code integration** (`src/cc_agent.py`) -- bonus scoring
   - Claude Code as coding agent to iterate on test cases based on results

4. **Demo endpoint** (`src/app.py`) -- FastAPI web interface
   - POST /generate: takes workflow description, returns test suite
   - POST /run: triggers UiPath Test Cloud execution
   - GET /report: returns Claude-analyzed results

## Blockers (need Zac)

1. UiPath Labs cloud access request TODAY at:
   https://www.uipath.com/developers/agenthack
   (3 business day approval -- must request June 23 to get access by June 26)

2. Devpost registration + project creation at:
   https://uipath-agenthack.devpost.com/

3. Anthropic API key (for Claude API calls)

## Timeline

- June 23 (today): Scaffold code, Zac requests cloud access + registers Devpost
- June 24-25: Build core Claude API integration, mock UiPath connector
- June 26: Zac gets cloud access, connect live Test Cloud API
- June 27-28: Demo recording (5 min), GitHub repo cleanup, Devpost submission
- June 29: Submit before 11:45 PM EDT

## Submission requirements

- Devpost project page: description + demo video + team
- GitHub repo (public): README, code, UiPath project files
- 5-minute demo video: show end-to-end: description -> Claude -> Test Cloud -> report
- UiPath Automation Cloud deployment (live)

## Differentiators for judges

1. Claude Code as the coding agent for test improvement (bonus track)
2. End-to-end AI: no human writing test cases
3. Recursive improvement: Claude analyzes failures and regenerates better tests
4. Business case: QA automation cost reduction, regression test coverage

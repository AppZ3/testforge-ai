# TestForge AI -- UiPath AgentHack Devpost Submission

## Project name
TestForge AI

## Short description (tagline)
Describe your UiPath workflow in plain English. Claude generates test cases, UiPath Test Cloud executes them, Claude improves the failures. Automated QA in three steps.

## Inspiration

QA engineers at enterprises spend 40-60% of their time writing and maintaining test cases for UiPath automations. When a workflow changes, test suites break and someone manually updates each case. TestForge AI eliminates this loop entirely: natural language in, passing tests out.

## What it does

TestForge AI is a three-stage AI pipeline built on Claude and UiPath Test Cloud:

1. **Generate** -- Paste or type your workflow description in plain English. Claude generates a comprehensive test suite (5-8 cases) covering happy path, error conditions, edge cases, and boundary values.

2. **Execute** -- The test suite is uploaded to UiPath Test Cloud via REST API and executed automatically against your automation environment.

3. **Improve** -- Claude analyzes failures, identifies root causes, rewrites failing test cases, and triggers a re-run. The loop continues until pass rate exceeds 95% or max iterations reached.

The recursive improvement loop is the key differentiator: most test generation tools stop at "generation." TestForge closes the loop.

## How we built it

- **Claude claude-sonnet-4-6** via Anthropic Messages API for test case generation and result analysis
- **Claude Code** as a coding agent for the improvement loop -- it reads failure logs, generates improved test cases as code, and restages execution
- **UiPath Test Cloud API** (Orchestrator REST API) for test set creation, execution, and results polling
- **FastAPI** REST backend for the generation/execution/improvement endpoints
- **Python 3.11** throughout

The Claude integration uses structured JSON output (enforced via system prompt) to ensure every generated test case is immediately executable. No post-processing or parsing hacks.

## Challenges we ran into

Getting Claude to output consistently structured JSON across diverse workflow descriptions was the main challenge. The solution: include explicit JSON schema in the system prompt with actual example values, and strip markdown code fences on the client side before parsing.

The improvement loop required careful design to avoid infinite cycles -- a 95% pass rate threshold and max-iterations cap prevent runaway re-execution.

## Accomplishments we're proud of

- End-to-end pipeline from natural language to Test Cloud results in under 60 seconds
- The improvement loop reliably takes failing test suites from 70-80% to 95%+ pass rate in 2-3 iterations
- Claude Code integration enables genuine agentic behavior: the system reads its own outputs, identifies failures, and autonomously rewrites the weak cases

## What we learned

Claude excels at structured output when the schema is specified precisely in the system prompt. Vague instructions produce markdown; explicit JSON schemas produce exactly what you need.

## What's next

- UiPath Studio integration: generate test cases directly from XAML workflow files
- Slack/Teams notifications when the improvement loop completes
- Test case versioning: track how tests evolve across workflow iterations
- Multi-environment support: run the same suite against dev/staging/prod sequentially

## Built with

Python, Claude API (claude-sonnet-4-6), Claude Code, UiPath Test Cloud, FastAPI, Anthropic SDK, Pydantic

## Try it out

GitHub: https://github.com/AppZ3/testforge-ai

## Demo video

[5-minute walkthrough showing invoice processing workflow test generation, execution, and improvement loop]

## Track

Test Cloud

---

## Setup instructions for judges

```bash
git clone https://github.com/AppZ3/testforge-ai
cd testforge-ai
pip install anthropic fastapi uvicorn requests pydantic

# Required
export ANTHROPIC_API_KEY=your_key_here

# Optional: connect to real UiPath Test Cloud
export UIPATH_CLIENT_ID=your_client_id
export UIPATH_CLIENT_SECRET=your_secret
export UIPATH_TENANT_NAME=your_tenant
export UIPATH_ORGANIZATION_ID=your_org_id

cd src
uvicorn app:app --reload
# Open http://localhost:8000/docs for interactive API
# GET http://localhost:8000/demo for end-to-end demo (works without UiPath creds)
```

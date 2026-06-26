# TestForge AI

AI-powered UiPath test case generation using Claude API.

## What it does

TestForge AI converts natural language workflow descriptions into executable UiPath Test Cloud test suites:

1. **Describe** your UiPath workflow in plain English
2. **Claude generates** comprehensive test cases (happy path, error handling, edge cases)
3. **UiPath Test Cloud executes** the test suite automatically
4. **Claude analyzes** results and suggests improvements
5. **Recursive improvement** -- failed tests are automatically improved and re-run

## Built with

- **Claude claude-sonnet-4-6** (Anthropic API) -- test case generation + analysis
- **Claude Code** -- agentic coding integration for test improvement
- **UiPath Test Cloud** -- test execution platform
- **FastAPI** -- REST API layer
- **Python 3.11+**

## Quick start

```bash
pip install anthropic fastapi uvicorn requests pydantic

export ANTHROPIC_API_KEY=your_key_here
# Optional: add UiPath credentials for live execution
# export UIPATH_CLIENT_ID=...
# export UIPATH_CLIENT_SECRET=...
# export UIPATH_TENANT_NAME=...
# export UIPATH_ORGANIZATION_ID=...

cd src
uvicorn app:app --reload
```

Open http://localhost:8000 -- API docs at http://localhost:8000/docs

## Demo (no UiPath account needed)

```bash
curl http://localhost:8000/demo
```

Runs a full end-to-end demo with a mock UiPath connector showing the complete pipeline.

## API

| Endpoint | Method | Description |
|---|---|---|
| `/generate` | POST | Generate test cases from workflow description |
| `/run` | POST | Upload + execute test suite on UiPath Test Cloud |
| `/analyze` | POST | Analyze execution results with Claude |
| `/improve` | POST | Iterative improvement loop (analyze -> regenerate -> re-run) |
| `/demo` | GET | Full end-to-end demo with mock data |

## Generate test cases

```bash
curl -X POST http://localhost:8000/generate \
  -H "Content-Type: application/json" \
  -d '{"workflow_description": "Monitor email inbox for invoices, extract PDF data via OCR, validate and post to QuickBooks. Reject if amount over $50k.", "workflow_name": "Invoice Processing"}'
```

## Run against UiPath Test Cloud

```bash
# First generate a suite, then:
curl -X POST http://localhost:8000/run \
  -H "Content-Type: application/json" \
  -d '{"test_suite": <suite_from_generate>}'
```

## How the Claude Code agent works

`cc_agent.py` implements a genuine agentic loop using Claude's tool use API:

```
Failing tests detected
    -> Claude agent calls read_failure_details tool
    -> Claude calls get_workflow_context if needed
    -> Claude decides root cause (flaky assertion, wrong selector, logic error)
    -> Claude calls update_test_case with improved steps
    -> Repeat until all failures addressed
    -> Re-run on UiPath Test Cloud
```

Claude autonomously decides **which** tools to call and **in what order** -- it is not scripted. The agent loop runs until Claude issues `end_turn`, meaning the model determines when it has fixed all failures. This improves pass rates from ~70% to 95%+ across 2-3 iterations.

```bash
# Run the Claude Code agent directly
python src/cc_agent.py
```

## UiPath AgentHack -- Track

**Test Cloud track** -- AI-driven testing platform built on UiPath Test Cloud.

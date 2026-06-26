# TestForge AI -- 5-Minute Demo Script

## Setup (before recording)

1. Start the server: `cd src && uvicorn app:app --reload`
2. Open http://localhost:8000/docs in browser
3. Have the curl commands ready in a terminal
4. Optional: have the live UiPath Test Cloud credentials set if Labs access confirmed

---

## Scene 1: The Problem (30 seconds)

**Narrate:** "QA engineers spend hours writing test cases for every UiPath workflow. When the workflow changes, the tests break. It's manual, repetitive, and slows down releases."

**Show:** A fake spreadsheet with 20 rows of test cases, highlight the tedium.

---

## Scene 2: Generate Test Cases (90 seconds)

**Show terminal, type:**
```bash
curl -X POST http://localhost:8000/generate \
  -H "Content-Type: application/json" \
  -d '{
    "workflow_description": "Invoice Processing Automation: Monitor invoices@company.com for emails with PDF attachments. Download PDF, extract vendor name, invoice number, amount and due date via OCR. Validate against ERP - reject if vendor unknown. Auto-approve if amount under $10,000 and post to QuickBooks. Route to manager for approval if over $10,000. Send confirmation email to vendor.",
    "workflow_name": "Invoice Processing v2.1"
  }'
```

**Narrate:** "I describe the workflow in plain English. Claude generates a full test suite."

**Show output:** Point out the 7 test cases -- happy path, high-value invoice, unknown vendor, malformed PDF, OCR failure, QuickBooks API error, concurrent processing.

**Key line:** "Happy path, error handling, edge cases -- in under 10 seconds."

---

## Scene 3: Execute on UiPath Test Cloud (60 seconds)

**Show terminal, type:**
```bash
curl -X POST http://localhost:8000/run \
  -H "Content-Type: application/json" \
  -d '{"test_suite": <paste_suite_from_generate>}'
```

*OR with live UiPath:* Show the UiPath Test Cloud dashboard with the test set created and running.

**Narrate:** "TestForge uploads the suite to UiPath Test Cloud and triggers execution. I wait for results."

**Show results:** "5 passed, 1 failed -- the concurrent processing race condition."

---

## Scene 4: Claude Analyzes and Improves (90 seconds)

**Show terminal, type:**
```bash
curl -X POST http://localhost:8000/improve \
  -H "Content-Type: application/json" \
  -d '{"test_suite": <suite>, "execution_results": <results>, "max_iterations": 2}'
```

**Narrate:** "This is where TestForge is different from any other tool. Claude reads the failure, identifies the root cause -- a race condition -- and rewrites the test case to properly handle concurrent execution."

**Show:** The improved TC006 with a retry assertion and queue-drain wait step added.

**Show:** Re-run results -- 6/6 passing. 100% pass rate.

**Key line:** "Two iterations. Zero manual intervention."

---

## Scene 5: Claude Code Integration (60 seconds)

**Narrate:** "For judges evaluating the Claude Code bonus track -- TestForge uses Claude Code as a coding agent during the improvement loop."

**Show:** The cc_agent.py integration where Claude Code reads the failure log, generates new Python test code, and stages the re-run.

**Key line:** "Claude Code doesn't just suggest improvements -- it writes and executes them autonomously."

---

## Scene 6: Wrap-up (30 seconds)

**Narrate:** "TestForge AI: natural language in, passing test suite out. Built on Claude claude-sonnet-4-6, UiPath Test Cloud, and Claude Code."

**Show:** http://localhost:8000/docs -- the full API is available for judges to try.

**Close:** GitHub link.

---

## Recording tips

- Use 1080p screen recording
- Show terminal output clearly -- zoom in if needed
- For the improvement loop, the before/after contrast is the money shot: "1 failure -> 0 failures"
- Don't rush -- the Claude API calls take 3-5 seconds each, show the AI "thinking"
- Total target: under 5 minutes

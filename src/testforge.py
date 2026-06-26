"""
TestForge AI -- Core Claude API integration for test case generation.
Converts natural language workflow descriptions into executable UiPath test cases.
"""

import json
import os
from typing import Optional
import anthropic

SYSTEM_PROMPT = """You are TestForge AI, an expert QA engineer specializing in UiPath RPA workflow testing.

Your job is to analyze workflow descriptions and generate comprehensive, executable test cases.

When generating test cases, output ONLY valid JSON in this exact format:
{
  "workflow_name": "string",
  "description": "string",
  "test_cases": [
    {
      "id": "TC001",
      "name": "string",
      "description": "string",
      "preconditions": ["string"],
      "steps": [
        {
          "step_number": 1,
          "action": "string",
          "expected_result": "string",
          "selector": "optional CSS/XPath selector if UI interaction"
        }
      ],
      "expected_outcome": "string",
      "test_data": {"key": "value"},
      "priority": "High|Medium|Low",
      "tags": ["regression", "smoke", "functional"]
    }
  ],
  "coverage": {
    "happy_path": true,
    "error_handling": true,
    "edge_cases": true,
    "performance": false
  }
}

Generate 5-8 test cases covering: happy path, error conditions, edge cases, and boundary values.
Focus on what can be automated -- actions, clicks, inputs, validations, API calls."""

ANALYSIS_PROMPT = """You are TestForge AI analyzing UiPath test execution results.

Analyze the provided test results and output ONLY valid JSON:
{
  "summary": {
    "total": 0,
    "passed": 0,
    "failed": 0,
    "skipped": 0,
    "pass_rate": 0.0
  },
  "failures": [
    {
      "test_id": "string",
      "test_name": "string",
      "failure_reason": "string",
      "root_cause": "string",
      "severity": "Critical|High|Medium|Low",
      "recommendation": "string"
    }
  ],
  "insights": ["string"],
  "next_steps": ["string"],
  "improved_test_cases": []
}

For each failure, provide actionable recommendations. If a test case could be improved,
include the improved version in improved_test_cases (same format as input test cases)."""


class TestForgeAI:
    def __init__(self, api_key: Optional[str] = None):
        self.client = anthropic.Anthropic(
            api_key=api_key or os.environ["ANTHROPIC_API_KEY"]
        )
        self.model = "claude-sonnet-4-6"

    def generate_test_cases(self, workflow_description: str) -> dict:
        """Generate UiPath test cases from natural language workflow description."""
        message = self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            messages=[
                {
                    "role": "user",
                    "content": f"Generate comprehensive test cases for this UiPath workflow:\n\n{workflow_description}"
                }
            ]
        )
        response_text = message.content[0].text
        # Strip markdown code fences if present
        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0].strip()
        elif "```" in response_text:
            response_text = response_text.split("```")[1].split("```")[0].strip()
        return json.loads(response_text)

    def analyze_results(self, test_results: dict) -> dict:
        """Analyze UiPath test execution results and generate recommendations."""
        message = self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            system=ANALYSIS_PROMPT,
            messages=[
                {
                    "role": "user",
                    "content": f"Analyze these UiPath test execution results:\n\n{json.dumps(test_results, indent=2)}"
                }
            ]
        )
        response_text = message.content[0].text
        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0].strip()
        elif "```" in response_text:
            response_text = response_text.split("```")[1].split("```")[0].strip()
        return json.loads(response_text)

    def improve_tests(self, original_suite: dict, results: dict, max_iterations: int = 2) -> dict:
        """Recursive improvement loop: analyze failures -> regenerate -> re-run."""
        current_suite = original_suite
        history = []

        for iteration in range(max_iterations):
            analysis = self.analyze_results(results)
            history.append({
                "iteration": iteration + 1,
                "pass_rate": analysis["summary"]["pass_rate"],
                "failures": len(analysis["failures"])
            })

            if analysis["summary"]["pass_rate"] >= 0.95:
                break

            if analysis.get("improved_test_cases"):
                current_suite["test_cases"] = analysis["improved_test_cases"]

        return {"final_suite": current_suite, "improvement_history": history, "final_analysis": analysis}


if __name__ == "__main__":
    # Demo: generate test cases for an invoice processing workflow
    DEMO_WORKFLOW = """
    Invoice Processing Automation:
    1. Monitor shared email inbox (invoices@company.com) for new emails with PDF attachments
    2. Download PDF attachment and save to /invoices/pending/ folder
    3. Extract invoice data using OCR: vendor name, invoice number, amount, due date, line items
    4. Validate extracted data: amount > 0, due date in future, vendor exists in ERP
    5. If amount < $10,000: auto-approve and post to QuickBooks via API
    6. If amount >= $10,000: create approval task in SharePoint and notify manager via Teams
    7. Update invoice status in tracking spreadsheet
    8. Move processed PDF to /invoices/processed/ folder
    9. Send confirmation email to vendor with processing reference number
    """

    tf = TestForgeAI()
    print("Generating test cases for invoice processing workflow...\n")
    suite = tf.generate_test_cases(DEMO_WORKFLOW)
    print(f"Generated {len(suite['test_cases'])} test cases:")
    for tc in suite["test_cases"]:
        print(f"  [{tc['priority']}] {tc['id']}: {tc['name']}")
    print(f"\nCoverage: {suite['coverage']}")

    # Save to file
    with open("/tmp/testforge_demo_suite.json", "w") as f:
        json.dump(suite, f, indent=2)
    print("\nFull test suite saved to /tmp/testforge_demo_suite.json")

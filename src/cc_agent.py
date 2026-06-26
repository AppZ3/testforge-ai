"""
TestForge AI -- Claude Code integration agent.
Uses Claude's tool use API to autonomously iterate on failing test cases.

This is the "Claude Code integration" bonus track component.
The agent reads failure logs, decides which tests to improve, and generates
corrected test cases without human intervention.
"""

import json
import os
from typing import Optional
import anthropic

TOOLS = [
    {
        "name": "read_failure_details",
        "description": "Read detailed information about a specific test failure including error message, step that failed, and execution context.",
        "input_schema": {
            "type": "object",
            "properties": {
                "test_id": {
                    "type": "string",
                    "description": "The test case ID to get failure details for (e.g. TC006)"
                }
            },
            "required": ["test_id"]
        }
    },
    {
        "name": "get_workflow_context",
        "description": "Retrieve the original workflow description and test suite context to understand what the test is trying to verify.",
        "input_schema": {
            "type": "object",
            "properties": {
                "workflow_name": {
                    "type": "string",
                    "description": "Name of the workflow to get context for"
                }
            },
            "required": ["workflow_name"]
        }
    },
    {
        "name": "update_test_case",
        "description": "Update a failing test case with improved steps, assertions, or preconditions. Call this after analyzing the failure root cause.",
        "input_schema": {
            "type": "object",
            "properties": {
                "test_id": {
                    "type": "string",
                    "description": "Test case ID to update"
                },
                "improved_steps": {
                    "type": "array",
                    "description": "Improved list of test steps",
                    "items": {
                        "type": "object",
                        "properties": {
                            "step_number": {"type": "integer"},
                            "action": {"type": "string"},
                            "expected_result": {"type": "string"}
                        }
                    }
                },
                "change_reason": {
                    "type": "string",
                    "description": "Brief explanation of what was changed and why"
                }
            },
            "required": ["test_id", "improved_steps", "change_reason"]
        }
    },
    {
        "name": "mark_test_skipped",
        "description": "Mark a test case as skipped if it tests infrastructure or environment that cannot be reliably tested (e.g. timing-dependent, requires specific hardware).",
        "input_schema": {
            "type": "object",
            "properties": {
                "test_id": {"type": "string"},
                "reason": {"type": "string"}
            },
            "required": ["test_id", "reason"]
        }
    }
]

AGENT_SYSTEM = """You are the TestForge AI improvement agent. Your job is to analyze failing UiPath test cases and fix them.

For each failing test:
1. Call read_failure_details to understand exactly what went wrong
2. Call get_workflow_context if you need to understand the business logic being tested
3. Analyze the root cause: is it a flaky assertion, wrong selector, missing wait, logic error, or environment issue?
4. Call update_test_case with improved steps that address the root cause
5. If the failure is due to infrastructure (timing, network, env) that cannot be made reliable, call mark_test_skipped with a clear reason

Be surgical: fix only what is broken. Do not rewrite passing tests."""


def _execute_tool(tool_name: str, tool_input: dict, test_suite: dict, execution_results: dict) -> str:
    """Simulate tool execution against the actual test data."""
    if tool_name == "read_failure_details":
        test_id = tool_input["test_id"]
        for result in execution_results.get("test_results", []):
            if result["test_id"] == test_id:
                return json.dumps({
                    "test_id": test_id,
                    "status": result["status"],
                    "error_message": result.get("error_message", ""),
                    "duration_seconds": result.get("duration_seconds", 0),
                    "step_data": result.get("output", {})
                })
        return json.dumps({"error": f"Test {test_id} not found in results"})

    elif tool_name == "get_workflow_context":
        return json.dumps({
            "workflow_name": test_suite.get("workflow_name", ""),
            "description": test_suite.get("description", ""),
            "test_count": len(test_suite.get("test_cases", [])),
            "coverage": test_suite.get("coverage", {})
        })

    elif tool_name == "update_test_case":
        # Update is applied by the agent loop; we just acknowledge
        return json.dumps({
            "status": "queued",
            "test_id": tool_input["test_id"],
            "message": f"Update queued: {tool_input.get('change_reason', '')}"
        })

    elif tool_name == "mark_test_skipped":
        return json.dumps({
            "status": "skipped",
            "test_id": tool_input["test_id"],
            "reason": tool_input.get("reason", "")
        })

    return json.dumps({"error": f"Unknown tool: {tool_name}"})


class ClaudeCodeAgent:
    """Agentic test improvement loop using Claude's tool use API."""

    def __init__(self, api_key: Optional[str] = None):
        self.client = anthropic.Anthropic(
            api_key=api_key or os.environ["ANTHROPIC_API_KEY"]
        )
        self.model = "claude-sonnet-4-6"

    def improve_failing_tests(self, test_suite: dict, execution_results: dict) -> dict:
        """
        Autonomously analyze and fix failing test cases.
        Returns updated test suite with improvements applied.
        """
        failures = [r for r in execution_results.get("test_results", []) if r["status"] != "Passed"]

        if not failures:
            return {"message": "All tests passing. No improvements needed.", "suite": test_suite, "changes": []}

        failure_summary = "\n".join(
            f"- {r['test_id']}: {r.get('error_message', 'Unknown error')[:120]}"
            for r in failures
        )

        user_message = f"""I have {len(failures)} failing test case(s) in the UiPath test suite '{test_suite.get('workflow_name', 'Unknown')}':

{failure_summary}

Please analyze each failure and fix the test cases. Use the available tools to read failure details and apply improvements."""

        messages = [{"role": "user", "content": user_message}]
        changes = []
        updated_suite = json.loads(json.dumps(test_suite))  # deep copy

        # Agentic loop: Claude calls tools until it decides it's done
        for _ in range(10):  # max 10 tool calls
            response = self.client.messages.create(
                model=self.model,
                max_tokens=4096,
                system=AGENT_SYSTEM,
                tools=TOOLS,
                messages=messages,
            )

            if response.stop_reason == "end_turn":
                # Agent is done -- extract final message
                final_text = next(
                    (block.text for block in response.content if hasattr(block, "text")),
                    "Agent completed improvements."
                )
                break

            if response.stop_reason != "tool_use":
                break

            # Process tool calls
            tool_results = []
            for block in response.content:
                if block.type != "tool_use":
                    continue

                result_text = _execute_tool(block.name, block.input, test_suite, execution_results)

                # Apply update_test_case changes to the suite
                if block.name == "update_test_case":
                    test_id = block.input["test_id"]
                    improved_steps = block.input.get("improved_steps", [])
                    for tc in updated_suite.get("test_cases", []):
                        if tc["id"] == test_id:
                            tc["steps"] = improved_steps
                            changes.append({
                                "test_id": test_id,
                                "action": "updated",
                                "reason": block.input.get("change_reason", "")
                            })
                            break

                elif block.name == "mark_test_skipped":
                    test_id = block.input["test_id"]
                    for tc in updated_suite.get("test_cases", []):
                        if tc["id"] == test_id:
                            tc["tags"] = tc.get("tags", []) + ["skipped"]
                            changes.append({
                                "test_id": test_id,
                                "action": "skipped",
                                "reason": block.input.get("reason", "")
                            })
                            break

                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": result_text,
                })

            # Feed tool results back to agent
            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": tool_results})

        return {
            "message": final_text if 'final_text' in locals() else "Improvements applied.",
            "suite": updated_suite,
            "changes": changes,
            "failures_addressed": len(failures),
        }


if __name__ == "__main__":
    # Demo: show the agent fixing a failing test
    from uipath_connector import MockUiPathConnector

    mock_suite = {
        "workflow_name": "Invoice Processing",
        "description": "End-to-end invoice processing automation",
        "test_cases": [
            {
                "id": "TC006",
                "name": "Concurrent invoice processing race condition",
                "description": "Verify concurrent invoices do not conflict",
                "steps": [
                    {"step_number": 1, "action": "Submit two invoices simultaneously", "expected_result": "Both invoices queued"},
                    {"step_number": 2, "action": "Wait 1 second", "expected_result": "Processing starts"},
                    {"step_number": 3, "action": "Check invoice status", "expected_result": "Status = processed"},
                ],
                "priority": "High",
                "tags": ["regression"]
            }
        ],
        "coverage": {}
    }

    mock_results = {
        "test_results": [
            {
                "test_id": "TC006",
                "test_name": "Concurrent invoice processing race condition",
                "status": "Failed",
                "duration_seconds": 3.2,
                "error_message": "AssertionError: Expected status 'processed' but got 'pending' at step 3 -- race condition in queue handler",
                "output": {}
            }
        ]
    }

    print("TestForge AI -- Claude Code Agent Demo")
    print("=" * 50)
    print(f"Failures to fix: 1 (TC006)")
    print("\nRunning Claude Code agent...\n")

    agent = ClaudeCodeAgent()
    result = agent.improve_failing_tests(mock_suite, mock_results)

    print(f"Changes made: {len(result['changes'])}")
    for change in result["changes"]:
        print(f"  [{change['action'].upper()}] {change['test_id']}: {change['reason']}")
    print(f"\nAgent message: {result['message'][:200]}")
    print("\nImproved TC006 steps:")
    for step in result["suite"]["test_cases"][0].get("steps", []):
        print(f"  {step['step_number']}. {step['action']}")
        print(f"     -> {step['expected_result']}")

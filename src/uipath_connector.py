"""
UiPath Test Cloud API connector.
Wraps the UiPath Orchestrator/Test Cloud REST API for test suite creation and execution.

Requires:
  UIPATH_TENANT_NAME: your tenant (e.g. mycompany)
  UIPATH_CLIENT_ID: app client ID from UiPath Automation Cloud
  UIPATH_CLIENT_SECRET: app client secret
  UIPATH_ORGANIZATION_ID: your org ID
"""

import os
import time
import requests
from typing import Optional


class UiPathConnector:
    BASE_URL = "https://cloud.uipath.com"
    AUTH_URL = "https://account.uipath.com/oauth/token"

    def __init__(
        self,
        tenant_name: Optional[str] = None,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        organization_id: Optional[str] = None,
    ):
        self.tenant = tenant_name or os.environ.get("UIPATH_TENANT_NAME", "")
        self.client_id = client_id or os.environ.get("UIPATH_CLIENT_ID", "")
        self.client_secret = client_secret or os.environ.get("UIPATH_CLIENT_SECRET", "")
        self.org_id = organization_id or os.environ.get("UIPATH_ORGANIZATION_ID", "")
        self._token = None
        self._token_expiry = 0

    def _get_token(self) -> str:
        if self._token and time.time() < self._token_expiry - 60:
            return self._token

        resp = requests.post(
            self.AUTH_URL,
            json={
                "grant_type": "client_credentials",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "scope": "OR.TestSets OR.TestSetExecutions OR.TestCases",
            },
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        self._token = data["access_token"]
        self._token_expiry = time.time() + data.get("expires_in", 3600)
        return self._token

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self._get_token()}",
            "Content-Type": "application/json",
            "X-UIPATH-TenantName": self.tenant,
        }

    def _url(self, path: str) -> str:
        return f"{self.BASE_URL}/{self.org_id}/{self.tenant}{path}"

    def create_test_set(self, name: str, test_cases: list) -> dict:
        """Create a test set in UiPath Test Cloud from generated test cases."""
        payload = {
            "name": name,
            "description": f"TestForge AI generated test set -- {name}",
            "testCases": [
                {
                    "identifier": tc["id"],
                    "name": tc["name"],
                    "description": tc["description"],
                    "priority": tc.get("priority", "Medium"),
                }
                for tc in test_cases
            ],
        }
        resp = requests.post(
            self._url("/orchestrator_/odata/TestSets"),
            headers=self._headers(),
            json=payload,
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()

    def trigger_execution(self, test_set_id: int, environment_id: Optional[int] = None) -> dict:
        """Trigger execution of a test set. Returns execution info."""
        payload = {"testSetId": test_set_id}
        if environment_id:
            payload["testEnvironmentId"] = environment_id

        resp = requests.post(
            self._url("/orchestrator_/odata/TestSetExecutions/UiPath.Server.Configuration.OData.StartTestSetExecution"),
            headers=self._headers(),
            json=payload,
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()

    def get_execution_results(self, execution_id: int, poll_interval: int = 10, max_wait: int = 300) -> dict:
        """Poll execution until complete. Returns full results."""
        url = self._url(f"/orchestrator_/odata/TestSetExecutions({execution_id})?$expand=TestCaseExecutions")
        deadline = time.time() + max_wait

        while time.time() < deadline:
            resp = requests.get(url, headers=self._headers(), timeout=30)
            resp.raise_for_status()
            data = resp.json()

            status = data.get("Status", "")
            if status in ("Passed", "Failed", "Cancelled", "Faulted"):
                return self._normalize_results(data)

            time.sleep(poll_interval)

        raise TimeoutError(f"Execution {execution_id} did not complete within {max_wait}s")

    def _normalize_results(self, raw: dict) -> dict:
        """Convert UiPath API response to TestForge standard format."""
        executions = raw.get("TestCaseExecutions", {}).get("value", [])
        results = []
        for ex in executions:
            results.append({
                "test_id": ex.get("TestCaseId", ""),
                "test_name": ex.get("TestCaseName", ""),
                "status": ex.get("Status", "Unknown"),
                "duration_seconds": ex.get("Duration", 0),
                "error_message": ex.get("ErrorMessage", ""),
                "output": ex.get("Output", {}),
            })

        passed = sum(1 for r in results if r["status"] == "Passed")
        return {
            "execution_id": raw.get("Id"),
            "overall_status": raw.get("Status"),
            "started_at": raw.get("StartTime"),
            "ended_at": raw.get("EndTime"),
            "test_results": results,
            "summary": {
                "total": len(results),
                "passed": passed,
                "failed": len(results) - passed,
                "pass_rate": passed / len(results) if results else 0.0,
            },
        }


class MockUiPathConnector(UiPathConnector):
    """Mock connector for development/demo without real UiPath Cloud access."""

    def _get_token(self) -> str:
        return "mock-token-for-demo"

    def create_test_set(self, name: str, test_cases: list) -> dict:
        return {"Id": 99001, "Name": name, "TestCasesCount": len(test_cases)}

    def trigger_execution(self, test_set_id: int, environment_id=None) -> dict:
        return {"Id": 88001, "TestSetId": test_set_id, "Status": "Running"}

    def get_execution_results(self, execution_id: int, poll_interval=10, max_wait=300) -> dict:
        # Deterministic demo results: 5 pass, 1 fail (shows improvement loop working)
        demo_cases = [
            ("TC001", "Happy path - valid invoice under $10k", True, 1.2, ""),
            ("TC002", "High-value invoice routes to manager approval", True, 2.4, ""),
            ("TC003", "Invalid PDF attachment rejected gracefully", True, 0.8, ""),
            ("TC004", "Duplicate invoice detection and rejection", True, 1.6, ""),
            ("TC005", "ERP validation failure handled correctly", True, 1.1, ""),
            ("TC006", "Concurrent invoice processing race condition", False, 3.2, "AssertionError: Expected status 'processed' but got 'pending' at step 4 -- race condition in queue handler"),
        ]
        test_results = [
            {
                "test_id": tc_id,
                "test_name": name,
                "status": "Passed" if passed else "Failed",
                "duration_seconds": duration,
                "error_message": error,
                "output": {},
            }
            for tc_id, name, passed, duration, error in demo_cases
        ]

        passed_count = sum(1 for r in test_results if r["status"] == "Passed")
        return {
            "execution_id": execution_id,
            "overall_status": "Passed" if passed_count == len(test_results) else "Failed",
            "started_at": "2026-06-23T10:00:00Z",
            "ended_at": "2026-06-23T10:00:45Z",
            "test_results": test_results,
            "summary": {
                "total": len(test_results),
                "passed": passed_count,
                "failed": len(test_results) - passed_count,
                "pass_rate": passed_count / len(test_results),
            },
        }

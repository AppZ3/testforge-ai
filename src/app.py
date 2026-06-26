"""
TestForge AI -- FastAPI web application.
Provides REST endpoints for test generation, execution, and analysis.

Run: uvicorn app:app --reload
"""

import os
import json
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import Optional

from testforge import TestForgeAI
from uipath_connector import UiPathConnector, MockUiPathConnector

app = FastAPI(
    title="TestForge AI",
    description="AI-powered UiPath test case generation and analysis",
    version="1.0.0",
)

# Use mock connector if no UiPath credentials (development mode)
USE_MOCK = not os.environ.get("UIPATH_CLIENT_ID")
connector_class = MockUiPathConnector if USE_MOCK else UiPathConnector

testforge = TestForgeAI()
uipath = connector_class()

if USE_MOCK:
    print("WARNING: Running in MOCK mode (no UiPath credentials). Set UIPATH_CLIENT_ID to use live.")


class GenerateRequest(BaseModel):
    workflow_description: str
    workflow_name: Optional[str] = "TestForge Suite"


class RunRequest(BaseModel):
    test_suite: dict
    environment_id: Optional[int] = None


class ImproveRequest(BaseModel):
    test_suite: dict
    execution_results: dict
    max_iterations: Optional[int] = 2


@app.get("/", response_class=HTMLResponse)
async def root():
    return """
    <html><body>
    <h1>TestForge AI</h1>
    <p>AI-powered UiPath test case generation via Claude API.</p>
    <ul>
      <li>POST /generate - Generate test cases from workflow description</li>
      <li>POST /run - Execute test suite on UiPath Test Cloud</li>
      <li>POST /analyze - Analyze execution results</li>
      <li>POST /improve - Iterative improvement loop</li>
      <li>GET /docs - API documentation</li>
    </ul>
    <p>Mode: """ + ("MOCK (demo)" if USE_MOCK else "LIVE (UiPath Cloud)") + """</p>
    </body></html>
    """


@app.post("/generate")
async def generate_test_cases(req: GenerateRequest):
    """Generate UiPath test cases from a natural language workflow description."""
    try:
        suite = testforge.generate_test_cases(req.workflow_description)
        suite["workflow_name"] = req.workflow_name
        return {
            "status": "success",
            "workflow_name": req.workflow_name,
            "test_count": len(suite["test_cases"]),
            "suite": suite,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/run")
async def run_test_suite(req: RunRequest):
    """Upload test suite to UiPath Test Cloud and execute it."""
    try:
        suite = req.test_suite
        # Create test set in UiPath
        test_set = uipath.create_test_set(
            name=suite.get("workflow_name", "TestForge Suite"),
            test_cases=suite.get("test_cases", []),
        )
        # Trigger execution
        execution = uipath.trigger_execution(
            test_set_id=test_set["Id"],
            environment_id=req.environment_id,
        )
        # Wait for results
        results = uipath.get_execution_results(execution["Id"])
        return {
            "status": "complete",
            "test_set_id": test_set["Id"],
            "execution_id": execution["Id"],
            "results": results,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/analyze")
async def analyze_results(execution_results: dict):
    """Analyze UiPath test execution results using Claude."""
    try:
        analysis = testforge.analyze_results(execution_results)
        return {"status": "success", "analysis": analysis}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/improve")
async def improve_test_suite(req: ImproveRequest):
    """Run the improvement loop: analyze failures -> regenerate -> re-run."""
    try:
        result = testforge.improve_tests(
            original_suite=req.test_suite,
            results=req.execution_results,
            max_iterations=req.max_iterations,
        )
        return {"status": "success", "result": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/demo")
async def demo():
    """Run a full end-to-end demo with mock data."""
    workflow = """
    Invoice Processing Automation:
    Monitor inbox for PDF invoices, extract data via OCR,
    validate against ERP, auto-approve under $10k,
    route to manager for approval above $10k,
    post to QuickBooks, notify vendor.
    """
    # Generate
    suite = testforge.generate_test_cases(workflow)
    # Create + run (mock)
    test_set = uipath.create_test_set("Demo Suite", suite["test_cases"])
    execution = uipath.trigger_execution(test_set["Id"])
    results = uipath.get_execution_results(execution["Id"])
    # Analyze
    analysis = testforge.analyze_results(results)
    return {
        "demo": "full_pipeline",
        "generated_tests": len(suite["test_cases"]),
        "execution_summary": results["summary"],
        "analysis_summary": analysis["summary"],
        "top_insight": analysis["insights"][0] if analysis.get("insights") else None,
    }

"""Real browser end-to-end Playwright test + screenshot capture for OpsPilot."""

from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

import httpx
from playwright.sync_api import sync_playwright

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SCREENSHOTS_DIR = PROJECT_ROOT / "docs" / "screenshots"
FRONTEND_URL = "http://127.0.0.1:3000"
BACKEND_URL = "http://127.0.0.1:8000"


def _run_lab(action: str) -> None:
    subprocess.run(
        ["powershell", "-ExecutionPolicy", "Bypass", "-File", str(PROJECT_ROOT / "scripts" / "lab.ps1"), "-Action", action],
        check=True,
    )


def run_e2e() -> None:
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["PYTHONPATH"] = f"{PROJECT_ROOT}{os.pathsep}{PROJECT_ROOT / 'backend'}"

    # Start live FastAPI + Next.js
    be = subprocess.Popen(
        [str(PROJECT_ROOT / ".venv" / "Scripts" / "uvicorn.exe"), "app.main:app", "--host", "127.0.0.1", "--port", "8000"],
        cwd=str(PROJECT_ROOT / "backend"),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    fe = subprocess.Popen(
        ["cmd.exe", "/c", "npm run start"],
        cwd=str(PROJECT_ROOT / "frontend"),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    try:
        # Wait for both servers
        with httpx.Client(trust_env=False, timeout=5.0) as hc:
            for _ in range(30):
                try:
                    if hc.get(f"{BACKEND_URL}/api/v1/health").status_code == 200 and hc.get(FRONTEND_URL).status_code == 200:
                        break
                except Exception:
                    pass
                time.sleep(1)

        with sync_playwright() as p:
            browser = p.chromium.launch(channel="msedge", headless=True)
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            page = context.new_page()

            # 1. Verify all 7 pages at desktop resolution
            pages = [
                ("/", "01-overview.png", "Infrastructure Services"),
                ("/infrastructure", "02-infrastructure.png", "Container Logs"),
                ("/knowledge", "03-knowledge.png", "Indexed Documents"),
                ("/history", "04-history.png", "Incident History"),
                ("/settings", "05-settings.png", "Local AI Runtime"),
            ]
            for route, fname, expected_text in pages:
                page.goto(f"{FRONTEND_URL}{route}", wait_until="networkidle")
                page.wait_for_selector(f"text={expected_text}", timeout=15000)
                page.wait_for_timeout(800)
                page.screenshot(path=str(SCREENSHOTS_DIR / fname), full_page=True)
                print(f"Verified & captured {route} -> {fname}")

            # Verify responsive smaller viewport on Overview
            page.set_viewport_size({"width": 768, "height": 900})
            page.goto(f"{FRONTEND_URL}/", wait_until="networkidle")
            page.wait_for_timeout(500)
            page.screenshot(path=str(SCREENSHOTS_DIR / "01-overview-tablet.png"), full_page=True)
            page.set_viewport_size({"width": 1440, "height": 900})

            # 2. Live End-to-End Scenario A: 502 fault -> Investigate -> Approve -> Recover
            _run_lab("fault-502")
            try:
                page.goto(f"{FRONTEND_URL}/investigations", wait_until="networkidle")
                page.fill(
                    "input[aria-label='Incident description']",
                    "My Django application is returning 502 Bad Gateway. Investigate the problem and fix it if possible.",
                )
                page.click("button:has-text('Investigate')")

                # Wait for polling to reach awaiting_approval (CPU inference takes ~2-4m)
                page.wait_for_selector("text=Human Approval Required", timeout=360000)
                # Test browser refresh preserves state
                page.reload(wait_until="networkidle")
                page.wait_for_selector("text=Human Approval Required", timeout=15000)
                page.screenshot(path=str(SCREENSHOTS_DIR / "06-investigation-awaiting-approval.png"), full_page=True)
                print("Verified investigation reached awaiting_approval and survived browser refresh!")

                # Navigate to Approval Center
                page.click("a:has-text('Open Approval Center')")
                page.wait_for_selector("button:has-text('Approve & Execute')", timeout=15000)
                page.screenshot(path=str(SCREENSHOTS_DIR / "07-approval-center-pending.png"), full_page=True)

                # Approve via confirmation modal
                page.click("button:has-text('Approve & Execute')")
                page.wait_for_selector("[role='dialog']", timeout=5000)
                page.click("[role='dialog'] button:has-text('Confirm')")

                # Wait for execution + post-action verification
                page.wait_for_selector("text=verification=RECOVERED", timeout=60000)
                page.screenshot(path=str(SCREENSHOTS_DIR / "08-approval-recovered.png"), full_page=True)
                print("Verified approval execution and RECOVERED outcome in browser!")

                # Verify Incident History shows resolved incident
                page.goto(f"{FRONTEND_URL}/history", wait_until="networkidle")
                page.wait_for_selector("tbody >> text=resolved", timeout=15000)
                page.screenshot(path=str(SCREENSHOTS_DIR / "09-history-resolved.png"), full_page=True)
                print("Verified resolved incident in Incident History!")
            finally:
                _run_lab("restore")

            # 3. Scenario F: Backend unavailable displays error cleanly
            be.terminate()
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(be.pid)], capture_output=True)
            page.goto(f"{FRONTEND_URL}/", wait_until="networkidle")
            page.wait_for_selector("text=Unable to reach OpsPilot backend", timeout=15000)
            page.screenshot(path=str(SCREENSHOTS_DIR / "10-backend-offline.png"), full_page=True)
            print("Verified backend-offline state in browser!")

            browser.close()
    finally:
        be.terminate()
        fe.terminate()
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(fe.pid)], capture_output=True)
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(be.pid)], capture_output=True)


if __name__ == "__main__":
    run_e2e()

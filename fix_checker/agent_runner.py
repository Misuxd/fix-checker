"""Runs browser-use agents on a background asyncio loop."""
from __future__ import annotations

import asyncio
import queue
import threading
from typing import Any, List, Optional

from .models import RegressionTask, TestReport


class BrowserAgentRunner:
    """Owns one asyncio loop in a worker thread so the UI never freezes."""

    def __init__(self) -> None:
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.thread.start()
        self.steps: "queue.Queue[dict]" = queue.Queue()
        self._job: Optional[asyncio.Future] = None

    # -- lifecycle ---------------------------------------------------------
    def _run_loop(self) -> None:
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()

    def close(self) -> None:
        try:
            self.loop.call_soon_threadsafe(self.loop.stop)
        except RuntimeError:  # pragma: no cover - loop already gone
            pass

    @property
    def busy(self) -> bool:
        return self._job is not None and not self._job.done()

    # -- public API --------------------------------------------------------
    def submit(
        self,
        settings: dict,
        path: str,
        fix_text: str,
        tasks: List[RegressionTask],
        headless: bool,
    ) -> None:
        """Queue a run. Steps and the final report arrive on *steps*."""
        if self.busy:
            self.steps.put({"kind": "error", "text": "A test is already running."})
            return
        self._job = asyncio.run_coroutine_threadsafe(
            self._run(settings, path, fix_text, tasks, headless), self.loop
        )

    @staticmethod
    def build_prompt(
        settings: dict, path: str, fix_text: str, tasks: List[RegressionTask]
    ) -> str:
        base = (settings.get("base_url") or "http://localhost:3000").rstrip("/")
        target = base + (path if path.startswith("/") else "/" + path)
        lines = [
            f"Target page: {target}",
            "",
            "What changed in this commit:",
            fix_text.strip() or "(nothing recorded)",
            "",
            "Regression flows that must still work:",
        ]
        active = [t for t in tasks if t.enabled]
        if active:
            for t in active:
                lines.append(f"- {t.name} ({base}{t.path}): {t.steps}")
        else:
            lines.append("- none selected")
        lines += [
            "",
            "Rules:",
            "1. Start at the target page and follow the steps in order.",
            "2. Stop at the FIRST failure. Do not try to repair the page.",
            "3. Note the step number and URL where you stopped.",
            "4. Fill the structured report with status, stopped_at_step, stopped_url,",
            "   failed_test_name and error_details.",
        ]
        return "\n".join(lines)

    # -- internals ---------------------------------------------------------
    async def _run(
        self,
        settings: dict,
        path: str,
        fix_text: str,
        tasks: List[RegressionTask],
        headless: bool,
    ) -> None:
        self.steps.put({"kind": "log", "text": "Starting browser agent..."})
        try:
            from browser_use import Agent  # type: ignore
            from langchain_openai import ChatOpenAI  # type: ignore
        except ImportError as exc:
            self.steps.put(
                {
                    "kind": "error",
                    "text": f"Missing dependency ({exc}). Run: pip install -r requirements.txt",
                }
            )
            self.steps.put({"kind": "done", "report": None})
            return

        task_text = self.build_prompt(settings, path, fix_text, tasks)
        llm = ChatOpenAI(
            model=settings.get("model") or "gpt-6-luna",
            api_key=settings.get("openai_key") or "",
            temperature=0,
        )
        try:
            kwargs: dict = {"task": task_text, "llm": llm, "output_model": TestReport}
            browser = self._make_browser(headless)
            if browser is not None:
                kwargs["browser"] = browser
            agent = Agent(**kwargs)
            self.steps.put({"kind": "log", "text": f"Task:\n{task_text}"})
            self.steps.put({"kind": "log", "text": "Agent is working..."})
            result = await agent.run()
            self.steps.put({"kind": "done", "report": self._extract_report(result)})
        except Exception as exc:  # browser-use changes its API between versions
            self.steps.put({"kind": "error", "text": f"Agent failed: {exc}"})
            self.steps.put({"kind": "done", "report": None})

    @staticmethod
    def _make_browser(headless: bool):
        """Build a browser session, tolerating the names used by each version."""
        for name in ("BrowserSession", "Browser"):
            try:
                module = __import__("browser_use", fromlist=[name])
                cls = getattr(module, name, None)
            except ImportError:  # pragma: no cover
                continue
            if cls is None:
                continue
            try:
                return cls(headless=headless)
            except Exception:
                continue
        return None

    @staticmethod
    def _extract_report(result: Any) -> TestReport:
        """Pull the structured report out of whatever browser-use returns."""
        value = result
        for attr in ("final_result", "model_output", "output"):
            try:
                candidate = getattr(value, attr)
            except AttributeError:
                continue
            value = candidate() if callable(candidate) else candidate
            if value is not None:
                break
        if isinstance(value, TestReport):
            return value
        if isinstance(value, dict):
            try:
                return TestReport(**value)
            except Exception:
                pass
        text = str(value or "")
        for status in ("passed", "failed"):
            if status in text.lower():
                return TestReport(
                    status=status,  # type: ignore[arg-type]
                    error_details=text[:400],
                )
        return TestReport(status="failed", error_details=text[:400] or "No report returned.")

import asyncio
import logging
from pathlib import Path
import re

from mac_ai_agent.agent.tool_registry import ToolRegistry
from mac_ai_agent.automation.engine import AutomationEngine
from mac_ai_agent.browser.browser_automation import BrowserAutomation
from mac_ai_agent.core.config import AppConfig
from mac_ai_agent.core.events import AgentCommand, AgentResult, AgentTask, AgentTrace
from mac_ai_agent.finance.financial_intelligence import FinancialIntelligence
from mac_ai_agent.finance.metatrader import MetaTraderAnalyzer
from mac_ai_agent.memory.memory_manager import MemoryManager
from mac_ai_agent.vision.models import ImageRegion
from mac_ai_agent.vision.ocr import OCRReader
from mac_ai_agent.vision.screen_analysis import ScreenAnalyzer
from mac_ai_agent.vision.screenshot import ScreenshotService
from mac_ai_agent.workflows.manager import WorkflowManager


logger = logging.getLogger(__name__)


class ReactEngine:
    def __init__(
        self,
        config: AppConfig,
        memory: MemoryManager,
        max_iterations: int = 5,
    ) -> None:
        self.config = config
        self.memory = memory
        self.max_iterations = max_iterations
        self.automation = AutomationEngine(screenshot_dir=config.screenshot_dir)
        self.browser = BrowserAutomation(
            headless=config.playwright_headless,
            screenshot_dir=config.screenshot_dir / "browser",
        )
        self.screenshots = ScreenshotService(config.screenshot_dir)
        self.ocr = OCRReader(tesseract_cmd=config.tesseract_cmd)
        self.screen_analyzer = ScreenAnalyzer(self.screenshots, self.ocr)
        self.metatrader = MetaTraderAnalyzer()
        self.finance = FinancialIntelligence(output_dir=config.data_dir / "charts", ocr_engine=self.ocr)
        self.workflows = WorkflowManager()
        self.tools = ToolRegistry()
        self._register_tools()

    def run(self, task: AgentTask) -> AgentResult:
        command = task.command
        logger.info(
            "react.start",
            extra={
                "task_id": task.task_id,
                "command_id": command.command_id,
                "intent": command.intent,
            },
        )

        try:
            for iteration in range(1, self.max_iterations + 1):
                task.attempts = iteration
                action_result, trace = self._execute_iteration(task)
                task.traces.append(trace)

                if trace.verified:
                    return self._result_from_trace(command, trace, action_result, success=True)

                if not action_result.data.get("retry", False):
                    return AgentResult(
                        command_id=command.command_id,
                        success=False,
                        message=action_result.message,
                        data={"traces": [trace.__dict__ for trace in task.traces]},
                    )

                logger.warning(
                    "react.retry",
                    extra={
                        "task_id": task.task_id,
                        "iteration": iteration,
                        "observation": trace.observation,
                    },
                )

            return AgentResult(
                command_id=command.command_id,
                success=False,
                message=f"Stopped after {self.max_iterations} ReAct iterations.",
                data={"traces": [trace.__dict__ for trace in task.traces]},
            )
        except Exception as exc:
            logger.exception(
                "react.error",
                extra={"task_id": task.task_id, "intent": command.intent},
            )
            return AgentResult(
                command_id=command.command_id,
                success=False,
                message=f"Command failed: {exc}",
            )

    def _execute_iteration(self, task: AgentTask) -> tuple[AgentResult, AgentTrace]:
        command = task.command
        thought = self._reason(command)
        plan = self._plan(command)
        action_result = self._act(command)
        observation = self._observe(action_result)
        verified = self._verify(action_result)

        logger.info(
            "react.step",
            extra={
                "task_id": task.task_id,
                "iteration": task.attempts,
                "phase": "REASON_PLAN_ACT_OBSERVE_VERIFY",
                "intent": command.intent,
                "success": action_result.success,
            },
        )

        return (
            action_result,
            AgentTrace(
                phase=f"iteration_{task.attempts}",
                thought=thought,
                plan=plan,
                action=command.intent,
                observation=observation,
                verified=verified,
            ),
        )

    def _reason(self, command: AgentCommand) -> str:
        if command.intent in {"help", "tools", "memory"}:
            return "The request asks for local agent information."
        if command.intent == "workflow":
            return "The request should be resolved by running a registered workflow."
        if command.intent == "desktop":
            return "The request is a natural language desktop automation instruction."
        return f"The request maps directly to the '{command.intent}' tool."

    def _plan(self, command: AgentCommand) -> str:
        plans = {
            "empty": "Ask the user to provide a command.",
            "help": "List available commands and examples.",
            "tools": "List registered tools.",
            "memory": "Load recent conversation memories.",
            "remember": "Save the provided text as a memory note.",
            "screenshot": "Capture the current desktop and save it to the screenshot folder.",
            "ocr": "Read text from the image path supplied in the command payload.",
            "extract_text": "Capture the screen or requested region, then extract OCR text.",
            "screen_analysis": "Capture the screen and summarize OCR, UI elements, and chart-like regions.",
            "screen_summary": "Capture the screen and return a concise visible-content summary.",
            "browser": "Open the supplied URL and return the page title.",
            "finance": "Load the supplied CSV and create a simple financial summary.",
            "metatrader": "Load the exported MetaTrader CSV and summarize its columns.",
            "workflow": "Look up the workflow and execute its steps sequentially.",
            "desktop": "Send the instruction to the desktop automation engine.",
            "clear": "Clear short-term conversation memory where supported.",
        }
        return plans.get(command.intent, "Report that the command is unknown.")

    def _act(self, command: AgentCommand) -> AgentResult:
        tool = self.tools.get(command.intent)
        if tool is None:
            return AgentResult(
                command_id=command.command_id,
                success=False,
                message=f"Unknown command '{command.intent}'. Try /help.",
            )

        logger.info(
            "tool.call",
            extra={"tool": tool.name, "command_id": command.command_id},
        )
        return tool.handler(command)

    @staticmethod
    def _observe(result: AgentResult) -> str:
        return result.message

    @staticmethod
    def _verify(result: AgentResult) -> bool:
        return result.success

    @staticmethod
    def _result_from_trace(
        command: AgentCommand,
        trace: AgentTrace,
        action_result: AgentResult,
        success: bool,
    ) -> AgentResult:
        data = dict(action_result.data)
        data["trace"] = trace.__dict__
        return AgentResult(
            command_id=command.command_id,
            success=success,
            message=trace.observation,
            data=data,
        )

    def _register_tools(self) -> None:
        self.tools.register("empty", "Handle an empty command.", self._tool_empty)
        self.tools.register("help", "Show practical example commands.", self._tool_help)
        self.tools.register("tools", "List registered tool names.", self._tool_tools)
        self.tools.register("memory", "Show recent conversation memory.", self._tool_memory)
        self.tools.register("remember", "Save a note to conversation memory.", self._tool_remember)
        self.tools.register("screenshot", "Capture a macOS desktop screenshot.", self._tool_screenshot)
        self.tools.register("ocr", "Read text from an image file with Tesseract.", self._tool_ocr)
        self.tools.register("extract_text", "Extract text from the visible screen or a region.", self._tool_extract_text)
        self.tools.register("screen_analysis", "Analyze visible screen text, UI elements, and charts.", self._tool_screen_analysis)
        self.tools.register("screen_summary", "Summarize visible screen content.", self._tool_screen_summary)
        self.tools.register("browser", "Open a URL with Playwright.", self._tool_browser)
        self.tools.register("finance", "Summarize financial CSV data.", self._tool_finance)
        self.tools.register("metatrader", "Summarize exported MetaTrader CSV data.", self._tool_metatrader)
        self.tools.register("workflow", "Run a registered workflow by name.", self._tool_workflow)
        self.tools.register("desktop", "Route a natural language desktop instruction.", self._tool_desktop)
        self.tools.register("clear", "Clear the current in-memory task queue.", self._tool_clear)

    def _tool_empty(self, command: AgentCommand) -> AgentResult:
        return AgentResult(command.command_id, False, "Enter a command to run.")

    def _tool_help(self, command: AgentCommand) -> AgentResult:
        examples = [
            "/screenshot",
            "/screenshot active_window",
            "analyze screen",
            "extract text",
            "extract text region 100 100 400 200",
            "summarize visible content",
            "/browser https://example.com",
            "search Tesla stock",
            "summarize financial news",
            "capture chart screenshot for Tesla",
            "/ocr data/screenshots/example.png",
            "/finance data/market.csv",
            "/finance summary data/market.csv",
            "/finance chart data/screenshots/chart.png",
            "/finance portfolio data/portfolio.txt",
            "/finance dashboard data/dashboard.png",
            "/metatrader data/mt5_export.csv",
            "/workflow daily_market_check",
            "open Safari",
            "search Google for PyAutoGUI",
            "switch to Chrome",
            "type hello from the agent",
            "click 400 300",
            "take a screenshot then show memories",
        ]
        return AgentResult(
            command.command_id,
            True,
            "Available examples:\n" + "\n".join(f"- {example}" for example in examples),
        )

    def _tool_tools(self, command: AgentCommand) -> AgentResult:
        return AgentResult(command.command_id, True, self.tools.describe_tools())

    def _tool_memory(self, command: AgentCommand) -> AgentResult:
        context = self.memory.context_snapshot()
        if not any(context.values()):
            return AgentResult(command.command_id, True, "No persistent context saved yet.", context)

        lines = ["Persistent context snapshot:"]
        if context["conversation"]:
            lines.append("Recent conversation:")
            lines.extend(
                f"- {item['created_at']} | {item['role']}: {item['content'][:160]}"
                for item in context["conversation"]
            )
        if context["recent_actions"]:
            lines.append("Recent actions:")
            lines.extend(
                f"- {item['created_at']} | {item['action_type']} | success={item['success']}: {item['description'][:160]}"
                for item in context["recent_actions"]
            )
        if context["workflows"]:
            lines.append("Workflow history:")
            lines.extend(
                f"- {item['created_at']} | {item['workflow_name']} | {item['status']}"
                for item in context["workflows"]
            )
        if context["screenshots"]:
            lines.append("Screenshot references:")
            lines.extend(f"- {item['created_at']} | {item['path']}" for item in context["screenshots"])
        if context["memories"]:
            lines.append("Saved memory records:")
            lines.extend(
                f"- {item['created_at']} | {item['key']}: {item['value'][:160]}"
                for item in context["memories"]
            )
        return AgentResult(command.command_id, True, "\n".join(lines), context)

    def _tool_remember(self, command: AgentCommand) -> AgentResult:
        if not command.payload:
            return AgentResult(command.command_id, False, "Provide text after remember.")
        self.memory.remember_text("note", command.payload)
        return AgentResult(command.command_id, True, "Saved note to memory.")

    def _tool_screenshot(self, command: AgentCommand) -> AgentResult:
        if command.payload.lower() in {"active", "active_window", "window"}:
            capture = self.screenshots.capture_active_window()
        else:
            capture = self.screenshots.capture_full_screen()
        return AgentResult(
            command.command_id,
            True,
            f"Screenshot saved to {capture.path}",
            {
                "path": str(capture.path),
                "source": capture.source,
                "region": capture.region.__dict__ if capture.region else None,
            },
        )

    def _tool_ocr(self, command: AgentCommand) -> AgentResult:
        if not command.payload:
            return AgentResult(command.command_id, False, "Provide an image path after /ocr.")
        text = self.ocr.read_text(Path(command.payload))
        return AgentResult(command.command_id, True, text or "No text detected.")

    def _tool_extract_text(self, command: AgentCommand) -> AgentResult:
        payload = command.payload.strip()
        active_window = "active" in payload.lower() or "window" in payload.lower()
        region = self._parse_region(payload)

        if region:
            result = self.screen_analyzer.extract_region_text(region, active_window=active_window)
        else:
            result = self.screen_analyzer.extract_visible_text(active_window=active_window)

        message = result.text or "No readable text detected."
        return AgentResult(
            command.command_id,
            True,
            message,
            result.to_dict(),
        )

    def _tool_screen_analysis(self, command: AgentCommand) -> AgentResult:
        active_window = "active" in command.payload.lower() or "window" in command.payload.lower()
        analysis = self.screen_analyzer.analyze_screen(active_window=active_window)
        return AgentResult(
            command.command_id,
            True,
            analysis.summary,
            analysis.to_dict(),
        )

    def _tool_screen_summary(self, command: AgentCommand) -> AgentResult:
        active_window = "active" in command.payload.lower() or "window" in command.payload.lower()
        analysis = self.screen_analyzer.analyze_screen(active_window=active_window)
        return AgentResult(
            command.command_id,
            True,
            analysis.summary,
            {
                "screenshot": str(analysis.screenshot.path),
                "text_preview": analysis.ocr.text[:500],
                "ui_element_count": len(analysis.ui_elements),
                "chart_found": analysis.chart_summary.found,
            },
        )

    def _tool_browser(self, command: AgentCommand) -> AgentResult:
        if not command.payload:
            return AgentResult(command.command_id, False, "Provide a URL or browser command after /browser.")
        result = asyncio.run(self.browser.run_command(command.payload))
        return AgentResult(
            command.command_id,
            result.success,
            result.message,
            result.to_agent_data(),
        )

    def _tool_finance(self, command: AgentCommand) -> AgentResult:
        if not command.payload:
            return AgentResult(
                command.command_id,
                False,
                "Provide finance input, for example: /finance summary data/market.csv",
            )
        summary, data = self.finance.analyze_command(command.payload)
        return AgentResult(command.command_id, True, summary, data)

    def _tool_metatrader(self, command: AgentCommand) -> AgentResult:
        if not command.payload:
            return AgentResult(command.command_id, False, "Provide a CSV path after /metatrader.")
        summary = self.metatrader.analyze_export(Path(command.payload))
        return AgentResult(command.command_id, True, summary)

    def _tool_workflow(self, command: AgentCommand) -> AgentResult:
        if not command.payload:
            return AgentResult(command.command_id, False, "Provide a workflow name after /workflow.")
        message = self.workflows.run(command.payload, self._act)
        success = "was not found" not in message and "status: failed" not in message.lower()
        return AgentResult(command.command_id, success, message)

    def _tool_desktop(self, command: AgentCommand) -> AgentResult:
        result = self.automation.run_desktop_command(command.payload)
        return AgentResult(
            command.command_id,
            result.success,
            result.message,
            result.data,
        )

    def _tool_clear(self, command: AgentCommand) -> AgentResult:
        return AgentResult(command.command_id, True, "Nothing to clear in this skeleton session.")

    @staticmethod
    def _parse_region(payload: str) -> ImageRegion | None:
        match = re.search(r"region\s+(\d+)\D+(\d+)\D+(\d+)\D+(\d+)", payload, re.IGNORECASE)
        if not match:
            return None
        return ImageRegion(
            x=int(match.group(1)),
            y=int(match.group(2)),
            width=int(match.group(3)),
            height=int(match.group(4)),
        )

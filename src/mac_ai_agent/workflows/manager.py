import logging
from collections.abc import Callable

from mac_ai_agent.core.events import AgentCommand, AgentResult
from mac_ai_agent.workflows.models import (
    Workflow,
    WorkflowExecutionState,
    WorkflowStatus,
    WorkflowStep,
)


logger = logging.getLogger(__name__)
WorkflowToolRunner = Callable[[AgentCommand], AgentResult]


class WorkflowManager:
    def __init__(self) -> None:
        self.workflows: dict[str, Workflow] = {}
        self.last_state: WorkflowExecutionState | None = None
        self._register_defaults()

    def register(self, workflow: Workflow) -> None:
        logger.info("Registering workflow: %s", workflow.name)
        self.workflows[workflow.name] = workflow

    def run(self, name: str, tool_runner: WorkflowToolRunner | None = None) -> str:
        workflow = self.workflows.get(name)
        if workflow is None:
            available = ", ".join(sorted(self.workflows)) or "none"
            return f"Workflow '{name}' was not found. Available workflows: {available}"

        state = WorkflowExecutionState(
            workflow_name=workflow.name,
            status=WorkflowStatus.RUNNING,
        )
        self.last_state = state
        logger.info(
            "workflow.start",
            extra={"workflow": workflow.name, "step_count": len(workflow.steps)},
        )

        for index, step in enumerate(workflow.steps):
            state.current_step_index = index
            logger.info(
                "workflow.step.start",
                extra={"workflow": workflow.name, "step": step.name, "intent": step.intent},
            )

            if tool_runner is None:
                observation = f"Prepared step '{step.name}': {step.instruction}"
                state.observations.append(observation)
                state.completed_steps.append(step.name)
                continue

            command = AgentCommand(
                raw_text=step.instruction,
                intent=step.intent,
                payload=step.payload or step.instruction,
            )
            result = tool_runner(command)
            state.observations.append(result.message)

            if not result.success:
                state.status = WorkflowStatus.FAILED
                state.failed_step = step.name
                logger.warning(
                    "workflow.step.failed",
                    extra={"workflow": workflow.name, "step": step.name},
                )
                return self._format_state(state)

            state.completed_steps.append(step.name)
            logger.info(
                "workflow.step.finish",
                extra={"workflow": workflow.name, "step": step.name},
            )

        state.status = WorkflowStatus.SUCCEEDED
        logger.info("workflow.finish", extra={"workflow": workflow.name})
        return self._format_state(state)

    @staticmethod
    def _format_state(state: WorkflowExecutionState) -> str:
        lines = [
            f"Workflow '{state.workflow_name}' finished with status: {state.status.value}",
            f"Completed steps: {', '.join(state.completed_steps) or 'none'}",
        ]
        if state.failed_step:
            lines.append(f"Failed step: {state.failed_step}")
        if state.observations:
            lines.append("Observations:")
            lines.extend(f"- {observation}" for observation in state.observations)
        return "\n".join(lines)

    def _register_defaults(self) -> None:
        self.register(
            Workflow(
                name="daily_market_check",
                description="Basic market review workflow skeleton.",
                steps=[
                    WorkflowStep(
                        name="capture_context",
                        instruction="Capture the current desktop state.",
                        intent="screenshot",
                    ),
                    WorkflowStep(
                        name="prepare_market_summary",
                        instruction="Prepare a basic market analysis note.",
                        intent="desktop",
                        payload="Prepare a concise market summary from visible context.",
                    ),
                    WorkflowStep(
                        name="show_memory",
                        instruction="Show recent context remembered by the agent.",
                        intent="memory",
                    ),
                ],
            )
        )
        self.register(
            Workflow(
                name="browser_research_check",
                description="Open a web page and store a short research reminder.",
                steps=[
                    WorkflowStep(
                        name="open_example",
                        instruction="Open example.com as a browser automation smoke test.",
                        intent="browser",
                        payload="https://example.com",
                    ),
                    WorkflowStep(
                        name="remember_review",
                        instruction="Remember that browser research was checked.",
                        intent="remember",
                        payload="Browser research workflow was checked.",
                    ),
                ],
            )
        )
        self.register(
            Workflow(
                name="financial_research_check",
                description="Search Google Finance, summarize market news, and capture a chart screenshot.",
                steps=[
                    WorkflowStep(
                        name="search_tesla_stock",
                        instruction="Search Tesla stock on Google Finance.",
                        intent="browser",
                        payload="google finance Tesla stock",
                    ),
                    WorkflowStep(
                        name="summarize_financial_news",
                        instruction="Summarize current financial news.",
                        intent="browser",
                        payload="summarize financial news",
                    ),
                    WorkflowStep(
                        name="capture_tesla_chart",
                        instruction="Capture a Tesla chart screenshot.",
                        intent="browser",
                        payload="capture chart screenshot for Tesla stock",
                    ),
                ],
            )
        )

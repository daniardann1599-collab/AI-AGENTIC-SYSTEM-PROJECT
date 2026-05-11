import logging

from mac_ai_agent.agent.command_parser import CommandParser
from mac_ai_agent.agent.react_engine import ReactEngine
from mac_ai_agent.agent.task_queue import TaskQueue
from mac_ai_agent.core.config import AppConfig
from mac_ai_agent.core.events import AgentResult, AgentTask, TaskStatus
from mac_ai_agent.core.security import SecurityManager
from mac_ai_agent.memory.memory_manager import MemoryManager


logger = logging.getLogger(__name__)


class AgentController:
    def __init__(
        self,
        config: AppConfig,
        memory: MemoryManager,
    ) -> None:
        self.config = config
        self.memory = memory
        self.max_tasks_per_request = config.max_tasks_per_request
        self.parser = CommandParser()
        self.security = SecurityManager()
        self.pending_confirmations: dict[str, str] = {}
        self.react_engine = ReactEngine(
            config=config,
            memory=memory,
            max_iterations=config.max_react_iterations,
        )
        self.task_queue = TaskQueue()

    def handle_user_command(self, raw_text: str) -> AgentResult:
        logger.info("agent.intake", extra={"raw_text": raw_text})
        self.memory.add_conversation_message("user", raw_text)

        if raw_text.strip().lower() in {
            "stop",
            "cancel",
            "interrupt",
            "stop workflow",
            "cancel workflow",
            "/stop",
            "/cancel",
            "/interrupt",
        }:
            self.task_queue.clear()
            self.pending_confirmations.clear()
            result = AgentResult(
                command_id="workflow-interrupt",
                success=True,
                message="Interrupted pending workflow actions and cleared pending confirmations.",
                data={"interrupted": True},
            )
            self.memory.log_recent_action(result.command_id, "workflow_interrupt", result.message, True)
            self.memory.add_conversation_message("assistant", result.message, result.command_id)
            return result

        confirmation_id = self.security.parse_confirmation(raw_text)
        if confirmation_id:
            confirmed_command = self.pending_confirmations.pop(confirmation_id, None)
            if confirmed_command is None:
                result = AgentResult(
                    command_id="confirmation",
                    success=False,
                    message=f"No pending command found for confirmation ID: {confirmation_id}",
                    data={"confirmation_id": confirmation_id},
                )
                self.memory.add_conversation_message("assistant", result.message, result.command_id)
                return result
            logger.info("security.confirmed", extra={"confirmation_id": confirmation_id})
            return self._execute_confirmed_command(confirmed_command)

        security_decision = self.security.validate_user_command(raw_text)
        if security_decision.blocked:
            result = AgentResult(
                command_id="security-block",
                success=False,
                message=f"Blocked by safety policy: {security_decision.reason}",
                data={"matched_rules": security_decision.matched_rules},
            )
            self.memory.log_recent_action("security-block", "security_block", result.message, False)
            self.memory.add_conversation_message("assistant", result.message, result.command_id)
            return result

        if security_decision.requires_confirmation and security_decision.confirmation_id:
            self.pending_confirmations[security_decision.confirmation_id] = raw_text
            message = self.security.confirmation_prompt(raw_text, security_decision)
            result = AgentResult(
                command_id=security_decision.confirmation_id,
                success=False,
                message=message,
                data={
                    "confirmation_required": True,
                    "confirmation_id": security_decision.confirmation_id,
                    "matched_rules": security_decision.matched_rules,
                },
            )
            self.memory.log_recent_action(result.command_id, "confirmation_required", message, False)
            self.memory.add_conversation_message("assistant", result.message, result.command_id)
            return result

        return self._execute_confirmed_command(raw_text)

    def _execute_confirmed_command(self, raw_text: str) -> AgentResult:
        commands = self.parser.parse_many(raw_text)
        if len(commands) > self.max_tasks_per_request:
            result = AgentResult(
                command_id=commands[0].command_id,
                success=False,
                message=f"Request has {len(commands)} steps. Limit is {self.max_tasks_per_request}.",
            )
            self.memory.add_conversation_message("assistant", result.message, result.command_id)
            return result

        for command in commands:
            self.task_queue.add(AgentTask(command=command))

        completed_tasks = self._drain_queue()
        result = self._combine_results(completed_tasks)
        self.memory.add_conversation_message("assistant", result.message, result.command_id)
        return result

    def _drain_queue(self) -> list[AgentTask]:
        completed: list[AgentTask] = []

        while len(self.task_queue) > 0:
            task = self.task_queue.pop_next()
            if task is None:
                break

            task.status = TaskStatus.RUNNING
            logger.info(
                "agent.task.start",
                extra={
                    "task_id": task.task_id,
                    "command_id": task.command.command_id,
                    "intent": task.command.intent,
                    "payload": task.command.payload,
                },
            )

            self.memory.log_task_start(task)
            result = self.react_engine.run(task)
            task.result = result
            task.status = TaskStatus.SUCCEEDED if result.success else TaskStatus.FAILED
            self.memory.log_task_finish(task)
            self.memory.remember_result(task.command, result)
            completed.append(task)

            logger.info(
                "agent.task.finish",
                extra={
                    "task_id": task.task_id,
                    "status": task.status.value,
                    "success": result.success,
                },
            )

            if not result.success:
                logger.warning("agent.sequence.stop_on_failure", extra={"task_id": task.task_id})
                break

        return completed

    @staticmethod
    def _combine_results(tasks: list[AgentTask]) -> AgentResult:
        if not tasks:
            return AgentResult(command_id="no-command", success=False, message="No task was created.")

        success = all(task.result is not None and task.result.success for task in tasks)
        messages = []
        trace_lines = []
        task_results = []

        for index, task in enumerate(tasks, start=1):
            result_message = task.result.message if task.result else "No result."
            messages.append(f"{index}. [{task.status.value}] {result_message}")
            task_results.append(
                {
                    "status": task.status.value,
                    "intent": task.command.intent,
                    "message": result_message,
                    "data": task.result.data if task.result else {},
                }
            )
            for trace in task.traces:
                trace_lines.append(
                    f"{index}.{trace.phase}: plan={trace.plan}; action={trace.action}; "
                    f"observation={trace.observation}; verified={trace.verified}"
                )

        return AgentResult(
            command_id=tasks[0].command.command_id,
            success=success,
            message="\n".join(messages),
            data={
                "task_count": len(tasks),
                "traces": trace_lines,
                "task_results": task_results,
                **(tasks[-1].result.data if tasks[-1].result else {}),
            },
        )

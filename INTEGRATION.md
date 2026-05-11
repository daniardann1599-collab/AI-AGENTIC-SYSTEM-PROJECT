# Integration Guide

## Startup Entrypoint

Run the full desktop agent with:

```bash
python scripts/run_app.py
```

Startup flow:

```text
scripts/run_app.py
  -> mac_ai_agent.app.main()
  -> AppConfig.from_env()
  -> configure_logging()
  -> SQLiteDatabase.initialize()
  -> MemoryManager
  -> AgentController
  -> ReactEngine
  -> ToolRegistry + subsystem construction
  -> MainWindow
  -> Qt event loop
```

If a subsystem cannot load, the app keeps launching in degraded mode and reports warnings in the UI chat/log panels.

## Dependency Flow

```text
PyQt6 UI
  -> CommandWorker in QThread
  -> AgentController
  -> CommandParser
  -> TaskQueue
  -> ReactEngine
  -> ToolRegistry
  -> automation / vision / browser / finance / memory / workflows
```

Backend modules do not import UI modules. UI modules call the controller through a worker signal-slot boundary.

## Connected Subsystems

- UI: `mac_ai_agent.ui.main_window.MainWindow`
- Controller: `mac_ai_agent.agent.controller.AgentController`
- ReAct loop: `mac_ai_agent.agent.react_engine.ReactEngine`
- Desktop automation: `mac_ai_agent.automation.engine.AutomationEngine`
- OCR and screen analysis: `mac_ai_agent.vision`
- Browser automation: `mac_ai_agent.browser`
- SQLite memory: `mac_ai_agent.memory` + `mac_ai_agent.storage`
- Logging: `mac_ai_agent.core.logging_config` + UI `QtLogHandler`
- Shared runtime state: `mac_ai_agent.core.runtime.RuntimeState`
- Security layer: `mac_ai_agent.core.security.SecurityManager`

## Command Pipeline

```text
User command in UI
  -> CommandInput.command_submitted
  -> MainWindow._run_command()
  -> CommandWorker.run()
  -> AgentController.handle_user_command()
  -> SecurityManager validation / confirmation
  -> CommandParser.parse_many()
  -> TaskQueue
  -> ReactEngine.run()
  -> selected registered tool
  -> AgentResult
  -> UI response, workflow monitor, debug console, screenshot preview, logs
```

## Persistent Memory

SQLite persistence is initialized at startup by `SQLiteDatabase.initialize()`.

Stored context:

```text
conversations              session metadata
conversation_messages      user and assistant messages
agent_events               command-level outcomes
memory_records             lightweight key/value memories
task_logs                  task start/finish/status/data
workflow_runs              workflow execution history
screenshot_references      screenshot and chart image paths
recent_actions             recent tool/action summaries
```

Retrieval helpers live in `MemoryManager`:

```text
conversation_history()
recent_actions()
workflow_history()
screenshot_history()
task_history()
context_snapshot()
```

Use `show memories` or `/memory` in the UI to inspect the current persistent context snapshot.

## Working Examples

```text
/tools
remember this project is modular
show memories
analyze screen
extract text
active window screenshot
open Safari
click 400 300
/browser https://example.com
search Tesla stock
summarize financial news
capture chart screenshot for Tesla
/finance summary data/market.csv
/finance chart data/screenshots/chart.png
/finance portfolio data/portfolio.txt
/finance dashboard data/dashboard.png
/workflow daily_market_check
/workflow financial_research_check
/interrupt
```

## Safety Flow

```text
raw user command
  -> forbidden command scan
  -> app whitelist check
  -> dangerous desktop action check
  -> confirmation prompt when needed
  -> task execution only after allow/confirm
```

Lower-level protection:

```text
AutomationEngine validates parsed actions
AppleScriptRunner validates script text
SecurityManager.safe_subprocess_run allows only osascript without shell=True
Task queue stops on the first failed or blocked action
```

Use `/interrupt`, `stop`, or `cancel` to clear pending workflow actions and pending confirmations.

## Debugging Recommendations

1. Start with `/tools` to verify controller, parser, ReAct loop, tool registry, SQLite memory, and UI response flow.
2. Use `remember test` then `show memories` to verify SQLite writes and reads.
3. Use `/browser https://example.com` to verify Playwright availability.
4. Use `active window screenshot` to verify macOS Screen Recording permission.
5. Use `open Safari` or `click 400 300` to verify Accessibility permission.
6. Use `extract text` to verify screenshot capture, Pillow/OpenCV preprocessing, and Tesseract.
7. Use `/finance summary data/market.csv` to verify pandas-backed indicator summaries.
8. Use `/finance portfolio data/portfolio.txt` to verify financial OCR/text parsing without live market claims.
9. Check `logs/agent.log` and the UI Action Log Console for structured subsystem errors.
10. If the UI opens but actions fail, the app is in degraded mode; install or grant permissions for the failed subsystem and restart.

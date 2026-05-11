# Project Structure

# Project Structure

```text
src/mac_ai_agent/
├─ agent/
│  ├─ action_planner.py       # LLM-driven multi-step task planning
│  ├─ controller.py           # Main orchestration and UI integration
│  ├─ intent_interpreter.py   # Intent classification via Ollama
│  ├─ observation_manager.py  # Screen state feedback summarization
│  ├─ react_engine.py         # Autonomous ReAct execution loop
│  ├─ recovery_manager.py     # Failure handling and retry logic
│  ├─ reflection_engine.py    # LLM-based outcome verification
│  ├─ task_queue.py           # Ordered command execution queue
│  └─ tool_registry.py        # System tool management
├─ automation/
│  ├─ command_parser.py       # Natural language command to tool mapping
│  ├─ desktop.py              # macOS AppleScript & PyAutoGUI bridge
│  └─ engine.py               # Desktop automation orchestrator
├─ browser/
│  ├─ manager.py              # Playwright browser orchestration
│  └─ browser_automation.py   # Web search and analysis tools
├─ vision/
│  ├─ ocr.py                  # Tesseract-powered text recognition
│  ├─ screen_analysis.py      # UI element and layout detection
│  ├─ screenshot.py           # macOS screen capture service
│  └─ vision_manager.py       # Consolidated OCR-to-LLM bridge
├─ core/
│  ├─ config.py               # Environment and app configuration
│  ├─ events.py               # Shared data models (Command, Result, Task)
│  └─ security.py             # Neutralized security validation layer
├─ memory/
│  └─ memory_manager.py       # Persistent SQLite memory management
├─ llm/
│  └─ ollama_client.py        # Ollama llama3.2:3b integration
└─ ui/
    └─ main_window.py         # PyQt6 desktop interface
```

### Autonomous Architecture
The system follows a strict hierarchical planning and execution flow:
1. **Intake**: `AgentController` receives user natural language.
2. **Intent**: `IntentInterpreter` classifies the goal (e.g., browser vs desktop).
3. **Plan**: `ActionPlanner` generates a multi-step `ExecutionPlan` with reasoning.
4. **Execute**: `ReactEngine` runs the plan through a **Think-Act-Observe-Reflect** loop.
5. **Observe**: `ObservationManager` summarizes the screen state after each action.
6. **Reflect**: `ReflectionEngine` verifies if the action succeeded or the goal is met.
7. **Recover**: `RecoveryManager` handles failures with retries, clarfications, or fallbacks.

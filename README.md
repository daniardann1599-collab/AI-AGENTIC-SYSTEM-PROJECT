# Autonomous macOS AI Desktop Agent

![Project Status: Completed](https://img.shields.io/badge/Status-Completed-success)
![Platform: macOS](https://img.shields.io/badge/Platform-macOS-lightgrey)
![Python: 3.11](https://img.shields.io/badge/Python-3.11-blue)

## Project Overview

The Autonomous macOS AI Desktop Agent is a modular, local-first application designed to act as an intelligent operator for your Mac. Built as a university-level project, it provides a minimal yet robust architecture for autonomous task execution, desktop automation, screen analysis (OCR), browser interaction, and simple financial intelligence.

The application features a sleek PyQt6 dark-mode interface that bridges user commands to a backend ReAct (Reason, Plan, Act, Observe, Verify) execution engine. It is strictly local, ensuring data privacy and maintaining strong safety guardrails against destructive system actions.

## Architecture Explanation

The project is built on a clean, decoupled architecture:

- **UI Layer (PyQt6):** A responsive, multi-panel dark console containing chat, command input, response preview, workflow monitors, and logs. It operates independently of the backend.
- **Agent Controller & ReAct Engine:** The brain of the operation. Parses natural language and slash commands, enqueues tasks, and executes them through the `REASON -> PLAN -> ACT -> OBSERVE -> VERIFY` loop.
- **Tool Registry:** A modular plugin system where capabilities (screenshot, OCR, browser control, finance analysis) are registered and dispatched.
- **Storage & Memory:** SQLite-backed memory manager that persists conversational context, task history, workflow runs, and application state.
- **Subsystems:**
  - `automation`: Wraps PyAutoGUI, pynput, and safe AppleScript for mouse/keyboard control.
  - `browser`: Playwright-based headless browser automation and extraction.
  - `vision`: OpenCV and Tesseract OCR for screen understanding.
  - `finance`: MetaTrader CSV parsing, dashboard analysis, and cautious market summaries.

**Data Flow:**
`UI -> QThread Worker -> Agent Controller -> Command Parser -> Task Queue -> ReAct Engine -> Tool Execution -> SQLite Persistence -> UI Update`

## Screenshots

*(Note: Replace placeholder links with actual screenshots in your final submission)*

- **Main Operator Console:** `[Insert Screenshot: Operator Console with Chat and Log Panels]`
- **Workflow Monitor:** `[Insert Screenshot: ReAct Loop tracing an active task]`
- **Vision Analysis:** `[Insert Screenshot: Screen OCR extraction and preview]`

## Installation Instructions & Setup Guide

### Prerequisites
- macOS (Accessibility and Screen Recording permissions required)
- Python 3.11+
- Tesseract OCR (`brew install tesseract`)

### Step-by-Step Setup
1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd "AI AGENTIC SYSTEM PROJECT"
   ```
2. **Create and activate a virtual environment:**
   ```bash
   python3.11 -m venv .venv
   source .venv/bin/activate
   ```
3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
4. **Install Playwright browsers:**
   ```bash
   playwright install
   ```
5. **Configure Environment:**
   ```bash
   cp .env.example .env
   # Edit .env to adjust local paths if necessary
   ```
6. **Run the Application:**
   ```bash
   python scripts/run_app.py
   # Or using module execution:
   # python -m mac_ai_agent
   ```

### Permissions
Upon first run, macOS will prompt you to grant Accessibility (for mouse/keyboard) and Screen Recording (for screenshots/OCR) permissions to your terminal or Python executable.

## Command & Workflow Examples

### General & Vision Commands
- `screenshot`
- `active window screenshot`
- `analyze screen`
- `extract text region 100 100 400 200`
- `take a screenshot then show memories`

### Desktop Automation (Requires Confirmation)
- `open Safari`
- `click 400 300`
- `type hello from the agent`
- `scroll down 5`

### System & Browser Workflows
- `/tools` (List available capabilities)
- `/memory` (Show recent persistent context)
- `/browser https://example.com`
- `search Tesla stock`

### Finance Examples
- `/finance summary data/market.csv`
- `/finance chart data/screenshots/chart.png`

## Security & Safety Explanation

Security is built-in by design to prevent runaway automation and system damage:
- **Confirmation Prompts:** Dangerous desktop actions (clicks, types, keypresses) require manual user confirmation via UI.
- **Application Whitelist:** Only predefined safe applications can be launched via automation.
- **Command Blocking:** Shell-like destructive commands (`rm -rf`, `sudo`, `shutdown`) are aggressively blocked.
- **Safe Subprocesses:** AppleScript execution is limited to safe `osascript` calls; shell execution inside AppleScript is forbidden.
- **Interrupt Mechanism:** Users can halt the task queue instantly with `/interrupt`, `stop`, or `cancel`.

## Limitations

- **No Active LLM Integration:** The current scaffold implements the practical ReAct loop, parsing, and execution. It does *not* include active network calls to an LLM (like OpenAI or local Ollama) out of the box, meaning complex reasoning relies on predefined heuristics and parsing rules rather than dynamic inference.
- **macOS Exclusive:** Desktop automation leverages AppleScript and macOS-specific paths, making it incompatible with Windows/Linux.
- **Static Coordinate Automation:** Absolute coordinate clicking (e.g., `click 400 300`) can be brittle and fail if UI layouts change or screen resolutions differ.

## AI Assistance Disclosure

This project was developed with the assistance of Artificial Intelligence tools (including large language models and autonomous coding agents) for architecture design, boilerplate generation, documentation drafting, and debugging complex signal-slot Qt interactions. All AI-generated code has been reviewed, tested, and integrated manually to ensure functional completeness, security, and architectural integrity.

## Demo Walkthrough

Use this guide to demonstrate the project for your university submission.

**Preparation:**
1. Ensure the application is running: `python scripts/run_app.py`.
2. Clear previous logs/memories if a clean slate is desired (delete or backup the SQLite DB file).

**Step 1: Introduction & UI Walkthrough (1 minute)**
- Show the dark-mode PyQt6 UI.
- Highlight the Chat Panel, Debug Console, and Action Log.
- Run `/tools` to demonstrate the tool registry and ReAct engine response.

**Step 2: Vision & OCR Demonstration (2 minutes)**
- Open a text-heavy application (e.g., a website or document) in the background.
- Command: `active window screenshot`. Show the image preview in the UI.
- Command: `extract text`. Show the agent performing OCR on the screenshot and displaying parsed text.

**Step 3: Desktop Automation & Safety (2 minutes)**
- Command: `open Safari`.
- Explain the **Security layer** when the agent asks for confirmation.
- Input: `confirm <id>` and watch Safari open.
- Try a blocked command: `sudo rm -rf /`. Show how the security layer immediately rejects it.

**Step 4: Browser Automation & Memory (2 minutes)**
- Command: `/browser https://en.wikipedia.org/wiki/Artificial_intelligence`.
- The agent should navigate headlessly. Next, run `/page-text https://en.wikipedia.org/wiki/Artificial_intelligence` (or equivalent parsing tool).
- Command: `/memory` or `show memories` to prove the agent persistently saved the session's context into the SQLite database.

**Step 5: Wrap-up & Architecture Review (1 minute)**
- Briefly show the codebase (`src/mac_ai_agent/app.py`, `src/mac_ai_agent/agent/react_engine.py`, `src/mac_ai_agent/core/security.py`) to highlight the modular design and clean architecture.
- Reiterate the safety boundaries and local execution.

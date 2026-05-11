# Project Structure

```
ai_agent/
├─ app/
│  ├─ __init__.py
│  ├─ main.py                # entry point
│  ├─ config.py              # loads .env
│  ├─ logging/
│  │   ├─ __init__.py
│  │   └─ logger.py          # central logger setup
│  ├─ utils/
│  │   ├─ __init__.py
│  │   └─ shared_state.py    # thread‑safe shared state
│  ├─ db/
│  │   ├─ __init__.py
│  │   └─ memory.py          # SQLite wrapper for short‑term memory
│  ├─ ocr/
│  │   ├─ __init__.py
│  │   └─ ocr_engine.py      # OpenCV + Tesseract OCR
│  ├─ screenshot/
│  │   ├─ __init__.py
│  │   └─ manager.py         # periodic screenshot capture
│  ├─ automation/
│  │   ├─ __init__.py
│  │   ├─ command_parser.py   # parses LLM output into actions
│  │   ├─ pyautogui_engine.py# UI automation via PyAutoGUI
│  │   └─ playwright_engine.py# Web automation via Playwright
│  ├─ agent/
│  │   ├─ __init__.py
│  │   ├─ react.py            # ReAct loop implementation
│  │   └─ controller.py       # glue between UI, ReAct and automation
│  └─ ui/
│      ├─ __init__.py
│      └─ main_window.py      # PyQt6 main window
├─ .env                         # environment variables (example provided)
├─ requirements.txt
└─ README.md
```

*All modules are deliberately lightweight, use type hints, and share a single `SharedState` instance. The `controller` runs the ReAct loop in a background thread while the UI stays responsive.*

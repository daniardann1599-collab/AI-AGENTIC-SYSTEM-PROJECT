import sys
from pathlib import Path

from .logging.logger import setup_logger
from .utils.shared_state import SharedState
from .ui.main_window import MainWindow
from .agent.controller import AgentController


def main() -> None:
    """Application entry point.

    - Initialise logger
    - Create a shared state instance that is passed to all components
    - Initialise the Qt application and main window
    - Start the AgentController in a background thread
    - Enter the Qt event loop
    """
    # Ensure the project root is on sys.path for imports when running directly
    project_root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(project_root))

    logger = setup_logger()
    logger.info("Starting AI desktop agent")

    state = SharedState()
    # Store logger and state for global access if needed
    state.set("logger", logger)
    state.set("shared_state", state)

    # Initialise Qt UI
    from PyQt6.QtWidgets import QApplication
    app = QApplication(sys.argv)
    window = MainWindow(state)
    window.show()

    # Start the ReAct controller (runs in its own thread)
    controller = AgentController(state)
    controller.start()

    # Run the Qt event loop; on exit we stop the controller
    exit_code = app.exec()
    controller.stop()
    logger.info("Application shutdown complete")
    sys.exit(exit_code)


if __name__ == "__main__":
    main()

from PyQt6.QtWidgets import QVBoxLayout, QTextEdit, QWidget, QLabel
from PyQt6.QtGui import QFont

class ReasoningPanel(QWidget):
    """
    Displays the AI agent's internal reasoning, planning, and observations.
    """

    def __init__(self) -> None:
        super().__init__()
        self.layout = QVBoxLayout()
        self.layout.setContentsMargins(0, 0, 0, 0)
        
        self.header = QLabel("AI Reasoning Trace")
        self.header.setObjectName("PanelHeader")
        
        self.text_area = QTextEdit()
        self.text_area.setReadOnly(True)
        self.text_area.setPlaceholderText("Autonomous reasoning will appear here during task execution...")
        
        # Use a monospace font for structured data
        mono_font = QFont("Menlo")
        if not mono_font.exactMatch():
            mono_font = QFont("Courier New")
        mono_font.setPointSize(12)
        self.text_area.setFont(mono_font)
        
        self.layout.addWidget(self.text_area)
        self.setLayout(self.layout)

    def update_from_result_data(self, data: dict) -> None:
        """
        Populates the text area with formatted reasoning and traces.
        """
        if not data:
            return
            
        content = []
        
        # 1. Global Plan Reasoning
        if "plan_reasoning" in data:
            content.append("### Global Execution Plan Reasoning")
            for reason in data["plan_reasoning"]:
                content.append(f"→ {reason}")
            content.append("")
            
        # 2. Detailed Traces per Task
        task_results = data.get("task_results", [])
        for i, task in enumerate(task_results, start=1):
            content.append(f"### Task {i}: {task.get('intent', 'unknown').upper()}")
            content.append(f"Status: {task.get('status', 'N/A')}")
            
            traces = task.get("traces", [])
            for trace in traces:
                phase = trace.get("phase", "step")
                content.append(f"\n[{phase.upper()}]")
                if trace.get("thought"):
                    content.append(f"  THOUGHT: {trace['thought']}")
                if trace.get("plan"):
                    content.append(f"  PLAN:    {trace['plan']}")
                if trace.get("observation"):
                    obs = trace['observation']
                    # Truncate long observations
                    if len(obs) > 300:
                        obs = obs[:297] + "..."
                    content.append(f"  OBSERVE: {obs}")
                content.append(f"  VERIFIED: {'✅' if trace.get('verified') else '❌'}")
            
            content.append("-" * 40)
            
        self.text_area.setPlainText("\n".join(content))

    def clear(self) -> None:
        self.text_area.clear()

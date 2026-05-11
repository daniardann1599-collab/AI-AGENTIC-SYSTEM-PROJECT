from typing import Any

from PyQt6.QtWidgets import QHeaderView, QTableWidget, QTableWidgetItem


class WorkflowMonitor(QTableWidget):
    def __init__(self) -> None:
        super().__init__(0, 4)
        self.setHorizontalHeaderLabels(["Step", "Phase", "Action", "Verified"])
        self.verticalHeader().setVisible(False)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

    def update_from_result_data(self, data: dict[str, Any]) -> None:
        traces = data.get("traces") or []
        if not traces and "trace" in data:
            traces = [data["trace"]]

        self.setRowCount(0)
        for index, trace in enumerate(traces, start=1):
            if isinstance(trace, str):
                phase = trace
                action = ""
                verified = ""
            elif isinstance(trace, dict):
                phase = str(trace.get("phase", ""))
                action = str(trace.get("action", ""))
                verified = str(trace.get("verified", ""))
            else:
                phase = str(trace)
                action = ""
                verified = ""
            self._add_row(str(index), phase, action, verified)

    def _add_row(self, step: str, phase: str, action: str, verified: str) -> None:
        row = self.rowCount()
        self.insertRow(row)
        for column, value in enumerate([step, phase, action, verified]):
            self.setItem(row, column, QTableWidgetItem(value))

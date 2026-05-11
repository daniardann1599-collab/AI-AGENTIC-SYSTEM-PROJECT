from __future__ import annotations

import logging
from pathlib import Path

from mac_ai_agent.finance.models import ChartImageAnalysis, FinanceAssumption, FinanceObservation, PriceLevel

try:
    import cv2
except Exception as exc:
    cv2 = None
    CV2_IMPORT_ERROR = exc
else:
    CV2_IMPORT_ERROR = None

try:
    import numpy as np
except Exception:
    np = None


logger = logging.getLogger(__name__)


class ChartImageAnalyzer:
    def analyze(self, image_path: Path) -> ChartImageAnalysis:
        if not image_path.exists():
            raise FileNotFoundError(f"Chart screenshot not found: {image_path}")

        if cv2 is None or np is None:
            return ChartImageAnalysis(
                image_path=image_path,
                trend="unavailable",
                support_levels=[],
                resistance_levels=[],
                observations=[FinanceObservation("chart_analysis", f"OpenCV unavailable: {CV2_IMPORT_ERROR}", "runtime")],
                assumptions=[FinanceAssumption("Chart image analysis could not run without OpenCV/NumPy.", 1.0)],
            )

        logger.info("finance.chart.analyze", extra={"path": str(image_path)})
        image = cv2.imread(str(image_path))
        if image is None:
            raise ValueError(f"OpenCV could not read chart image: {image_path}")

        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 60, 180)
        lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=80, minLineLength=60, maxLineGap=10)

        trend = "unclear"
        horizontal_levels: list[int] = []
        angled_slopes: list[float] = []
        if lines is not None:
            for x1, y1, x2, y2 in lines[:, 0]:
                dx = x2 - x1
                dy = y2 - y1
                if abs(dy) <= 4 and abs(dx) > 80:
                    horizontal_levels.append(int((y1 + y2) / 2))
                elif abs(dx) > 40 and abs(dy) > 8:
                    angled_slopes.append(dy / dx)

        if angled_slopes:
            median_slope = float(np.median(angled_slopes))
            if median_slope < -0.08:
                trend = "upward visual slope"
            elif median_slope > 0.08:
                trend = "downward visual slope"
            else:
                trend = "mostly sideways visual slope"

        height = gray.shape[0]
        unique_levels = sorted(set(self._cluster_levels(horizontal_levels)))
        support = [
            PriceLevel("visual_support", None, f"horizontal pixel band near y={y}")
            for y in unique_levels[-2:]
        ]
        resistance = [
            PriceLevel("visual_resistance", None, f"horizontal pixel band near y={y}")
            for y in unique_levels[:2]
        ]

        observations = [
            FinanceObservation("image_size", f"{gray.shape[1]}x{height}", "chart screenshot"),
            FinanceObservation("detected_lines", str(0 if lines is None else len(lines)), "OpenCV HoughLinesP"),
            FinanceObservation("visual_trend", trend, "chart screenshot heuristic"),
        ]
        assumptions = [
            FinanceAssumption("Pixel-level trend and support/resistance are approximate because chart axes are not mapped to prices.", 0.65),
            FinanceAssumption("This screenshot analysis is descriptive and should be confirmed with source market data.", 0.9),
        ]

        return ChartImageAnalysis(
            image_path=image_path,
            trend=trend,
            support_levels=support,
            resistance_levels=resistance,
            observations=observations,
            assumptions=assumptions,
        )

    @staticmethod
    def _cluster_levels(levels: list[int], tolerance: int = 8) -> list[int]:
        if not levels:
            return []
        clusters: list[list[int]] = []
        for level in sorted(levels):
            if not clusters or abs(clusters[-1][-1] - level) > tolerance:
                clusters.append([level])
            else:
                clusters[-1].append(level)
        return [int(sum(cluster) / len(cluster)) for cluster in clusters if len(cluster) >= 2]

from __future__ import annotations

import logging
from pathlib import Path

try:
    from PIL import Image
except Exception as exc:
    Image = None
    PIL_IMPORT_ERROR = exc
else:
    PIL_IMPORT_ERROR = None

try:
    import pytesseract
    from pytesseract import Output
except Exception as exc:
    pytesseract = None
    Output = None
    PYTESSERACT_IMPORT_ERROR = exc
else:
    PYTESSERACT_IMPORT_ERROR = None

from mac_ai_agent.vision.models import ImageRegion, OCRBox, OCRResult
from mac_ai_agent.vision.preprocessing import ImagePreprocessor


logger = logging.getLogger(__name__)


class OCREngine:
    def __init__(
        self,
        tesseract_cmd: str | None = None,
        preprocessor: ImagePreprocessor | None = None,
    ) -> None:
        self.startup_error: str | None = None
        if pytesseract is None:
            self.startup_error = f"OCR unavailable: {PYTESSERACT_IMPORT_ERROR}"
            logger.warning("vision.ocr.degraded", extra={"error": self.startup_error})
        elif tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
        self.preprocessor = preprocessor or ImagePreprocessor()

    def extract_text(
        self,
        image_path: Path,
        preprocess: bool = True,
        language: str = "eng",
    ) -> OCRResult:
        if not image_path.exists():
            raise FileNotFoundError(f"OCR image not found: {image_path}")
        if Image is None:
            raise RuntimeError(f"OCR image loading is unavailable: {PIL_IMPORT_ERROR}")
        if pytesseract is None or Output is None:
            raise RuntimeError(f"OCR is unavailable: {PYTESSERACT_IMPORT_ERROR}")

        ocr_image_path = image_path
        processed_image_path: Path | None = None
        if preprocess:
            processed_image_path = self.preprocessor.preprocess_for_ocr(image_path)
            ocr_image_path = processed_image_path

        logger.info(
            "vision.ocr.extract",
            extra={"image_path": str(image_path), "preprocess": preprocess},
        )
        with Image.open(ocr_image_path) as image:
            text = pytesseract.image_to_string(image, lang=language).strip()
            raw_data = pytesseract.image_to_data(image, lang=language, output_type=Output.DICT)

        boxes = self._boxes_from_tesseract(raw_data)
        average_confidence = self._average_confidence(boxes)
        return OCRResult(
            image_path=image_path,
            text=text,
            boxes=boxes,
            average_confidence=average_confidence,
            processed_image_path=processed_image_path,
        )

    def extract_region_text(
        self,
        image_path: Path,
        region: ImageRegion,
        output_dir: Path,
    ) -> OCRResult:
        cropped_path = output_dir / f"{image_path.stem}_region_{region.x}_{region.y}_{region.width}_{region.height}.png"
        self.preprocessor.crop_region(
            image_path,
            (region.x, region.y, region.width, region.height),
            cropped_path,
        )
        return self.extract_text(cropped_path)

    def read_text(self, image_path: Path) -> str:
        return self.extract_text(image_path).text

    @staticmethod
    def _boxes_from_tesseract(raw_data: dict[str, list]) -> list[OCRBox]:
        boxes: list[OCRBox] = []
        total = len(raw_data.get("text", []))
        for index in range(total):
            text = str(raw_data["text"][index]).strip()
            if not text:
                continue

            try:
                confidence = float(raw_data["conf"][index])
            except (ValueError, TypeError):
                confidence = -1.0

            if confidence < 0:
                continue

            boxes.append(
                OCRBox(
                    text=text,
                    confidence=confidence,
                    region=ImageRegion(
                        x=int(raw_data["left"][index]),
                        y=int(raw_data["top"][index]),
                        width=int(raw_data["width"][index]),
                        height=int(raw_data["height"][index]),
                    ),
                )
            )
        return boxes

    @staticmethod
    def _average_confidence(boxes: list[OCRBox]) -> float:
        if not boxes:
            return 0.0
        return round(sum(box.confidence for box in boxes) / len(boxes), 2)


OCRReader = OCREngine

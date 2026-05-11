from __future__ import annotations

import logging
from pathlib import Path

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

try:
    from PIL import Image
except Exception as exc:
    Image = None
    PIL_IMPORT_ERROR = exc
else:
    PIL_IMPORT_ERROR = None


logger = logging.getLogger(__name__)


class ImagePreprocessor:
    def preprocess_for_ocr(
        self,
        image_path: Path,
        output_path: Path | None = None,
        upscale: float = 1.5,
    ) -> Path:
        if not image_path.exists():
            raise FileNotFoundError(f"Image not found: {image_path}")

        output_path = output_path or image_path.with_name(f"{image_path.stem}_processed.png")
        output_path.parent.mkdir(parents=True, exist_ok=True)

        if cv2 is None:
            logger.warning("vision.preprocess.degraded", extra={"error": str(CV2_IMPORT_ERROR)})
            if Image is None:
                raise RuntimeError(f"Image preprocessing is unavailable: {PIL_IMPORT_ERROR}")
            with Image.open(image_path) as image:
                image.convert("L").save(output_path)
            return output_path

        logger.info(
            "vision.preprocess.ocr",
            extra={"image_path": str(image_path), "output_path": str(output_path)},
        )
        image = cv2.imread(str(image_path))
        if image is None:
            raise ValueError(f"OpenCV could not read image: {image_path}")

        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        if upscale != 1:
            gray = cv2.resize(
                gray,
                None,
                fx=upscale,
                fy=upscale,
                interpolation=cv2.INTER_CUBIC,
            )

        denoised = cv2.fastNlMeansDenoising(gray, h=12)
        thresholded = cv2.adaptiveThreshold(
            denoised,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            31,
            11,
        )
        cv2.imwrite(str(output_path), thresholded)
        return output_path

    def load_pillow(self, image_path: Path) -> Image.Image:
        if Image is None:
            raise RuntimeError(f"Pillow is unavailable: {PIL_IMPORT_ERROR}")
        return Image.open(image_path)

    @staticmethod
    def read_bgr(image_path: Path):
        if cv2 is None:
            raise RuntimeError(f"OpenCV is unavailable: {CV2_IMPORT_ERROR}")
        image = cv2.imread(str(image_path))
        if image is None:
            raise ValueError(f"OpenCV could not read image: {image_path}")
        return image

    @staticmethod
    def crop_region(image_path: Path, region: tuple[int, int, int, int], output_path: Path) -> Path:
        if Image is None:
            raise RuntimeError(f"Region cropping is unavailable: {PIL_IMPORT_ERROR}")
        image = Image.open(image_path)
        x, y, width, height = region
        cropped = image.crop((x, y, x + width, y + height))
        output_path.parent.mkdir(parents=True, exist_ok=True)
        cropped.save(output_path)
        return output_path

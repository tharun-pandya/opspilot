"""Small OpenCV steps that prepare a scanned work order for OCR."""

import cv2
import numpy as np


def read_image(path: str) -> np.ndarray:
    """Read an image file into memory."""
    image = cv2.imread(path, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"Cannot read image: {path}")
    return image


def to_gray(image: np.ndarray) -> np.ndarray:
    """Convert a colour image to grey."""
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)


def scale_up(gray: np.ndarray) -> np.ndarray:
    """Double the size of narrow images so small text is readable."""
    if gray.shape[1] >= 1000:
        return gray
    return cv2.resize(gray, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)


def denoise(gray: np.ndarray) -> np.ndarray:
    """Remove speckle with a median filter."""
    return cv2.medianBlur(gray, 3)


def deskew(gray: np.ndarray) -> np.ndarray:
    """Rotate back a small tilt measured from the dark pixels."""
    binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV)[1]
    coords = cv2.findNonZero(binary)
    if coords is None:
        return gray
    angle = cv2.minAreaRect(coords)[-1]
    if angle < -45:
        angle += 90
    if abs(angle) >= 5:
        return gray
    center = (gray.shape[1] / 2, gray.shape[0] / 2)
    matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
    return cv2.warpAffine(
        gray, matrix, (gray.shape[1], gray.shape[0]), borderValue=255
    )


def adaptive_threshold(gray: np.ndarray) -> np.ndarray:
    """Turn grey text into clean black and white."""
    return cv2.adaptiveThreshold(
        gray,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        31,
        10,
    )


def preprocess(path: str) -> np.ndarray:
    """Run all preprocessing steps in order."""
    gray = to_gray(read_image(path))
    gray = scale_up(gray)
    gray = denoise(gray)
    gray = deskew(gray)
    return adaptive_threshold(gray)

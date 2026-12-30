"""Bộ tìm bàn tay MediaPipe chạy trên máy, có thể không cài. Không tự tải và không gọi dịch vụ ngoài."""
import io
from importlib.util import find_spec
from pathlib import Path
from PIL import Image, UnidentifiedImageError

MAX_BYTES = 1_000_000
MAX_PIXELS = 2_000_000

class DetectorUnavailable(RuntimeError):
    pass


def ready(model_path):
    return bool(model_path) and Path(model_path).is_file() and find_spec('mediapipe') is not None


def decode_jpeg(data):
    if not data or len(data)>MAX_BYTES:
        raise ValueError('Image size out of range')
    try:
        with Image.open(io.BytesIO(data)) as image:
            if image.format != 'JPEG' or image.width*image.height>MAX_PIXELS or min(image.size)<64:
                raise ValueError('Expected JPEG within size limits')
            image.load()
            return image.convert('RGB')
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ValueError('Invalid image') from exc


def detect(image, model_path):
    if not model_path or not Path(model_path).is_file():
        raise DetectorUnavailable('Model file missing')
    try:
        import mediapipe as mp
        import numpy as np
        from mediapipe.tasks import python
        from mediapipe.tasks.python import vision
        options=vision.HandLandmarkerOptions(
            base_options=python.BaseOptions(model_asset_path=str(model_path)),
            running_mode=vision.RunningMode.IMAGE,num_hands=2,
            min_hand_detection_confidence=.5,min_hand_presence_confidence=.5)
        with vision.HandLandmarker.create_from_options(options) as model:
            result=model.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=np.array(image)))
        return [[(float(p.x),float(p.y)) for p in hand] for hand in result.hand_landmarks]
    except (ImportError, RuntimeError, ValueError, OSError, AttributeError) as exc:
        raise DetectorUnavailable('Detector not ready') from exc

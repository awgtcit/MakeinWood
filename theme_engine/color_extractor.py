"""
MakeinWood — Logo Color Extractor
Extracts dominant colors from a logo using K-Means clustering.
"""
import io
import structlog
from PIL import Image, ImageFilter
import numpy as np
from sklearn.cluster import KMeans

logger = structlog.get_logger(__name__)


def extract_colors(image_input, n_colors: int = 5, quality: int = 10) -> list:
    """
    Extract dominant colors from an image (file path, bytes, or PIL Image).
    
    Returns list of dicts: [{"hex": "#8B6914", "rgb": [139,105,20], "percentage": 0.35}, ...]
    """
    img = _load_image(image_input)
    img = _preprocess(img)

    pixels = np.array(img).reshape(-1, 3)

    # Sample for performance
    if len(pixels) > 10000:
        indices = np.random.choice(len(pixels), 10000, replace=False)
        pixels = pixels[indices]

    kmeans = KMeans(n_clusters=n_colors, n_init=10, random_state=42)
    labels = kmeans.fit_predict(pixels)

    # Calculate percentage for each cluster
    label_counts = np.bincount(labels, minlength=n_colors)
    total = label_counts.sum()

    colors = []
    for i in range(n_colors):
        rgb = kmeans.cluster_centers_[i].astype(int).tolist()
        colors.append({
            "hex": "#{:02X}{:02X}{:02X}".format(*rgb),
            "rgb": rgb,
            "percentage": round(label_counts[i] / total, 4),
        })

    # Sort by percentage descending
    colors.sort(key=lambda c: c["percentage"], reverse=True)

    logger.info("colors_extracted", count=len(colors), dominant=colors[0]["hex"])
    return colors


def _load_image(image_input) -> Image.Image:
    """Load image from path, bytes, or PIL Image."""
    if isinstance(image_input, Image.Image):
        return image_input
    if isinstance(image_input, bytes):
        return Image.open(io.BytesIO(image_input))
    return Image.open(image_input)


def _preprocess(img: Image.Image) -> Image.Image:
    """Resize and convert for analysis."""
    img = img.convert("RGB")
    # Resize to max 400px on longest side for speed
    max_size = 400
    if max(img.size) > max_size:
        ratio = max_size / max(img.size)
        new_size = (int(img.size[0] * ratio), int(img.size[1] * ratio))
        img = img.resize(new_size, Image.LANCZOS)
    # Slight blur to reduce noise
    img = img.filter(ImageFilter.GaussianBlur(radius=1))
    return img

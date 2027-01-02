import mimetypes
from datetime import datetime
from pathlib import Path
from typing import Any

from PIL import ExifTags, Image
from pillow_heif import register_heif_opener
from tqdm import tqdm

from src.constants.file_constants import UNCATEGORIZED_ALBUM

# Add some unsuported mimetypes into the recognized formats
mimetypes.add_type("image/heic", ".heic")
mimetypes.add_type("image/heif", ".heif")
# Register heif opener for pillow
register_heif_opener()


def is_image(directory: Path, file: str) -> bool:
    full_path = directory.joinpath(file)

    # If not a file immediatelly return
    if not full_path.is_file():
        return False

    mimetypes_guess = mimetypes.guess_type(full_path)
    first_guess = mimetypes_guess[0]
    if not first_guess:
        return False

    return first_guess.startswith("image")


def get_image_exif(image: Image.Image) -> dict[str, Any]:
    image_full_exif = image.getexif()
    image_treated_exif = {}

    for key, value in image_full_exif.items():
        # if key is not recognized
        if key not in ExifTags.TAGS:
            continue

        treated_key = ExifTags.TAGS[key]
        image_treated_exif[treated_key] = value

    return image_treated_exif


def parse_image_datetime(image_datetime_str: str) -> datetime:
    for fmt in ("%Y:%m:%d %H:%M:%S", "%Y-%m-%dT%H:%M:%SGMT"):
        try:
            return datetime.strptime(image_datetime_str, fmt)
        except ValueError:
            continue
    raise ValueError(f"Unrecognized date format: {image_datetime_str}")


def group_images(images: list[str]) -> dict[str, list[str]]:
    images_grouped: dict[str, list[str]] = {}

    progress_bar_images = tqdm(images, desc="Processing images", leave=False)
    for image_filepath in progress_bar_images:
        try:
            image = Image.open(image_filepath)
            image_exif = get_image_exif(image)
        except Exception:
            image_exif = {}

        image_key = UNCATEGORIZED_ALBUM
        image_datetime_str = image_exif.get("DateTime")
        if isinstance(image_datetime_str, str):
            try:
                image_datetime = parse_image_datetime(image_datetime_str.strip())
            except ValueError:
                image_datetime = None
            if image_datetime is not None:
                image_key = datetime.strftime(image_datetime, "%Y.%m.%d")

        if image_key not in images_grouped:
            images_grouped[image_key] = []
        images_grouped[image_key].append(image_filepath)

    return images_grouped

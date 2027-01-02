from pathlib import Path

from PIL import Image

from src.utils.image_non_graphic_utils import group_images


def test_group_images_invalid_exif_datetime_falls_back_to_unknown(tmp_path: Path) -> None:
    image_path = tmp_path / "bad-date.jpg"
    image = Image.new("RGB", (4, 4))
    exif = image.getexif()
    exif[306] = "not-a-real-date"
    image.save(image_path, exif=exif)

    grouped = group_images([str(image_path)])

    assert grouped == {"UNKNOWN": [str(image_path)]}

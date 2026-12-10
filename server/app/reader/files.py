"""Preparar el archivo subido para el lector: fotos a JPG, Excel y CSV a texto.

Todo pasa en memoria: el archivo no se guarda en disco ni en la base (solo su
nombre). Límites de imagen según la documentación de Anthropic: hasta 8000 px y
10 MB; se reduce a 2000 px por lado, que el modelo lee sin reescalar.
"""

import csv
import io

from openpyxl import load_workbook
from PIL import Image, ImageOps, UnidentifiedImageError
from pillow_heif import register_heif_opener

from app.core.models import PreparedFile

register_heif_opener()  # para abrir fotos HEIC de iPhone con Pillow

MAX_IMAGE_SIDE = 2000
MAX_ROWS = 200
IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "heic", "heif", "webp"}
SHEET_EXTENSIONS = {"xlsx"}
TEXT_EXTENSIONS = {"csv", "txt"}
ALLOWED_EXTENSIONS = IMAGE_EXTENSIONS | SHEET_EXTENSIONS | TEXT_EXTENSIONS


class FileUnreadable(Exception):
    """El archivo no se pudo abrir o no es de un tipo que se acepte."""


def extension(file_name: str) -> str:
    return file_name.rsplit(".", 1)[-1].lower() if "." in file_name else ""


def prepare(file_name: str, data: bytes) -> PreparedFile:
    ext = extension(file_name)
    try:
        if ext in IMAGE_EXTENSIONS:
            return PreparedFile(file_name=file_name, image_jpeg=_image_to_jpeg(data))
        if ext in SHEET_EXTENSIONS:
            return PreparedFile(file_name=file_name, text=_xlsx_to_csv(data))
        if ext in TEXT_EXTENSIONS:
            return PreparedFile(file_name=file_name, text=_normalize_csv(data))
    except FileUnreadable:
        raise
    except Exception as exc:  # cualquier error de las librerías = archivo ilegible
        raise FileUnreadable(str(exc)) from exc
    raise FileUnreadable(f"Tipo de archivo no aceptado: {ext or 'sin extensión'}")


def _image_to_jpeg(data: bytes) -> bytes:
    try:
        image = Image.open(io.BytesIO(data))
        image = ImageOps.exif_transpose(image)
    except UnidentifiedImageError as exc:
        raise FileUnreadable("No es una imagen") from exc
    image = image.convert("RGB")
    image.thumbnail((MAX_IMAGE_SIDE, MAX_IMAGE_SIDE))
    out = io.BytesIO()
    image.save(out, format="JPEG", quality=85)
    return out.getvalue()


def _xlsx_to_csv(data: bytes) -> str:
    sheet = load_workbook(io.BytesIO(data), read_only=True, data_only=True).worksheets[0]
    out = io.StringIO()
    writer = csv.writer(out)
    for index, row in enumerate(sheet.iter_rows(values_only=True)):
        if index > MAX_ROWS:
            break
        cells = ["" if value is None else str(value) for value in row]
        if any(cell.strip() for cell in cells):
            writer.writerow(cells)
    return out.getvalue()


def _normalize_csv(data: bytes) -> str:
    """Detecta codificación (UTF-8 o Latin-1) y separador (coma o punto y coma)."""
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("latin-1")
    lines = [line for line in text.splitlines() if line.strip()][: MAX_ROWS + 1]
    if not lines:
        raise FileUnreadable("El archivo está vacío")
    sample = "\n".join(lines[:5])
    delimiter = ";" if sample.count(";") > sample.count(",") else ","
    out = io.StringIO()
    writer = csv.writer(out)
    for row in csv.reader(lines, delimiter=delimiter):
        writer.writerow(row)
    return out.getvalue()

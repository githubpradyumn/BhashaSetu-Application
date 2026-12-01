
"""Native and OCR-based page-aware PDF extraction."""

import io
import os
import re
import time
import unicodedata
from pathlib import Path

from pypdf import PdfReader

import config as cfg


def normalize_text(text):

    text = "".join(
        "\ufffd" if "\ud800" <= c <= "\udfff" else c
        for c in text
    )

    text = unicodedata.normalize("NFC", text)

    return " ".join(
        text.replace("\x00", " ").split()
    )


def text_statistics(text):

    visible = re.sub(r"\s", "", text)
    total = len(visible)

    hindi = len(
        re.findall(r"[\u0900-\u097F]", visible)
    )

    corrupted = sum(
        c == "\ufffd"
        or unicodedata.category(c) in ("Co", "Cs")
        for c in visible
    )

    return {
        "characters": len(text),

        "hindi_ratio": round(
            hindi / max(total, 1), 4
        ),

        "corruption_ratio": round(
            corrupted / max(total, 1), 4
        )
    }

def expected_language(pdf_source):

    if isinstance(pdf_source, (str, os.PathLike)):
        name = Path(pdf_source).name
    else:
        name = getattr(pdf_source, "name", "")

        if not isinstance(name, (str, os.PathLike)):
            name = ""

        name = Path(name).name

    if re.match(r"^H\d{2}_", name, re.IGNORECASE):
        return "hi"

    if re.match(r"^E\d{2}_", name, re.IGNORECASE):
        return "en"

    return "unknown"


def prepare_source(pdf_source):

    if isinstance(pdf_source, (str, os.PathLike)):
        return str(pdf_source), None

    if isinstance(pdf_source, (bytes, bytearray)):
        content = bytes(pdf_source)
        return io.BytesIO(content), content

    if hasattr(pdf_source, "read"):

        original_position = pdf_source.tell()

        try:
            pdf_source.seek(0)
            content = pdf_source.read()
        finally:
            pdf_source.seek(original_position)

        return io.BytesIO(content), content

    raise ValueError("Unsupported PDF input type.")


def needs_ocr(text, language):

    stats = text_statistics(text)

    if stats["characters"] < cfg.OCR_MIN_CHARACTERS:
        return True

    if stats["corruption_ratio"] > 0.01:
        return True

    if language == "hi":
        return True

    return False


def extract_ocr(page, language):

    import pytesseract
    from PIL import Image

    if cfg.TESSERACT_PATH:
        pytesseract.pytesseract.tesseract_cmd = (
            cfg.TESSERACT_PATH
        )

    pix = page.get_pixmap(
        dpi=cfg.OCR_DPI,
        colorspace=__import__("pymupdf").csRGB,
        alpha=False
    )

    image = Image.frombytes(
        "RGB",
        (pix.width, pix.height),
        pix.samples
    )

    start = time.perf_counter()

    data = pytesseract.image_to_data(
        image,
        lang="eng" if language == "en" else "hin+eng",
        config=f"--oem 1 --psm {cfg.OCR_PSM}",
        output_type=pytesseract.Output.DICT,
        timeout=cfg.OCR_TIMEOUT
    )

    lines = {}
    confidences = []

    for i, word in enumerate(data["text"]):

        word = word.strip()

        if not word:
            continue

        confidence = float(data["conf"][i])

        if confidence >= 0:
            confidences.append(confidence)

        key = (
            data["block_num"][i],
            data["par_num"][i],
            data["line_num"][i]
        )

        lines.setdefault(key, []).append(word)

    text = "\n".join(
        " ".join(words)
        for words in lines.values()
    )

    confidence = (
        sum(confidences) / len(confidences)
        if confidences else 0
    )

    return {
        "text": normalize_text(text),
        "confidence": round(confidence, 2),
        "seconds": round(
            time.perf_counter() - start, 2
        )
    }


def extract_pdf_pages(pdf_path, mode=None):

    mode = mode or cfg.PDF_EXTRACTION_MODE

    if mode not in ("native", "hybrid"):
        raise ValueError("Invalid PDF extraction mode")

    language = expected_language(pdf_path)

    try:

        reader_source, pdf_content = prepare_source(
            pdf_path
        )

        reader = PdfReader(reader_source)

        if reader.is_encrypted:
            raise ValueError(
                "Encrypted PDFs are unsupported; "
                "upload an unlocked copy."
            )

        total_pages = len(reader.pages)

        if total_pages > cfg.MAX_PDF_PAGES:
            raise ValueError(
                f"PDF exceeds {cfg.MAX_PDF_PAGES} pages."
            )

    except ValueError:
        raise

    except Exception as exc:
        raise ValueError(
            "Cannot parse PDF; it may be corrupted."
        ) from exc

    results = []
    rendered_pdf = None

    try:

        for index, page in enumerate(reader.pages):

            native_error = False

            try:

                native = normalize_text(
                    page.extract_text() or ""
                )

            except Exception:

                native = ""
                native_error = True

            native_stats = text_statistics(native)

            record = {
                "page": index + 1,
                "text": native,
                "language": language,
                "extraction_method": "native",

                "native_characters":
                    len(native),

                "native_hindi_ratio":
                    native_stats["hindi_ratio"],

                "ocr_confidence": -1.0,
                "ocr_seconds": 0.0,
                "requires_review": native_error,
                "ocr_error": False,
                "numeric_discrepancy": False
            }

            if (
                mode == "hybrid"
                and needs_ocr(native, language)
            ):

                try:

                    if rendered_pdf is None:

                        import pymupdf

                        if pdf_content is not None:

                            rendered_pdf = pymupdf.open(
                                stream=pdf_content,
                                filetype="pdf"
                            )

                        else:

                            rendered_pdf = pymupdf.open(
                                str(pdf_path)
                            )

                    ocr = extract_ocr(
                        rendered_pdf[index],
                        language
                    )

                    ocr_text = ocr["text"]

                    ocr_stats = text_statistics(
                        ocr_text
                    )

                    record["ocr_confidence"] = (
                        ocr["confidence"]
                    )

                    record["ocr_seconds"] = (
                        ocr["seconds"]
                    )

                    native_numbers = re.findall(
                        r"\d+", native
                    )

                    ocr_numbers = re.findall(
                        r"\d+", ocr_text
                    )

                    record["numeric_discrepancy"] = (
                        native_numbers != ocr_numbers
                    )

                    if language == "hi":

                        usable = (
                            bool(ocr_text)
                            and ocr_stats["hindi_ratio"] >= 0.20
                        )

                    else:

                        usable = (
                            bool(ocr_text)
                            and (
                                not native
                                or len(ocr_text) > len(native)
                                or native_stats["corruption_ratio"]
                                    > 0.01
                            )
                        )

                    if usable:

                        record["text"] = ocr_text

                        record["extraction_method"] = (
                            "ocr"
                        )

                    record["requires_review"] = (
                        native_error
                        or not usable
                        or ocr["confidence"]
                            < cfg.OCR_MIN_CONFIDENCE
                        or record["numeric_discrepancy"]
                        or (
                            len(native) >= 100
                            and len(ocr_text)
                                < 0.7 * len(native)
                        )
                    )

                    if (
                        language == "hi"
                        and not usable
                        and native_stats["hindi_ratio"] < 0.20
                    ):

                        record["text"] = ""

                        record["extraction_method"] = (
                            "unusable"
                        )

                except Exception:

                    record["ocr_error"] = True
                    record["requires_review"] = True

                    if (
                        not native
                        or (
                            language == "hi"
                            and native_stats["hindi_ratio"] < 0.20
                        )
                    ):

                        record["text"] = ""

                        record["extraction_method"] = (
                            "unusable"
                        )

            record["selected_characters"] = len(
                record["text"]
            )

            if not record["text"]:

                record["requires_review"] = True

            results.append(record)

    finally:

        if rendered_pdf is not None:
            rendered_pdf.close()

    return results

import pytesseract
from PIL import Image
from pdf2image import convert_from_path

def extract_text_from_document(file_path: str) -> str:
    text = ""

    if file_path.endswith(".pdf"):
        pages = convert_from_path(file_path)
        for page in pages:
            text += pytesseract.image_to_string(page)
    else:
        image = Image.open(file_path)
        text = pytesseract.image_to_string(image)

    return text
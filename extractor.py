import fitz
from docx import Document


def extract_pdf(file_path):

    doc = fitz.open(file_path)

    text = []

    for page in doc:
        text.append(page.get_text())

    return "\n".join(text)


def extract_docx(file_path):

    doc = Document(file_path)

    text = []

    for para in doc.paragraphs:

        if para.text.strip():
            text.append(para.text)

    return "\n".join(text)


def extract_text(file_path):

    if file_path.lower().endswith(".pdf"):
        return extract_pdf(file_path)

    if file_path.lower().endswith(".docx"):
        return extract_docx(file_path)

    return ""
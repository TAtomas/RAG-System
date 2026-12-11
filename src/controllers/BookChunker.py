"""Structure-aware splitting for book text and OCR output."""

import re

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter


class BookChunker:
    def __init__(self, chunk_size: int = 2000, overlap_size: int = 250):
        if chunk_size < 200 or overlap_size < 0 or overlap_size >= chunk_size:
            raise ValueError("chunk_size must be >= 200 and overlap_size must be smaller")
        self.chunk_size = chunk_size
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=overlap_size,
            separators=["\n\n", "\n", "۔ ", "؟ ", ". ", "! ", "? ", " ", ""],
            length_function=len,
        )

    @staticmethod
    def clean(text: str) -> str:
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        text = re.sub(r"(?<=\w)-\n(?=\w)", "", text)
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n[ \t]*\n[\n \t]*", "\n\n", text)
        # Single line breaks inside OCR paragraphs are layout artifacts.
        text = re.sub(r"(?<!\n)\n(?!\n)", " ", text)
        return text.strip()

    @staticmethod
    def is_heading(paragraph: str) -> bool:
        line = paragraph.strip()
        return bool(
            len(line) <= 90
            and "\n" not in line
            and not line.endswith((".", "؟", "?", "!", ",", "،"))
            and (re.match(r"^(?:chapter|part|section|الفصل|الباب|القسم)\b", line, re.I)
                 or re.match(r"^\d+(?:\.\d+)*[.) -]", line))
        )

    def split(self, pages: list[Document], file_id: str) -> list[Document]:
        result = []
        current_section = None
        for page in pages:
            text = self.clean(page.page_content)
            if not text:
                continue
            paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
            groups = []
            group = []
            for paragraph in paragraphs:
                if self.is_heading(paragraph):
                    if group:
                        groups.append((current_section, "\n\n".join(group)))
                        group = []
                    current_section = paragraph
                else:
                    group.append(paragraph)
            if group:
                groups.append((current_section, "\n\n".join(group)))
            for section, body in groups:
                metadata = dict(page.metadata)
                metadata.update({"file_id": file_id, "section": section})
                # The heading supplies context to search, but is never guessed from OCR.
                content = f"{section}\n\n{body}" if section else body
                for part in self.splitter.split_text(content):
                    result.append(Document(page_content=part, metadata=dict(metadata)))
        for index, chunk in enumerate(result, start=1):
            chunk.metadata["chunk_order"] = index
        return result

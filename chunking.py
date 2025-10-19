from typing import List

def simple_chunk_text(text: str, max_chars: int = 2000, overlap: int = 200) -> List[str]:
    if len(text) <= max_chars:
        return [text]
    chunks = []
    start = 0
    text_len = len(text)
    while start < text_len:
        end = start + max_chars
        if end >= text_len:
            chunks.append(text[start:text_len])
            break
        window = text[start:end]
        last_newline = window.rfind("\n")
        last_space = window.rfind(" ")
        cut = max(last_newline, last_space)
        if cut <= 0:
            cut = end
        chunk = text[start:start+cut].strip()
        chunks.append(chunk)
        start = start + cut - overlap
        if start < 0:
            start = 0
    return chunks

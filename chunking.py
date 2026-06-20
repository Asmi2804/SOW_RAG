import re

MAX_CHUNK_SIZE = 1000


def semantic_chunk(text):

    sentences = text.split(". ")

    chunks = []

    current_chunk = ""

    for sentence in sentences:

        if len(current_chunk) + len(sentence) < MAX_CHUNK_SIZE:

            current_chunk += sentence + ". "

        else:

            chunks.append(current_chunk.strip())

            current_chunk = sentence + ". "

    if current_chunk.strip():

        chunks.append(current_chunk.strip())

    return chunks
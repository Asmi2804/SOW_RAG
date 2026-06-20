# import json
# import os
# import numpy as np

# from sklearn.metrics.pairwise import cosine_similarity

# from embeddings import generate_embedding

# CHUNKS_DIR = "chunks"


# def load_folder_chunks(folder_name):

#     safe_name = (
#         folder_name
#         .replace("/", "_")
#         .replace("\\", "_")
#         .replace(" ", "_")
#     )

#     file_path = os.path.join(
#         CHUNKS_DIR,
#         f"{safe_name}_chunks.json"
#     )

#     if not os.path.exists(file_path):

#         raise Exception(
#             f"Chunk file not found: {file_path}"
#         )

#     with open(
#         file_path,
#         "r",
#         encoding="utf-8"
#     ) as f:

#         return json.load(f)


# def retrieve_chunks(
#     folder_name,
#     query,
#     allowed_files,
#     similarity_threshold=0.45
# ):

#     chunks = load_folder_chunks(
#         folder_name
#     )

#     query_embedding = np.array(
#         generate_embedding(query)
#     ).reshape(1, -1)

#     results = []

#     for chunk in chunks:

#         try:

#             if (
#                 chunk["file_name"]
#                 not in allowed_files
#             ):
#                 continue

#             chunk_embedding = np.array(
#                 chunk["embedding"]
#             ).reshape(1, -1)

#             similarity = cosine_similarity(
#                 query_embedding,
#                 chunk_embedding
#             )[0][0]

#             if similarity >= similarity_threshold:

#                 results.append({

#                     "chunk_id":
#                     chunk["chunk_id"],

#                     "vector_id":
#                     chunk["vector_id"],

#                     "file_name":
#                     chunk["file_name"],

#                     "folder_name":
#                     chunk["folder_name"],

#                     "chunk_text":
#                     chunk["chunk_text"],

#                     "similarity_score":
#                     round(
#                         float(similarity),
#                         4
#                     )
#                 })

#         except Exception as e:

#             print(
#                 f"Chunk Error: {e}"
#             )

#     results = sorted(
#         results,
#         key=lambda x:
#         x["similarity_score"],
#         reverse=True
#     )
#     return results


import json
import os
import numpy as np

from embeddings import generate_embedding

CHUNKS_DIR = "chunks"


def load_folder_chunks(folder_name):

    safe_name = (
        folder_name
        .replace("/", "_")
        .replace("\\", "_")
        .replace(" ", "_")
    )

    file_path = os.path.join(
        CHUNKS_DIR,
        f"{safe_name}_chunks.json"
    )

    if not os.path.exists(file_path):
        raise Exception(f"Chunk file not found: {file_path}")

    chunks = []

    with open(file_path, "r", encoding="utf-8") as f:

        for line in f:

            line = line.strip()

            if line:
                chunks.append(json.loads(line))

    return chunks


def cosine_score(query_embedding, chunk_embedding):

    query_vector = np.array(query_embedding, dtype="float32")
    chunk_vector = np.array(chunk_embedding, dtype="float32")

    denominator = (
        np.linalg.norm(query_vector)
        * np.linalg.norm(chunk_vector)
    )

    if denominator == 0:
        return 0.0

    return float(
        np.dot(query_vector, chunk_vector)
        / denominator
    )


def retrieve_chunks(
    folder_name,
    query,
    processed_files,
    file_count=20,
    similarity_threshold=0.20
):

    chunks = load_folder_chunks(folder_name)

    all_files = []
    seen_files = set()

    for chunk in chunks:

        filename = chunk.get("file_name")

        if filename and filename not in seen_files:
            seen_files.add(filename)
            all_files.append(filename)

    pending_files = [
        file
        for file in all_files
        if file not in processed_files
    ]

    selected_files = pending_files[:file_count]

    if not selected_files:

        return {
            "selected_files": [],
            "results": []
        }

    query_embedding = generate_embedding(query)

    results = []

    for chunk in chunks:

        filename = chunk.get("file_name")

        if filename not in selected_files:
            continue

        if "embedding" not in chunk:
            continue

        score = cosine_score(
            query_embedding,
            chunk["embedding"]
        )

        if score < similarity_threshold:
            continue

        results.append({

            "chunk_id": chunk.get("chunk_id"),
            "vector_id": chunk.get("vector_id"),
            "file_name": filename,
            "folder_name": chunk.get("folder_name"),
            "chunk_text": chunk.get("chunk_text"),
            "chunk_length": chunk.get("chunk_length"),
            "createdDateTime": chunk.get("createdDateTime"),
            "lastModifiedDateTime": chunk.get("lastModifiedDateTime"),
            "similarity_score": round(score, 4)
        })

    results.sort(
        key=lambda x: (
            selected_files.index(x["file_name"]),
            -x["similarity_score"]
        )
    )

    return {
        "selected_files": selected_files,
        "results": results
    }
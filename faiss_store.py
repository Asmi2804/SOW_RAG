# import os
# import faiss
# import numpy as np

# INDEX_PATH = "indexes/sow.index"

# DIMENSION = 384

# os.makedirs(
#     "indexes",
#     exist_ok=True
# )

# if os.path.exists(INDEX_PATH):

#     index = faiss.read_index(
#         INDEX_PATH
#     )

#     print("=" * 80)
#     print(
#         "FAISS Index Loaded:",
#         index.ntotal,
#         "vectors"
#     )
#     print("=" * 80)

# else:

#     index = faiss.IndexFlatL2(
#         DIMENSION
#     )

#     print("=" * 80)
#     print("New FAISS Index Created")
#     print("=" * 80)


# def add_embeddings_batch(
#     embeddings
# ):

#     vectors = np.array(
#         embeddings,
#         dtype="float32"
#     )

#     start_id = index.ntotal

#     index.add(vectors)

#     return start_id


# def save_index():

#     faiss.write_index(
#         index,
#         INDEX_PATH
#     )


# def search_embeddings(
#     query_embedding,
#     top_k=200
# ):

#     query_np = np.array(
#         [query_embedding],
#         dtype="float32"
#     )

#     distances, indices = index.search(
#         query_np,
#         top_k
#     )

#     return (
#         distances[0],
#         indices[0]
#     )



import os
import faiss
import numpy as np

DIMENSION = 384

os.makedirs("indexes", exist_ok=True)

_indexes = {}


def get_index(index_path):

    if index_path in _indexes:

        return _indexes[index_path]

    if os.path.exists(index_path):

        index = faiss.read_index(index_path)

        print(
            f"FAISS Index Loaded: {index_path} | {index.ntotal} vectors"
        )

    else:

        index = faiss.IndexFlatL2(DIMENSION)

        print(
            f"New FAISS Index Created: {index_path}"
        )

    _indexes[index_path] = index

    return index


def add_embeddings_batch(
    embeddings,
    index_path
):

    index = get_index(index_path)

    vectors = np.array(
        embeddings,
        dtype="float32"
    )

    start_id = index.ntotal

    index.add(vectors)

    return start_id


def save_index(index_path):

    index = get_index(index_path)

    faiss.write_index(
        index,
        index_path
    )
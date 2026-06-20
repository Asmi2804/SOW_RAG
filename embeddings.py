# from sentence_transformers import SentenceTransformer


# model = SentenceTransformer(
#     "BAAI/bge-small-en-v1.5"
# )


# def generate_embedding(text):

#     embedding = model.encode(text)

#     return embedding.tolist()



from sentence_transformers import SentenceTransformer

model = SentenceTransformer(
    "BAAI/bge-small-en-v1.5"
)

def generate_embedding(text):

    return model.encode(
        text,
        normalize_embeddings=True
    ).tolist()


def generate_embeddings(texts):

    return model.encode(
        texts,
        batch_size=32,
        normalize_embeddings=True
    ).tolist()
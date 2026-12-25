
import os
import numpy as np

from dotenv import load_dotenv
from google import genai

from database import database


load_dotenv()

MODEL_NAME = "gemini-embedding-001"

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

code_collection = database["code_chunks"]


def generate_query_embedding(query):

    response = client.models.embed_content(
        model=MODEL_NAME,
        contents=query
    )

    return np.array(
        response.embeddings[0].values,
        dtype=float
    )


def cosine_similarity(vector_a, vector_b):

    vector_a = np.array(vector_a, dtype=float)
    vector_b = np.array(vector_b, dtype=float)

    denominator = (
        np.linalg.norm(vector_a) *
        np.linalg.norm(vector_b)
    )

    if denominator == 0:
        return 0.0

    return float(
        np.dot(vector_a, vector_b) / denominator
    )


def search_code_semantic(query, top_k=5):

    query_embedding = generate_query_embedding(query)

    chunks = list(
        code_collection.find(
            {},
            {
                "file": 1,
                "start_line": 1,
                "end_line": 1,
                "content": 1,
                "embedding": 1
            }
        )
    )

    results = []

    for chunk in chunks:

        similarity = cosine_similarity(
            query_embedding,
            chunk["embedding"]
        )

        results.append({
            "file": chunk["file"],
            "start_line": chunk["start_line"],
            "end_line": chunk["end_line"],
            "content": chunk["content"],
            "similarity": round(similarity, 4)
        })

    results.sort(
        key=lambda item: item["similarity"],
        reverse=True
    )

    return results[:top_k]


if __name__ == "__main__":

    query = "Where is the application exception handled?"

    results = search_code_semantic(query)

    print("\nSemantic code search results:\n")

    for result in results:

        print("File:", result["file"])
        print(
            "Lines:",
            result["start_line"],
            "-",
            result["end_line"]
        )
        print("Similarity:", result["similarity"])
        print("Code:\n", result["content"])
        print("-" * 60)

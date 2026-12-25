
import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from pymongo import ASCENDING

from database import database


load_dotenv()

PROJECT_DIR = Path(__file__).resolve().parent.parent

MODEL_NAME = "gemini-embedding-001"

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError("GEMINI_API_KEY missing from .env")

client = genai.Client(api_key=API_KEY)

code_collection = database["code_chunks"]

ALLOWED_EXTENSIONS = {
    ".py", ".js", ".jsx", ".ts", ".tsx"
}

IGNORED_DIRECTORIES = {
    "venv",
    ".venv",
    "node_modules",
    "__pycache__",
    ".git",
    "dist",
    "build"
}

CHUNK_SIZE = 40
OVERLAP = 10
BATCH_SIZE = 20


def collect_source_files():

    files = []

    for path in PROJECT_DIR.rglob("*"):

        if not path.is_file():
            continue

        if path.suffix.lower() not in ALLOWED_EXTENSIONS:
            continue

        if any(
            part in IGNORED_DIRECTORIES
            for part in path.parts
        ):
            continue

        files.append(path)

    return files


def create_chunks(file_path):

    try:
        lines = file_path.read_text(
            encoding="utf-8",
            errors="ignore"
        ).splitlines()

    except OSError:
        return []

    chunks = []

    step = CHUNK_SIZE - OVERLAP

    for start in range(0, len(lines), step):

        end = min(start + CHUNK_SIZE, len(lines))

        content = "\n".join(lines[start:end])

        if not content.strip():
            continue

        chunks.append({
            "file": str(file_path.relative_to(PROJECT_DIR)),
            "start_line": start + 1,
            "end_line": end,
            "content": content
        })

        if end == len(lines):
            break

    return chunks


def generate_embeddings(texts):

    response = client.models.embed_content(
        model=MODEL_NAME,
        contents=texts
    )

    return [
        embedding.values
        for embedding in response.embeddings
    ]


def build_code_index():

    source_files = collect_source_files()

    print("Source files found:", len(source_files))

    all_chunks = []

    for file_path in source_files:
        all_chunks.extend(create_chunks(file_path))

    print("Total code chunks:", len(all_chunks))

    if not all_chunks:
        print("No source code chunks found.")
        return

    # Rebuild the index so removed or changed files
    # don't leave stale chunks behind.
    code_collection.delete_many({})

    for start in range(0, len(all_chunks), BATCH_SIZE):

        batch = all_chunks[start:start + BATCH_SIZE]

        texts = [
            f"File: {chunk['file']}\n"
            f"Lines: {chunk['start_line']}-{chunk['end_line']}\n"
            f"Code:\n{chunk['content']}"
            for chunk in batch
        ]

        embeddings = generate_embeddings(texts)

        documents = []

        for chunk, embedding in zip(batch, embeddings):

            documents.append({
                **chunk,
                "embedding": embedding,
                "embedding_model": MODEL_NAME
            })

        code_collection.insert_many(documents)

        print(
            f"Indexed {min(start + len(batch), len(all_chunks))}"
            f"/{len(all_chunks)} chunks"
        )

    code_collection.create_index(
        [("file", ASCENDING)]
    )

    print("\nCode indexing completed successfully!")
    print("Stored chunks:", code_collection.count_documents({}))


if __name__ == "__main__":
    build_code_index()

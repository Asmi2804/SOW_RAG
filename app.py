import os
import json
import uuid
import re

from fastapi import FastAPI
from pydantic import BaseModel
from typing import Optional

from typing import List
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from typing import Any, Dict
from fabric_helper import save_sow_extracted_values_without_duplicates

from sharepoint import (
    get_access_token,
    get_site_id,
    get_drive_id,
    list_files_recursive,
    download_file
)

from extractor import extract_text
from chunking import semantic_chunk
from embeddings import (
    generate_embedding,
    generate_embeddings
)

from faiss_store import (
    add_embeddings_batch,
    save_index
)
from cosine_retriever import retrieve_chunks
from fabric_helper import (
    get_processed_files,
    save_sow_extracted_values_without_duplicates
)

from source_config import get_source_config
from sharepoint_load import update_sharepoint_excel
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()




# =========================================================
# FASTAPI
# =========================================================

app = FastAPI(
    title="SOW RAG Loader"
)

# =========================================================
# CONFIG
# =========================================================

CHUNKS_DIR = "chunks"

os.makedirs(CHUNKS_DIR, exist_ok=True)

# DEFAULT_FOLDERS = [
#     "Finance SOW",
#     "SOW"
# ]

DEFAULT_FOLDERS = [
    os.getenv("SHAREPOINT_FOLDER")
]

# =========================================================
# REQUEST MODEL
# =========================================================

class LoadRequest(BaseModel):
    folder_name: Optional[str] = None


# =========================================================
# CHUNK FILE
# =========================================================

def get_chunks_file(folder_name):

    safe_name = (
        folder_name
        .replace("/", "_")
        .replace("\\", "_")
        .replace(" ", "_")
    )

    return os.path.join(
        CHUNKS_DIR,
        f"{safe_name}_chunks.json"
    )


# =========================================================
# CLEAN TEXT
# =========================================================

def clean_text(text):

    text = text.encode(
        "ascii",
        errors="ignore"
    ).decode()

    text = re.sub(
        r"Docusign Envelope ID:.*?",
        " ",
        text,
        flags=re.IGNORECASE
    )

    text = re.sub(
        r"\bPage\s+\d+\b",
        " ",
        text,
        flags=re.IGNORECASE
    )

    text = re.sub(
        r"[^A-Za-z0-9\s.,:/()$\-]",
        " ",
        text
    )

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()


# =========================================================
# SAVE CHUNK
# =========================================================


def save_chunks_batch(chunk_list, folder_name):

    chunks_file = get_chunks_file(folder_name)

    with open(
        chunks_file,
        "a",
        encoding="utf-8"
    ) as f:

        for chunk in chunk_list:

            f.write(
                json.dumps(
                    chunk,
                    ensure_ascii=False
                ) + "\n"
            )


# =========================================================
# PROCESS FILE
# =========================================================


# def process_file(
#     file_path,
#     filename,
#     folder_name,
#     created_datetime=None,
#     last_modified_datetime=None
# ):

#     print("=" * 80)
#     print(f"Processing File: {filename}")

#     raw_text = extract_text(file_path)

#     if not raw_text.strip():
#         return 0

#     cleaned_text = clean_text(raw_text)

#     chunks = semantic_chunk(cleaned_text)

#     chunks = [
#         c
#         for c in chunks
#         if len(c.strip()) >= 50
#     ]

#     if not chunks:
#         return 0

#     embeddings = generate_embeddings(chunks)

#     start_vector_id = add_embeddings_batch(
#         embeddings
#     )

#     chunk_records = []

#     for i, (chunk, embedding) in enumerate(
#         zip(chunks, embeddings)
#     ):

#         chunk_records.append({

#             "chunk_id": str(uuid.uuid4()),

#             "vector_id": start_vector_id + i,

#             "file_name": filename,

#             "folder_name": folder_name,

#             "chunk_text": chunk,

#             "embedding": embedding,

#             "chunk_length": len(chunk),

#             "createdDateTime": created_datetime,

#             "lastModifiedDateTime": last_modified_datetime
#         })

#     save_chunks_batch(
#         chunk_records,
#         folder_name
#     )

#     return len(chunk_records)



def process_file(
    file_path,
    filename,
    folder_name,
    sharepoint_path,
    index_path,
    created_datetime=None,
    last_modified_datetime=None
):

    print("=" * 80)
    print(f"Processing File: {filename}")

    raw_text = extract_text(file_path)

    if not raw_text.strip():
        return 0

    cleaned_text = clean_text(raw_text)

    chunks = semantic_chunk(cleaned_text)

    chunks = [
        c
        for c in chunks
        if len(c.strip()) >= 50
    ]

    if not chunks:
        return 0

    embeddings = generate_embeddings(chunks)

    start_vector_id = add_embeddings_batch(
        embeddings,
        index_path
    )

    chunk_records = []

    for i, (chunk, embedding) in enumerate(
        zip(chunks, embeddings)
    ):

        chunk_records.append({

            "chunk_id": str(uuid.uuid4()),
            "vector_id": start_vector_id + i,

            "file_name": filename,
            "sharepoint_path": sharepoint_path,
            "folder_name": folder_name,

            "chunk_text": chunk,
            "embedding": embedding,
            "chunk_length": len(chunk),

            "createdDateTime": created_datetime,
            "lastModifiedDateTime": last_modified_datetime
        })

    save_chunks_batch(
        chunk_records,
        folder_name
    )

    return len(chunk_records)


# =========================================================
# LOAD FOLDER
# =========================================================


# def process_folder(
#     token,
#     drive_id,
#     folder_name
# ):

#     print("=" * 80)
#     print(f"Reading Folder: {folder_name}")

#     files = list_files_recursive(
#         drive_id,
#         folder_name
#     )

#     print(f"Files Found: {len(files)}")

#     total_chunks = 0
#     processed_files = 0
#     failed_files = []

#     for idx, file_item in enumerate(files, start=1):

#         sharepoint_path = file_item["path"]
#         filename = file_item["file_name"]
#         created_datetime = file_item.get("createdDateTime")
#         last_modified_datetime = file_item.get("lastModifiedDateTime")

#         local_file = None

#         try:

#             print("-" * 80)
#             print(
#                 f"[{idx}/{len(files)}] "
#                 f"Downloading: {sharepoint_path}"
#             )

#             local_file = download_file(
#                 drive_id,
#                 sharepoint_path
#             )

#             chunk_count = process_file(
#                 local_file,
#                 filename,
#                 folder_name,
#                 created_datetime,
#                 last_modified_datetime
#             )

#             save_index()

#             total_chunks += chunk_count
#             processed_files += 1

#             print(
#                 f"[{idx}/{len(files)}] "
#                 f"Completed: {filename}"
#             )

#         except Exception as e:

#             print(f"Failed File: {filename}")
#             print(str(e))

#             failed_files.append({
#                 "file_name": filename,
#                 "error": str(e)
#             })

#         finally:

#             if local_file and os.path.exists(local_file):

#                 try:
#                     os.remove(local_file)
#                 except:
#                     pass


#     return {
#         "folder_name": folder_name,
#         "total_files": len(files),
#         "processed_files": processed_files,
#         "failed_files": len(failed_files),
#         "chunks_created": total_chunks,
#         "failed_file_details": failed_files
#     }


def process_folder(
    drive_id,
    folder_name,
    folder_path,
    index_path
):

    print("=" * 80)
    print(f"Reading Folder: {folder_path}")

    files = list_files_recursive(
        drive_id,
        folder_path
    )

    print(f"Files Found: {len(files)}")

    existing_chunked_paths = get_existing_chunked_paths(
        folder_name
    )

    print(
        f"Already Chunked Files: {len(existing_chunked_paths)}"
    )

    total_chunks = 0
    processed_files = 0
    skipped_files = 0
    failed_files = []

    for idx, file_item in enumerate(files, start=1):

        sharepoint_path = file_item["path"]
        filename = file_item["file_name"]

        created_datetime = file_item.get("createdDateTime")
        last_modified_datetime = file_item.get("lastModifiedDateTime")

        if sharepoint_path in existing_chunked_paths:

            skipped_files += 1

            print(
                f"[{idx}/{len(files)}] Skipping Already Chunked: {filename}"
            )

            continue

        local_file = None

        try:

            print(
                f"[{idx}/{len(files)}] Downloading: {sharepoint_path}"
            )

            local_file = download_file(
                drive_id,
                sharepoint_path
            )

            chunk_count = process_file(
                local_file,
                filename,
                folder_name,
                sharepoint_path,
                index_path,
                created_datetime,
                last_modified_datetime
            )

            save_index(index_path)

            total_chunks += chunk_count
            processed_files += 1

            print(
                f"[{idx}/{len(files)}] Completed: {filename}"
            )

        except Exception as e:

            print(f"Failed File: {filename}")
            print(str(e))

            failed_files.append({
                "file_name": filename,
                "sharepoint_path": sharepoint_path,
                "error": str(e)
            })

        finally:

            if local_file and os.path.exists(local_file):

                try:
                    os.remove(local_file)
                except:
                    pass

    return {
        "folder_name": folder_name,
        "folder_path": folder_path,
        "total_files": len(files),
        "processed_files": processed_files,
        "skipped_files": skipped_files,
        "failed_files": len(failed_files),
        "chunks_created": total_chunks,
        "index_path": index_path,
        "failed_file_details": failed_files
    }



# =========================================================
# HEALTH CHECK
# =========================================================

@app.get("/")
def health():

    return {
        "status": "running"
    }




# =========================================================
# CHECK PROCESSED FILES
# =========================================================

def get_existing_chunked_paths(folder_name):

    chunks_file = get_chunks_file(folder_name)

    existing_paths = set()

    if not os.path.exists(chunks_file):

        return existing_paths

    with open(chunks_file, "r", encoding="utf-8") as f:

        for line in f:

            line = line.strip()

            if not line:
                continue

            try:
                chunk = json.loads(line)

                if chunk.get("sharepoint_path"):
                    existing_paths.add(chunk["sharepoint_path"])

            except:
                pass

    return existing_paths


# =========================================================
# LOAD CHUNKS API
# =========================================================

# @app.post("/load_chunks")
# def load_chunks(
#     request: LoadRequest
# ):

#     try:

#         token = get_access_token()


#         drive_id = get_drive_id(token)

#         folders = (
#             [request.folder_name]
#             if request.folder_name
#             else DEFAULT_FOLDERS
#         )

#         results = []

#         for folder in folders:

#             result = process_folder(
#                 token,
#                 drive_id,
#                 folder  
#             )

#             results.append(result)

#         return {
#             "status": "success",
#             "folders_processed": len(results),
#             "results": results
#         }

#     except Exception as e:

#         return {
#             "status": "failed",
#             "error": str(e)
#         }
    


@app.post("/load_chunks")
def load_chunks(
    request: LoadRequest
):

    try:

        source = get_source_config(
            request.folder_name
        )

        drive_id = source["drive_id"]
        folder_name = source["name"]
        folder_path = source["folder_path"]
        index_path = source["index_path"]

        result = process_folder(
            drive_id=drive_id,
            folder_name=folder_name,
            folder_path=folder_path,
            index_path=index_path
        )

        return {
            "status": "success",
            "source": folder_name,
            "result": result
        }

    except Exception as e:

        return {
            "status": "failed",
            "error": str(e)
        }




class SearchRequest(BaseModel):

    folder_name: str

    file_count: int = 10

    queries: List[str]

    similarity_threshold: float = 0.45



class SaveExtractedJsonRequest(BaseModel):
    folder_name: str
    total_files_processed: int
    data: List[Dict[str, Any]]




# ========================================================
# SEARCH CHUNKS API 
# ========================================================

@app.post("/search")
def search_chunks(request: SearchRequest):

    try:

        processed_files = get_processed_files()

        combined_query = "\n".join(
            request.queries
        )

        retrieve_result = retrieve_chunks(
            folder_name=request.folder_name,
            query=combined_query,
            processed_files=processed_files,
            file_count=request.file_count,
            similarity_threshold=request.similarity_threshold
        )

        return {
            "success": True,
            "folder_name": request.folder_name,
            "requested_file_count": request.file_count,
            "files_selected": len(retrieve_result["selected_files"]),
            "selected_files": retrieve_result["selected_files"],
            "total_relevant_chunks": len(retrieve_result["results"]),
            "results": retrieve_result["results"]
        }

    except Exception as e:

        return {
            "success": False,
            "error": str(e)
        }





@app.post("/save_extracted_values")
def save_extracted_values(
    request: SaveExtractedJsonRequest
):
    try:
        result = save_sow_extracted_values_without_duplicates(
            extracted_json=request.model_dump()
        )

        return {
            "success": True,
            "message": result.get("message"),
            "table_was_empty": result.get("table_was_empty"),
            "total_files_received": request.total_files_processed,
            "inserted_files": result.get("inserted_files", []),
            "already_existing_files": result.get("already_existing_files", []),
            "duplicate_files_in_request": result.get("duplicate_files_in_request", []),
            "rows_inserted": result.get("rows_inserted", 0)
        }

    except Exception as e:
        print("Save Extracted Values Error:", str(e), flush=True)

        return {
            "success": False,
            "error": str(e)
        }
    





class Payload(BaseModel):
    folder_name: str | None = None
    total_files_processed: int | None = None
    data: list


@app.post("/sharepoint-load")
async def sharepoint_load(payload: Payload):

    try:

        result = update_sharepoint_excel(
            payload.model_dump()
        )

        return result

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )
# from fastapi import FastAPI, HTTPException
# from pydantic import BaseModel
# import requests
# import pyodbc
# import time
# import uuid
# import os
# from dotenv import load_dotenv


# app = FastAPI()

# load_dotenv()

# # ==========================
# # Configuration
# # ==========================

# AGENT_URL = (
#     "https://bluecoast-sk-eqe8f4e7e8gyfyds.eastus2-01.azurewebsites.net"
#     "/api/iGenticAutonomousAgent/Executor/{id}"
# )

# AGENT_ID = "5fa4907c-0762-43f1-91ec-467e7bc01402"      
# EXECUTION_ID = "05bcb2c0-1cc9-4524-b83e-4fadc61f76cc"

# TOTAL_FILES = 119
# BATCH_SIZE = 20

# # Fabric Warehouse Details
# FABRIC_SQL_ENDPOINT = os.getenv("FABRIC_SQL_ENDPOINT")
# FABRIC_WAREHOUSE = os.getenv("FABRIC_WAREHOUSE")
# FABRIC_CLIENT_ID = os.getenv("FABRIC_CLIENT_ID")
# FABRIC_CLIENT_SECRET = os.getenv("FABRIC_CLIENT_SECRET")


# # ==========================
# # Request Model
# # ==========================

# class ChatRequest(BaseModel):
#     userInput: str


# # ==========================
# # Warehouse Connection
# # ==========================

# def get_warehouse_connection():
#     conn = pyodbc.connect(
#         f"""
#         Driver={{ODBC Driver 18 for SQL Server}};
#         Server={FABRIC_SQL_ENDPOINT};
#         Database={FABRIC_WAREHOUSE};
#         UID={FABRIC_CLIENT_ID};
#         PWD={FABRIC_CLIENT_SECRET};
#         Authentication=ActiveDirectoryServicePrincipal;
#         Encrypt=yes;
#         TrustServerCertificate=no;
#         """
#     )

#     return conn


# # ==========================
# # Get processed file count
# # ==========================

# def get_processed_file_count():
#     conn = get_warehouse_connection()

#     try:
#         cursor = conn.cursor()

#         cursor.execute("""
#             SELECT COUNT(DISTINCT filename)
#             FROM sow_extracted_data_wh
#         """)

#         count = cursor.fetchone()[0]

#         return count

#     finally:
#         conn.close()


# # ==========================
# # Trigger Agent
# # ==========================

# def trigger_agent():
#     payload = {
#         "userInput": f"read {BATCH_SIZE} sow files from SOW",
#         "sessionId": "",
#         "executionId": EXECUTION_ID,
#         "connectionID": "react-chat-ui",
#         "isImage": False,
#         "base64string": "",
#         "evalId": "",
#         "userInputType": ""
#     }

#     response = requests.post(
#         AGENT_URL.format(id=AGENT_ID),
#         json=payload,
#         timeout=300
#     )

#     response.raise_for_status()

#     return response.json()


# # ==========================
# # Process all files
# # ==========================

# def process_all_sow_files():
#     processed_count = get_processed_file_count()

#     while processed_count < TOTAL_FILES:

#         remaining = TOTAL_FILES - processed_count

#         print(
#             f"Processed: {processed_count}/{TOTAL_FILES}. "
#             f"Remaining: {remaining}"
#         )

#         trigger_agent()

#         print("Waiting for agent execution to complete...")

#         # Adjust based on actual execution time
#         time.sleep(60)

#         processed_count = get_processed_file_count()

#     return processed_count


# # ==========================
# # FastAPI Endpoint
# # ==========================

# @app.post("/chat")
# def chatbot(request: ChatRequest):

#     if request.userInput.lower().strip() != "read all the sow files from sow":
#         return {
#             "message": "Unsupported input."
#         }

#     try:
#         final_count = process_all_sow_files()

#         return {
#             "status": "success",
#             "message": "All SOW files processed successfully.",
#             "processed_files": final_count,
#             "total_files": TOTAL_FILES
#         }

#     except Exception as e:
#         raise HTTPException(
#             status_code=500,
#             detail=str(e)
#         )




import json
from collections import defaultdict

CHUNKS_FILE = r"chunks\Revenue_Team_Client_MSA,_SOW,_PO_Project_Doc-_MSAs,SOWs_&_POs_chunks.json"

file_chunk_count = defaultdict(int)

total_chunks = 0

with open(
    CHUNKS_FILE,
    "r",
    encoding="utf-8"
) as f:

    for line in f:

        line = line.strip()

        if not line:
            continue

        chunk = json.loads(line)

        filename = chunk.get(
            "file_name",
            "UNKNOWN"
        )

        file_chunk_count[
            filename
        ] += 1

        total_chunks += 1


total_files = len(
    file_chunk_count
)

print("=" * 80)
print("SUMMARY")
print("=" * 80)
print(
    f"Total Chunks : {total_chunks}"
)
print(
    f"Total Files  : {total_files}"
)

if total_files > 0:

    print(
        f"Average Chunks/File : "
        f"{round(total_chunks / total_files, 2)}"
    )

print()


print("=" * 80)
print("TOP 20 FILES WITH MOST CHUNKS")
print("=" * 80)

for file_name, count in sorted(
    file_chunk_count.items(),
    key=lambda x: x[1],
    reverse=True
)[:20]:

    print(
        f"{count:5d}  |  {file_name}"
    )


print()
print("=" * 80)
print("FILES HAVING ONLY 1 CHUNK")
print("=" * 80)

single_chunk_files = [

    file_name

    for file_name, count
    in file_chunk_count.items()

    if count == 1
]

print(
    f"Total Files with 1 Chunk: "
    f"{len(single_chunk_files)}"
)

for file_name in single_chunk_files[:50]:

    print(file_name)


print()
print("=" * 80)
print("ALL FILES WITH CHUNK COUNT")
print("=" * 80)

for file_name, count in sorted(
    file_chunk_count.items(),
    key=lambda x: x[0].lower()
):

    print(
        f"{count:5d} | {file_name}"
    )
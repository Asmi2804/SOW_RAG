import os
import requests
from dotenv import load_dotenv
from urllib.parse import quote


load_dotenv()


GRAPH = "https://graph.microsoft.com/v1.0"


def get_access_token():

    tenant_id = os.getenv("TENANT_ID")
    client_id = os.getenv("CLIENT_ID")
    client_secret = os.getenv("CLIENT_SECRET")

    url = f"https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/token"

    data = {
        "grant_type": "client_credentials",
        "client_id": client_id,
        "client_secret": client_secret,
        "scope": "https://graph.microsoft.com/.default"
    }

    response = requests.post(url, data=data)

    response.raise_for_status()

    return response.json()["access_token"]


def get_site_id(token):

    hostname = os.getenv("SITE_HOSTNAME")
    site_name = os.getenv("SITE_NAME")

    url = f"{GRAPH}/sites/{hostname}:/sites/{site_name}"

    response = requests.get(
        url,
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    response.raise_for_status()

    return response.json()["id"]




def get_drive_id(token, site_id=None):

    drive_id = os.getenv("DRIVE_ID")

    if not drive_id:
        raise ValueError(
            "DRIVE_ID not found in environment variables"
        )

    return drive_id





# def list_files_recursive(
#     drive_id,
#     folder_path
# ):
    
#     token=get_access_token()

#     files = []

#     encoded_path = quote(
#         folder_path,
#         safe="/"
#     )

#     url = (
#         f"{GRAPH}/drives/{drive_id}"
#         f"/root:/{encoded_path}:/children"
#     )

#     print(
#         f"Scanning Folder => {folder_path}",
#         flush=True
#     )

#     print(
#         f"Encoded URL => {url}",
#         flush=True
#     )

#     response = requests.get(
#         url,
#         headers={
#             "Authorization": f"Bearer {token}"
#         }
#     )

#     print(
#         f"Status Code => {response.status_code}",
#         flush=True
#     )

#     response.raise_for_status()

#     items = response.json().get("value", [])

#     print(
#         f"Items Found => {len(items)}",
#         flush=True
#     )

#     for item in items:

#         name = item["name"]

#         if "file" in item:

#             if name.lower().endswith(
#                 (".pdf", ".docx")
#             ):
#                 files.append(
#                     f"{folder_path}/{name}"
#                 )

#         elif "folder" in item:

#             subfolder_path = (
#                 f"{folder_path}/{name}"
#             )

#             files.extend(
#                 list_files_recursive(
#                     drive_id,
#                     subfolder_path
#                 )
#             )

#     return files



def list_files_recursive(
    drive_id,
    folder_path
):

    token = get_access_token()

    files = []

    encoded_path = quote(
        folder_path,
        safe="/"
    )

    url = (
        f"{GRAPH}/drives/{drive_id}"
        f"/root:/{encoded_path}:/children"
    )

    print(
        f"Scanning Folder => {folder_path}",
        flush=True
    )

    response = requests.get(
        url,
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    print(
        f"Status Code => {response.status_code}",
        flush=True
    )

    response.raise_for_status()

    items = response.json().get("value", [])

    print(
        f"Items Found => {len(items)}",
        flush=True
    )

    for item in items:

        name = item["name"]

        if "file" in item:

            if name.lower().endswith(
                (".pdf", ".docx")
            ):

                files.append({
                    "path": f"{folder_path}/{name}",
                    "file_name": name,
                    "createdDateTime": item.get("createdDateTime"),
                    "lastModifiedDateTime": item.get("lastModifiedDateTime")
                })

        elif "folder" in item:

            subfolder_path = (
                f"{folder_path}/{name}"
            )

            files.extend(
                list_files_recursive(
                    drive_id,
                    subfolder_path
                )
            )

    return files




def download_file(
    drive_id,
    file_path
):
    token=get_access_token()

    os.makedirs(
        "downloads",
        exist_ok=True
    )

    encoded_path = quote(file_path, safe="/")
    url = (
    f"{GRAPH}/drives/{drive_id}"
    f"/root:/{encoded_path}:/content"
    )

    response = requests.get(
        url,
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    response.raise_for_status()

    filename = os.path.basename(
        file_path
    )

    local_path = os.path.join(
        "downloads",
        filename
    )

    with open(local_path, "wb") as f:

        f.write(response.content)

    return local_path 
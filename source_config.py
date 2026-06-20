import os


def get_source_config(folder_name):

    sources = [
        {
            "name": os.getenv("SOURCE_1_NAME"),
            "site_hostname": os.getenv("SOURCE_1_SITE_HOSTNAME"),
            "site_name": os.getenv("SOURCE_1_SITE_NAME"),
            "drive_id": os.getenv("SOURCE_1_DRIVE_ID"),
            "folder_path": os.getenv("SOURCE_1_FOLDER_PATH"),
            "index_path": os.getenv("SOURCE_1_INDEX_PATH"),
        },
        {
            "name": os.getenv("SOURCE_2_NAME"),
            "site_hostname": os.getenv("SOURCE_2_SITE_HOSTNAME"),
            "site_name": os.getenv("SOURCE_2_SITE_NAME"),
            "drive_id": os.getenv("SOURCE_2_DRIVE_ID"),
            "folder_path": os.getenv("SOURCE_2_FOLDER_PATH"),
            "index_path": os.getenv("SOURCE_2_INDEX_PATH"),
        }
    ]

    for source in sources:

        if source["name"] == folder_name:

            return source

    raise Exception(
        f"No source configuration found for folder_name: {folder_name}"
    )
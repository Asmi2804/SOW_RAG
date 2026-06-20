import os
import struct
import pyodbc
from datetime import datetime
from azure.identity import ClientSecretCredential
from dotenv import load_dotenv

load_dotenv()

FABRIC_TENANT_ID = os.getenv("FABRIC_TENANT_ID")
FABRIC_CLIENT_ID = os.getenv("FABRIC_CLIENT_ID")
FABRIC_CLIENT_SECRET = os.getenv("FABRIC_CLIENT_SECRET")
FABRIC_SQL_ENDPOINT = os.getenv("FABRIC_SQL_ENDPOINT")
FABRIC_WAREHOUSE = os.getenv("FABRIC_WAREHOUSE")

TABLE_NAME = "sow_extracted_data_wh_test"


# =========================================================
# GET FABRIC ACCESS TOKEN
# =========================================================

def get_fabric_access_token():
    credential = ClientSecretCredential(
        tenant_id=FABRIC_TENANT_ID,
        client_id=FABRIC_CLIENT_ID,
        client_secret=FABRIC_CLIENT_SECRET
    )

    token = credential.get_token(
        "https://database.windows.net/.default"
    )

    return token.token


# =========================================================
# CREATE FABRIC CONNECTION
# =========================================================

def get_fabric_connection():
    access_token = get_fabric_access_token()

    token_bytes = access_token.encode("utf-16-le")

    token_struct = struct.pack(
        f"<I{len(token_bytes)}s",
        len(token_bytes),
        token_bytes
    )

    SQL_COPT_SS_ACCESS_TOKEN = 1256

    connection_string = (
        "Driver={ODBC Driver 18 for SQL Server};"
        f"Server={FABRIC_SQL_ENDPOINT};"
        f"Database={FABRIC_WAREHOUSE};"
        "Encrypt=yes;"
        "TrustServerCertificate=no;"
    )

    conn = pyodbc.connect(
        connection_string,
        attrs_before={
            SQL_COPT_SS_ACCESS_TOKEN: token_struct
        }
    )

    return conn


# =========================================================
# SAFE VALUES
# =========================================================

def safe_value(value):
    if value is None:
        return None

    return str(value)


def safe_int(value):
    if value is None:
        return None

    try:
        return int(value)
    except:
        return None


# =========================================================
# GET PROCESSED FILES
# =========================================================

def get_processed_files():
    conn = get_fabric_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            f"""
            SELECT DISTINCT filename
            FROM {TABLE_NAME}
            WHERE filename IS NOT NULL
            """
        )

        rows = cursor.fetchall()

        return {
            row[0]
            for row in rows
        }

    finally:
        cursor.close()
        conn.close()


# =========================================================
# TABLE COUNT
# =========================================================

def get_table_count(cursor):
    cursor.execute(
        f"""
        SELECT COUNT(*)
        FROM {TABLE_NAME}
        """
    )

    row = cursor.fetchone()

    return row[0] if row else 0


# =========================================================
# CHECK EXISTING FILENAMES
# =========================================================

def get_existing_filenames(cursor, filenames):
    if not filenames:
        return set()

    placeholders = ",".join(["?"] * len(filenames))

    query = f"""
        SELECT DISTINCT filename
        FROM {TABLE_NAME}
        WHERE filename IN ({placeholders})
    """

    cursor.execute(query, filenames)

    existing_files = set()

    for row in cursor.fetchall():
        existing_files.add(row[0])

    return existing_files


# =========================================================
# INSERT ONE ROW
# =========================================================

def insert_sow_row(
    cursor,
    filename,
    core_fields,
    resource=None,
    milestone=None
):
    resource = resource or {}
    milestone = milestone or {}

    cursor.execute(
        f"""
        INSERT INTO {TABLE_NAME} (
            filename,
            customer_account_name,
            project_name,
            project_type,
            po_number,
            sow_value,
            direct_billing_amount,
            microsoft_funding_amount,
            po_value,
            sow_start_date,
            sow_end_date,
            signed_by_customer,
            signed_by_ilink,
            sow_status,
            buyer_legal_name,
            seller_legal_name,
            buyer_address,
            seller_address,
            buyer_contact_details,
            seller_contact_details,
            buyer_country,
            seller_country,
            buyer_state,
            seller_state,
            net_payment_terms,
            sow_reference,
            description_of_services,
            billing_entity_name,
            gm_details,
            gm_details_note,
            role,
            resource_count,
            billing_rate,
            billing_unit,
            milestone_name,
            estimated_effort,
            milestone_amount,
            scheduled_date,
            milestone_description,
            load_timestamp
        )
        VALUES (
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
        )
        """,
        safe_value(filename),
        safe_value(core_fields.get("customer_account_name")),
        safe_value(core_fields.get("project_name")),
        safe_value(core_fields.get("project_type")),
        safe_value(core_fields.get("po_number")),
        safe_value(core_fields.get("sow_value")),
        safe_value(core_fields.get("direct_billing_amount")),
        safe_value(core_fields.get("microsoft_funding_amount")),
        safe_value(core_fields.get("po_value")),
        safe_value(core_fields.get("sow_start_date")),
        safe_value(core_fields.get("sow_end_date")),
        safe_value(core_fields.get("signed_by_customer")),
        safe_value(core_fields.get("signed_by_ilink")),
        safe_value(core_fields.get("sow_status")),
        safe_value(core_fields.get("buyer_legal_name")),
        safe_value(core_fields.get("seller_legal_name")),
        safe_value(core_fields.get("buyer_address")),
        safe_value(core_fields.get("seller_address")),
        safe_value(core_fields.get("buyer_contact_details")),
        safe_value(core_fields.get("seller_contact_details")),
        safe_value(core_fields.get("buyer_country")),
        safe_value(core_fields.get("seller_country")),
        safe_value(core_fields.get("buyer_state")),
        safe_value(core_fields.get("seller_state")),
        safe_value(core_fields.get("net_payment_terms")),
        safe_value(core_fields.get("sow_reference")),
        safe_value(core_fields.get("description_of_services")),
        safe_value(core_fields.get("billing_entity_name")),
        safe_value(core_fields.get("gm_details")),
        safe_value(core_fields.get("gm_details_note")),
        safe_value(resource.get("role")),
        safe_int(resource.get("resource_count")),
        safe_value(resource.get("billing_rate")),
        safe_value(resource.get("billing_unit")),
        safe_value(milestone.get("milestone_name")),
        safe_value(milestone.get("estimated_effort")),
        safe_value(milestone.get("milestone_amount")),
        safe_value(milestone.get("scheduled_date")),
        safe_value(milestone.get("description")),
        datetime.utcnow()
    )


# =========================================================
# INSERT FILE DATA
# =========================================================

def insert_file_data(cursor, item):
    filename = item.get("filename")
    core_fields = item.get("core_fields", {})

    rows_inserted = 0

    tm_fields = item.get("tm_fields", {})
    resources = tm_fields.get("resources", [])

    fixed_bid_fields = item.get("fixed_bid_fields", {})
    milestones = fixed_bid_fields.get("milestones", [])

    has_resources = isinstance(resources, list) and len(resources) > 0
    has_milestones = isinstance(milestones, list) and len(milestones) > 0

    if has_resources:
        for resource in resources:
            insert_sow_row(
                cursor=cursor,
                filename=filename,
                core_fields=core_fields,
                resource=resource,
                milestone=None
            )
            rows_inserted += 1

    elif has_milestones:
        for milestone in milestones:
            insert_sow_row(
                cursor=cursor,
                filename=filename,
                core_fields=core_fields,
                resource=None,
                milestone=milestone
            )
            rows_inserted += 1

    else:
        insert_sow_row(
            cursor=cursor,
            filename=filename,
            core_fields=core_fields,
            resource=None,
            milestone=None
        )
        rows_inserted += 1

    return rows_inserted


# =========================================================
# SAVE WITHOUT DUPLICATE FILENAMES
# =========================================================

def save_sow_extracted_values_without_duplicates(extracted_json):
    data = extracted_json.get("data", [])

    if not isinstance(data, list):
        raise Exception("Invalid JSON format: data must be an array")

    conn = get_fabric_connection()
    cursor = conn.cursor()

    rows_inserted = 0
    inserted_files = []
    already_existing_files = []
    duplicate_files_in_request = []

    try:
        table_count = get_table_count(cursor)
        table_was_empty = table_count == 0

        seen_request_files = set()
        unique_items = []

        for item in data:
            filename = item.get("filename")

            if not filename:
                continue

            if filename in seen_request_files:
                duplicate_files_in_request.append(filename)
                continue

            seen_request_files.add(filename)
            unique_items.append(item)

        incoming_filenames = [
            item.get("filename")
            for item in unique_items
            if item.get("filename")
        ]

        if table_was_empty:
            existing_files = set()
        else:
            existing_files = get_existing_filenames(
                cursor,
                incoming_filenames
            )

        for item in unique_items:
            filename = item.get("filename")

            if filename in existing_files:
                already_existing_files.append(filename)
                continue

            inserted_count = insert_file_data(
                cursor=cursor,
                item=item
            )

            rows_inserted += inserted_count
            inserted_files.append(filename)

        conn.commit()

        if already_existing_files and inserted_files:
            message = "New files saved. Some files were already available in Fabric table and skipped."
        elif already_existing_files and not inserted_files:
            message = "All received files already exist in Fabric table. No duplicate files were stored."
        elif table_was_empty:
            message = "Fabric table was empty. All received files saved successfully."
        else:
            message = "All new files saved successfully."

        return {
            "message": message,
            "table_was_empty": table_was_empty,
            "rows_inserted": rows_inserted,
            "inserted_files": inserted_files,
            "already_existing_files": already_existing_files,
            "duplicate_files_in_request": duplicate_files_in_request
        }

    except Exception as e:
        conn.rollback()
        raise e

    finally:
        cursor.close()
        conn.close()
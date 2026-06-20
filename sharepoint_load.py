import requests
import tempfile
import os
from io import BytesIO

import pandas as pd
from openpyxl import load_workbook
from dotenv import load_dotenv
import json
from datetime import datetime
import pyodbc


load_dotenv()
# =====================================================
# AZURE APP
# =====================================================

TENANT_ID = os.getenv("TENANT_ID")
CLIENT_ID = os.getenv("CLIENT_ID")
CLIENT_SECRET = os.getenv("CLIENT_SECRET")
FABRIC_CLIENT_ID=os.getenv("FABRIC_CLIENT_ID")
FABRIC_CLIENT_SECRET=os.getenv("FABRIC_CLIENT_SECRET")
FABRIC_TENANT_ID=os.getenv("FABRIC_TENANT_ID")
FABRIC_SQL_ENDPOINT = os.getenv("FABRIC_SQL_ENDPOINT")
FABRIC_WAREHOUSE = os.getenv("FABRIC_WAREHOUSE")

# =====================================================
# SHAREPOINT
# =====================================================



SITE_HOSTNAME = "ilinksystemsinc449.sharepoint.com"
SITE_PATH = "IAT-iGenticProject"

GRAPH = "https://graph.microsoft.com/v1.0"

FILE_PATH = "DBTable/SOWData.xlsx"


# =====================================================
# AUTH
# =====================================================

def get_access_token():

    url = (
        f"https://login.microsoftonline.com/"
        f"{TENANT_ID}/oauth2/v2.0/token"
    )

    payload = {
        "grant_type": "client_credentials",
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "scope": "https://graph.microsoft.com/.default"
    }

    r = requests.post(url, data=payload)

    r.raise_for_status()

    return r.json()["access_token"]


def get_site_id(token):

    url = (
        f"{GRAPH}/sites/"
        f"{SITE_HOSTNAME}:/sites/{SITE_PATH}"
    )

    r = requests.get(
        url,
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    r.raise_for_status()

    return r.json()["id"]


# =====================================================
# DOWNLOAD FILE
# =====================================================

def download_excel(site_id, token):

    url = (
        f"{GRAPH}/sites/{site_id}"
        f"/drive/root:/{FILE_PATH}:/content"
    )

    r = requests.get(
        url,
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    r.raise_for_status()

    temp_file = tempfile.NamedTemporaryFile(
        delete=False,
        suffix=".xlsx"
    )

    temp_file.write(r.content)

    temp_file.close()

    return temp_file.name


# =====================================================
# UPLOAD FILE
# =====================================================

def upload_excel(site_id, token, local_file):

    url = (
        f"{GRAPH}/sites/{site_id}"
        f"/drive/root:/{FILE_PATH}:/content"
    )

    with open(local_file, "rb") as f:

        r = requests.put(
            url,
            headers={
                "Authorization": f"Bearer {token}"
            },
            data=f
        )

    r.raise_for_status()


# =====================================================
# FLATTEN
# =====================================================

def flatten_dict(d, parent_key="", sep="_"):

    items = {}

    for k, v in d.items():

        new_key = (
            f"{parent_key}{sep}{k}"
            if parent_key
            else k
        )

        if isinstance(v, dict):

            items.update(
                flatten_dict(v, new_key, sep)
            )

        elif isinstance(v, list):

            items[new_key] = v

        else:

            items[new_key] = v

    return items


# =====================================================
# MAIN
# =====================================================





def update_sharepoint_excel(payload):

    if payload is None:
        raise Exception("Payload is None")

    records = payload.get("data") or []

    token = get_access_token()
    site_id = get_site_id(token)

    local_excel = download_excel(
        site_id,
        token
    )

    try:

        # ---------------------------------------
        # Read existing sheets
        # ---------------------------------------

        main_df = pd.read_excel(
            local_excel,
            sheet_name="Main Data"
        )

        milestone_df = pd.read_excel(
            local_excel,
            sheet_name="fixed_bid_fields_milestones"
        )

        resource_df = pd.read_excel(
            local_excel,
            sheet_name="tm_fields_resources"
        )

        # ---------------------------------------
        # Process each record
        # ---------------------------------------

        for record in records:

            # Skip invalid records
            if not isinstance(record, dict):
                print(
                    f"Skipping invalid record: {record}"
                )
                continue

            filename = record.get("filename")

            if not filename:
                print(
                    "Skipping record without filename"
                )
                continue

            print(
                f"Processing filename: {filename}"
            )

            # ===================================
            # DELETE EXISTING RECORDS
            # ===================================

            if "filename" in main_df.columns:

                main_df = main_df[
                    main_df["filename"] != filename
                ]

            if (
                "parent_filename"
                in milestone_df.columns
            ):

                milestone_df = milestone_df[
                    milestone_df[
                        "parent_filename"
                    ] != filename
                ]

            if (
                "parent_filename"
                in resource_df.columns
            ):

                resource_df = resource_df[
                    resource_df[
                        "parent_filename"
                    ] != filename
                ]

            # ===================================
            # MAIN DATA
            # ===================================

            flat = flatten_dict(record)

            main_row = {}

            for k, v in flat.items():

                if not isinstance(v, list):

                    main_row[k] = v

            main_df = pd.concat(
                [
                    main_df,
                    pd.DataFrame([main_row])
                ],
                ignore_index=True
            )

            # ===================================
            # MILESTONES
            # ===================================

            fixed_bid = (
                record.get(
                    "fixed_bid_fields"
                )
                or {}
            )

            milestones = (
                fixed_bid.get(
                    "milestones"
                )
                or []
            )

            milestone_rows = []

            for milestone in milestones:

                if not isinstance(
                    milestone,
                    dict
                ):
                    continue

                row = milestone.copy()

                row[
                    "parent_filename"
                ] = filename

                milestone_rows.append(row)

            if milestone_rows:

                milestone_df = pd.concat(
                    [
                        milestone_df,
                        pd.DataFrame(
                            milestone_rows
                        )
                    ],
                    ignore_index=True
                )

            # ===================================
            # RESOURCES
            # ===================================

            tm_fields = (
                record.get("tm_fields")
                or {}
            )

            resources = (
                tm_fields.get(
                    "resources"
                )
                or []
            )

            resource_rows = []

            for resource in resources:

                if not isinstance(
                    resource,
                    dict
                ):
                    continue

                row = resource.copy()

                row[
                    "parent_filename"
                ] = filename

                resource_rows.append(row)

            if resource_rows:

                resource_df = pd.concat(
                    [
                        resource_df,
                        pd.DataFrame(
                            resource_rows
                        )
                    ],
                    ignore_index=True
                )

        # ---------------------------------------
        # Save updated sheets
        # ---------------------------------------

        with pd.ExcelWriter(
            local_excel,
            engine="openpyxl",
            mode="w"
        ) as writer:

            main_df.to_excel(
                writer,
                sheet_name="Main Data",
                index=False
            )

            milestone_df.to_excel(
                writer,
                sheet_name=(
                    "fixed_bid_fields_milestones"
                ),
                index=False
            )

            resource_df.to_excel(
                writer,
                sheet_name=(
                    "tm_fields_resources"
                ),
                index=False
            )

        # ---------------------------------------
        # Upload back to SharePoint
        # ---------------------------------------

        upload_excel(
            site_id,
            token,
            local_excel
        )

        # ---------------------------------------
        # Load to Warehouse
        # ---------------------------------------

        warehouse_result = (
            load_to_warehouse(payload)
        )

        return {
            "status": "success",
            "message":
                "SharePoint Excel updated successfully",
            "warehouse":
                warehouse_result
        }

    finally:

        if (
            local_excel
            and os.path.exists(local_excel)
        ):

            os.remove(local_excel)




# =====================================================
# FABRIC WAREHOUSE
# =====================================================


def get_warehouse_connection():

    conn = pyodbc.connect(
        f"""
        Driver={{ODBC Driver 18 for SQL Server}};
        Server={FABRIC_SQL_ENDPOINT};
        Database={FABRIC_WAREHOUSE};
        UID={FABRIC_CLIENT_ID};
        PWD={FABRIC_CLIENT_SECRET};
        Authentication=ActiveDirectoryServicePrincipal;
        Encrypt=yes;
        TrustServerCertificate=no;
        """
    )

    return conn


def load_to_warehouse(payload):

    conn = get_warehouse_connection()
    cursor = conn.cursor()

    try:

        insert_sql = """
        INSERT INTO dbo.sow_extracted_data_wh
        (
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
        VALUES
        (
            ?,?,?,?,?,?,?,?,?,?,
            ?,?,?,?,?,?,?,?,?,?,
            ?,?,?,?,?,?,?,?,?,?,
            ?,?,?,?,?,?,?,?,?,?
        )
        """

        records = payload.get("data") or []

        for record in records:

            # Skip completely invalid records
            if not record:
                continue

            filename = record.get("filename")

            if not filename:
                continue

            cursor.execute(
                """
                DELETE FROM dbo.sow_extracted_data_wh
                WHERE filename = ?
                """,
                filename
            )

            core = record.get("core_fields") or {}
            fixed_bid = record.get("fixed_bid_fields") or {}
            tm_fields = record.get("tm_fields") or {}

            milestones = fixed_bid.get("milestones") or []
            resources = tm_fields.get("resources") or []

            rows = []

            # =====================================================
            # Fixed Bid
            # =====================================================
            if milestones:

                for milestone in milestones:

                    milestone = milestone or {}

                    rows.append((
                        filename,
                        core.get("customer_account_name"),
                        core.get("project_name"),
                        core.get("project_type"),
                        core.get("po_number"),
                        core.get("sow_value"),
                        core.get("direct_billing_amount"),
                        core.get("microsoft_funding_amount"),
                        core.get("po_value"),
                        core.get("sow_start_date"),
                        core.get("sow_end_date"),
                        core.get("signed_by_customer"),
                        core.get("signed_by_ilink"),
                        core.get("sow_status"),
                        core.get("buyer_legal_name"),
                        core.get("seller_legal_name"),
                        core.get("buyer_address"),
                        core.get("seller_address"),
                        core.get("buyer_contact_details"),
                        core.get("seller_contact_details"),
                        core.get("buyer_country"),
                        core.get("seller_country"),
                        core.get("buyer_state"),
                        core.get("seller_state"),
                        core.get("net_payment_terms"),
                        core.get("sow_reference"),
                        core.get("description_of_services"),
                        core.get("billing_entity_name"),
                        core.get("gm_details"),
                        core.get("gm_details_note"),

                        None,
                        None,
                        None,
                        None,

                        milestone.get("milestone_name"),
                        milestone.get("estimated_effort"),
                        milestone.get("milestone_amount"),
                        milestone.get("scheduled_date"),
                        milestone.get("description"),

                        datetime.now()
                    ))

            # =====================================================
            # T&M
            # =====================================================
            elif resources:

                for resource in resources:

                    resource = resource or {}

                    rows.append((
                        filename,
                        core.get("customer_account_name"),
                        core.get("project_name"),
                        core.get("project_type"),
                        core.get("po_number"),
                        core.get("sow_value"),
                        core.get("direct_billing_amount"),
                        core.get("microsoft_funding_amount"),
                        core.get("po_value"),
                        core.get("sow_start_date"),
                        core.get("sow_end_date"),
                        core.get("signed_by_customer"),
                        core.get("signed_by_ilink"),
                        core.get("sow_status"),
                        core.get("buyer_legal_name"),
                        core.get("seller_legal_name"),
                        core.get("buyer_address"),
                        core.get("seller_address"),
                        core.get("buyer_contact_details"),
                        core.get("seller_contact_details"),
                        core.get("buyer_country"),
                        core.get("seller_country"),
                        core.get("buyer_state"),
                        core.get("seller_state"),
                        core.get("net_payment_terms"),
                        core.get("sow_reference"),
                        core.get("description_of_services"),
                        core.get("billing_entity_name"),
                        core.get("gm_details"),
                        core.get("gm_details_note"),

                        resource.get("role"),
                        resource.get("resource_count"),
                        resource.get("billing_rate"),
                        resource.get("billing_unit"),

                        None,
                        None,
                        None,
                        None,
                        None,

                        datetime.now()
                    ))

            # =====================================================
            # Core Only
            # =====================================================
            else:

                rows.append((
                    filename,
                    core.get("customer_account_name"),
                    core.get("project_name"),
                    core.get("project_type"),
                    core.get("po_number"),
                    core.get("sow_value"),
                    core.get("direct_billing_amount"),
                    core.get("microsoft_funding_amount"),
                    core.get("po_value"),
                    core.get("sow_start_date"),
                    core.get("sow_end_date"),
                    core.get("signed_by_customer"),
                    core.get("signed_by_ilink"),
                    core.get("sow_status"),
                    core.get("buyer_legal_name"),
                    core.get("seller_legal_name"),
                    core.get("buyer_address"),
                    core.get("seller_address"),
                    core.get("buyer_contact_details"),
                    core.get("seller_contact_details"),
                    core.get("buyer_country"),
                    core.get("seller_country"),
                    core.get("buyer_state"),
                    core.get("seller_state"),
                    core.get("net_payment_terms"),
                    core.get("sow_reference"),
                    core.get("description_of_services"),
                    core.get("billing_entity_name"),
                    core.get("gm_details"),
                    core.get("gm_details_note"),

                    None,
                    None,
                    None,
                    None,

                    None,
                    None,
                    None,
                    None,
                    None,

                    datetime.now()
                ))

            cursor.executemany(insert_sql, rows)

        conn.commit()

        return {
            "status": "success",
            "message": "Warehouse loaded successfully"
        }

    except Exception as e:

        conn.rollback()

        raise Exception(f"Warehouse Load Error: {str(e)}")

    finally:

        cursor.close()
        conn.close()


























# def load_to_warehouse(payload):

#     conn = get_warehouse_connection()
#     cursor = conn.cursor()

#     try:

#         insert_sql = """
#         INSERT INTO dbo.sow_extracted_data_wh
#         (
#             filename,
#             customer_account_name,
#             project_name,
#             project_type,
#             po_number,
#             sow_value,
#             direct_billing_amount,
#             microsoft_funding_amount,
#             po_value,
#             sow_start_date,
#             sow_end_date,
#             signed_by_customer,
#             signed_by_ilink,
#             sow_status,
#             buyer_legal_name,
#             seller_legal_name,
#             buyer_address,
#             seller_address,
#             buyer_contact_details,
#             seller_contact_details,
#             buyer_country,
#             seller_country,
#             buyer_state,
#             seller_state,
#             net_payment_terms,
#             sow_reference,
#             description_of_services,
#             billing_entity_name,
#             gm_details,
#             gm_details_note,
#             role,
#             resource_count,
#             billing_rate,
#             billing_unit,
#             milestone_name,
#             estimated_effort,
#             milestone_amount,
#             scheduled_date,
#             milestone_description,
#             load_timestamp
#         )
#         VALUES
#         (
#             ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
#             ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
#             ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
#             ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
#         )
#         """

#         for record in payload.get("data", []):

#             filename = record.get("filename")

#             if not filename:
#                 continue

#             # --------------------------------------
#             # Delete old records
#             # --------------------------------------
#             cursor.execute(
#                 """
#                 DELETE FROM dbo.sow_extracted_data_wh
#                 WHERE filename = ?
#                 """,
#                 filename
#             )

#             core = record.get("core_fields") or {}

#             fixed_bid = record.get("fixed_bid_fields") or {}
#             tm_fields = record.get("tm_fields") or {}

#             milestones = fixed_bid.get("milestones", [])
#             resources = tm_fields.get("resources", [])

#             rows = []

#             # ====================================================
#             # FIXED BID PROJECTS
#             # ====================================================
#             if milestones:

#                 for milestone in milestones:

#                     row = (
#                         filename,
#                         core.get("customer_account_name"),
#                         core.get("project_name"),
#                         core.get("project_type"),
#                         core.get("po_number"),
#                         core.get("sow_value"),
#                         core.get("direct_billing_amount"),
#                         core.get("microsoft_funding_amount"),
#                         core.get("po_value"),
#                         core.get("sow_start_date"),
#                         core.get("sow_end_date"),
#                         core.get("signed_by_customer"),
#                         core.get("signed_by_ilink"),
#                         core.get("sow_status"),
#                         core.get("buyer_legal_name"),
#                         core.get("seller_legal_name"),
#                         core.get("buyer_address"),
#                         core.get("seller_address"),
#                         core.get("buyer_contact_details"),
#                         core.get("seller_contact_details"),
#                         core.get("buyer_country"),
#                         core.get("seller_country"),
#                         core.get("buyer_state"),
#                         core.get("seller_state"),
#                         core.get("net_payment_terms"),
#                         core.get("sow_reference"),
#                         core.get("description_of_services"),
#                         core.get("billing_entity_name"),
#                         core.get("gm_details"),
#                         core.get("gm_details_note"),

#                         # Resource columns
#                         None,
#                         None,
#                         None,
#                         None,

#                         # Milestone columns
#                         milestone.get("milestone_name"),
#                         milestone.get("estimated_effort"),
#                         milestone.get("milestone_amount"),
#                         milestone.get("scheduled_date"),
#                         milestone.get("description"),

#                         datetime.now()
#                     )

#                     rows.append(row)

#             # ====================================================
#             # T&M PROJECTS
#             # ====================================================
#             elif resources:

#                 for resource in resources:

#                     row = (
#                         filename,
#                         core.get("customer_account_name"),
#                         core.get("project_name"),
#                         core.get("project_type"),
#                         core.get("po_number"),
#                         core.get("sow_value"),
#                         core.get("direct_billing_amount"),
#                         core.get("microsoft_funding_amount"),
#                         core.get("po_value"),
#                         core.get("sow_start_date"),
#                         core.get("sow_end_date"),
#                         core.get("signed_by_customer"),
#                         core.get("signed_by_ilink"),
#                         core.get("sow_status"),
#                         core.get("buyer_legal_name"),
#                         core.get("seller_legal_name"),
#                         core.get("buyer_address"),
#                         core.get("seller_address"),
#                         core.get("buyer_contact_details"),
#                         core.get("seller_contact_details"),
#                         core.get("buyer_country"),
#                         core.get("seller_country"),
#                         core.get("buyer_state"),
#                         core.get("seller_state"),
#                         core.get("net_payment_terms"),
#                         core.get("sow_reference"),
#                         core.get("description_of_services"),
#                         core.get("billing_entity_name"),
#                         core.get("gm_details"),
#                         core.get("gm_details_note"),

#                         # Resource columns
#                         resource.get("role"),
#                         resource.get("resource_count"),
#                         resource.get("billing_rate"),
#                         resource.get("billing_unit"),

#                         # Milestone columns
#                         None,
#                         None,
#                         None,
#                         None,
#                         None,

#                         datetime.now()
#                     )

#                     rows.append(row)

#             # ====================================================
#             # CORE ONLY PROJECTS
#             # ====================================================
#             else:

#                 row = (
#                     filename,
#                     core.get("customer_account_name"),
#                     core.get("project_name"),
#                     core.get("project_type"),
#                     core.get("po_number"),
#                     core.get("sow_value"),
#                     core.get("direct_billing_amount"),
#                     core.get("microsoft_funding_amount"),
#                     core.get("po_value"),
#                     core.get("sow_start_date"),
#                     core.get("sow_end_date"),
#                     core.get("signed_by_customer"),
#                     core.get("signed_by_ilink"),
#                     core.get("sow_status"),
#                     core.get("buyer_legal_name"),
#                     core.get("seller_legal_name"),
#                     core.get("buyer_address"),
#                     core.get("seller_address"),
#                     core.get("buyer_contact_details"),
#                     core.get("seller_contact_details"),
#                     core.get("buyer_country"),
#                     core.get("seller_country"),
#                     core.get("buyer_state"),
#                     core.get("seller_state"),
#                     core.get("net_payment_terms"),
#                     core.get("sow_reference"),
#                     core.get("description_of_services"),
#                     core.get("billing_entity_name"),
#                     core.get("gm_details"),
#                     core.get("gm_details_note"),

#                     None,
#                     None,
#                     None,
#                     None,

#                     None,
#                     None,
#                     None,
#                     None,
#                     None,

#                     datetime.now()
#                 )

#                 rows.append(row)

#             # Final validation
#             for row in rows:
#                 if len(row) != 40:
#                     raise Exception(
#                         f"Expected 40 columns but got {len(row)} "
#                         f"for filename {filename}"
#                     )

#             cursor.executemany(insert_sql, rows)

#         conn.commit()

#         return {
#             "status": "success",
#             "message": "Warehouse loaded successfully"
#         }

#     except Exception:
#         conn.rollback()
#         raise

#     finally:
#         cursor.close()
#         conn.close()
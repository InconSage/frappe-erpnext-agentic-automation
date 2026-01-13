import frappe
import os
from ..utils.response import api_response
from ..utils.rag_index import index_single_file
from ..utils.rag_retrieve import retrieve_query
# ============================================================
# LIST FILES WITH TRUE ABSOLUTE PHYSICAL PATH
# ============================================================

@frappe.whitelist(methods=["GET"], allow_guest=False)
def get_all_files():
    try:
        files = frappe.get_all(
            "File",
            fields=["name"],
            filters={
                "file_type": ["in", ["PDF", "DOC", "DOCX"]]
            }
        )

        result = []

        for f in files:
            file_doc = frappe.get_doc("File", f.name)

            # 🔥 THIS is the key line
            full_path = os.path.abspath(file_doc.get_full_path())

            result.append({
                "name":file_doc.name,
                "file_name": file_doc.file_name,
                "file_type": file_doc.file_type,
                "file_size": file_doc.file_size,
                "is_private": file_doc.is_private,
                "file_url": file_doc.file_url,
                "physical_path": full_path
            })

        return api_response(
            data=result,
            message="Fetched files with TRUE absolute physical path successfully"
        )

    except Exception:
        frappe.log_error(frappe.get_traceback(), "List Files Absolute Path Error")
        return api_response(
            data=None,
            message="Failed to fetch files",
            success=False,
            http_status=500
        )


@frappe.whitelist(methods=["POST"], allow_guest=False)
def index_file(file_name):
    try:
        file_doc = frappe.get_doc("File", file_name)
        if file_doc is None:
            return api_response(
                data={},
                message=f"{e}",
                success=False,
                http_status=500
            )
        # 🧵 Queue ONE job per file
        full_path = os.path.abspath(file_doc.get_full_path())
        frappe.enqueue(
            method="erp_agentic.utils.rag_index.index_single_file",
            queue="long",
            timeout=600,
            is_async=True,
            job_name=f"RAG Index {file_doc.file_name}",
            file_path=full_path
        )
        
        return api_response(
            data=[],
            message="Fetched files with TRUE absolute physical path successfully"
        )
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "List Files Absolute Path Error")
        return api_response(
            data={},
            message=f"{e}",
            success=False,
            http_status=500
        )


@frappe.whitelist(methods=["POST"], allow_guest=False)
def retrieval_query(query):
    try:
        query_res=retrieve_query(query=query)
        return api_response(
            data=query_res,
            message="Result"
        )

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Error")
        return api_response(
            data={},
            message=f"{e}",
            success=False,
            http_status=500
        )
#!LOAD=>CHUNK=>EMBEDDING=>VECTOR STORE
#!QUERY=>EMBEDDING=>VECTOR STORE START=>VECTOR SIMILARITY SEARCH=>CONTEXT FROM SIMILARITY SEARCH=>SENT TO LLM
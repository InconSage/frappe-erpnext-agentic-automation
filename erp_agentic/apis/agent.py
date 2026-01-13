import frappe
from ..utils.response import api_response,api_response_alt
from pathlib import Path
from ..utils.sql_chat import llm_sql_query
from ..utils.agent_chat import agent_chat



@frappe.whitelist(methods=["POST"], allow_guest=False)
def text_sql_query(user_query):
    try:
        chat_response=llm_sql_query(question=user_query)
        return chat_response
        # return api_response(
        #     data={"response":chat_response},
        #     message="Response",
        #     success=True,
        #     http_status=201
        # )
        #!"details":result_details

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Failed to get a response ")
        return api_response(
            data=None,
            message=f"{e}",
            success=False,
            http_status=500
        )
    
@frappe.whitelist(methods=["POST"], allow_guest=False)
def chat_with_agent(user_query):
    try:
        chat_response=agent_chat(user_query=user_query)
      
        return api_response_alt(
            data={"response":chat_response},
            message="Response",
            success=True,
            http_status=201
        )
      

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Failed to get a response ")
        return api_response_alt(
            data=None,
            message=f"{e}",
            success=False,
            http_status=500
        )
import frappe

def api_response(data=None, message="OK", success=True, http_status=200):
    frappe.local.response["http_status_code"] = http_status
    
    
    return {
        "status": "success" if success else "error",
        "message": message,
        "data": data,
    }


def api_response_alt(data=None, message="OK", success=True, http_status=200):
    frappe.local.response["http_status_code"] = http_status
    frappe.local.response["data"] = data
    frappe.local.response["status"] = success
    
    return message
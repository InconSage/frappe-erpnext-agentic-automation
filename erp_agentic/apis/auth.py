import frappe 
from ..utils.response import api_response
from frappe.auth import LoginManager

@frappe.whitelist(allow_guest=True)
def app_login(usr, pwd):
    try:
        login_manager = LoginManager()
        login_manager.authenticate(usr, pwd)
        login_manager.post_login()

        user = login_manager.user

        key_details = generate_key(user)
        user_details = get_user_details(user)

        combined_token = f"Token {key_details.get('api_key')}:{key_details.get('api_secret')}"

        return api_response(
            data={
                "user": user_details,
                "tokens": {
                    "sid": frappe.session.sid,
                    "api_key": key_details.get("api_key"),
                    "api_secret": key_details.get("api_secret"),
                    "auth_token": combined_token
                },
            },
            message="Logged In",
            success=True,
            http_status=200,
        )

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "App Login Error")
        return api_response(
            data=None,
            message="Invalid username or password",
            success=False,
            http_status=401,
        )



def generate_key(user):
    user_doc = frappe.get_doc("User", user)
    api_secret = api_key = ""

    # Generate API Key & Secret if missing
    if not user_doc.api_key and not user_doc.api_secret:
        api_secret = frappe.generate_hash(length=15)
        api_key = frappe.generate_hash(length=15)
        user_doc.api_key = api_key
        user_doc.api_secret = api_secret
        user_doc.save(ignore_permissions=True)
    else:
        api_secret = user_doc.get_password("api_secret")
        api_key = user_doc.api_key

    return {"api_secret": api_secret, "api_key": api_key}


def get_user_details(user):
    return frappe.get_all(
        "User",
        filters={"name": user},
        fields=[
            "name",
            "first_name",
            "last_name",
            "email",
            "mobile_no",
            "gender",
            "role_profile_name",
        ],
        limit=1,
    )[0]
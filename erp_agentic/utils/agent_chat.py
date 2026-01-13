import frappe
from openai import OpenAI
from ..utils.prompts import SYSTEM_PROMPT


def get_openai_client():
    api_key = frappe.conf.get("OPENAI_API_KEY")
    if not api_key:
        frappe.throw("OpenAI API key not found in site_config.json")

    #! OpenAI SDK reads from env
    return OpenAI(api_key=api_key)


def agent_chat(user_query):
    client = get_openai_client()

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_query}
    ]

    response = client.chat.completions.create(
        model="gpt-5.2",
        messages=messages
    )

    return response.choices[0].message.content
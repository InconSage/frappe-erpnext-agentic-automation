import frappe
import json
from openai import OpenAI
from ..utils.memory import get_memory_client

@frappe.whitelist(methods=["POST"], allow_guest=False)
def mem0_chat(user_query: str):
    try:
        memory_client = get_memory_client()
        client = OpenAI(api_key=frappe.conf.get("OPENAI_API_KEY"))

        user_id = frappe.session.user or "anonymous"

        # 🔍 Search memory
        search_mem = memory_client.search(user_query, user_id=user_id)

        memories = [
            f"{m.get('id')}: {m.get('memory')}"
            for m in search_mem.get("results", [])
        ]

        system_prompt = f"""
You are an assistant with long-term memory.
Relevant past context:
{json.dumps(memories, indent=2)}
"""

        response = client.chat.completions.create(
            model="gpt-5.2",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_query}
            ]
        )

        ai_result = response.choices[0].message.content

        # 🧠 Store memory
        memory_client.add(
            messages=[
                {"role": "user", "content": user_query},
                {"role": "assistant", "content": ai_result}
            ],
            user_id=user_id,
            metadata={
                "source": "frappe_api",
                "module": "erp_agentic"
            }
        )

        return {
            "success": True,
            "response": ai_result
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "mem0_chat failed")
        return {
            "success": False,
            "error": str(e)
        }

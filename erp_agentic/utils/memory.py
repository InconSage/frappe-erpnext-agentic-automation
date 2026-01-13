import frappe
from mem0 import Memory

def get_memory_client():
    openai_key = frappe.conf.get("OPENAI_API_KEY")
    if not openai_key:
        frappe.throw("OPENAI_API_KEY missing in site_config.json")

    mem_config = {
        "version": "v1.1",

        "embedder": {
            "provider": "openai",
            "config": {
                "api_key": openai_key,
                "model": "text-embedding-3-large"
            }
        },

        "llm": {
            "provider": "openai",
            "config": {
                "api_key": openai_key,
                "model": "gpt-5.2"
            }
        },

        "vector_store": {
            "provider": "chroma",
            "config": {
                "path": frappe.get_site_path("chroma_db"),
                "collection_name": "sage_memory"
            }
        }

        # 🚫 graph_store REMOVED
    }

    return Memory.from_config(mem_config)

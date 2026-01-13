from typing_extensions import TypedDict
from typing import Optional, List, Literal

import frappe
from openai import OpenAI
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.mongodb import MongoDBSaver
from erpnext.selling.doctype.sales_order.sales_order import make_delivery_note


# =========================================================
# OpenAI Client
# =========================================================
def get_openai_api_key():
    api_key = frappe.conf.get("OPENAI_API_KEY")
    if not api_key:
        frappe.throw("OPENAI_API_KEY not found in site_config.json")
    return api_key


client = OpenAI(api_key=get_openai_api_key())


# =========================================================
# LangGraph State
# =========================================================
class SalesOrderState(TypedDict):
    sales_order_id: str
    customer: str
    customer_name: str
    transaction_date: str
    delivery_date: str
    total_qty: int
    base_grand_total: str
    items: List[str]
    tc_name: Optional[str]

    order_summary: Optional[str]
    is_approved: Optional[str]
    is_released: Optional[str]


# =========================================================
# Graph Nodes
# =========================================================
def so_approval(state: SalesOrderState):
    prompt = f"""
Generate:
1. Order summary
2. Risk analysis
3. Customer nature (LOW / MEDIUM / HIGH)

Sales Order: {state["sales_order_id"]}
Customer: {state["customer_name"]}
Transaction Date: {state["transaction_date"]}
Delivery Date: {state["delivery_date"]}
Total Qty: {state["total_qty"]}
Base Amount: {state["base_grand_total"]}
Items: {state["items"]}
Terms: {state.get("tc_name")}
"""

    response = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[{"role": "user", "content": prompt}],
    )

    state["order_summary"] = response.choices[0].message.content.strip()
    return state


def update_so(state: SalesOrderState):
    so = frappe.get_doc("Sales Order", state["sales_order_id"])
    so.custom_order_remark = state["order_summary"]
    so.save(ignore_permissions=True)
    frappe.db.commit()
    return state


def re_assess_so(state: SalesOrderState):
    prompt = f"""
Reply with ONE WORD only:
approved OR not_approved

Based on the analysis below:
{state["order_summary"]}
"""

    response = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[{"role": "user", "content": prompt}],
    )

    state["is_approved"] = response.choices[0].message.content.strip().lower()
    return state


def release_dn(state: SalesOrderState):
    try:
        make_delivery_note(state["sales_order_id"])
        state["is_released"] = "released"
    except Exception:
        state["is_released"] = "failed"
    return state


def end_node(state: SalesOrderState):
    return state


def evaluate_response(state: SalesOrderState) -> Literal["release_dn", "end_node"]:
    if state.get("is_approved") == "approved":
        return "release_dn"
    return "end_node"


# =========================================================
# Build Graph
# =========================================================
graph = StateGraph(SalesOrderState)

graph.add_node("so_approval", so_approval)
graph.add_node("update_so", update_so)
graph.add_node("re_assess_so", re_assess_so)
graph.add_node("release_dn", release_dn)
graph.add_node("end_node", end_node)

graph.add_edge(START, "so_approval")
graph.add_edge("so_approval", "update_so")
graph.add_edge("update_so", "re_assess_so")
graph.add_conditional_edges("re_assess_so", evaluate_response)
graph.add_edge("release_dn", "end_node")
graph.add_edge("end_node", END)


# =========================================================
# Enqueue Wrapper (called from hook)
# =========================================================
def enqueue_on_submit(doc, method=None):
    frappe.enqueue(
        method="erp_agentic.overrides.sales_order_langgraph.run_sales_order_agent",
        queue="long",
        timeout=1200,
        is_async=True,
        job_name=f"SO-AI-{doc.name}",
        docname=doc.name,
    )


# =========================================================
# Background Worker Job
# =========================================================
def run_sales_order_agent(docname):
    try:
        # Prevent duplicate runs
        cache_key = f"so_ai_running_{docname}"
        if frappe.cache().get_value(cache_key):
            return
        frappe.cache().set_value(cache_key, 1, expires_in_sec=1800)

        doc = frappe.get_doc("Sales Order", docname)

        initial_state: SalesOrderState = {
            "sales_order_id": doc.name,
            "customer": doc.customer,
            "customer_name": doc.customer_name,
            "transaction_date": str(doc.transaction_date),
            "delivery_date": str(doc.delivery_date),
            "total_qty": doc.total_qty,
            "base_grand_total": str(doc.base_grand_total),
            "items": [d.item_code for d in doc.items],
            "tc_name": doc.tc_name,
            "order_summary": None,
            "is_approved": None,
            "is_released": None,
        }

        DB_URL = "mongodb://localhost:27017"

        with MongoDBSaver.from_conn_string(DB_URL) as cp:
            app = graph.compile(checkpointer=cp)

            app.invoke(
                initial_state,
                config={
                    "configurable": {
                        "thread_id": doc.name
                    }
                }
            )

    except Exception:
        frappe.log_error(
            frappe.get_traceback(),
            f"Sales Order AI Agent Failed: {docname}"
        )

import frappe
from langchain_openai import ChatOpenAI
from langchain_community.utilities import SQLDatabase
from langchain_community.agent_toolkits import create_sql_agent


# -----------------------------
# OpenAI key
# -----------------------------
def get_openai_api_key():
    api_key = frappe.conf.get("OPENAI_API_KEY")
    if not api_key:
        frappe.throw("OpenAI API key not found in site_config.json")
    return api_key


# -----------------------------
# DB URI
# -----------------------------
def get_db_uri():
    db_user = frappe.conf.get("db_user")
    db_password = frappe.conf.get("db_root_password")
    db_name = frappe.conf.get("db_name")
    db_host = frappe.conf.get("db_host", "localhost")

    

    if not db_user or not db_password or not db_name:
        frappe.throw("Database credentials missing in site_config.json")

    return f"mysql+pymysql://{db_user}:{db_password}@{db_host}/{db_name}"



# -----------------------------
# Setup
# -----------------------------
API_KEY = get_openai_api_key()
DB_URI = get_db_uri()

#!DB DEFINE
db = SQLDatabase.from_uri(
    DB_URI,
    include_tables=[
        "tabCustomer",
        "tabSales Invoice",
        "tabSales Invoice Item",
        "tabSales Order",
        "tabSales Order Item",
        "tabDelivery Note",
        "tabPurchase Invoice",
        "tabPurchase Invoice Item",
        "tabItem",
        "tabGL Entry",
        "tabItem Group",
        "tabEmployee",
        "tabUser"

    ],
    sample_rows_in_table_info=2,   # helps LLM understand schema
)


#!LLM DEFINE
llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0,
    api_key=API_KEY,
)

# -----------------------------
# SQL Agent (stable)
# -----------------------------
#!DEFINE SQL AGENT
sql_agent = create_sql_agent(
    llm=llm,
    db=db,
    verbose=True,
)


#! -----------------------------
#! API function
#! -----------------------------
def llm_sql_query(question: str):
    """
    Convert natural language → SQL → result
    """

    response = sql_agent.invoke(
        {"input": question}
    )

    return {
        "result": response["output"]
    }

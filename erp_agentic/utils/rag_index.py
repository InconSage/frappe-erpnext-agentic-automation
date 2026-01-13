# frappe_rag/utils/rag_index.py

import frappe

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_qdrant import QdrantVectorStore


def get_openai_embeddings():
    """
    Fetch OpenAI key from site_config.json
    and pass it directly to OpenAIEmbeddings
    """
    api_key = frappe.conf.get("OPENAI_API_KEY")

    if not api_key:
        frappe.throw("❌ OpenAI API key not found in site_config.json")

    return OpenAIEmbeddings(
        model="text-embedding-3-large",
        api_key=api_key
    )


def index_single_file(file_path):
    try:

        # 📄 Load PDF
        loader = PyPDFLoader(file_path=file_path)
        docs = loader.load()

        # ✂️ Chunk
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=400
        )
        chunks = text_splitter.split_documents(docs)

        # 🧠 Embeddings (key injected directly)
        embeddings = get_openai_embeddings()

        # 🧲 Store in Qdrant
        QdrantVectorStore.from_documents(
            documents=chunks,
            embedding=embeddings,
            url="http://localhost:6333",
            collection_name="erp_agentic"
        )

        frappe.logger().info("✅ RAG indexing done")
        return {
                "success":True,
                "msg":"Successfully indexed"
            }
    except Exception as e:
             {
                "success":False,
                "msg":f"Successfully indexed{e}"
            }


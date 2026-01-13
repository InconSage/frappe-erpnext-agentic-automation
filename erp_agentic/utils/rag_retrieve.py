import frappe
from openai import OpenAI
from langchain_community.vectorstores import Qdrant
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




def retrieve_query(query: str, top_k: int = 5):
    #!GET THE EMBEDDING
    openai_embeddings=get_openai_embeddings()
    #!VECTOR STORE REINITIALIZE 
    vector_store=QdrantVectorStore.from_existing_collection(
        embedding=openai_embeddings,
        url="http://localhost:6333/",
        collection_name="erp_rag"
    )
    client=OpenAI(api_key=frappe.conf.get("OPENAI_API_KEY"))

    #!RELEVANT CHUNKS FETCHING
    vector_results=vector_store.similarity_search(query)

    context_str="\n\n\n".join([f"""Page Content{vector_result.page_content}\nPage Number:{vector_result.metadata['page_label']}
    \nFile Location {vector_result.metadata['source']}""" for vector_result in vector_results])

    # print(context_str)
    #!
    SYSTEM_PROMPT=f""" 
    YOU ARE AN HELPFUL AI ASSISTANT WHO ANSWERS QUERIES BASED ON AVAILABLE CONTENT AND RETURNS DATA WITH
    CONTEXT RETRIEVED FROM PDF ALONG WITH PAGE NUMBER AND CONTENT.
    CONTEXT:
    {context_str}
    """
    msg_history=[{
            "role":"system",
            "content":SYSTEM_PROMPT
        },
        {"role":"user",
        "content":query
        }

        ]
       
    response_entity=client.chat.completions.create(
                model="gpt-5.2",
                messages = msg_history,
        )
    
    response_content=response_entity.choices[0].message.content
        
    return response_content



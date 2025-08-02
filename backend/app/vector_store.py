from langchain_community.document_loaders import JSONLoader
from langchain_community.vectorstores import Qdrant
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from app.config import JSON_PATH, QDRANT_PATH, COLLECTION_NAME
from langchain.text_splitter import RecursiveCharacterTextSplitter
embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001")

# def load_documents():
#     loader = JSONLoader(
#         file_path=JSON_PATH,
#         jq_schema=".",
#         text_content=False,
#     )
#     return loader.load()

def init_vector_store():
#     documents = load_documents()
#     text_splitter = RecursiveCharacterTextSplitter(
#         chunk_size=500,
#         chunk_overlap=50
#     )
#     split_docs = text_splitter.split_documents(documents)
    vectordb = Qdrant.from_existing_collection(
        # split_docs,
        embeddings,
        path=QDRANT_PATH,
        collection_name=COLLECTION_NAME,
    )
    return vectordb
import os
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS

load_dotenv()

class IngestionEngine:
    def __init__(self):
        # Local embeddings (free, saves API quota)
        self.embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            separators=["\n\n", "\n", " ", ""]
        )

    def process_documents(self, file_paths):
        """Parses documents and builds/updates the FAISS index."""
        all_docs = []
        for file_path in file_paths:
            if file_path.endswith(".pdf"):
                loader = PyPDFLoader(file_path)
            elif file_path.endswith(".txt"):
                loader = TextLoader(file_path)
            else:
                continue
            
            raw_docs = loader.load()
            chunked_docs = self.text_splitter.split_documents(raw_docs)
            all_docs.extend(chunked_docs)
        
        if not all_docs:
            return None

        # Build and save FAISS locally
        vector_db = FAISS.from_documents(all_docs, self.embeddings)
        index_path = os.getenv("FAISS_INDEX_PATH", "./vectorstore/db_faiss")
        os.makedirs(os.path.dirname(index_path), exist_ok=True)
        vector_db.save_local(index_path)
        return vector_db

    def get_retriever(self):
        """Loads index and returns a retriever for the agents."""
        index_path = os.getenv("FAISS_INDEX_PATH", "./vectorstore/db_faiss")
        if os.path.exists(index_path):
            vector_db = FAISS.load_local(
                index_path, 
                self.embeddings, 
                allow_dangerous_deserialization=True
            )
            return vector_db.as_retriever(search_kwargs={"k": 5})
        return None
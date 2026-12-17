
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFDirectoryLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from services.embedding import GeminiEmbedding
from database.db import get_connection
from pgvector.psycopg2 import register_vector


load_dotenv()


        
class FetchKnowledge:
    def __init__(self):
        self.loadPdf()
    
    def loadPdf(self):
        loader = PyPDFDirectoryLoader("pdf/")
        documents = loader.load()
        
        self.str=""
        for doc in documents:
            self.str+=doc.page_content
        self.createChunks()
            
    def createChunks(self):
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=800,
            chunk_overlap=150
        )
        self.chunks = text_splitter.split_text(self.str)
        print(self.chunks[0],type(self.chunks),type(self.chunks[0]),len(self.chunks))
        # print(f"Total chunks ready for embedding: {len(self.chunks)}")
        self.getEmbedding()
        
    def getEmbedding(self):
        self.e=GeminiEmbedding()
        self.embeddings=self.e.get_embeddings(self.chunks)
        self.storeEmbeddings()
        
    def storeEmbeddings(self):
        conn = get_connection()
        register_vector(conn)
        cur = conn.cursor()
        
        for idx,chunk in enumerate(self.chunks):
            try:
                cur.execute("""
                    INSERT INTO advice_embeddings (information, embedding)
                    VALUES (%s,%s::vector)
                    
                """, (chunk, self.embeddings[idx]))

            except Exception as e:
                print(e)
                return {"message": "Some problem occured while storing the embeddings"}
                
            finally:
                conn.commit()
        cur.close()
        conn.close()

        return {"message": "Embedding stored ✅"}
        
        

fk=FetchKnowledge()

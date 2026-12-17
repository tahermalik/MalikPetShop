from database.db import get_connection
from pgvector.psycopg2 import register_vector
from abc import ABC,abstractmethod


class VectorServiceDatabase(ABC):
    @abstractmethod
    def add_product_embedding(self,product_id,productName, description, usp, embedding):
        pass
    
    @abstractmethod
    def addProductsEmbedding(self,embeddings: list, payload: list):
        pass
    
    @abstractmethod
    def deleteProduct(self,product_id: str):
        pass
    
    @abstractmethod
    def hard_reset(self):
        pass
    
    
    

class PostgreSQLDB(VectorServiceDatabase):
    def add_product_embedding(self,product_id,productName, description, usp, embedding):
        conn = get_connection()
        register_vector(conn)
        cur = conn.cursor()
        
        try:
            cur.execute("""
                INSERT INTO product_embeddings (product_id, productName,description, usp, embedding)
                VALUES (%s,%s, %s, %s, %s::vector)
                ON CONFLICT (product_id) DO UPDATE SET
                    productName= EXCLUDED.productName,
                    description = EXCLUDED.description,
                    usp = EXCLUDED.usp,
                    embedding = EXCLUDED.embedding;
            """, (product_id,productName, description, usp, embedding))

        except Exception as e:
            print(e)
            return {"message": "Some problem occured while storing the embeddings"}
            
        finally:
            conn.commit()
            cur.close()
            conn.close()

        return {"message": "Embedding stored ✅"}

    def addProductsEmbedding(self,embeddings: list, payload: list):
        """Hard reset then bulk insert all product embeddings"""
        conn = get_connection()
        register_vector(conn)
        cur = conn.cursor()
        
        try:

            # mirror hard_reset — wipe everything first
            cur.execute("DELETE FROM product_embeddings;")

            for i, obj in enumerate(payload):
                cur.execute("""
                    INSERT INTO product_embeddings (product_id, productName,description, usp, embedding)
                    VALUES (%s, %s,%s, %s, %s::vector)
                    ON CONFLICT (product_id) DO UPDATE SET
                        productName=EXCLUDED.productName,
                        description = EXCLUDED.description,
                        usp         = EXCLUDED.usp,
                        embedding   = EXCLUDED.embedding;
                """, (
                    str(obj["_id"]),
                    obj["productName"],
                    obj["description"],
                    obj["usp"],
                    embeddings[i]
                ))
                
        except Exception as e:
            return {"message": "Problem occured while storing embeddings"}
                
        finally:
            conn.commit()
            cur.close()
            conn.close()
            
        return {"message": "Embedding stored ✅"}

    def deleteProduct(self,product_id: str):
            """Mirror of rebuild_faiss — just delete the product by id"""
            conn = get_connection()
            cur = conn.cursor()

            cur.execute("""
                DELETE FROM product_embeddings
                WHERE product_id = %s;
            """, (product_id,))

            conn.commit()
            cur.close()
            conn.close()
        
    def hard_reset(self):
            """Wipe all embeddings"""
            conn = get_connection()
            cur = conn.cursor()
            cur.execute("DELETE FROM product_embeddings;")
            conn.commit()
            cur.close()
            conn.close()

    


# Searching according to cosine similarity but what if we chnaged serach tenchique in future

class SearchProductClass(ABC):
    @abstractmethod
    def search_similar_products(self,query_embedding,top_k):
        pass
    
    
class CosineSearch(SearchProductClass):
    def __init__(self):
        pass
    
    def search_similar_products(self, query_embedding, top_k=5):
        conn = get_connection()
        register_vector(conn)
        cur = conn.cursor()
        

        # <=> for cosine similarity and thereby array is converted into the vector so that comarison can be done
        cur.execute("""
            SELECT product_id, productName, description, usp
            FROM product_embeddings
            ORDER BY embedding <=> %s::vector   
            LIMIT %s;
        """, (query_embedding, top_k))

        results = cur.fetchall()
        

        cur.close()
        conn.close()

        # format output
        output = []
        # print(results)
        for row in results:
            output.append({
                "product_id": row[0],
                "productName":row[1],
                "description": row[2],
                "usp": row[3]
            })
            
        # print(output)

        return output
    
    def search_advice(self, query_embedding, top_k=5):
        conn = get_connection()
        register_vector(conn)
        cur = conn.cursor()
        

        # <=> for cosine similarity and thereby array is converted into the vector so that comarison can be done
        cur.execute("""
            SELECT information, embedding
            FROM advice_embeddings
            ORDER BY embedding <=> %s::vector   
            LIMIT %s;
        """, (query_embedding, top_k))

        results = cur.fetchall()
        

        cur.close()
        conn.close()

        # format output
        output = []
        for row in results:
            output.append({
                "information": row[0]
            })
            
        # print(output)
        

        return output
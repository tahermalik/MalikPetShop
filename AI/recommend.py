from services.embedding import GeminiEmbedding
class Recommender:
    def __init__(self,productIngestionVS, productSearchVS):
        # just need to change this OBJ to have diff embedding generation
        self.e=GeminiEmbedding()
        
        self.productIngestionVS=productIngestionVS
        self.productSearchVS=productSearchVS
    
    def ingest_products(self,payload : list):
        if (len(payload)==0):
            return {"status": "no products to ingest"}
        key_list=[]
        value_list=[]
        for obj in payload:
            key_list.append(obj["_id"])
            combinedData=f"DESCRIPTION:{obj["description"]}. USP:{obj["usp"]}"
            value_list.append(combinedData)
            
        # result is an list of list whereas each inner list is of length 1536
        result=self.e.get_embeddings(value_list) # getting the embeddings
        
        # passing the embedding to the VS so that it can be stored in the database
        response=self.productIngestionVS.addProductsEmbedding(result,payload)
        return response
    
    
    # in this case payload will be an object
    def ingest_product(self,payload):
        if (len(payload.keys())==0):
            return {"status": "no product to ingest"}
        key_list=[payload["_id"]]
        combinedData=f"DESCRIPTION:{payload["description"]}. USP:{payload["usp"]}"
        value_list=[combinedData]
            
        # result is an list of list whereas each inner list is of length 1536
        result=self.e.get_embedding(value_list[0])
        
        response=self.productIngestionVS.add_product_embedding(payload["_id"],payload["productName"],payload["description"],payload["usp"],result)
        return response
    
    def recommend_products(self,userQuery: str):
        print("Hola" ,"-->",userQuery)
        embedding=self.e.get_embedding(userQuery)
        
        # will return the list of dictionary
        return self.productSearchVS.search_similar_products(embedding,top_k=5)
    
    def recommend_advice(self,userQuery:str):
        embedding=self.e.get_embedding(userQuery)
        return self.productSearchVS.search_advice(embedding,top_k=5)
        
        
    
    
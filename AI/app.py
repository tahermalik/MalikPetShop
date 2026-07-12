from fastapi import FastAPI
from recommend import Recommender

from services.vector_service import PostgreSQLDB
from services.vector_service import CosineSearch

from fastapi.middleware.cors import CORSMiddleware
import redis
import os
import json
import threading
from abc import ABC, abstractmethod



    
class Ingestion():
    def __init__(self,recommender):
        self.recommender=recommender
    
    def ingestProducts(self,payload:dict):
        products_data=payload["products"]   # products_data will be an array of objects
        return self.recommender.ingest_products(products_data)
    
    def ingestProduct(self,payload:dict):
        product_data=payload["product"]   # product_data will be an object  
        return self.recommender.ingest_product(product_data)
    

class Recommendation():
    def __init__(self,recommender):
        self.recommender=recommender
    
    def recommendProducts(self,query:dict):
        userQuery=query["userQuery"]
        return self.recommender.recommend_products(userQuery)
        
    
# this is an interface in general
# Now no instantiation can be done
class QueueConsumer(ABC):
    @abstractmethod
    def consumeQueue(self,callback):
        pass
    
class RedisQueueConsumer(QueueConsumer):
    def __init__(self,redisClient,timeout,queueName):
        self.r=redisClient
        self.timeout=timeout
        self.queueName=queueName
    
    def consumeQueue(self,callback):
        while True:
            result = self.r.brpop(self.queueName, timeout=self.timeout)
            if result is None:
                continue
            _, data = result
            products = json.loads(data)
            callback(products)

class RecommenderApp():
    def __init__(self):
        self.app = FastAPI(
            title="MalikPetShop Recommender",
            version="1.0.0"
        )

        # implementing cors so that preflight request dont fail
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=[
                "http://localhost:5173",
                "http://localhost:5174",
                "https://malik-pet-shop-main.vercel.app",
                "malik-pet-shop-main-ovj0mol0i-taher-maliks-projects.vercel.app",
                "https://malik-pet-shop.vercel.app"
                
            ],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
        
        # if backend database chages just change the obj
        self.productIngestion=PostgreSQLDB()
        
        # if search approach changes just change this object
        self.productSearch=CosineSearch()
        
        self.recommender=Recommender(self.productIngestion,self.productSearch)
        
        # so if we in future we change the queue via which async communication need to be done then it can be done easily
        # self.r = redis.Redis(host='localhost') ## for local host stuff
        self.r = redis.Redis(host=os.getenv("REDIS_URL"))
        self.queueObj=RedisQueueConsumer(self.r,5,"ToIngest")
        
        # # start consumer in background
        self.t = threading.Thread(target=self.queueObj.consumeQueue,args=(self.recommender.ingest_products,), daemon=True)
        self.t.start()
        
        self.ingestion=Ingestion(self.recommender)
        self.recommendationObj=Recommendation(self.recommender)
        
        
    def healthCheck(self):
        return {"status":"ok"}
    
    def routesRegistry(self):
        # passing the definition of the function
        self.app.get("/health")(self.healthCheck)
        self.app.post("/ingest")(self.ingestion.ingestProducts)
        self.app.post("/ingestSingleProduct")(self.ingestion.ingestProduct)
        self.app.post("/recommend")(self.recommendationObj.recommendProducts)
        

server = RecommenderApp()
server.routesRegistry()
app=server.app
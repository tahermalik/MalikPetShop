from fastapi import FastAPI
from recommend import Recommender
from langchain_core.output_parsers import StrOutputParser
from typing import Literal
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
import os
from pydantic import BaseModel, Field
from services.vector_service import PostgreSQLDB
from services.vector_service import CosineSearch
from services.augmentation_service import AugmentationGemini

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
    
    def recommendProducts(self,query:str):
        return self.recommender.recommend_products(query)
    
    def recommendAdvice(self,query:str):
        return self.recommender.recommend_advice(query)
    
    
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

   
class YesNo(BaseModel):
    answer: Literal["Recommend","Don't Recommend"] = Field(description="if the query is asking for recommendation from product answer - recommend otherwise dont recommend")
        
class DecisionClass:
    def __init__(self):
        # if backend database chages just change the obj
        self.productIngestion=PostgreSQLDB()
        
        # if search approach changes just change this object
        self.productSearch=CosineSearch()
        
        self.recommender=Recommender(self.productIngestion,self.productSearch)
        
        self.recommendationObj=Recommendation(self.recommender)
        
        # just need to change this object if LLM gets changed
        self.augmentaion=AugmentationGemini()
    
    def makeDecision(self,query:dict):
        try:
            print("Helo inside decision making")
            query=query["userQuery"]
            
            llm = ChatGoogleGenerativeAI(
                model="gemini-3.5-flash-lite",
                temperature=0,
                timeout=30,
                max_retries=1,
            )

            # making use of the structured LLM
            structured_llm=llm.with_structured_output(YesNo)

            template = ChatPromptTemplate.from_messages([
                ("system", "You are a helpful {role}."),
                ("human", "query :- {query} \n\n "), 
            ]
            )

            chain = template | structured_llm 

            result = chain.invoke({"query":f"{query}","role":"Advisor"})
            option = dict(result)["answer"]

            if(option == "Recommend"):
                print("We need to recommend products")
                products=self.recommendationObj.recommendProducts(query)
                return self.augmentaion.augmentationProductDesc(products,query)
                
            else:
                print("No recommendation is needed")
                advices=self.recommendationObj.recommendAdvice(query)
                data=self.augmentaion.augmentationAdvice(advices,query)
                l=[]
                l.append(data)
                return l
        except Exception as e:
            print(e)
            
            
            
            
            
       

class ChatBot():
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
        self.decisionObj=DecisionClass()
        
        
    def healthCheck(self):
        return {"status":"ok"}
    
    def routesRegistry(self):
        # passing the definition of the function
        self.app.get("/health")(self.healthCheck)
        self.app.post("/ingest")(self.ingestion.ingestProducts)
        self.app.post("/ingestSingleProduct")(self.ingestion.ingestProduct)
        self.app.post("/chat")(self.decisionObj.makeDecision)
   

server = ChatBot()
server.routesRegistry()
app=server.app
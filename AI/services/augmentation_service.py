from abc import ABC, abstractmethod
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from typing import List, Optional
from pydantic import BaseModel, Field

# augmentation and Generation
class AugmentationClass(ABC):
    @abstractmethod
    def augmentationAdvice(self,advices:list,query:str):
        pass
    
    @abstractmethod
    def augmentationProductDesc(self,products:list,query:str):
        pass
    
class AugmentationAdviceStructure(BaseModel):
    summary: str = Field(description="1-2 sentences answering the question directly")
    advice: str = Field(description="Synthesized recommendations, not chunk-by-chunk summaries")
    warnings: List[str] = Field(default_factory=list, description="Risks, caveats, or conflicts between chunks")
    not_covered: Optional[str] = Field(
        default=None,
        description="One line on important gaps. Null if the chunks cover the question well enough",
    )
    sufficient_context: bool = Field(
        description="False ONLY if no chunk is relevant to the question"
    )    
    
class AugmentationDescStructure(BaseModel):
    summaries: List[str] = Field(description="One query-focused summary per product description, in the same order and with the same number of items as the input")          

    
    
class AugmentationGemini(AugmentationClass):
    def __init__(self):
        pass
    
    # it is definitely needed to fetch top 5 advices from the database
    def augmentationAdvice(self,advices:list,query:str):
        # print(type(advices),advices)
        llm = ChatGoogleGenerativeAI(
            model="gemini-3.5-flash-lite",
            temperature=0,
            timeout=30,
            max_retries=1,
        )
        
        
        template = ChatPromptTemplate.from_messages([
            ("system",
            "You are a helpful pet-care advisor. Answer using ONLY the provided context chunks. "
            "If the question is broad, give an overview of what the chunks cover."),
            ("human", """Question: {query}

        ## Retrieved context
        {context}

        ## Instructions
        1. Use only the information in the chunks; do not add outside facts.
        2. Identify every chunk relevant to the question and synthesize them into one coherent answer, not chunk-by-chunk summaries.
        3. If the question is broad or general, give an overview of the topics the chunks cover. Do not require a specific situation.
        4. Only tailor the advice if the question states a specific situation (species, age, problem).
        5. Say the context is insufficient only if NO chunk is relevant. If the chunks partially cover the question, answer with what they contain and briefly note gaps.
        6. If chunks conflict, point it out and say which seems more reliable.
        7. Cite chunks like [Chunk 2] after the statements they support.

        ## Output format
        **Summary:** 1-2 sentences.

        **Advice:**
        - Recommendation [Chunk X]

        **Things to watch out for:** (omit if none)

        **Not covered:** (omit unless an important gap exists; one line max)

        Keep the answer under {max_words} words."""),
        ])
        
        llm = llm.with_structured_output(AugmentationAdviceStructure)

        chain = template | llm
        
        result = chain.invoke({"query":query,"context":advices[:-1],"max_words":50})
        result = dict(result)
        
        result["type"]="advice"
        
        print(result)
        return result

    def augmentationProductDesc(self, products:list,query:str):
        descList=[i["description"] for i in products]
        
        llm = ChatGoogleGenerativeAI(
            model="gemini-3.5-flash-lite",
            temperature=0,
            timeout=30,
            max_retries=1,
        )
        
        
        
        template = ChatPromptTemplate.from_messages([
            ("system",
            "You are a precise product-description summarizer. You will receive a user's query and a numbered list "
            "of detailed product descriptions. Summarize each description so it highlights what matters most for "
            "that query, and return only the list of summaries."),
            ("human", """## User query
        {query}

        ## Product descriptions
        {descriptions}

        ## Instructions
        1. Write exactly one summary per description, in the same order as the input.
        2. The output list must have exactly {count} items, no more and no fewer.
        3. Focus each summary on the details relevant to the user query (features, ingredients, size, suitability, price, etc.). Put the most query-relevant points first.
        4. Drop details unrelated to the query, along with examples, repetition, and marketing filler.
        5. If a description has nothing relevant to the query, still return a short neutral summary of the product and mention that it doesn't clearly match the query.
        6. Use only the information in the description. Do not add outside facts or assumptions.
        7. Do not merge descriptions or skip any, even if two products are similar.
        8. Write each summary in your own words as 1-2 sentences, under {max_words} words.
        9. Return only the summaries, with no numbering, labels, or commentary."""),
        ])
        
        llm = llm.with_structured_output(AugmentationDescStructure)

        chain = template | llm
        
        result = chain.invoke({"query":query,"descriptions":descList,"count":len(descList),"max_words":20})
        
        result = dict(result)
        result=result["summaries"]
        for idx,product in enumerate(products):
            # print(result[idx])
            product["description"]=result[idx]
            
        # print(products)
        products.append({"type":"recommend"})
        return products
        
        

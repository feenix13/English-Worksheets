from typing import List, Dict, Any, Optional
import numpy as np
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain.docstore.document import Document
from langchain_community.retrievers import BM25Retriever
import faiss
import os
from .base_agent import BaseAgent

class AdvancedRAGAgent(BaseAgent):
    """Advanced RAG with multiple retrieval algorithms"""
    
    def __init__(self):
        super().__init__("AdvancedRAG")
        self.embeddings = None
        self.vectorstore = None
        self.bm25_retriever = None
        self.index_path = "data/embeddings"
        self.documents = []
        
    def build_hybrid_index(self, curriculum_docs: List[Dict[str, Any]]) -> bool:
        """Build both semantic (FAISS) and lexical (BM25) indexes"""
        try:
            # Initialize embeddings
            self.embeddings = OpenAIEmbeddings()
            
            # Create documents with metadata
            documents = []
            texts = []
            
            for doc in curriculum_docs:
                # Split content into chunks
                text_splitter = RecursiveCharacterTextSplitter(
                    chunk_size=1000,
                    chunk_overlap=200,
                    separators=["\n\n", "\n", ". ", " "]
                )
                
                chunks = text_splitter.split_text(doc['content'])
                
                for chunk in chunks:
                    doc_obj = Document(
                        page_content=chunk,
                        metadata={
                            'grade': doc.get('grade', ''),
                            'skill': doc.get('skill', ''),
                            'objective': doc.get('objective', ''),
                            'source': doc.get('source', ''),
                            'level': doc.get('level', '')
                        }
                    )
                    documents.append(doc_obj)
                    texts.append(chunk)
            
            self.documents = documents
            
            # Build FAISS semantic index
            self.vectorstore = FAISS.from_documents(documents, self.embeddings)
            
            # Build BM25 lexical index
            self.bm25_retriever = BM25Retriever.from_texts(texts)
            self.bm25_retriever.k = 10
            
            # Save indexes
            os.makedirs(self.index_path, exist_ok=True)
            self.vectorstore.save_local(self.index_path)
            
            # Save BM25 index
            import pickle
            with open(os.path.join(self.index_path, "bm25_retriever.pkl"), "wb") as f:
                pickle.dump(self.bm25_retriever, f)
            
            # Save documents
            with open(os.path.join(self.index_path, "documents.pkl"), "wb") as f:
                pickle.dump(documents, f)
            
            self.log_execution(len(curriculum_docs), len(documents), True)
            return True
            
        except Exception as e:
            self.logger.error(f"Error building hybrid index: {e}")
            return False
    
    def load_hybrid_index(self) -> bool:
        """Load both FAISS and BM25 indexes"""
        try:
            if not os.path.exists(self.index_path):
                return False
                
            # Load FAISS
            self.embeddings = OpenAIEmbeddings()
            self.vectorstore = FAISS.load_local(
                self.index_path, 
                self.embeddings,
                allow_dangerous_deserialization=True
            )
            
            # Load BM25
            import pickle
            bm25_path = os.path.join(self.index_path, "bm25_retriever.pkl")
            if os.path.exists(bm25_path):
                with open(bm25_path, "rb") as f:
                    self.bm25_retriever = pickle.load(f)
            
            # Load documents
            docs_path = os.path.join(self.index_path, "documents.pkl")
            if os.path.exists(docs_path):
                with open(docs_path, "rb") as f:
                    self.documents = pickle.load(f)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error loading hybrid index: {e}")
            return False
    
    def retrieve_semantic(self, query: str, k: int = 5) -> List[Document]:
        """Semantic retrieval using FAISS + embeddings"""
        if not self.vectorstore:
            return []
        
        return self.vectorstore.max_marginal_relevance_search(
            query, k=k, lambda_mult=0.7
        )
    
    def retrieve_lexical(self, query: str, k: int = 5) -> List[Document]:
        """Lexical retrieval using BM25"""
        if not self.bm25_retriever:
            return []
        
        # BM25 returns texts, map back to documents
        bm25_results = self.bm25_retriever.get_relevant_documents(query)
        return bm25_results[:k]
    
    def retrieve_hybrid(self, query: str, grade: str = "", skill: str = "", k: int = 5, 
                       semantic_weight: float = 0.7) -> List[Dict[str, Any]]:
        """Hybrid retrieval combining semantic + lexical with re-ranking"""
        
        # Get results from both methods
        semantic_docs = self.retrieve_semantic(query, k*2)
        lexical_docs = self.retrieve_lexical(query, k*2)
        
        # Combine and deduplicate
        all_docs = {}
        
        # Add semantic results with weights
        for i, doc in enumerate(semantic_docs):
            doc_key = doc.page_content[:100]  # Use content prefix as key
            score = semantic_weight * (1.0 - i / len(semantic_docs))
            all_docs[doc_key] = {'doc': doc, 'score': score}
        
        # Add lexical results with weights
        for i, doc in enumerate(lexical_docs):
            doc_key = doc.page_content[:100]
            lexical_score = (1.0 - semantic_weight) * (1.0 - i / len(lexical_docs))
            
            if doc_key in all_docs:
                all_docs[doc_key]['score'] += lexical_score
            else:
                all_docs[doc_key] = {'doc': doc, 'score': lexical_score}
        
        # Sort by combined score
        ranked_docs = sorted(all_docs.values(), key=lambda x: x['score'], reverse=True)
        
        # Filter by grade/skill and format results
        results = []
        for item in ranked_docs[:k*2]:  # Get more for filtering
            doc = item['doc']
            metadata = doc.metadata
            
            # Flexible filtering
            grade_match = not grade or any(g in metadata.get('grade', '').lower() 
                                         for g in grade.lower().split())
            skill_match = not skill or skill.lower().replace(' ', '') in \
                         metadata.get('skill', '').lower().replace(' ', '')
            
            if grade_match and skill_match:
                results.append({
                    'content': doc.page_content,
                    'metadata': metadata,
                    'grade': metadata.get('grade', ''),
                    'skill': metadata.get('skill', ''),
                    'objective': metadata.get('objective', ''),
                    'retrieval_score': item['score']
                })
            
            if len(results) >= k:
                break
        
        return results
    
    def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute advanced RAG retrieval"""
        if not self.load_hybrid_index():
            return {'context': [], 'error': 'Failed to load indexes'}
        
        query = input_data.get('query', '')
        grade = input_data.get('grade', '')
        skill = input_data.get('skill', '')
        k = input_data.get('k', 5)
        algorithm = input_data.get('algorithm', 'hybrid')  # semantic, lexical, hybrid
        
        if algorithm == 'semantic':
            docs = self.retrieve_semantic(query, k)
            context = [{'content': doc.page_content, 'metadata': doc.metadata} for doc in docs]
        elif algorithm == 'lexical':
            docs = self.retrieve_lexical(query, k)
            context = [{'content': doc.page_content, 'metadata': doc.metadata} for doc in docs]
        else:  # hybrid
            context = self.retrieve_hybrid(query, grade, skill, k)
        
        return {
            'context': context,
            'query': query,
            'grade': grade,
            'skill': skill,
            'algorithm': algorithm,
            'retrieved_count': len(context)
        }
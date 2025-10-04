import os
import pickle
from typing import List, Dict, Any
import numpy as np
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain.docstore.document import Document
import faiss
from .base_agent import BaseAgent

class RAGAgent(BaseAgent):
    """Retrieval-Augmented Generation Agent for curriculum content"""
    
    def __init__(self):
        super().__init__("RAG")
        self.embeddings = None
        self.vectorstore = None
        self.index_path = "data/embeddings"
        
    def build_index(self, curriculum_docs: List[Dict[str, Any]]) -> bool:
        """Build FAISS index from curriculum documents"""
        try:
            # Initialize embeddings
            self.embeddings = OpenAIEmbeddings()
            
            # Create documents with metadata
            documents = []
            for doc in curriculum_docs:
                # Split content into chunks
                text_splitter = RecursiveCharacterTextSplitter(
                    chunk_size=1000,
                    chunk_overlap=200,
                    separators=["\n\n", "\n", ". ", " "]
                )
                
                chunks = text_splitter.split_text(doc['content'])
                
                for chunk in chunks:
                    documents.append(Document(
                        page_content=chunk,
                        metadata={
                            'grade': doc.get('grade', ''),
                            'skill': doc.get('skill', ''),
                            'objective': doc.get('objective', ''),
                            'source': doc.get('source', ''),
                            'level': doc.get('level', '')
                        }
                    ))
            
            # Create FAISS vectorstore
            self.vectorstore = FAISS.from_documents(documents, self.embeddings)
            
            # Save index
            os.makedirs(self.index_path, exist_ok=True)
            self.vectorstore.save_local(self.index_path)
            
            self.log_execution(len(curriculum_docs), len(documents), True)
            return True
            
        except Exception as e:
            self.logger.error(f"Error building index: {e}")
            return False
    
    def load_index(self) -> bool:
        """Load existing FAISS index"""
        try:
            if not os.path.exists(self.index_path):
                return False
                
            self.embeddings = OpenAIEmbeddings()
            self.vectorstore = FAISS.load_local(
                self.index_path, 
                self.embeddings,
                allow_dangerous_deserialization=True
            )
            return True
            
        except Exception as e:
            self.logger.error(f"Error loading index: {e}")
            return False
    
    def retrieve_context(self, query: str, grade: str, skill: str, k: int = 5) -> List[Dict[str, Any]]:
        """Retrieve relevant curriculum chunks with MMR"""
        if not self.vectorstore:
            if not self.load_index():
                return []
        
        try:
            # Use MMR for diverse retrieval without strict filtering
            # FAISS filtering can be unreliable, so we'll filter after retrieval
            docs = self.vectorstore.max_marginal_relevance_search(
                query,
                k=k*2,  # Get more docs to filter from
                lambda_mult=0.7  # Balance relevance vs diversity
            )
            
            # Post-filter results if grade/skill specified (flexible matching)
            if grade or skill:
                filtered_docs = []
                for doc in docs:
                    metadata = doc.metadata
                    doc_grade = metadata.get('grade', '').lower()
                    doc_skill = metadata.get('skill', '').lower()
                    
                    # Flexible grade matching
                    grade_match = True
                    if grade:
                        grade_nums = ['3', '4', '5', '6']
                        grade_in_query = [g for g in grade_nums if g in grade.lower()]
                        grade_in_doc = [g for g in grade_nums if g in doc_grade]
                        grade_match = not grade_in_query or any(g in grade_in_doc for g in grade_in_query)
                    
                    # Flexible skill matching
                    skill_match = True
                    if skill:
                        skill_keywords = {
                            'languagefunction': ['language', 'function', 'communication'],
                            'readingcomprehension': ['reading', 'comprehension', 'comprehention'],
                            'grammar': ['grammar', 'grammer'],
                            'writing': ['writing', 'composition']
                        }
                        skill_key = skill.lower().replace(' ', '')
                        if skill_key in skill_keywords:
                            skill_match = any(keyword in doc_skill for keyword in skill_keywords[skill_key])
                        else:
                            skill_match = skill.lower() in doc_skill
                    
                    if grade_match and skill_match:
                        filtered_docs.append(doc)
                
                # If filtering resulted in too few docs, use original docs
                docs = filtered_docs[:k] if len(filtered_docs) >= k//2 else docs[:k]
            
            # Format results
            results = []
            for doc in docs:
                results.append({
                    'content': doc.page_content,
                    'metadata': doc.metadata,
                    'grade': doc.metadata.get('grade', ''),
                    'skill': doc.metadata.get('skill', ''),
                    'objective': doc.metadata.get('objective', '')
                })
            
            return results
            
        except Exception as e:
            self.logger.error(f"Error retrieving context: {e}")
            return []
    
    def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute RAG retrieval"""
        query = input_data.get('query', '')
        grade = input_data.get('grade', '')
        skill = input_data.get('skill', '')
        k = input_data.get('k', 5)
        
        context = self.retrieve_context(query, grade, skill, k)
        
        return {
            'context': context,
            'query': query,
            'grade': grade,
            'skill': skill,
            'retrieved_count': len(context)
        }
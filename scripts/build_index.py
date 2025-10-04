#!/usr/bin/env python3
"""
Build RAG index from Qatar curriculum documents
"""

import os
import sys
import logging
from pathlib import Path
import PyPDF2
from typing import List, Dict, Any
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from agents.rag_agent import RAGAgent

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def extract_pdf_content(pdf_path: str) -> str:
    """Extract text content from PDF file"""
    try:
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
        return text
    except Exception as e:
        logger.error(f"Error extracting PDF {pdf_path}: {e}")
        return ""

def process_curriculum_pdfs() -> List[Dict[str, Any]]:
    """Process all curriculum PDF files in the workspace"""
    curriculum_docs = []
    
    # Base directory for PDF files (in Docker container)
    pdf_base_dir = '/app/curriculum' if os.path.exists('/app/curriculum') else '.'
    logger.info(f"Looking for PDF files in: {pdf_base_dir}")
    
    # Define curriculum files and their metadata
    curriculum_files = [
        {
            'file': 'Grade 3 Curriculum Standards.pdf',
            'grade': 'Grade 3',
            'skills': ['Reading Comprehension', 'Grammar', 'Writing', 'Language Function']
        },
        {
            'file': 'Grade 4 Curriculum Standards.pdf', 
            'grade': 'Grade 4',
            'skills': ['Reading Comprehension', 'Grammar', 'Writing', 'Language Function']
        },
        {
            'file': 'Grade 5 Curriculum Standards.pdf',
            'grade': 'Grade 5', 
            'skills': ['Reading Comprehension', 'Grammar', 'Writing', 'Language Function']
        },
        {
            'file': 'Grade 6 Curriculum Standards.pdf',
            'grade': 'Grade 6',
            'skills': ['Reading Comprehension', 'Grammar', 'Writing', 'Language Function']
        }
    ]
    
    # Process TopStars textbooks as supplementary content
    topstars_files = [
        {
            'file': 'TopStars_3A_QTR_21-22_TB_001-168_LOW.pdf',
            'grade': 'Grade 3',
            'source_type': 'textbook'
        },
        {
            'file': 'TopStars_4A_QTR_21-22_TB_001-160_LOW.pdf',
            'grade': 'Grade 4', 
            'source_type': 'textbook'
        },
        {
            'file': 'TopStars_5A_QTR_2021-2022_TB_001_160_LOW.pdf',
            'grade': 'Grade 5',
            'source_type': 'textbook'
        },
        {
            'file': 'TopStars_6A_QTR_2021-2022_TB_001-160_LOW.pdf',
            'grade': 'Grade 6',
            'source_type': 'textbook'
        }
    ]
    
    # Process curriculum standards
    for curr_file in curriculum_files:
        file_path = os.path.join(pdf_base_dir, curr_file['file'])
        if os.path.exists(file_path):
            logger.info(f"Processing curriculum: {file_path}")
            content = extract_pdf_content(file_path)
            
            if content.strip():
                # Split content by skills (basic approach)
                for skill in curr_file['skills']:
                    curriculum_docs.append({
                        'content': content,
                        'grade': curr_file['grade'],
                        'skill': skill,
                        'source': file_path,
                        'source_type': 'curriculum_standard',
                        'objective': f"{curr_file['grade']} {skill} standards and objectives"
                    })
            else:
                logger.warning(f"No content extracted from {file_path}")
        else:
            logger.warning(f"File not found: {file_path}")
    
    # Process TopStars textbooks
    for ts_file in topstars_files:
        file_path = os.path.join(pdf_base_dir, ts_file['file'])
        if os.path.exists(file_path):
            logger.info(f"Processing textbook: {file_path}")
            content = extract_pdf_content(file_path)
            
            if content.strip():
                # Create entries for each skill
                skills = ['Reading Comprehension', 'Grammar', 'Writing', 'Language Function']
                for skill in skills:
                    curriculum_docs.append({
                        'content': content,
                        'grade': ts_file['grade'],
                        'skill': skill,
                        'source': file_path,
                        'source_type': 'textbook',
                        'objective': f"{ts_file['grade']} {skill} textbook content and examples"
                    })
            else:
                logger.warning(f"No content extracted from {file_path}")
        else:
            logger.warning(f"File not found: {file_path}")
    
    return curriculum_docs

def main():
    """Main function to build the RAG index"""
    logger.info("Starting RAG index build process...")
    
    # Process curriculum documents
    curriculum_docs = process_curriculum_pdfs()
    
    if not curriculum_docs:
        logger.error("No curriculum documents processed. Cannot build index.")
        return False
    
    logger.info(f"Processed {len(curriculum_docs)} curriculum document chunks")
    
    # Initialize RAG agent and build index
    rag_agent = RAGAgent()
    
    success = rag_agent.build_index(curriculum_docs)
    
    if success:
        logger.info("RAG index built successfully!")
        logger.info(f"Index saved to: {rag_agent.index_path}")
        return True
    else:
        logger.error("Failed to build RAG index")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
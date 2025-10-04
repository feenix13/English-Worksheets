<<<<<<< HEAD
# Personalized English Worksheets (Qatar) - Agentic AI System

An intelligent system that generates personalized English worksheets for Qatar's curriculum using agentic AI architecture with RAG (Retrieval-Augmented Generation).

## Architecture Overview

This system implements an **agentic LLM orchestration** approach with the following components:

### Core Agents
- **Ingestion Agent**: Loads and validates CSV/Excel student data
- **Validation Agent**: Checks columns/ranges (0-100), cleans data
- **Leveling Agent**: Per-skill Low/Medium/High classification (default: 75)
- **Objective Mapper**: Maps (grade, skill, level) → curriculum objectives
- **RAG Agent**: Standard FAISS + OpenAI embeddings retrieval
- **Advanced RAG Agent**: Hybrid retrieval (semantic + lexical BM25) with re-ranking
- **Generation Agent**: GPT-4 with two-draft generation and JSON schema validation
- **Critique Agent**: Schema/answers/readability/grounding checks with retry logic
- **Assembly Agent**: PDF formatting with headers, objectives, passages, Q&A
- **Telemetry Agent**: SQLite audit logs + teacher feedback collection
- **Orchestrator**: Reflect→act→observe loop with failure routing

### Technology Stack
- **Frontend**: Streamlit for interactive UI
- **Data Processing**: Pandas for quantitative analysis
- **AI/ML**: OpenAI GPT-4, LangChain, FAISS vector database
- **PDF Generation**: ReportLab for professional document formatting
- **Environment**: Python 3.11+ with dotenv configuration

## Quick Start

### 1. Setup Environment
```bash
# Install dependencies
pip install -r requirements.txt

# Configure OpenAI API key
echo "OPENAI_API_KEY=your_actual_api_key_here" > .env
```

### 2. Prepare Data
- Upload student Excel/CSV file with columns:
  - `StudentNumber`, `StudentName`
  - `LanguageFunction`, `ReadingComprehention`, `Grammer`, `Writing` (scores 0-25)
  - `Total` (score 0-100)

### 3. Run Application
```bash
streamlit run app.py
```

### 4. Build RAG Index (First Time)
1. Click "Build RAG Index" to process curriculum PDFs
2. Wait for embedding generation and FAISS index creation
3. Test retrieval to verify setup

### 5. Generate Worksheets
1. Select target skill and student level
2. Choose students for worksheet generation
3. Click "Generate Worksheets" to start agentic AI process
4. Download PDFs and answer keys

## Curriculum Documents

Place these files in the root directory:
- `Grade 3 Curriculum Standards.pdf`
- `Grade 4 Curriculum Standards.pdf`
- `Grade 5 Curriculum Standards.pdf`
- `Grade 6 Curriculum Standards.pdf`
- TopStars textbook PDFs (optional supplementary content)

## Agentic Workflow

The system uses a **reflect→act→observe** orchestration pattern:

1. **REFLECT**: Analyze student needs and determine generation strategy
2. **ACT**: Execute RAG retrieval → Content generation → Quality critique
3. **OBSERVE**: Evaluate results and retry with adjusted strategy if needed

### Quality Assurance Features
- Automatic MCQ validation (exactly one correct answer)
- Reading level appropriateness checking
- Answer grounding verification (answers must be found in passage)
- Curriculum objective alignment validation
- Retry logic with strategy adjustment (up to 3 attempts)

## Output Features

### Generated Worksheets Include:
- **Personalized reading passages** (150-300 words, grade-appropriate)
- **4-5 targeted questions** focusing on student's weak skill area
- **Multiple choice and short answer formats**
- **Cultural relevance** to Qatar/Middle East context
- **Curriculum objective alignment**
- **Professional PDF formatting**

### Teacher Resources:
- **Answer keys** with detailed explanations
- **Execution logs** showing AI decision process
- **Quality metrics** and success rates
- **Downloadable ZIP bundles** for classroom use

## Methodology (Research Context)

This system demonstrates:
- **Agentic LLM orchestration** with autonomous decision-making
- **RAG grounding** on Qatar curriculum (no fine-tuning required)
- **Prompt engineering** with structured output contracts
- **Deterministic quantitative processing** via Pandas
- **Quality assurance** through multi-agent validation

### Data Sources:
- **Primary (Quantitative)**: Student CSV scores → skill levels via Pandas
- **Secondary (Qualitative)**: Curriculum PDFs → retrieval context only

## File Structure

```
├── agents/                 # Agentic AI components
│   ├── base_agent.py      # Abstract base class
│   ├── rag_agent.py       # RAG retrieval with FAISS
│   ├── generation_agent.py # GPT-4 content generation
│   ├── critique_agent.py   # Quality assurance
│   ├── assembly_agent.py   # PDF formatting
│   └── orchestrator.py     # Workflow management
├── scripts/
│   └── build_index.py      # RAG index builder
├── data/
│   └── embeddings/         # FAISS vector store
├── app.py                  # Streamlit interface
├── requirements.txt        # Dependencies
├── .env                    # API keys (create this)
└── README.md              # This file
```

## Troubleshooting

### Common Issues:
1. **"No RAG Index found"**: Run "Build RAG Index" first
2. **"OpenAI API Error"**: Check your API key in `.env`
3. **"No curriculum content retrieved"**: Verify PDF files are in root directory
4. **Generation failures**: Check execution logs for specific error patterns

### Performance Tips:
- Build RAG index once, reuse for multiple sessions
- Start with 1-2 students to test the system
- Use "Test RAG Retrieval" to verify curriculum content loading
- Monitor execution logs to understand AI decision patterns

## License & Usage

This system is designed for educational research and Qatar's curriculum implementation. Ensure compliance with OpenAI's usage policies and local educational guidelines.
=======
# English-Worksheets
Personalized-Worksheets-Generator
>>>>>>> c52289f6bbdb04ef69a69dabe93f8f7a33868422

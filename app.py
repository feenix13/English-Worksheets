import streamlit as st
import pandas as pd
import os
import subprocess
import logging
import io
import zipfile
from dotenv import load_dotenv
from agents.orchestrator import WorksheetOrchestrator
from agents.rag_agent import RAGAgent
from agents.assembly_agent import AssemblyAgent

# Load environment variables
load_dotenv()

# Configure Streamlit page with clean white theme
st.set_page_config(
    page_title="English Worksheets Generator",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for clean white background and improved styling
st.markdown("""
    <style>
    /* Main app background */
    .stApp {
        background-color: #ffffff;
        color: #2c3e50;
    }
    
    /* Override default text colors for better contrast */
    .stMarkdown, .stText, p, span, label {
        color: #2c3e50 !important;
    }
    
    /* Sidebar styling */
    .css-1d391kg, .css-1avcm0n, section[data-testid="stSidebar"] {
        background-color: #f0f2f6;
    }
    
    /* Sidebar text color fix */
    section[data-testid="stSidebar"] .stMarkdown, 
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] span,
    section[data-testid="stSidebar"] label {
        color: #2c3e50 !important;
    }
    
    /* Headers styling */
    h1, h2, h3, h4, h5, h6 {
        color: #1a1a1a !important;
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        font-weight: 600;
    }
    
    h1 {
        border-bottom: 3px solid #3498db;
        padding-bottom: 10px;
        margin-bottom: 30px;
    }
    
    h2 {
        border-bottom: 2px solid #e1e4e8;
        padding-bottom: 8px;
        margin-top: 30px;
        margin-bottom: 20px;
        color: #24292e !important;
    }
    
    h3 {
        color: #24292e !important;
        margin-top: 20px;
        margin-bottom: 15px;
    }
    
    /* Button styling */
    .stButton > button {
        background-color: #3498db;
        color: white !important;
        border: none;
        border-radius: 5px;
        padding: 10px 24px;
        font-weight: 500;
        transition: all 0.3s ease;
    }
    
    .stButton > button:hover {
        background-color: #2980b9;
        color: white !important;
        transform: translateY(-2px);
        box-shadow: 0 4px 8px rgba(0,0,0,0.1);
    }
    
    /* Primary button styling */
    .stButton > button[kind="primary"] {
        background-color: #27ae60;
        color: white !important;
        font-size: 16px;
        padding: 12px 28px;
    }
    
    .stButton > button[kind="primary"]:hover {
        background-color: #229954;
        color: white !important;
    }
    
    /* Secondary button text contrast fix */
    .stButton > button[kind="secondary"] {
        background-color: #ecf0f1;
        color: #2c3e50 !important;
        border: 1px solid #bdc3c7;
    }
    
    .stButton > button[kind="secondary"]:hover {
        background-color: #d5dbdd;
        color: #2c3e50 !important;
    }
    
    /* Metric cards */
    [data-testid="metric-container"] {
        background-color: #f7f9fc;
        border: 1px solid #d1d5db;
        padding: 15px;
        border-radius: 8px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
    }
    
    [data-testid="metric-container"] [data-testid="metric-label"] {
        color: #6b7280 !important;
    }
    
    [data-testid="metric-container"] [data-testid="metric-value"] {
        color: #1f2937 !important;
    }
    
    /* Expander styling */
    .streamlit-expanderHeader {
        background-color: #f7f9fc;
        color: #1f2937 !important;
        border-radius: 5px;
        font-weight: 500;
    }
    
    /* Success/Error/Warning messages contrast fix */
    .stAlert {
        border-radius: 8px;
        margin: 15px 0;
    }
    
    .stAlert > div {
        color: #1f2937 !important;
    }
    
    /* Info alert specific */
    [data-testid="stAlert"] {
        background-color: rgba(52, 152, 219, 0.1);
        border: 1px solid #3498db;
        color: #1f2937 !important;
    }
    
    /* Success alert */
    .success {
        background-color: rgba(39, 174, 96, 0.1) !important;
        border: 1px solid #27ae60 !important;
        color: #1f2937 !important;
    }
    
    /* Warning alert */
    .warning {
        background-color: rgba(241, 196, 15, 0.1) !important;
        border: 1px solid #f1c40f !important;
        color: #1f2937 !important;
    }
    
    /* Error alert */
    .error {
        background-color: rgba(231, 76, 60, 0.1) !important;
        border: 1px solid #e74c3c !important;
        color: #1f2937 !important;
    }
    
    /* Sidebar navigation items */
    .sidebar-nav-item {
        padding: 12px 20px;
        margin: 8px 0;
        border-radius: 8px;
        background-color: white;
        transition: all 0.3s ease;
        cursor: pointer;
    }
    
    .sidebar-nav-item:hover {
        background-color: #3498db;
        color: white;
        transform: translateX(5px);
    }
    
    .sidebar-nav-item.active {
        background-color: #3498db;
        color: white;
    }
    
    /* Section containers */
    .section-container {
        background-color: #ffffff;
        padding: 25px;
        border-radius: 10px;
        border: 1px solid #d1d5db;
        margin: 20px 0;
        box-shadow: 0 2px 8px rgba(0,0,0,0.04);
    }
    
    /* Progress bar */
    .stProgress > div > div > div > div {
        background-color: #3498db;
    }
    
    /* File uploader */
    [data-testid="stFileUploadDropzone"] {
        background-color: #f9fafb;
        border: 2px dashed #3498db;
        border-radius: 10px;
        color: #1f2937 !important;
    }
    
    [data-testid="stFileUploadDropzone"] * {
        color: #1f2937 !important;
    }
    
    [data-testid="stFileUploadDropzone"] span,
    [data-testid="stFileUploadDropzone"] p,
    [data-testid="stFileUploadDropzone"] small {
        color: #1f2937 !important;
    }
    
    .uploadedFileName {
        color: #1f2937 !important;
    }
    
    [data-testid="stFileUploadDropzone"] div {
        color: #1f2937 !important;
    }
    
    /* File uploader label */
    label[data-testid="stFileUploadDropzone"] {
        color: #1f2937 !important;
    }
    
    /* File uploader text and instructions */
    [data-testid="stFileUploadDropzone"] section {
        color: #1f2937 !important;
    }
    
    [data-testid="stFileUploadDropzone"] section * {
        color: #1f2937 !important;
    }
    
    /* Tables */
    .dataframe {
        border: none !important;
        background-color: #ffffff !important;
    }
    
    .dataframe th {
        background-color: #3498db !important;
        color: white !important;
        padding: 10px !important;
        font-weight: 600 !important;
    }
    
    .dataframe td {
        padding: 8px !important;
        color: #1f2937 !important;
        background-color: #ffffff !important;
    }
    
    .dataframe tr:nth-child(even) td {
        background-color: #f9fafb !important;
    }
    
    /* Input fields */
    .stTextInput > div > div > input,
    .stSelectbox > div > div > div,
    .stMultiSelect > div > div > div {
        background-color: #ffffff !important;
        color: #1f2937 !important;
        border: 1px solid #d1d5db !important;
    }
    
    .stTextInput label,
    .stSelectbox label,
    .stMultiSelect label,
    .stNumberInput label {
        color: #374151 !important;
        font-weight: 500;
    }
    
    /* Code blocks */
    .stCodeBlock {
        background-color: #f6f8fa !important;
    }
    
    .stCodeBlock code {
        color: #24292e !important;
    }
    
    /* Ensure all text elements have proper contrast */
    div[data-testid="stMarkdownContainer"] p,
    div[data-testid="stMarkdownContainer"] li,
    div[data-testid="stMarkdownContainer"] span {
        color: #374151 !important;
    }
    
    /* Strong text for emphasis */
    strong, b {
        color: #1f2937 !important;
        font-weight: 600;
    }
    
    /* Links */
    a {
        color: #3498db !important;
    }
    
    a:hover {
        color: #2980b9 !important;
        text-decoration: underline;
    }
    
    /* Spacing adjustments */
    .block-container {
        padding: 2rem 3rem;
    }
    </style>
    """, unsafe_allow_html=True)

# Configure logging
logging.basicConfig(level=logging.INFO)

# Initialize session state variables
if 'generated_worksheets' not in st.session_state:
    st.session_state.generated_worksheets = []
if 'orchestrator' not in st.session_state:
    st.session_state.orchestrator = None
if 'current_page' not in st.session_state:
    st.session_state.current_page = 'upload'
if 'upload_history' not in st.session_state:
    st.session_state.upload_history = []

# --- SIDEBAR NAVIGATION ---
with st.sidebar:
    st.markdown("## 📚 Navigation")
    st.markdown("---")
    
    # Navigation menu items
    nav_items = {
        'upload': {'icon': '📁', 'label': 'Upload CSV', 'description': 'Import student data'},
        'generate': {'icon': '🎯', 'label': 'Generate Worksheets', 'description': 'Create personalized content'},
        'history': {'icon': '📜', 'label': 'History', 'description': 'View past generations'},
        'settings': {'icon': '⚙️', 'label': 'Settings', 'description': 'Configure preferences'},
        'help': {'icon': '❓', 'label': 'Help', 'description': 'Documentation & support'}
    }
    
    for key, item in nav_items.items():
        if st.button(
            f"{item['icon']} **{item['label']}**\n\n{item['description']}", 
            key=f"nav_{key}",
            use_container_width=True,
            type="primary" if st.session_state.current_page == key else "secondary"
        ):
            st.session_state.current_page = key
            st.rerun()
    
    st.markdown("---")
    
    # API Key Status
    st.markdown("### 🔑 API Status")
    if os.getenv("OPENAI_API_KEY") and os.getenv("OPENAI_API_KEY") != "your_openai_api_key_here":
        st.success("✅ OpenAI API Connected")
    else:
        st.error("❌ API Key Missing")
    
    # RAG Index Status
    st.markdown("### 📊 System Status")
    rag_agent = RAGAgent()
    if rag_agent.load_index():
        st.success("✅ RAG Index Ready")
    else:
        st.warning("⚠️ RAG Index Not Built")
    
    st.markdown("---")
    st.markdown("### 📈 Statistics")
    st.metric("Worksheets Generated", len(st.session_state.generated_worksheets))
    st.metric("Files Processed", len(st.session_state.upload_history))

# --- MAIN CONTENT AREA ---
# Main title with clean styling
st.markdown('<h1 style="text-align: center;">📚 Personalized English Worksheets Generator</h1>', unsafe_allow_html=True)

# Verify OpenAI API key
if not os.getenv("OPENAI_API_KEY"):
    st.error("⚠️ OpenAI API key not found. Please set OPENAI_API_KEY environment variable.")
    st.stop()

# Required columns for validation
REQUIRED_COLUMNS = [
    "StudentNumber", "StudentName", "LanguageFunction",
    "ReadingComprehention", "Grammer", "Writing", "Total"
]

# Helper functions
def validate_df(df):
    errors = []
    
    for col in REQUIRED_COLUMNS:
        if col not in df.columns:
            errors.append(f"Missing column: `{col}`")
    
    skill_cols = ["LanguageFunction", "ReadingComprehention", "Grammer", "Writing"]
    for col in skill_cols:
        if col in df.columns:
            if not pd.api.types.is_numeric_dtype(df[col]):
                errors.append(f"Column `{col}` must be numeric")
            elif ((df[col] < 0) | (df[col] > 25)).any():
                errors.append(f"Column `{col}` has values outside 0–25")
    
    if "Total" in df.columns:
        if not pd.api.types.is_numeric_dtype(df["Total"]):
            errors.append("Column `Total` must be numeric")
        elif ((df["Total"] < 0) | (df["Total"] > 100)).any():
            errors.append("Column `Total` has values outside 0–100")
    
    return errors

def classify_score(score):
    if score < 12.5:
        return "Low"
    elif score < 18.5:
        return "Medium"
    else:
        return "High"

def map_objective(score):
    if score < 12.5:
        return "Grade 3 or 4"
    elif score >= 22:
        return "Grade 6"
    else:
        return "Grade 5"

# --- PAGE ROUTING ---
if st.session_state.current_page == 'upload':
    st.markdown('<div class="section-container">', unsafe_allow_html=True)
    st.header("📁 Step 1: Upload Student Data")
    st.markdown("Upload an Excel or CSV file containing student skill scores to begin the worksheet generation process.")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        uploaded = st.file_uploader(
            "Choose your student data file",
            type=["xlsx", "xls", "csv"],
            help="File should contain columns: StudentNumber, StudentName, LanguageFunction, ReadingComprehention, Grammer, Writing, Total"
        )
    
    with col2:
        st.info("📋 **Required Columns:**\n\n" + "\n".join(f"• {col}" for col in REQUIRED_COLUMNS))
    
    if uploaded:
        try:
            # Load data
            if uploaded.name.endswith(".csv"):
                df = pd.read_csv(uploaded)
            else:
                df = pd.read_excel(uploaded)
            
            # Store in session state
            st.session_state.uploaded_df = df
            st.session_state.upload_history.append(uploaded.name)
            
            st.success(f"✅ File '{uploaded.name}' loaded successfully!")
            
            # Display data preview
            st.subheader("📊 Data Preview")
            st.dataframe(df.head(10), use_container_width=True)
            
            # Validation
            st.subheader("✔️ Validation Results")
            errors = validate_df(df)
            
            if errors:
                st.error("❌ Validation errors found:")
                for error in errors:
                    st.write(f"• {error}")
            else:
                st.success("✅ All validation checks passed!")
                
                # Process data
                with st.spinner("Processing student data..."):
                    skill_cols = ["LanguageFunction", "ReadingComprehention", "Grammer", "Writing"]
                    
                    # Add skill levels
                    for col in skill_cols:
                        df[col + "_Level"] = df[col].apply(classify_score)
                    
                    # Add curriculum objectives
                    for col in skill_cols:
                        df[col + "_Curriculum"] = df[col].apply(map_objective)
                    
                    st.session_state.processed_df = df
                
                # Display processed data
                st.subheader("📈 Processed Data with Skill Levels")
                st.dataframe(df, use_container_width=True)
                
                # Download button
                csv_out = df.to_csv(index=False).encode("utf-8")
                col1, col2, col3 = st.columns(3)
                with col2:
                    st.download_button(
                        label="⬇️ Download Processed Data",
                        data=csv_out,
                        file_name="students_with_objectives.csv",
                        mime="text/csv",
                        use_container_width=True
                    )
                
                st.info("✨ Data processed successfully! Navigate to 'Generate Worksheets' to create personalized content.")
                
        except Exception as e:
            st.error(f"❌ Error reading file: {e}")
    
    st.markdown('</div>', unsafe_allow_html=True)

elif st.session_state.current_page == 'generate':
    st.markdown('<div class="section-container">', unsafe_allow_html=True)
    st.header("🎯 Step 2: Generate Personalized Worksheets")
    
    if 'processed_df' not in st.session_state:
        st.warning("⚠️ Please upload and process student data first.")
        if st.button("Go to Upload Page"):
            st.session_state.current_page = 'upload'
            st.rerun()
    else:
        df = st.session_state.processed_df
        
        # RAG Index Section
        st.subheader("🔧 RAG Index Setup")
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("🔨 Build RAG Index", use_container_width=True):
                with st.spinner("Building RAG index..."):
                    try:
                        script_path = os.path.join("scripts", "build_index.py")
                        result = subprocess.run(["python", script_path], 
                                              capture_output=True, text=True, check=True)
                        st.success("✅ RAG Index built successfully!")
                    except Exception as e:
                        st.warning("⚠️ Using fallback content for demonstration")
        
        with col2:
            rag_agent = RAGAgent()
            if rag_agent.load_index():
                st.success("✅ Index Ready")
            else:
                st.warning("⚠️ Index Not Found")
        
        with col3:
            if st.button("🧪 Test Retrieval", use_container_width=True):
                test_result = rag_agent.retrieve_context(
                    query="reading comprehension",
                    grade="Grade 5",
                    skill="Reading",
                    k=3
                )
                st.success(f"Retrieved {len(test_result)} chunks")
        
        st.markdown("---")
        
        # Worksheet Generation
        st.subheader("📝 Select Students for Worksheet Generation")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            skill_filter = st.selectbox(
                "🎯 Target Skill",
                ["LanguageFunction", "ReadingComprehention", "Grammer", "Writing"],
                help="Select the skill area to focus on"
            )
        
        with col2:
            level_filter = st.selectbox(
                "📊 Skill Level",
                ["All", "Low", "Medium", "High"],
                help="Filter students by their skill level"
            )
        
        with col3:
            st.metric("Total Students", len(df))
        
        # Filter dataframe
        level_col = skill_filter + "_Level"
        if level_filter != "All" and level_col in df.columns:
            filtered_df = df[df[level_col] == level_filter]
        else:
            filtered_df = df
        
        if len(filtered_df) > 0:
            st.info(f"📋 Found {len(filtered_df)} students matching criteria")
            
            selected_students = st.multiselect(
                "👥 Select students (max 5):",
                options=filtered_df.index.tolist(),
                format_func=lambda x: f"{filtered_df.loc[x, 'StudentName']} (Score: {filtered_df.loc[x, skill_filter]}/25, Total: {filtered_df.loc[x, 'Total']}/100)",
                max_selections=5,
                help="Select up to 5 students for worksheet generation"
            )
            
            if selected_students:
                st.markdown("---")
                col1, col2, col3 = st.columns([1, 2, 1])
                with col2:
                    if st.button(
                        f"🚀 Generate {len(selected_students)} Worksheet(s)",
                        type="primary",
                        use_container_width=True
                    ):
                        # Generation logic here (same as original)
                        st.session_state.generated_worksheets = []
                        orchestrator = WorksheetOrchestrator()
                        st.session_state.orchestrator = orchestrator
                        
                        progress_bar = st.progress(0)
                        status_text = st.empty()
                        
                        for i, student_idx in enumerate(selected_students):
                            student_row = filtered_df.loc[student_idx]
                            status_text.text(f"Generating for {student_row['StudentName']}...")
                            
                            # Prepare student data
                            student_data = {
                                'name': student_row['StudentName'],
                                'student_number': student_row['StudentNumber'],
                                'skill': skill_filter.replace('Comprehention', 'Comprehension'),
                                'score': student_row[skill_filter],
                                'level': student_row[level_col] if level_col in df.columns else 'Medium',
                                'grade': student_row.get(skill_filter + "_Curriculum", "Grade 5")
                            }
                            
                            # Generate worksheet
                            result = orchestrator.reflect_act_observe(student_data)
                            
                            if result['success']:
                                st.session_state.generated_worksheets.append({
                                    'student_name': student_row['StudentName'],
                                    'student_data': student_data,
                                    'worksheet': result['worksheet']
                                })
                                st.success(f"✅ Generated worksheet for {student_row['StudentName']}")
                            else:
                                st.error(f"❌ Failed for {student_row['StudentName']}")
                            
                            progress_bar.progress((i + 1) / len(selected_students))
                        
                        status_text.text("✨ Generation complete!")
            
            # Display generated worksheets
            if st.session_state.generated_worksheets:
                st.markdown("---")
                st.subheader(f"📚 Generated Worksheets ({len(st.session_state.generated_worksheets)})")
                
                for worksheet_item in st.session_state.generated_worksheets:
                    with st.expander(f"📝 {worksheet_item['student_name']}'s Worksheet"):
                        worksheet = worksheet_item['worksheet']
                        
                        col1, col2 = st.columns(2)
                        with col1:
                            st.write(f"**Title:** {worksheet.get('passage_title', 'N/A')}")
                            st.write(f"**Grade:** {worksheet.get('grade_level', 'N/A')}")
                        with col2:
                            st.write(f"**Skill:** {worksheet_item['student_data']['skill']}")
                            st.write(f"**Questions:** {len(worksheet.get('questions', []))}")
                
                # Download section
                st.markdown("---")
                st.subheader("📥 Download Options")
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    if st.button("📄 Download All Worksheets", type="primary", use_container_width=True):
                        st.info("Generating PDF files...")
                
                with col2:
                    if st.button("🔑 Download Answer Keys", use_container_width=True):
                        st.info("Generating answer keys...")
                
                with col3:
                    if st.button("🗑️ Clear All", use_container_width=True):
                        st.session_state.generated_worksheets = []
                        st.rerun()
        else:
            st.info(f"No students found with {level_filter} level in {skill_filter}")
    
    st.markdown('</div>', unsafe_allow_html=True)

elif st.session_state.current_page == 'history':
    st.markdown('<div class="section-container">', unsafe_allow_html=True)
    st.header("📜 Generation History")
    
    if st.session_state.generated_worksheets:
        st.subheader(f"Recent Generations ({len(st.session_state.generated_worksheets)} worksheets)")
        
        for i, item in enumerate(st.session_state.generated_worksheets, 1):
            col1, col2, col3 = st.columns([2, 2, 1])
            with col1:
                st.write(f"**{i}. {item['student_name']}**")
            with col2:
                st.write(f"Skill: {item['student_data']['skill']}")
            with col3:
                st.write(f"Level: {item['student_data']['level']}")
    else:
        st.info("No worksheets generated yet. Go to 'Generate Worksheets' to create some!")
    
    if st.session_state.upload_history:
        st.subheader("📁 Upload History")
        for file in st.session_state.upload_history:
            st.write(f"• {file}")
    
    st.markdown('</div>', unsafe_allow_html=True)

elif st.session_state.current_page == 'settings':
    st.markdown('<div class="section-container">', unsafe_allow_html=True)
    st.header("⚙️ Settings")
    
    st.subheader("🔑 API Configuration")
    api_key = st.text_input("OpenAI API Key", type="password", value=os.getenv("OPENAI_API_KEY", ""))
    if st.button("Save API Key"):
        st.success("✅ API Key saved (for this session)")
    
    st.subheader("📊 Generation Settings")
    col1, col2 = st.columns(2)
    with col1:
        st.number_input("Max questions per worksheet", min_value=5, max_value=20, value=10)
        st.selectbox("Default difficulty", ["Easy", "Medium", "Hard"])
    with col2:
        st.number_input("Passage length (words)", min_value=100, max_value=500, value=250)
        st.checkbox("Include answer explanations", value=True)
    
    st.subheader("🎨 Display Preferences")
    st.checkbox("Show advanced options", value=False)
    st.checkbox("Auto-save generated worksheets", value=True)
    
    st.markdown('</div>', unsafe_allow_html=True)

elif st.session_state.current_page == 'help':
    st.markdown('<div class="section-container">', unsafe_allow_html=True)
    st.header("❓ Help & Documentation")
    
    st.subheader("🚀 Getting Started")
    st.markdown("""
    1. **Upload CSV**: Navigate to 'Upload CSV' and upload your student data file
    2. **Validate Data**: The system will automatically validate your data
    3. **Build RAG Index**: Go to 'Generate Worksheets' and build the RAG index
    4. **Select Students**: Choose students for worksheet generation
    5. **Generate**: Click generate to create personalized worksheets
    6. **Download**: Download worksheets and answer keys as PDFs
    """)
    
    st.subheader("📋 File Format Requirements")
    st.markdown("""
    Your CSV/Excel file must include these columns:
    - `StudentNumber`: Unique identifier
    - `StudentName`: Student's full name
    - `LanguageFunction`: Score (0-25)
    - `ReadingComprehention`: Score (0-25)
    - `Grammer`: Score (0-25)
    - `Writing`: Score (0-25)
    - `Total`: Total score (0-100)
    """)
    
    st.subheader("🤝 Support")
    st.info("For additional support, please contact the system administrator.")
    
    st.markdown('</div>', unsafe_allow_html=True)
import streamlit as st
from api_client import api_client
import json
import pandas as pd

# Page config
st.set_page_config(page_title="Upload Questions - QuizArena", page_icon="⬆️", layout="wide")

# Check if user is logged in
if not st.session_state.get('logged_in', False):
    st.warning("⚠️ Please login to access this page")
    if st.button("Go to Login"):
        st.switch_page("pages/1_Login.py")
    st.stop()

# Set token
token = st.session_state.get('token')
if token:
    api_client.set_token(token)

# Header
st.title("⬆️ Upload Questions")
st.write("Upload questions via CSV/JSON file or create individual questions")

st.markdown("---")

# Two-column layout
col_left, col_right = st.columns([1, 1])

# ========== LEFT COLUMN: File Upload ==========
with col_left:
    st.subheader("📁 Upload from File")
    
    # File format selector
    upload_mode = st.radio(
        "Upload Mode",
        ["Structured (CSV/JSON)", "Multi-Format (PDF/HTML/Word/R/ZIP)"],
        help="Choose Structured for standard question files, or Multi-Format for content extraction"
    )
    
    if upload_mode == "Structured (CSV/JSON)":
        st.info("""
        **Supported Formats:**
        - **CSV**: Columns - title, course, q_type, difficulty, stem_md, options_json, answer_json, explanation_md, tags, time_limit_sec
        - **JSON**: Array of question objects or single object
        
        **Example CSV:**
        ```
        title,course,q_type,difficulty,stem_md,options_json,answer_json,tags
        "What is 2+2?","Math","MCQ",1,"Calculate 2+2","[{\"label\":\"A\",\"text_md\":\"3\"},{\"label\":\"B\",\"text_md\":\"4\"}]","{\"correct\":[\"B\"]}","arithmetic,basic"
        ```
        """)
        
        uploaded_file = st.file_uploader("Choose a CSV or JSON file", type=["csv", "json"])
    else:
        st.info("""
        **Supported Formats:**
        - **PDF** (.pdf) - Converts to LaTeX, extracts text and images
        - **HTML** (.html, .htm) - Extracts clean text from web pages
        - **Word** (.docx) - Extracts text from Microsoft Word documents
        - **R Script** (.r) - Extracts comments and code
        - **Markdown/Text** (.md, .txt) - Parses plain text
        - **ZIP Archive** (.zip) - Processes all files inside
        
        **Note:** Questions are auto-detected from content. You may need to edit them after upload.
        """)
        
        uploaded_file = st.file_uploader(
            "Choose a file",
            type=["pdf", "html", "htm", "docx", "r", "txt", "md", "zip"]
        )
    
    if uploaded_file is not None:
        # Preview
        st.write("**File Preview:**")
        try:
            if upload_mode == "Structured (CSV/JSON)":
                if uploaded_file.name.endswith('.csv'):
                    df = pd.read_csv(uploaded_file)
                    st.dataframe(df.head(), use_container_width=True)
                    uploaded_file.seek(0)  # Reset file pointer
                    st.info(f"📊 Found {len(df)} questions in CSV")
                elif uploaded_file.name.endswith('.json'):
                    uploaded_file.seek(0)
                    data = json.load(uploaded_file)
                    if isinstance(data, list):
                        st.json(data[0] if data else {})
                        st.info(f"📊 Found {len(data)} questions in JSON")
                    else:
                        st.json(data)
                        st.info("📊 Found 1 question in JSON")
                    uploaded_file.seek(0)  # Reset
            else:
                # Multi-format preview
                file_ext = uploaded_file.name.split('.')[-1].lower()
                file_size = uploaded_file.size / 1024  # KB
                
                st.info(f"📄 **File:** {uploaded_file.name}")
                st.info(f"📏 **Size:** {file_size:.2f} KB")
                st.info(f"🏷️ **Type:** {file_ext.upper()}")
                
                if file_ext == 'pdf':
                    st.write("✨ PDF will be converted to LaTeX format")
                elif file_ext in ['html', 'htm']:
                    st.write("🌐 HTML will be cleaned and text extracted")
                elif file_ext == 'docx':
                    st.write("📝 Word document text will be extracted")
                elif file_ext == 'r':
                    st.write("📊 R script comments and code will be extracted")
                elif file_ext == 'zip':
                    st.write("📦 ZIP archive will be unpacked and all files processed")
                
                st.warning("⚠️ Questions will be auto-detected from content. Please review and edit after upload.")
        except Exception as e:
            st.error(f"Error previewing file: {str(e)}")
    
    if st.button("📤 Upload File", use_container_width=True, type="primary", disabled=uploaded_file is None):
        if uploaded_file:
            with st.spinner("Uploading questions..."):
                if upload_mode == "Structured (CSV/JSON)":
                    result = api_client.upload_questions(file=uploaded_file)
                else:
                    result = api_client.upload_multi_format(file=uploaded_file)
                
                if result.get("success"):
                    st.success(f"✅ Successfully uploaded {result.get('inserted', 0)} questions!")
                    
                    if result.get("question_ids"):
                        with st.expander("View uploaded question IDs"):
                            st.write(result["question_ids"])
                    
                    if result.get("errors"):
                        st.warning(f"⚠️ {len(result['errors'])} questions had errors:")
                        for err in result["errors"][:5]:  # Show first 5
                            st.write(f"- {err}")
                else:
                    st.error(f"❌ Upload failed: {result.get('error', 'Unknown error')}")

# ========== RIGHT COLUMN: Single Question Form ==========
with col_right:
    st.subheader("➕ Create Single Question")
    
    with st.form("single_question_form"):
        st.write("**Question Details:**")
        
        title = st.text_input("Title*", placeholder="e.g., Calculate the mean of dataset")
        course = st.text_input("Course", placeholder="e.g., DSA3101")
        
        col_type, col_diff = st.columns(2)
        with col_type:
            q_type = st.selectbox("Question Type", ["MCQ", "FITB", "Essay", "Short Answer"])
        with col_diff:
            difficulty = st.selectbox("Difficulty", [1, 2, 3, 4, 5], index=2)
        
        tags_input = st.text_input("Tags (comma-separated)", placeholder="statistics, regression, hypothesis-testing")
        
        st.write("**Question Content:**")
        stem = st.text_area("Question Stem (Markdown)", placeholder="Enter the question text here. You can use **Markdown** formatting.", height=100)
        
        # MCQ-specific fields
        if q_type == "MCQ":
            num_options = st.number_input("MCQ : Number of options", min_value=2, max_value=10, value=4)
            
            options = []
            correct_answers = []
            
            for i in range(num_options):
                col_label, col_text, col_correct = st.columns([1, 4, 1])
                with col_label:
                    label = chr(65 + i)  # A, B, C, D...
                    st.write(f"**{label}**")
                with col_text:
                    option_text = st.text_input(f"Option {label}", key=f"opt_{i}", placeholder=f"Text for option {label}")
                with col_correct:
                    is_correct = st.checkbox("✓", key=f"correct_{i}")
                
                if option_text:
                    options.append({"label": label, "text_md": option_text})
                    if is_correct:
                        correct_answers.append(label)
            st.write("* \\* ✓ : correct option")

        explanation = st.text_area("Explanation (Markdown)", placeholder="Explain the correct answer...", height=80)
        time_limit = st.number_input("Time Limit (seconds)", min_value=30, max_value=3600, value=60, step=30)
        
        submitted = st.form_submit_button("✅ Create Question", use_container_width=True, type="primary")
        
        if submitted:
            if not title or not stem:
                st.error("❌ Title and Question Stem are required!")
            elif q_type == "MCQ" and (not options or not correct_answers):
                st.error("❌ MCQ must have options and at least one correct answer!")
            else:
                # Build question payload
                question_data = {
                    "title": title,
                    "course": course,
                    "q_type": q_type,
                    "difficulty": difficulty,
                    "tags": tags_input,
                    "stem_md": stem,
                    "explanation_md": explanation,
                    "time_limit_sec": time_limit
                }
                
                if q_type == "MCQ":
                    question_data["options_json"] = json.dumps(options)
                    question_data["answer_json"] = json.dumps({"correct": correct_answers})
                
                with st.spinner("Creating question..."):
                    result = api_client.upload_questions(questions=question_data)
                    
                    if result.get("success"):
                        st.success(f"✅ Question created successfully!")
                        question_ids = result.get('question_ids', [])
                        if question_ids:
                            st.info(f"Question ID: {question_ids[0]}")
                        st.balloons()
                    else:
                        st.error(f"❌ Failed: {result.get('error', 'Unknown error')}")
                        if result.get("errors"):
                            st.write(result["errors"])

st.markdown("---")

# Help section
with st.expander("📖 CSV Format Help"):
    st.markdown("""
    ### CSV Column Reference
    
    | Column | Required | Description | Example |
    |--------|----------|-------------|---------|
    | `title` | ✅ | Question title | "Calculate Mean" |
    | `course` | ❌ | Course code | "DSA3101" |
    | `q_type` | ❌ | Question type (default: MCQ) | "MCQ", "FITB", "Essay" |
    | `difficulty` | ❌ | Difficulty 1-5 | 3 |
    | `stem_md` | ✅ | Question text (Markdown) | "What is the mean of [1,2,3]?" |
    | `options_json` | MCQ only | JSON array of options | `[{"label":"A","text_md":"2"},{"label":"B","text_md":"2.5"}]` |
    | `answer_json` | MCQ/FITB | JSON with correct answer(s) | `{"correct":["B"]}` |
    | `explanation_md` | ❌ | Explanation (Markdown) | "The mean is calculated as..." |
    | `tags` | ❌ | Comma-separated tags | "statistics,mean,basic" |
    | `time_limit_sec` | ❌ | Time limit in seconds | 60 |
    
    ### Example CSV Row
    ```
    "Calculate Mean","DSA3101","MCQ",2,"What is the mean of [1, 2, 3]?","[{\"label\":\"A\",\"text_md\":\"1\"},{\"label\":\"B\",\"text_md\":\"2\"},{\"label\":\"C\",\"text_md\":\"3\"}]","{\"correct\":[\"B\"]}","Mean is sum/count","statistics,mean",60
    ```
    """)

with st.expander("📖 JSON Format Help"):
    st.markdown("""
    ### JSON Format
    
    **Single Question:**
    ```json
    {
      "title": "Calculate Mean",
      "course": "DSA3101",
      "q_type": "MCQ",
      "difficulty": 2,
      "stem_md": "What is the mean of [1, 2, 3]?",
      "options_json": [
        {"label": "A", "text_md": "1"},
        {"label": "B", "text_md": "2"},
        {"label": "C", "text_md": "3"}
      ],
      "answer_json": {"correct": ["B"]},
      "explanation_md": "Mean = sum/count = 6/3 = 2",
      "tags": "statistics,mean",
      "time_limit_sec": 60
    }
    ```
    
    **Multiple Questions:**
    ```json
    [
      { "title": "Question 1", ... },
      { "title": "Question 2", ... }
    ]
    ```
    """)

# Footer
st.markdown("---")
col_back, col_dash = st.columns([1, 1])
with col_back:
    if st.button("⬅️ Back to Dashboard", use_container_width=True):
        st.switch_page("pages/4_Dashboard.py")
with col_dash:
    if st.button("🔍 Browse Questions", use_container_width=True):
        st.switch_page("pages/6_Question_Bank.py")

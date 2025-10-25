import streamlit as st
import pdfplumber
import time

if "uploaded_file_content" not in st.session_state:
    st.session_state.uploaded_file_content = None
if "uploaded_file_name" not in st.session_state:
    st.session_state.uploaded_file_name = None

st.set_page_config(page_title="Upload Questions", layout="wide")

st.title("📤 Upload Questions")

def read_uploaded_questions(file):
    """Read questions from pdf using pdfplumber. Extracts word blocks from all pages."""
    try:
        file.seek(0)
        questions = []
        with pdfplumber.open(file) as pdf:
            blocks = []
            for page in pdf.pages:
                # Extract word blocks with given tolerances
                blocks += page.extract_words(x_tolerance=3, y_tolerance=3, keep_blank_chars=False)
            # Combine all words into a single text per page (or adapt as needed)
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text and page_text.strip():
                    questions.append(page_text.strip())
        return questions
    except Exception as e:
        # Fail gracefully: cannot read PDF, return empty list
        return []

if st.session_state.uploaded_file_content is not None:
    st.info(f"File already uploaded: {st.session_state.uploaded_file_name}")

    col1, col2 = st.columns([1, 1])
    with col1:
        view_questions = st.button("View Questions")
        if view_questions:
            st.switch_page("pages/Question_Selection.py")

    with col2:
        upload_new = st.button("Upload a new file")
        if upload_new:
            # Clear previous file from session state
            st.session_state.uploaded_file_content = None
            st.session_state.uploaded_file_name = None
            st.rerun()
else:
    uploaded_file = st.file_uploader("Drag a file here", type=["pdf"])
    if uploaded_file:
        # TODO: Convert and extract Questions from PDF at this step before adding to session state
        st.success("File uploaded!")
        file_content = uploaded_file.getvalue()
        file_name = uploaded_file.name
        st.session_state.uploaded_file_content = file_content
        st.session_state.uploaded_file_name = file_name
        time.sleep(1)
        st.switch_page("pages/Question_Selection.py")

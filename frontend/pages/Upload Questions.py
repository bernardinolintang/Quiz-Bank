import streamlit as st
import pdfplumber
import time
import json
from api_client import api_client


if "uploaded_file_content" not in st.session_state:
    st.session_state.uploaded_file_content = None
if "uploaded_file_name" not in st.session_state:
    st.session_state.uploaded_file_name = None

st.set_page_config(page_title="Upload Questions", layout="wide")

# --- SIDEBAR ---
st.sidebar.page_link("pages/Homepage.py", label="🏠 Homepage", help='Return to the homepage')
st.sidebar.page_link("pages/Add Questions.py", label="➕ Add Questions", help='Add new questions to the bank')
st.sidebar.page_link("pages/Shop.py", label="🔍 Shop", help='Browse and purchase questions')
st.sidebar.page_link("pages/My Cart.py", label="🛒 My Cart", help='View items in your cart')
st.sidebar.page_link("pages/Workspace.py", label="📋 Workspace", help='Organize, assemble and edit your papers')
st.sidebar.page_link("pages/Bookmark.py", label="🔖 Bookmarks", help='View your bookmarked questions')
st.sidebar.page_link("pages/My Profile.py", label="👤 My Profile", help='View and edit your profile')

st.sidebar.markdown("---")

if st.sidebar.button("🚪 Logout", use_container_width=True):
    st.session_state.logged_in = False
    st.switch_page("Login.py")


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
            st.switch_page("pages/Question Selection.py")

    with col2:
        upload_new = st.button("Upload a new file")
        if upload_new:
            # Clear previous file from session state
            st.session_state.uploaded_file_content = None
            st.session_state.uploaded_file_name = None
            st.rerun()
else:
    # Accept common text formats and zip archives
    uploaded_file = st.file_uploader("Drag a file here", type=["pdf", "zip", "docx", "html", "htm", "r", "txt", "md"])
    if uploaded_file:
        file_name = uploaded_file.name
        st.info(f"Uploading {file_name} to backend for parsing...")

        # Use the central API client to upload and let backend parse multi-format files (including ZIP)
        try:
            resp = api_client.upload_multi_format(file=uploaded_file)
        except Exception as e:
            st.error(f"Upload failed: {e}")
            resp = {"error": str(e)}

        if resp and resp.get("error"):
            st.error(f"Server error: {resp.get('error')}")
        else:
            # show insert summary if available
            added = resp.get('inserted') if isinstance(resp, dict) else None
            qids = resp.get('question_ids') if isinstance(resp, dict) else None
            if added is not None:
                st.success(f"Upload complete — inserted {added} question(s)")
            else:
                st.success("Upload complete")

            # Save metadata in session and forward to selection page
            st.session_state.uploaded_file_content = None
            st.session_state.uploaded_file_name = file_name

            # If the backend returned created question IDs, fetch their records
            if qids:
                fetched = []
                for qid in qids:
                    try:
                        q = api_client.get_question(qid)
                        # normalize expected keys and parse content JSON if present
                        if isinstance(q, dict) and q.get('id'):
                            content_raw = q.get('content') or ''
                            stem = ''
                            try:
                                content_obj = json.loads(content_raw) if isinstance(content_raw, str) and content_raw.strip().startswith('{') else None
                            except Exception:
                                content_obj = None

                            if isinstance(content_obj, dict):
                                stem = content_obj.get('stem_md') or content_obj.get('stem') or content_obj.get('full_text') or content_obj.get('latex_full') or ''
                            else:
                                # sometimes backend stores plain text in content
                                stem = content_raw if isinstance(content_raw, str) else str(content_raw)

                            fetched.append({
                                'id': q.get('id'),
                                'title': q.get('title') or (stem[:120] or q.get('id')),
                                'content': content_raw,
                                'stem': stem,
                                'text': stem,  # compatibility with Shop/other pages
                                'question': stem,  # standardized key for question text
                                'type': q.get('q_type') or 'Essay',  # standardized as 'type'
                                'q_type': q.get('q_type'),  # keep for backend compatibility
                                'course': q.get('course') or 'Imported',
                                'concept': q.get('tags') or 'General',  # map tags to concept
                                'tags': q.get('tags'),
                                'difficulty': q.get('difficulty') or 'Medium',
                                'answer': q.get('answer') or '',
                                'is_bookmarked': False  # initialize bookmark state
                            })
                    except Exception:
                        pass
                # store as a list so pages expecting lists will work
                if fetched:
                    st.session_state.questions = fetched

            # Signal other pages (e.g., Shop) to refresh from backend instead of using cached session questions
            st.session_state.refresh_questions = True

            time.sleep(0.5)
            st.switch_page("pages/Question Selection.py")
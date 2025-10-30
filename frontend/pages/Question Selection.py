import streamlit as st
import time

st.set_page_config(page_title="Question Selection", layout="wide")

# --- SIDEBAR ---
st.sidebar.page_link("pages/Homepage.py", label="🏠 Homepage", help='Return to the homepage')
st.sidebar.page_link("pages/Shop.py", label="🔍 Question Shopping", help='Browse and purchase questions')
st.sidebar.page_link("pages/My Cart.py", label="🛒 My Cart", help='View items in your cart')
st.sidebar.page_link("pages/Workspace.py", label="📋 Workspace", help='Organize, assemble and edit your papers')
st.sidebar.page_link("pages/My Profile.py", label="👤 My Profile", help='View and edit your profile')
st.sidebar.page_link("pages/Bookmark.py", label="🔖 Bookmarks", help='View your bookmarked questions')
st.sidebar.page_link("pages/Add Questions.py", label="➕ Add Questions", help='Add new questions to the bank')

st.sidebar.markdown("---")

if st.sidebar.button("🚪 Logout", use_container_width=True):
    st.session_state.logged_in = False
    st.switch_page("Login.py")
    

# Initialize session-state keys to avoid AttributeError on refresh/direct load
if "uploaded_file_name" not in st.session_state:
    st.session_state.uploaded_file_name = None
if "uploaded_file_content" not in st.session_state:
    st.session_state.uploaded_file_content = None
if "selected_questions" not in st.session_state:
    st.session_state.selected_questions = []
if "questions" not in st.session_state:
    # prefer a list of question dicts
    st.session_state.questions = []
if "editing_id" not in st.session_state:
    st.session_state.editing_id = None

if st.session_state.uploaded_file_name is not None:
    st.title(f"✅ Question Selection - {st.session_state.uploaded_file_name}")
    st.markdown(
        """
        Review the questions extracted from your uploaded file, make any edits, and select the ones you want to keep.
        When you click **Add to Repository**, the chosen questions are stored in the data bank for future assignments and reference.
        """
    )
    # questions state lives in session so edits persist between reruns

    # Normalize storage: we prefer a list of question dicts for downstream pages.
    # Backends may return a dict or list; coerce into a list of normalized dicts.
    def _extract_text_from_content(raw):
        import json as _j
        if not raw:
            return ""
        if isinstance(raw, dict):
            # common keys: stem_md, latex_full, full_text
            return raw.get('stem_md') or raw.get('full_text') or raw.get('latex_full') or str(raw)
        if isinstance(raw, str):
            # try parse JSON
            try:
                parsed = _j.loads(raw)
                if isinstance(parsed, dict):
                    return parsed.get('stem_md') or parsed.get('full_text') or parsed.get('latex_full') or str(parsed)
            except Exception:
                # not JSON, return raw
                return raw
        return str(raw)

    normalized = []
    if isinstance(st.session_state.questions, dict):
        try:
            # if dict looks like {id: {...}} or numeric keys
            for k, v in st.session_state.questions.items():
                q = v if isinstance(v, dict) else {'content': v}
                q['content'] = _extract_text_from_content(q.get('content'))
                q['title'] = q.get('title') or q.get('id') or str(k)
                q.setdefault('answer', '')
                normalized.append(q)
            st.session_state.questions = normalized
        except Exception:
            st.session_state.questions = []
    elif isinstance(st.session_state.questions, list):
        # normalize each element
        for q in st.session_state.questions:
            if not isinstance(q, dict):
                st_q = {'content': str(q), 'title': str(q), 'answer': ''}
            else:
                st_q = q.copy()
                st_q['content'] = _extract_text_from_content(st_q.get('content'))
                st_q['title'] = st_q.get('title') or st_q.get('id') or st_q.get('file') or 'Imported Question'
                st_q.setdefault('answer', '')
            normalized.append(st_q)
        st.session_state.questions = normalized

    if "editing_id" not in st.session_state:
        st.session_state.editing_id = None

    # Note: we store questions as a list of dicts in `st.session_state.questions`.
    # Other pages may read this list directly.

    # Build an indexable sequence of question entries. Internally we'll use
    # a 1-based numeric index for display but store questions as a list.
    entry_list = st.session_state.questions or []

    def _get_question_by_key(k):
        # k is 1-based index
        try:
            return entry_list[k-1]
        except Exception:
            return None

    for idx in range(1, len(entry_list) + 1):
        with st.container(border=True):
            # Bottom row with Edit button and Select checkbox inside the box
            col1, col2 = st.columns([6, 2])
            with col1:
                st.write(f"**Question {idx}:**")
                if st.session_state.editing_id == idx:
                    qdict = _get_question_by_key(idx) or {'content':'','answer':''}
                    new_content = st.text_area("Content", value=qdict.get('content',''), key=f"edit_content_{idx}", height=160)
                    new_answer = st.text_area("Answer", value=qdict.get('answer',''), key=f"edit_answer_{idx}", height=100)
                    save_col, cancel_col = st.columns([1,1])
                    with save_col:
                        if st.button("Save", key=f"save_{idx}"):
                            # write back to underlying storage (entry_list)
                            try:
                                entry_list[idx-1].setdefault('content', new_content)
                                entry_list[idx-1].setdefault('answer', new_answer)
                            except Exception:
                                pass
                            # persist back into session_state
                            st.session_state.questions = entry_list
                            st.session_state.editing_id = None
                            st.success("Saved.")
                            st.rerun()
                    with cancel_col:
                        if st.button("Cancel", key=f"cancel_{idx}"):
                            st.session_state.editing_id = None
                            st.rerun()
                else:
                    qdict = _get_question_by_key(idx) or {'content':'','answer':''}
                    # Display title and a trimmed content preview
                    st.markdown(f"**{qdict.get('title','Imported Question')}**")
                    preview = qdict.get('content','') or ''
                    # trim very long content for readability
                    if len(preview) > 500:
                        preview = preview[:500] + '\n\n*...truncated*'
                    st.markdown(preview)
                    st.write("**Answer:**")
                    st.markdown(qdict.get('answer',''))   
            with col2:
                checked = st.checkbox("Select", key=f"select_{idx}", help="Select this question")
                if checked and idx not in st.session_state.selected_questions:
                    st.session_state.selected_questions.append(idx)
                elif not checked and idx in st.session_state.selected_questions:
                    st.session_state.selected_questions.remove(idx)

                if st.button(f"✏️ Edit", key=f"edit_{idx}"):
                    st.session_state.editing_id = idx
                    st.rerun()

    # Show selected questions their current content/answer state
    if st.session_state.selected_questions:
        st.write("**Selected Questions**")
        for k in st.session_state.selected_questions:
            q = _get_question_by_key(k)
            if q:
                st.markdown(f"**Question {k}: {q.get('title','')}**")
                st.markdown(q.get('content',''))
            else:
                st.warning(f"Question ID {k} not found in current session data.")
    
    if st.button("Add to Repository"):
        # TODO: add to database
        st.success("Successfully Added to Repository!")
        time.sleep(2)
        # TODO: traverse to repository page to show all questions
        # st.switch_page('')
else:
    st.error("Upload questions first!")
    time.sleep(2)
    st.switch_page("pages/Upload Questions.py")

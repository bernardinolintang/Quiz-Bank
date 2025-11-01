import streamlit as st
from api_client import api_client

st.set_page_config(page_title="Workspace", layout="wide")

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

# --- HEADER ---
st.markdown("<h1 style='text-align:center;'>Workspace</h1>", unsafe_allow_html=True)
st.divider()

## josh: Initialize session state for papers if not already present
if 'papers' not in st.session_state:
    st.session_state.papers = {
        "Paper A": {
            "status": "unfinished",
            "questions": []
        },
        "Paper B": {
            "status": "unfinished",
            "questions": []
        },
        "Paper C": {
            "status": "finished",
            "questions": []
        },
        "Paper D": {
            "status": "unfinished",
            "questions": []
        }
    }

# josh: Get paper names from session state instead of hardcoded list
paper_names = list(st.session_state.papers.keys())

# josh: Pre-select paper if coming from Cart page
default_paper = st.session_state.get('selected_paper_for_workspace', paper_names[0])
default_index = paper_names.index(default_paper) if default_paper in paper_names else 0


# josh: --- TOP BAR: Paper selection ---
selected_paper = st.radio("Choose Paper", paper_names, index=default_index, horizontal=True)

# josh: Show paper metadata if available, course code, academic year, and type from Cart
if selected_paper in st.session_state.papers:
    paper_info = st.session_state.papers[selected_paper]
    metadata_parts = []
    if paper_info.get('course_code'):
        metadata_parts.append(f"📚 {paper_info['course_code']}")
    if paper_info.get('academic_year'):
        metadata_parts.append(f"📅 {paper_info['academic_year']}")
    if paper_info.get('type'):
        metadata_parts.append(f"📝 {paper_info['type']}")
    
    if metadata_parts:
        st.markdown(f"**Selected:** {selected_paper} | {' | '.join(metadata_parts)}")
    else:
        st.markdown(f"**Selected:** {selected_paper}")
else:
    st.markdown(f"**Selected:** {selected_paper}")

# josh: Load questions for selected paper in session state
# Use workspace_questions to avoid conflict with Shop's question catalog
if selected_paper in st.session_state.papers:
    st.session_state.workspace_questions = st.session_state.papers[selected_paper]["questions"]
else:
    # Fallback to default if paper not found
    if "workspace_questions" not in st.session_state:
        st.session_state.workspace_questions = [
            {"id": "Obp2Wzmu-DBLf-YCko-0JON-Fy7BlJCI7BYS", "original": "What is 2 + 2?", "edited": "What is 2 + 2?"},
            {"id": "2hsshLWY-gcj3-yAum-9kyP-CNqPfKZKYjEP", "original": "Explain the Central Limit Theorem.", "edited": "Explain the Central Limit Theorem."},
            {"id": "4b18YOqz-aVPF-12VY-IjC4-R0rx8EvL9XYB", "original": "Write a Python function to find factorial.", "edited": "Write a Python function to find factorial."},
        ]

# josh: Clear the selected_paper_for_workspace flag after using it once
if 'selected_paper_for_workspace' in st.session_state:
    del st.session_state['selected_paper_for_workspace']


# --- MAIN LAYOUT ---
col1, col2 = st.columns([2,1])

# --- LEFT PANEL: Questions List ---
with col1:
    st.markdown("### 📝 Questions List")

    # # TO DO: connect to actual list of questions from database session state
    # if "questions" not in st.session_state:
    #     st.session_state.questions= [
    #     {"id": 1, "original": "What is 2 + 2?", "edited": "What is 2 + 2?"},
    #     {"id": 2, "original": "Explain the Central Limit Theorem.", "edited": "Explain the Central Limit Theorem."},
    #     {"id": 3, "original": "Write a Python function to find factorial.", "edited": "Write a Python function to find factorial."},
    # ]

    if "editing_index" not in st.session_state:
        st.session_state["editing_index"]=None
        
    if len(st.session_state.workspace_questions) == 0:
        st.info("📭 No questions in this paper yet. Add some from the Cart!")
    
    for i, q in enumerate(st.session_state.workspace_questions):
        cols = st.columns([0.1, 1, 0.1])
        with cols[0]:
            # josh: Implement delete functionality and save to papers - Remove question and update papers in session state
            if st.button("🗑️", key=f"delete_{i}"):
                st.session_state.workspace_questions.pop(i)
                # Save changes back to papers
                st.session_state.papers[selected_paper]["questions"] = st.session_state.workspace_questions
                st.success("Question deleted!")
                st.rerun()
        
        with cols[1]:
            st.write(f"**Q{i+1}:** {q['edited']}")
        with cols[2]:
            if st.button("✏️", key=f"edit_{i}"):
                st.session_state["editing_index"]=i

        if st.session_state["editing_index"]==i:
            st.markdown("---")
            st.markdown(f"### ✍️ Edit Question {i+1}")
            subcols=st.columns(2)
            with subcols[0]:
                st.text_area("Original Question", q["original"],disabled=True,height=100,key=f"orig_{i}")
            with subcols [1]:
                edited_text=st.text_area("Edited Question Text", q["edited"],placeholder="Make edits here",height=100,key=f"edit_text_{i}")
            st.radio("This becomes:", ["New question", "New version of same question"], horizontal=True,key=f"version_{i}")

            btn_cols=st.columns(2)
            with btn_cols[0]:
                if st.button("💾 Save Draft", key=f"save_{i}"):
                    st.session_state.workspace_questions[i]["edited"]=edited_text
                    # josh: Save changes back to papers in session state - Persist edits across pages
                    st.session_state.papers[selected_paper]["questions"] = st.session_state.workspace_questions
                    st.success(f"Saved changes for Q{i+1}")
                    st.session_state["editing_index"]=None
                    st.rerun()
            with btn_cols[1]:
                if st.button("❌ Cancel",key=f"cancel_{i}"):
                    st.session_state["editing_index"]=None
                    st.rerun()
            st.markdown("---")

    # for i, q in enumerate(st.session_state.questions):
    #     cols = st.columns([0.1, 1, 0.1])
    #     with cols[0]:
    #         st.button("🗑️", key=f"delete_{i}")
    #     with cols[1]:
    #         st.write(f"**Q{i+1}:** {q['edited']}")
    #     with cols[2]:
    #         if st.button("✏️", key=f"edit_{i}"):
    #             st.session_state["editing_index"]=i

    #     if st.session_state["editing_index"]==i:
    #         st.markdown("---")
    #         st.markdown(f"### ✍️ Edit Question {i+1}")
    #         subcols=st.columns(2)
    #         with subcols[0]:
    #             st.text_area("Original Question", q["original"],disabled=True,height=100,key=f"orig_{i}")
    #         with subcols [1]:
    #             edited_text=st.text_area("Edited Question Text", q["edited"],placeholder="Make edits here",height=100,key=f"edit_text_{i}")
    #         st.radio("This becomes:", ["New question", "New version of same question"], horizontal=True,key=f"version_{i}")

    #         btn_cols=st.columns(2)
    #         with btn_cols[0]:
    #             if st.button("💾 Save Draft", key=f"save_{i}"):
    #                 st.session_state.questions[i]["edited"]=edited_text
    #                 st.success(f"Saved changed for Q{i+1}")
    #                 st.session_state["editing_index"]=None
    #         with btn_cols[1]:
    #             if st.button("❌ Cancel",key=f"cancel_{i}"):
    #                 st.session_state["editing_index"]=None
    #         st.markdown("---")

# --- RIGHT PANEL: Paper Preview and Export ---
with col2:
    st.markdown("### 📄 Paper Preview")
    st.info(f"📊 {len(st.session_state.workspace_questions)} question(s) in this paper")
    
    st.markdown("---")
    st.markdown("#### Export Options")
    export_formats = st.multiselect("Choose export format:", ["PDF", "QTI XƒML", "LaTeX", "RMD"])
    if st.button("⬇️ Export Paper"):
        if not export_formats:
            st.warning("Please select at least one format.")
        else:
            paper_info = st.session_state.papers[selected_paper]
            assembly_id = paper_info.get("assembly_id")
            if not assembly_id:
                # Create backend assembly first
                question_ids = [q["id"] for q in st.session_state.workspace_questions]
                result = api_client.create_assembly(title=selected_paper, question_ids=question_ids)
                
                if result.get("error"):
                    st.error(f"Failed to create assembly: {result['error']}")
                else:
                    assembly_id = result.get("assembly_id")
                    st.session_state.papers[selected_paper]["assembly_id"] = assembly_id
                    st.success(f"Created backend assembly with ID {assembly_id}")

            if assembly_id:
                token = st.session_state.get("access_token")  # if you store JWT in session_state
                for fmt in export_formats:
                    fmt_param = fmt.lower()
                    if fmt_param == "qti xƒml":
                        fmt_param = "qti"

                    with st.spinner(f"Exporting {selected_paper} as {fmt_param.upper()}..."):
                        file_data, mime_type, error = api_client.export_assembly(assembly_id, fmt_param, token)
                        if error:
                            st.error(error)

                        if file_data:
                            ext = "pdf" if fmt_param == "pdf" else "xml" if fmt_param == "qti" else "md"
                            filename = f"{selected_paper}.{ext}"
                            st.download_button(
                                label=f"⬇️ Download {fmt_param.upper()}",
                                data=file_data,
                                file_name=filename,
                                mime=mime_type,
                                key=f"download_{fmt_param}"
                            )

    # st.info("Live preview of your paper will appear here.")
    # st.markdown("---")
    # st.markdown("#### Export Options")
    # export_formats = st.multiselect("Choose export format:", ["PDF", "QTI XML", "LaTeX", "RMD"])
    # if st.button("⬇️ Export Paper"):
    #     if export_formats:
    #         st.success(f"Exported as: {', '.join(export_formats)}")
    #     else:
    #         st.warning("Please select valid format")

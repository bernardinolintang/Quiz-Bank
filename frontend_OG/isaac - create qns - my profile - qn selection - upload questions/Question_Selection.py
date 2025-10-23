import streamlit as st
import time

st.set_page_config(page_title="Question Selection", layout="wide")

# Initialize session-state keys to avoid AttributeError on refresh/direct load
if "uploaded_file_name" not in st.session_state:
    st.session_state.uploaded_file_name = None
if "uploaded_file_content" not in st.session_state:
    st.session_state.uploaded_file_content = None
if "selected_questions" not in st.session_state:
    st.session_state.selected_questions = []
if "questions" not in st.session_state:
    st.session_state.questions = {}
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
    if "questions" not in st.session_state:
        st.session_state.questions = {}
                    # {
                    #   qn_id: 
                    #       {
                    #           content : string,
                    #           answer : string (if have),
                    #       }
                    # }

    if "uploaded_file_content" in st.session_state and st.session_state.uploaded_file_content:
        # Seed only once
        if not st.session_state.questions:
            st.session_state.questions = {
                1: {
                    "content": "What is the capital of France?",
                    "answer": "Paris"
                },
                2: {
                    "content": "Solve for $x$: $2x + 3 = 7$.",
                    "answer": "2"
                },
                3: {
                    "content": "Define the term *mitosis*.",
                    "answer": "Mitosis is the process by which a single cell divides to produce two genetically identical daughter cells, each containing the same number of chromosomes as the original (parent) cell."
                }
            }

    if "editing_id" not in st.session_state:
        st.session_state.editing_id = None

    for k in list(st.session_state.questions.keys()):
        with st.container(border=True):
            # Bottom row with Edit button and Select checkbox inside the box
            col1, col2 = st.columns([6, 2])
            with col1:
                st.write(f"**Question {k}:**")
                if st.session_state.editing_id == k:
                    new_content = st.text_area("Content", value=st.session_state.questions[k]['content'], key=f"edit_content_{k}", height=160)
                    new_answer = st.text_area("Answer", value=st.session_state.questions[k]['answer'], key=f"edit_answer_{k}", height=100)
                    save_col, cancel_col = st.columns([1,1])
                    with save_col:
                        if st.button("Save", key=f"save_{k}"):
                            st.session_state.questions[k]['content'] = new_content
                            st.session_state.questions[k]['answer'] = new_answer
                            st.session_state.editing_id = None
                            st.success("Saved.")
                            st.rerun()
                    with cancel_col:
                        if st.button("Cancel", key=f"cancel_{k}"):
                            st.session_state.editing_id = None
                            st.rerun()
                else:
                    st.markdown(st.session_state.questions[k]['content'])
                    st.write("**Answer:**")
                    st.markdown(st.session_state.questions[k]['answer'])   
            with col2:
                checked = st.checkbox("Select", key=f"select_{k}", help="Select this question")
                if checked and k not in st.session_state.selected_questions:
                    st.session_state.selected_questions.append(k)
                elif not checked and k in st.session_state.selected_questions:
                    st.session_state.selected_questions.remove(k)

                if st.button(f"✏️ Edit", key=f"edit_{k}"):
                    st.session_state.editing_id = k
                    st.rerun()

    # Show selected questions their current content/answer state
    if st.session_state.selected_questions:
        st.write("**Selected Questions Data: [DEBUGGING]**")
        for k in st.session_state.selected_questions:
            q = st.session_state.questions.get(k)
            if q:
                st.markdown(f"**Question {k}:** {q['content']}")
                st.markdown(f"**Answer:** {q['answer']}")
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
    st.switch_page("pages/Upload_Questions.py")

import streamlit as st

st.set_page_config(page_title="Assembly", layout="wide")

# --- HEADER ---
st.markdown("<h1 style='text-align:center;'>Assembly</h1>", unsafe_allow_html=True)
st.divider()

# --- TOP BAR: Paper selection ---
selected_paper = st.radio("Choose Paper", ["Paper A", "Paper B", "Paper C", "Paper D"], horizontal=True)
st.markdown(f"**Selected:** {selected_paper}")

# --- MAIN LAYOUT ---
col1, col2 = st.columns([2,1])

# --- LEFT PANEL: Questions List ---
with col1:
    st.markdown("### 📝 Questions List")

    # TO DO: connect to actual list of questions from database session state
    if "questions" not in st.session_state:
        st.session_state.questions= [
        {"id": 1, "original": "What is 2 + 2?", "edited": "What is 2 + 2?"},
        {"id": 2, "original": "Explain the Central Limit Theorem.", "edited": "Explain the Central Limit Theorem."},
        {"id": 3, "original": "Write a Python function to find factorial.", "edited": "Write a Python function to find factorial."},
    ]

    if "editing_index" not in st.session_state:
        st.session_state["editing_index"]=None
        
    for i, q in enumerate(st.session_state.questions):
        cols = st.columns([0.1, 1, 0.1])
        with cols[0]:
            st.button("🗑️", key=f"delete_{i}")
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
                    st.session_state.questions[i]["edited"]=edited_text
                    st.success(f"Saved changed for Q{i+1}")
                    st.session_state["editing_index"]=None
            with btn_cols[1]:
                if st.button("❌ Cancel",key=f"cancel_{i}"):
                    st.session_state["editing_index"]=None
            st.markdown("---")

# --- RIGHT PANEL: Paper Preview and Export ---
with col2:
    st.markdown("### 📄 Paper Preview")
    st.info("Live preview of your paper will appear here.")
    st.markdown("---")
    st.markdown("#### Export Options")
    export_formats = st.multiselect("Choose export format:", ["PDF", "QTI XML", "LaTeX", "RMD"])
    if st.button("⬇️ Export Paper"):
        if export_formats:
            st.success(f"Exported as: {', '.join(export_formats)}")
        else:
            st.warning("Please select valid format")

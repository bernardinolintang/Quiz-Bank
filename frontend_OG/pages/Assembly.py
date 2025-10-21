import streamlit as st

st.set_page_config(page_title="Assembly", layout="wide")

# --- HEADER ---
st.markdown("<h1 style='text-align:center;'>Assembly</h1>", unsafe_allow_html=True)
st.divider()

# --- TOP BAR: Paper selection ---
selected_paper = st.radio("Choose Paper", ["Paper A", "Paper B", "Paper C", "Paper D"], horizontal=True)
st.markdown(f"**Selected:** {selected_paper}")

# --- MAIN LAYOUT ---
col1, col2, col3 = st.columns([2, 2, 1])

# --- LEFT PANEL: Question list ---
with col1:
    st.markdown("### 📝 Edit Questions")

    # Example list of questions
    questions = [f"Question {i+1}" for i in range(5)]
    for i, q in enumerate(questions):
        cols = st.columns([0.2, 1, 0.2])
        with cols[0]:
            st.button("🗑️", key=f"delete_{i}")
        with cols[1]:
            st.write(q)
        with cols[2]:
            st.button("✏️", key=f"edit_{i}")

    st.markdown("#### Question Metadata")
    st.multiselect("Filter by", ["Difficulty", "Concept", "Topic", "Type", "Weightage", "Last Used"])

# --- MIDDLE PANEL: Editing area ---
with col2:
    st.markdown("### ✍️ Edit Question")

    tab1, tab2 = st.tabs(["Original", "Edited Version"])
    with tab1:
        st.text_area("Original Question Text", "Enter or view question details here...")
    with tab2:
        st.text_area("Edited Question Text", "Make changes or update version...")

    version_type = st.radio("This becomes:", ["New question", "New version of same question"], horizontal=True)

    c1, c2 = st.columns(2)
    with c1:
        st.button("💾 Save Draft")
    with c2:
        st.button("➡️ Next")

# --- RIGHT PANEL: Paper Preview and Export ---
with col3:
    st.markdown("### 📄 Paper Preview")
    st.write("Live preview of your paper will appear here.")
    st.markdown("---")
    st.markdown("#### Export Options")
    export_formats = st.multiselect("Choose export format:", ["PDF", "QTI XML", "LaTeX", "RMD"])
    if st.button("⬇️ Export Paper"):
        st.success(f"Exported as: {', '.join(export_formats)}")

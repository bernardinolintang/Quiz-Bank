import streamlit as st

st.set_page_config(page_title="Add Questions", layout="wide")
st.title("Add Questions")


st.markdown("### Choose how you'd like to add questions to your bank:")

col1, col2 = st.columns([1, 1])

with col1:
    upload_button = st.button(
        "📤 Upload Questions",
        use_container_width=True,
        type="primary"
    )
    
    if upload_button:
        st.switch_page("pages/Upload Questions.py")

    st.markdown("""
        Upload PDF files containing questions to add them to the quiz bank.
        Perfect for importing existing question sets.
    """, unsafe_allow_html=True)
    


with col2:
    create_button = st.button(
        "📝 Create a Question",
        use_container_width=True,
        type="primary"
    )
    
    if create_button:
        st.switch_page("pages/Create Questions.py")

    st.markdown("""
        Create new questions manually with a rich editor.
        Add formatting, LaTeX math, and detailed question content.
    """, unsafe_allow_html=True)
    

import streamlit as st
import pypdfium2 as pdfium

st.set_page_config(page_title="Create Questions", layout="wide")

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

st.title("📝 Create Questions")

# Ensure LaTeX blocks do not overflow the column; allow horizontal scroll if needed
st.markdown(
    "<style>.stLatex{max-width:100%; overflow-x:auto; display:block;}</style>",
    unsafe_allow_html=True,
)

# QUESTION

col1, col2 = st.columns(2)

with col1:
    st.subheader("Question Input")
    st.markdown("**Instructions:** Type your question below. Use `$...$` for inline math and `$$...$$` for display math.")
    
    question_text = st.text_area(
        "Enter your question", 
        height=300, 
        key="question_input",
        placeholder="Example:\n\nWhat is the derivative of f(x) = $x^2 + 3x + 1$?\n\nA) $2x + 3$\nB) $x^2 + 3$\nC) $2x$\nD) $3x + 1$"
    )

with col2:
    st.subheader("Question Preview")
    preview_container = st.container()
    with preview_container:
        live_text = st.session_state.get("question_input", question_text)
        if live_text:
            # Process the text to handle both regular text and LaTeX math
            try:
                # Use st.markdown to render the text with LaTeX support
                st.markdown(live_text)
            except Exception as e:
                st.warning("Error rendering preview. Check your LaTeX syntax.")
                st.code(live_text, language="text")
        else:
            st.info("Enter your question on the left to see the preview here.")

# ANSWER

col3, col4 = st.columns(2)

with col3:
    st.subheader("Answer Input")
    st.markdown("**Instructions:** Type the answer to your question below. Use LaTeX formatting for math as needed (e.g., `$...$`, `$$...$$`).")

    question_answer = st.text_area(
        "Enter the answer",
        height=150,
        key="question_answer_input",
        placeholder="Example:\n\n$2x + 3$"
    )

with col4:
    st.subheader("Answer Preview")
    answer_preview_container = st.container()
    with answer_preview_container:
        live_answer = st.session_state.get("question_answer_input", question_answer)
        if live_answer:
            try:
                st.markdown(live_answer)
            except Exception as e:
                st.warning("Error rendering answer preview. Check your LaTeX syntax.")
                st.code(live_answer, language="text")
        else:
            st.info("Enter the answer on the left to see the preview here.")

# SAVE BUTTON

if st.button("💾 Save"):
    # Get the question title and content
    question_content = st.session_state.get("question_input", "")
    
    if question_content and question_answer:
        # Create the question dictionary in the specified format
        question_dict = {
            "content": question_content,
            "answer": question_answer
        }
        
        # TODO: take the question itself and add into the repository

        st.success("Question saved successfully!")
        st.json(question_dict)  # Show the saved format
        
    else:
        st.error("Please enter both the question and answer.")

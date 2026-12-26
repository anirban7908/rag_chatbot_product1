import streamlit as st
from rag_chatbot.rag.upload_validation import validate_upload


def render_document_upload_form() -> None:
    """Show the document upload form and check that both fields are filled."""
    with st.form("document_upload"):
        display_name = st.text_input("Document name")
        uploaded_file = st.file_uploader("Choose a PDF or TXT file", type=["pdf", "txt"])
        submitted = st.form_submit_button("Check upload")

    if not submitted:
        return

    if not display_name.strip() or uploaded_file is None:
        st.warning("Enter a document name and choose a file.")
        return

    try:
        validate_upload(uploaded_file.name, uploaded_file.getvalue())
    except ValueError as error:
        st.warning(str(error))
        return

    st.success("The document name and file are ready for processing.")
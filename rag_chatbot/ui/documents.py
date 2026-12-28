import streamlit as st
from bson import ObjectId
from pymongo.errors import DuplicateKeyError, PyMongoError
from rag_chatbot.rag.upload_validation import validate_upload
from rag_chatbot.rag.ingestion import index_registered_document, register_upload
from rag_chatbot.storage.documents import list_user_documents

def render_document_upload_form(owner_id: ObjectId) -> None:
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
        document_id = register_upload(
            owner_id=owner_id,
            display_name=display_name,
            filename=uploaded_file.name,
            content=uploaded_file.getvalue(),
        )
    except DuplicateKeyError:
        st.warning("You already have a document with that name.")
        return
    except ValueError as error:
        st.warning(str(error))
        return
    except (OSError, PyMongoError):
        st.error("The document could not be saved.")
        return

    try:
        with st.spinner("Indexing your document..."):
            chunk_count = index_registered_document(owner_id, document_id)
    except Exception:
        st.error("The original file was saved, but indexing did not finish.")
        return

    st.success(f"Document ready. Indexed {chunk_count} chunk(s).")


def render_document_list(owner_id: ObjectId) -> None:
    st.subheader("Your Documents")
    docs = list_user_documents(owner_id)

    if not docs:
        st.info("No documents uploaded yet.")
        return

    status_badges = {
        "ready": ":green[Ready]",
        "processing": ":orange[Processing]",
        "failed": ":red[Failed]",
    }

    for doc in docs:
        col1, col2, col3 = st.columns([3, 1, 1])
        col1.write(f"**{doc['display_name']}**")
        col2.write(doc["file_type"].upper())
        col3.markdown(status_badges.get(doc["status"], doc["status"]))
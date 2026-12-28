from bson import ObjectId
import streamlit as st
from rag_chatbot.rag.generation import generate_cited_answer
from rag_chatbot.rag.retrieval import get_ready_chat_documents, retrieve_chat_passages

from rag_chatbot.storage.chats import (
    add_message,
    create_chat,
    delete_chat,
    get_user_chat,
    list_chat_document_ids,
    list_chat_messages,
    list_user_chats,
    rename_chat,
    set_chat_documents,
)
from rag_chatbot.storage.documents import list_user_documents


def render_chat_sidebar(owner_id: ObjectId) -> ObjectId | None:
    """Render the chat list in the sidebar and return the active chat's ObjectId."""
    st.sidebar.header("Chats")

    if st.sidebar.button("+ New Chat", use_container_width=True):
        new_chat_id = create_chat(owner_id, "New Chat")
        st.session_state["active_chat_id"] = str(new_chat_id)
        st.rerun()

    chats = list_user_chats(owner_id)
    if not chats:
        st.sidebar.caption("No chats yet. Click '+ New Chat' to start.")
        st.session_state.pop("active_chat_id", None)
        return None

    # Validate active_chat_id against the signed-in owner's chats
    valid_ids = {str(chat["_id"]) for chat in chats}
    active_id_str = st.session_state.get("active_chat_id")
    if active_id_str not in valid_ids:
        active_id_str = str(chats[0]["_id"])
        st.session_state["active_chat_id"] = active_id_str

    for chat in chats:
        chat_id_str = str(chat["_id"])
        is_active = chat_id_str == active_id_str
        button_type = "primary" if is_active else "secondary"
        if st.sidebar.button(
            chat["title"],
            key=f"select_chat_{chat_id_str}",
            type=button_type,
            use_container_width=True,
        ):
            st.session_state["active_chat_id"] = chat_id_str
            st.rerun()

    return ObjectId(active_id_str)


def render_chat_workspace(owner_id: ObjectId, chat_id: ObjectId | None) -> None:
    """Render chat controls, document attachments, message history, and input."""
    if chat_id is None:
        st.info("Create a chat from the sidebar to get started.")
        return

    chat = get_user_chat(owner_id, chat_id)
    if chat is None:
        st.warning("This chat is no longer available.")
        st.session_state.pop("active_chat_id", None)
        return

    # --- Header & Chat Settings (Rename / Delete) ---
    col_title, col_settings = st.columns([4, 1])
    col_title.subheader(chat["title"])

    with col_settings.popover("Manage"):
        with st.form(f"rename_chat_{chat_id}"):
            new_title = st.text_input("Rename chat", value=chat["title"])
            if st.form_submit_button("Save name", use_container_width=True):
                try:
                    rename_chat(owner_id, chat_id, new_title)
                    st.rerun()
                except ValueError as error:
                    st.warning(str(error))

        st.divider()
        confirm_delete = st.checkbox(
            "Confirm delete", key=f"confirm_del_{chat_id}"
        )
        if st.button(
            "Delete chat",
            type="primary",
            disabled=not confirm_delete,
            use_container_width=True,
        ):
            delete_chat(owner_id, chat_id)
            st.session_state.pop("active_chat_id", None)
            st.rerun()

    # --- Attach Ready Documents ---
    ready_docs = [
        doc for doc in list_user_documents(owner_id) if doc["status"] == "ready"
    ]
    if not ready_docs:
        st.info("Upload a document in the Documents tab before attaching it here.")
    else:
        doc_by_id = {str(doc["_id"]): doc["display_name"] for doc in ready_docs}
        current_attached = [
            str(doc_id)
            for doc_id in list_chat_document_ids(owner_id, chat_id)
            if str(doc_id) in doc_by_id
        ]

        selected_ids = st.multiselect(
            "Attached documents",
            options=list(doc_by_id.keys()),
            default=current_attached,
            format_func=lambda doc_id: doc_by_id[doc_id],
            key=f"attachments_{chat_id}",
        )

        if set(selected_ids) != set(current_attached):
            set_chat_documents(
                owner_id,
                chat_id,
                [ObjectId(doc_id) for doc_id in selected_ids],
            )
            st.toast("Chat documents updated.")

    st.divider()

    # --- Message History ---
    messages = list_chat_messages(owner_id, chat_id)
    for msg in messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            citations = msg.get("citations") or []
            if citations:
                formatted = ", ".join(
                    f"{c['display_name']} (p. {c['page_number']})"
                    if c.get("page_number")
                    else c["display_name"]
                    for c in citations
                )
                st.caption(f"Sources: {formatted}")

# --- Chat Input (Milestone 5: Retrieval + Cited Groq Answer) ---
    prompt = st.chat_input("Ask a question about your attached documents...")
    if prompt and prompt.strip():
        question = prompt.strip()

        # Check ready attachments before saving or calling Groq
        ready_attached = get_ready_chat_documents(owner_id, chat_id)
        if not ready_attached:
            st.warning("Attach at least one Ready document to this chat before asking a question.")
            return

        # Build a search query that includes the previous user message for follow-ups
        recent_user_msgs = [m["content"] for m in messages if m["role"] == "user"]
        search_query = (
            f"{recent_user_msgs[-1]} {question}"
            if recent_user_msgs and len(question.split()) <= 6
            else question
        )

        try:
            with st.spinner("Searching documents and generating answer..."):
                passages = retrieve_chat_passages(
                    owner_id=owner_id,
                    chat_id=chat_id,
                    query=search_query,
                )
                answer, citations = generate_cited_answer(
                    question=question,
                    passages=passages,
                    history=messages,
                )
        except RuntimeError as error:
            st.error(str(error))
            return
        except Exception as error:
            st.error(f"Could not generate an answer: {error}")
            return

        # Persist both messages only after generation succeeds (avoids duplicates on retry)
        add_message(
            owner_id=owner_id,
            chat_id=chat_id,
            role="user",
            content=question,
        )
        add_message(
            owner_id=owner_id,
            chat_id=chat_id,
            role="assistant",
            content=answer,
            citations=citations,
        )
        st.rerun()
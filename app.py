import streamlit as st

from rag_chatbot.storage.chats import ensure_chat_indexes
from rag_chatbot.storage.mongo import get_or_create_user
from rag_chatbot.ui.chats import render_chat_sidebar, render_chat_workspace
from rag_chatbot.ui.documents import render_document_list, render_document_upload_form

st.set_page_config(page_title="Rag Chatbot", layout="wide")
st.title("Rag Chatbot")

if not st.user.is_logged_in:
    st.button("Sign in with Google", on_click=st.login)
    st.stop()

identity = st.user.to_dict()
issuer = identity.get("iss")
subject = identity.get("sub")

if not issuer or not subject:
    st.error("Google sign-in did not provide the required identity fields.")
    st.stop()

user_id = get_or_create_user(issuer, subject)
ensure_chat_indexes()

with st.sidebar:
    st.write(f"Signed in as **{st.user.name}**")
    st.button("Sign out", on_click=st.logout, use_container_width=True)
    st.divider()

active_chat_id = render_chat_sidebar(user_id)

tab_chat, tab_docs = st.tabs(["Chat", "Documents"])

with tab_chat:
    render_chat_workspace(user_id, active_chat_id)

with tab_docs:
    render_document_upload_form(user_id)
    render_document_list(user_id)
import streamlit as st
from rag_chatbot.storage.mongo import get_or_create_user
from rag_chatbot.ui.documents import render_document_upload_form

st.title("Rag Chatbot")
if not st.user.is_logged_in:
    st.button("Sign in with Google", on_click=st.login)
    st.stop()

st.write(f"Welcome, {st.user.name}!")
st.button("Sign-Out from Google", on_click=st.logout)

identity = st.user.to_dict()
issuer = identity.get("iss")
subject = identity.get("sub")

if not issuer or not subject:
    st.error("Google sign-in did not provide the required identity fields.")
    st.stop()
    
user_id = get_or_create_user(issuer, subject)
st.success("Account connected")
render_document_upload_form(user_id)
    
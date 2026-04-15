import os
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

# Euri AI API Key - check Streamlit secrets first, then .env
def get_api_key():
    # Try Streamlit secrets (for deployment)
    try:
        return st.secrets["EURI_API_KEY"]
    except:
        pass
    # Fallback to .env (for local dev)
    return os.getenv("EURI_API_KEY", "your-api-key-here")

EURI_API_KEY = get_api_key()

# Model settings
MODEL_NAME = "gpt-4.1-nano"
TEMPERATURE = 0.7

# Vector store settings
VECTOR_STORE_PATH = "data/vectorstore"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"

# Retrieval settings
TOP_K_RESULTS = 5

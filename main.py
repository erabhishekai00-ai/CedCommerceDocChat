import streamlit as st
from app.rag_pipeline import RAGPipeline
from app.config import EURI_API_KEY

st.set_page_config(
    page_title="CedCommerce BigCommerce Assistant",
    page_icon="🛒",
    layout="wide"
)

st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1E88E5;
        text-align: center;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        font-size: 1.1rem;
        color: #666;
        text-align: center;
        margin-bottom: 2rem;
    }
    .source-card {
        background-color: #f8f9fa;
        padding: 0.5rem 1rem;
        border-radius: 0.5rem;
        margin: 0.25rem 0;
        border-left: 3px solid #1E88E5;
    }
</style>
""", unsafe_allow_html=True)

# Header
st.markdown('<p class="main-header">🛒 CedCommerce BigCommerce Assistant</p>', unsafe_allow_html=True)
st.markdown('<p class="sub-header">Ask questions about BigCommerce marketplace integrations</p>', unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.markdown("### 📚 Available Documentation")
    st.markdown("""
    - Walmart Integration
    - Walmart Canada Integration
    - Wish Integration
    - Newegg Integration
    - Sears Integration
    - Fruugo Integration
    - Bonanza Integration
    - Google Shopping Integration
    """)

    st.markdown("---")
    st.markdown("### 💡 Example Questions")
    st.markdown("""
    - How to install Walmart integration?
    - What are the features of Wish integration?
    - How to sync products with Newegg?
    - How to manage orders from Fruugo?
    """)

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []

if "rag_pipeline" not in st.session_state:
    st.session_state.rag_pipeline = None

# Load RAG pipeline
@st.cache_resource
def load_rag_pipeline():
    pipeline = RAGPipeline(api_key=EURI_API_KEY)
    pipeline.load()
    return pipeline

# Main chat interface
try:
    rag = load_rag_pipeline()
    st.session_state.rag_pipeline = rag
except Exception as e:
    st.error(f"Error loading pipeline: {e}")
    rag = None

# Display chat messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if "sources" in message and message["sources"]:
            with st.expander("📖 Sources"):
                for src in message["sources"]:
                    st.markdown(f"**{src['title']}**")
                    st.markdown(f"[View Documentation]({src['url']})")
                    st.markdown("---")

# Chat input
if prompt := st.chat_input("Ask about BigCommerce integrations..."):
    # Add user message
    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.chat_message("user"):
        st.markdown(prompt)

    # Generate response
    if rag:
        with st.chat_message("assistant"):
            with st.spinner("🔍 Searching documentation..."):
                try:
                    result = rag.query(prompt)
                    response = result["answer"]
                    sources = result["sources"]

                    st.markdown(response)

                    if sources:
                        with st.expander("📖 Sources"):
                            for src in sources[:3]:
                                st.markdown(f"**{src['title']}**")
                                st.markdown(f"[View Documentation]({src['url']})")
                                st.markdown("---")

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": response,
                        "sources": sources[:3]
                    })

                except Exception as e:
                    error_msg = f"Error generating response: {str(e)}"
                    st.error(error_msg)
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": error_msg,
                        "sources": []
                    })
    else:
        with st.chat_message("assistant"):
            st.warning("Please enter your API key in the sidebar first.")

# Footer
st.markdown("---")
st.markdown(
    '<p style="text-align: center; color: #888;">Powered by CedCommerce Documentation | Built with Streamlit & Euri AI</p>',
    unsafe_allow_html=True
)

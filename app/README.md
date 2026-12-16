# Aevum — AI Time Travel Simulator

A Streamlit interface prototype with three destinations and exactly three selectable personas per era. The interface includes character cards, suggested conversation prompts, and a session-based travel journal that adds a short note after each successful reply.

## Run

From the project root:

```powershell
python -m pip install -r app/requirements.txt
streamlit run app/streamlit_app.py
```

Conversation replies are generated through `utils/llm.py` using a Groq-hosted Qwen model. Add `GROQ_TOKEN` or `GROQ_API_KEY` to a `.env` file at the project root; `.env` is ignored by Git. Conversations are stored in Streamlit session state, so they reset on refresh, and switching era or persona starts a new conversation.

For grounded answers, `utils/rag.py` retrieves supporting passages from `sources/passages/` (era-filtered keyword overlap, conservative min-score gate) and passes them as background reference notes. When the model returns validated source IDs for that turn, the UI shows a "Sources" panel; the character never cites sources. See `docs/RAG.md`.

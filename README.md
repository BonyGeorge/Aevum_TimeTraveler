# Aevum: AI Time Travel Simulator

An interactive historical role-play experience for exploring past eras through AI-generated character conversations.

## Project status

A Streamlit interface prototype is available in `app/`. It includes three destinations, exactly three selectable personas per era, multi-turn generated conversations, suggested prompts, and a session-based journal. Character replies are generated through `utils/llm.py` using a Groq-hosted Qwen model. Conversation state is kept in Streamlit session state and resets on refresh; selecting a different era or persona starts a new conversation.

The app also includes a small backend RAG layer (`utils/rag.py`, `sources/passages/`): era-filtered keyword retrieval selects top supporting passages, the model receives them as reference notes (background only), and the UI shows a source citation panel only when the model returns validated source IDs for that turn. The character never cites sources. See `docs/RAG.md` for behavior/config.

## Run

```powershell
python -m pip install -r app/requirements.txt
streamlit run app/streamlit_app.py
```

See [docs/PROJECT_STRUCTURE.md](docs/PROJECT_STRUCTURE.md) for the folder guide.

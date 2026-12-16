# Project Structure

This structure follows the proposal for a Python/Streamlit AI Time Travel Simulator.

- `prompts/` - layered prompt materials loaded by the app.
- `app/` - Streamlit interface, requirements, and run instructions.
- `utils/` - conversation models, Groq-backed LLM client, and RAG retrieval.
- `sources/passages/` - curated Markdown source passages used for RAG grounding/citations.
- `docs/` - project structure and scope notes.

The current interface includes three destinations, character selection, multi-turn generated conversations, suggested prompts, and an in-session journal. The app passes completed conversation history to the model through `utils/llm.py` and stores the active conversation in Streamlit session state. Retrieved source passages can be injected as background reference notes; when the model returns validated source IDs, the UI renders a citation panel from stored metadata (the character never cites). Do not commit credentials or API keys; load them from an ignored `.env` file.

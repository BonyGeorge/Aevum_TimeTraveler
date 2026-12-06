# Project Structure

This structure follows the proposal for a Python/Streamlit AI Time Travel Simulator.

- `prompts/` - layered prompt materials loaded by the app.
- `app/` - Streamlit interface, requirements, and run instructions.
- `utils/` - conversation models and the Groq-backed LLM client.
- `docs/` - project structure and scope notes.

The current interface includes three destinations, character selection, multi-turn generated conversations, suggested prompts, and an in-session journal. The app passes completed conversation history to the model through `utils/llm.py` and stores the active conversation in Streamlit session state. Do not commit credentials or API keys; load them from an ignored `.env` file.

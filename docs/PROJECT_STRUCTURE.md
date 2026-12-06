# Project Structure

This structure follows the proposal for a Python/Streamlit AI Time Travel Simulator.

- `docs/proposal/` - proposal and scope notes.
- `research/historical-periods/` - historically grounded era and character research.
- `research/ai-concepts/` - notes on conversational AI, context, and multi-turn dialogue.
- `prompts/` - draft system instructions and persona prompt materials.
- `assets/` - visual and other interface assets.
- `data/raw/` and `data/processed/` - source material and any prepared datasets, if needed.
- `app/` - Streamlit interface, requirements, and run instructions.
- `tests/` - future checks for app behavior and conversation requirements.
- `outputs/demo-conversations/` - sample conversations or demonstration exports.

The current interface includes three destinations, character selection, multi-turn generated conversations, suggested prompts, and an in-session journal. The app passes completed conversation history to the model through `utils/llm.py` and stores the active conversation in Streamlit session state. Keep research sources and citations with the notes they support. Do not commit credentials or API keys; load them from an ignored `.env` file.

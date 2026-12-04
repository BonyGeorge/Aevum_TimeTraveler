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

The current interface includes three destinations, character selection, a conversation preview, suggested prompts, and an in-session journal. Connect a language model to replace the offline reply preview. Keep research sources and citations with the notes they support. Do not place credentials or API keys in this project; configure those outside tracked files.

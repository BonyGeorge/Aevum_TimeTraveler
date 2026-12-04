# AI Time Travel Simulator

An interactive historical role-play experience for exploring past eras through AI-generated character conversations.

## Project status

A Streamlit interface prototype is available in `app/`. It includes three destinations, exactly three selectable personas per era, a conversation interface, suggested prompts, and a session-based journal. Dialogue is an offline preview; no language model is connected yet.

## Run

```powershell
python -m pip install -r app/requirements.txt
streamlit run app/streamlit_app.py
```

See [docs/PROJECT_STRUCTURE.md](docs/PROJECT_STRUCTURE.md) for the folder guide and [docs/proposal/](docs/proposal/) for proposal materials.

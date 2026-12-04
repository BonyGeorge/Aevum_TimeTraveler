# Aevum � AI Time Travel Simulator

A Streamlit interface prototype with three destinations and exactly three selectable personas per era. The interface includes character cards, suggested conversation prompts, and a session-based travel journal.

## Run

From the project root:

```powershell
python -m pip install -r app/requirements.txt
streamlit run app/streamlit_app.py
```

Conversation replies are currently an offline UI preview. Connect a language model to `demo_reply` to enable generated, historically grounded conversations. Configure API credentials outside the repository.

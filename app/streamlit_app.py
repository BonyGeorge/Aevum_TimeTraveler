"""Aevum: a Streamlit front end for the AI time-travel conversation prototype."""

import html
import re
import sys
import uuid
from datetime import datetime
from pathlib import Path
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from utils.conversation import Citation, Conversation, ConversationExchange
from utils.llm import LLM

st.set_page_config(page_title="Aevum — History, in conversation", page_icon="⌛", layout="wide")

ERAS = {
    "Ancient Egypt": {"date": "3100 BCE — 30 BCE", "place": "THE NILE VALLEY", "icon": "𓂀", "tone": "#e1b66e", "people": {
        "Merit": ("Temple scribe", "Keeps the temple's records and knows how stories survive.", "✧"),
        "Kha": ("Boat builder", "Makes river boats and follows the rhythm of the Nile.", "⌁"),
        "Tia": ("Market baker", "Wakes before dawn to bake bread for the neighborhood.", "☼"),
    }, "suggestions": ["What does a day in your life look like?", "What stories do people tell here?", "What do you love about the Nile?"]},
    "Medieval Europe": {"date": "500 — 1500 CE", "place": "A VILLAGE IN ENGLAND", "icon": "♜", "tone": "#b4a9e3", "people": {
        "Alice": ("Village healer", "Knows the local plants and cares for neighbors.", "✿"),
        "Thomas": ("Apprentice", "Learns a craft in town and is full of questions.", "⚒"),
        "Joan": ("Traveling storyteller", "Carries songs and tales from one village to the next.", "♫"),
    }, "suggestions": ["What are you learning these days?", "What grows around here?", "What makes a good day for you?"]},
    "Victorian London": {"date": "1837 — 1901 CE", "place": "LONDON, ENGLAND", "icon": "✦", "tone": "#8bc2b2", "people": {
        "Ada": ("Telegraph clerk", "Sends messages across the city with the new electric telegraph.", "⌁"),
        "Arthur": ("Museum guide", "Loves helping visitors make sense of the collections.", "◇"),
        "Eleanor": ("Botanical illustrator", "Draws the plants she studies in exquisite detail.", "❀"),
    }, "suggestions": ["How has London changed?", "What can the telegraph do?", "Where do you go to escape the city?"]},
}

ERA_IDS = {
    "Ancient Egypt": "ancient-egypt",
    "Medieval Europe": "medieval-europe",
    "Victorian London": "victorian-london",
}


@st.cache_resource(show_spinner=False)
def get_llm():
    """Return the shared LLM client, created once per server process."""
    return LLM(model_kwargs={"temperature": 0.2, "max_tokens": 360})


def persona_id_for(character):
    """Map a display name such as ``"Merit"`` to its persona id."""
    return character.strip().lower().replace(" ", "-")


def reset_conversation(clear_character=False):
    """Clear the active conversation and destination.

    Args:
        clear_character: Also deselect the current character.
    """
    st.session_state.conversation = None
    st.session_state.active_destination = None
    st.session_state.pop("pending_question", None)
    if clear_character:
        st.session_state.selected_character = None


def start_conversation(era, character):
    """Create a fresh conversation for an era and character."""
    era_id = ERA_IDS[era]
    persona_id = persona_id_for(character)
    llm = get_llm()

    return Conversation(
        conversation_id=f"conv-{uuid.uuid4().hex[:12]}",
        era_id=era_id,
        persona_id=persona_id,
        prompt_version=llm.get_prompt_version(era_id, persona_id),
    )


def ensure_conversation(era, character):
    """Return the current conversation, replacing it if era or character changed."""
    era_id = ERA_IDS[era]
    persona_id = persona_id_for(character)
    conversation = st.session_state.conversation

    if (
        conversation is None
        or conversation.era_id != era_id
        or conversation.persona_id != persona_id
    ):
        conversation = start_conversation(era, character)
        st.session_state.conversation = conversation
    return conversation


def conversation_messages(conversation):
    """Flatten a conversation's exchanges into chat messages for rendering."""
    if conversation is None:
        return []

    messages = []
    for exchange in sorted(conversation.exchanges, key=lambda item: item.turn_number):
        messages.append({"role": "user", "content": exchange.user_prompt})
        if exchange.response:
            messages.append(
                {
                    "role": "assistant",
                    "content": exchange.response,
                    "citations": [citation.model_dump() for citation in exchange.citations],
                }
            )
    return messages


def render_citations(citations):
    """Render source citations in the UI (never in character voice)."""
    if not citations:
        return
    with st.expander("Sources", expanded=False):
        for citation in citations:
            authors = ", ".join(citation.get("source_authors", []))
            meta = citation.get("source_title", "Source")
            if authors:
                meta += f" - {authors}"
            section = citation.get("section", "")
            page = citation.get("page", "")
            if section:
                meta += f" | {section}"
            if page:
                meta += f", p. {page}"
            st.markdown(f"**{meta}**")
            url = citation.get("source_url")
            if url:
                st.caption(url)
            excerpt = citation.get("excerpt", "")
            if excerpt:
                st.caption(f'Excerpt: "{excerpt}"')

            license_name = citation.get("license")
            if license_name:
                st.caption(f"License: {license_name}")


def shorten(text, limit):
    """Collapse whitespace and trim text to ``limit`` characters.

    Whole sentences are kept where possible so the result does not end
    mid-word; otherwise the text is hard-truncated with an ellipsis.
    """
    text = " ".join(text.split())
    if len(text) <= limit:
        return text

    result = ""
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        candidate = f"{result} {sentence}".strip()
        if len(candidate) > limit:
            break
        result = candidate

    return result or f"{text[: limit - 1].rstrip()}…"


def add_journal_note(era, character, prompt, response):
    """Append a short session-journal entry for one successful exchange."""
    st.session_state.journal.append(
        {
            "era": era,
            "character": character,
            "note": (
                f"You asked {character}: “{shorten(prompt, 80)}”\n"
                f"{character} replied: “{shorten(response, 140)}”"
            ),
            "time": datetime.now().strftime("%b %d · %H:%M"),
        }
    )


st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:wght@500;600;700&display=swap');
:root{--bg:#10120f;--line:#292c25;--ink:#f2efe6;--muted:#99998e;--gold:#d8b477}
html,body,[class*="css"]{font-family:'DM Sans',sans-serif}.stApp{background:radial-gradient(ellipse at 84% 0%,#25251d 0,#121410 40%,#10120f 72%);color:var(--ink)}
[data-testid="stHeader"]{background:transparent}[data-testid="stSidebar"]{background:#141611;border-right:1px solid var(--line)}[data-testid="stSidebar"]>div:first-child{padding-top:1.5rem}
.block-container{max-width:1260px;padding-top:1.7rem;padding-bottom:3rem}h1,h2,h3{font-family:'Playfair Display',serif!important;color:var(--ink)!important;letter-spacing:-.035em}
[data-testid="stCaptionContainer"],.stCaption{color:var(--muted)!important}.brand{font-family:'Playfair Display',serif;font-size:1.55rem;color:#f2eee6;letter-spacing:-.05em}.brand span{color:var(--gold)}
.eyebrow,.section-label,.era-meta,.count{font-family:'DM Mono',monospace;text-transform:uppercase;letter-spacing:.14em}.eyebrow{font-size:.65rem;color:var(--gold)}.section-label{font-size:.65rem;color:#9e9d91;margin:.9rem 0 .55rem}.count{font-size:.62rem;color:#89897e}
.hero{position:relative;padding:1.15rem 0 1.45rem;border-bottom:1px solid var(--line);margin-bottom:1.15rem}.hero h1{font-size:clamp(2.55rem,5.1vw,4.45rem);line-height:.99;margin:.6rem 0 .75rem}.hero p{color:#aaa99e;max-width:590px;font-size:.98rem;line-height:1.7;margin:0}.hero-mark{position:absolute;right:5%;top:10%;font-size:clamp(5rem,12vw,9rem);color:#d8b477;opacity:.13;font-family:'Playfair Display',serif;line-height:1}
.destination{border:1px solid #37372e;border-radius:15px;padding:1.05rem 1.25rem;background:linear-gradient(115deg,rgba(211,174,111,.10),rgba(27,29,24,.93) 52%);margin:.25rem 0 .9rem}.destination-head{display:flex;align-items:center;gap:.8rem}.destination-icon{font-size:1.7rem;color:var(--gold)}.destination-title{font-family:'Playfair Display',serif;font-size:1.5rem;letter-spacing:-.025em;color:#f0ede3}.era-meta{font-size:.62rem;color:#a5a294;margin-top:.35rem}.dest-line{width:36px;height:1px;background:#8d7851;margin:.7rem 0}
.persona-card{min-height:125px;padding:.75rem .8rem .35rem;border:1px solid #30322b;border-radius:12px;background:linear-gradient(150deg,#1c1e19,#171915);margin-bottom:.5rem}.persona-card.selected{border-color:#a88d5d;background:linear-gradient(150deg,#29251c,#191a16)}.persona-icon{font-size:1.25rem;color:var(--gold)}.persona-name{font-family:'Playfair Display',serif;font-size:1.05rem;color:#f0ede4;margin:.27rem 0 .08rem}.persona-role{font-family:'DM Mono',monospace;text-transform:uppercase;font-size:.57rem;letter-spacing:.12em;color:#b7a47f}.persona-desc{font-size:.73rem;line-height:1.43;color:#a8a79b;margin-top:.45rem}
.stButton>button{border:1px solid #34362f;background:#1a1c18;color:#dedbd1;border-radius:9px;min-height:2.35rem;transition:all .16s ease;font-size:.8rem}.stButton>button:hover{border-color:#bea16e;color:#f3e4c9;background:#23231d}.stButton>button[kind="primary"]{background:#d2ad70;border-color:#d2ad70;color:#181810;font-weight:700}.stButton>button[kind="primary"]:hover{background:#e3c184;border-color:#e3c184;color:#181810}
.chat-shell{border:1px solid #2e302a;border-radius:15px;background:linear-gradient(155deg,rgba(28,30,25,.86),rgba(20,22,18,.9));padding:1rem 1.1rem .35rem;min-height:255px}.chat-head{display:flex;justify-content:space-between;align-items:center;padding-bottom:.7rem;border-bottom:1px solid #2d2f29}.chat-title{font-family:'Playfair Display',serif;font-size:1.15rem;color:#eeece3}.chat-status{font-family:'DM Mono',monospace;font-size:.6rem;letter-spacing:.08em;color:#91b59a}.empty-state{text-align:center;padding:2.1rem .6rem}.empty-icon{font-family:'Playfair Display',serif;font-size:2.2rem;color:var(--gold)}.empty-title{font-family:'Playfair Display',serif;font-size:1.25rem;margin:.45rem 0 .25rem;color:#eeeade}.empty-copy{color:#99998e;font-size:.82rem}
[data-testid="stChatMessage"]{background:#1c1e19;border:1px solid #2d3029;border-radius:12px;padding:.35rem .65rem}[data-testid="stChatInput"] textarea{background:#1b1d18!important;border:1px solid #383a32!important;color:#eeeae1!important}[data-testid="stChatInput"] textarea:focus{border-color:#b99356!important;box-shadow:0 0 0 1px #b99356!important}
[data-testid="stSelectbox"]>div>div{background:#1b1d19;border-color:#36382f}.journal-card{background:#191b17;border:1px solid #30312b;border-radius:11px;padding:.8rem .9rem;color:#d4d0c5;font-size:.82rem;line-height:1.55;margin:.55rem 0}.journal-time{font-family:'DM Mono',monospace;color:#b59a69;text-transform:uppercase;font-size:.58rem;letter-spacing:.1em}.stDivider{border-color:var(--line)!important}footer{visibility:hidden}
@media(max-width:750px){.hero-mark{right:1%;top:8%;font-size:5rem;opacity:.09}.block-container{padding-top:1rem}.persona-card{min-height:148px}}
</style>""", unsafe_allow_html=True)

if "conversation" not in st.session_state: st.session_state.conversation = None
if "journal" not in st.session_state: st.session_state.journal = []
if "active_destination" not in st.session_state: st.session_state.active_destination = None
if "selected_character" not in st.session_state: st.session_state.selected_character = None
if "last_era" not in st.session_state: st.session_state.last_era = None

with st.sidebar:
    st.markdown('<div class="brand">aevum<span>.</span></div><div class="eyebrow">A small window through time</div>', unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<div class="section-label">YOUR DESTINATION</div>', unsafe_allow_html=True)
    era = st.selectbox("Time period", list(ERAS), label_visibility="collapsed")
    data = ERAS[era]

    if st.session_state.last_era is None:
        st.session_state.last_era = era
    elif st.session_state.last_era != era:
        st.session_state.last_era = era
        reset_conversation(clear_character=True)

    st.markdown('<div class="journal-card"><span class="journal-time">A note from the archive</span><br><br>Each persona is an imagined character. It\'s voice opens a door to the past; it is not a substitute for historical sources.</div>', unsafe_allow_html=True)
    if st.button("↺  Start a new journey", use_container_width=True):
        reset_conversation(clear_character=True)
        st.rerun()
    st.markdown('<div class="section-label">TRAVEL JOURNAL</div>', unsafe_allow_html=True)
    if st.session_state.journal:
        for item in reversed(st.session_state.journal[-3:]):
            meta = html.escape(f'{item["time"]} · {item["era"]}')
            note = html.escape(item["note"]).replace("\n", "<br>")
            st.markdown(f'<div class="journal-card"><span class="journal-time">{meta}</span><br>{note}</div>', unsafe_allow_html=True)
    else:
        st.caption("A short note will appear after each reply.")

st.markdown('<div class="hero"><div class="eyebrow">A living history experience &nbsp; / &nbsp; 03 destinations</div><h1>Breathing Life into the Past</h1><p>Step into another time. Meet someone who lives there. Start with the question you have always wanted to ask.</p><div class="hero-mark">⌁</div></div>', unsafe_allow_html=True)
st.markdown(f'<div class="destination"><div class="destination-head"><span class="destination-icon">{data["icon"]}</span><div><div class="destination-title">{era}</div><div class="era-meta">{data["place"]} &nbsp; · &nbsp; {data["date"]}</div></div></div><div class="dest-line"></div><span class="count">CHOOSE A VOICE &nbsp; / &nbsp; THREE PEOPLE, THREE PERSPECTIVES</span></div>', unsafe_allow_html=True)

persona_cols = st.columns(3, gap="medium")
for index, (person, details) in enumerate(data["people"].items()):
    role, description, icon = details
    selected = st.session_state.selected_character == person
    with persona_cols[index]:
        st.markdown(f'<div class="persona-card {"selected" if selected else ""}"><div class="persona-icon">{icon}</div><div class="persona-name">{person}</div><div class="persona-role">{role}</div><div class="persona-desc">{description}</div></div>', unsafe_allow_html=True)
        if st.button("In conversation ✓" if selected else f"Meet {person}", key=f"persona_{era}_{person}", type="primary" if selected else "secondary", use_container_width=True):
            if st.session_state.selected_character != person:
                st.session_state.selected_character = person
                reset_conversation()
            st.rerun()

character = st.session_state.selected_character
if character not in data["people"]:
    character = None
    st.markdown('<div class="chat-shell"><div class="chat-head"><div class="chat-title">Your conversation</div><div class="chat-status">● READY WHEN YOU ARE</div></div><div class="empty-state"><div class="empty-icon">⌁</div><div class="empty-title">Choose a voice to begin.</div><div class="empty-copy">Choose one of the personas above and start your journey.</div></div></div>', unsafe_allow_html=True)
else:
    destination = (era, character)
    if st.session_state.active_destination != destination:
        st.session_state.conversation = None
        st.session_state.active_destination = destination

    conversation = st.session_state.conversation
    messages = conversation_messages(conversation)
    role = data["people"][character][0]
    assistant_avatar = {
        "Ancient Egypt": "🏺",
        "Medieval Europe": "📜",
        "Victorian London": "🎩",
    }[era]
    turn_count = len(conversation.exchanges) if conversation else 0
    if turn_count:
        status = f"● {turn_count} TURN{'S' if turn_count != 1 else ''}"
    else:
        status = f"● {role.upper()}"

    st.markdown(f'<div class="chat-shell"><div class="chat-head"><div class="chat-title">In conversation with {character}</div><div class="chat-status">{status}</div></div>', unsafe_allow_html=True)
    if not messages:
        st.markdown(f'<div class="empty-state"><div class="empty-icon">{data["people"][character][2]}</div><div class="empty-title">{character} is here.</div><div class="empty-copy">Try one of these, or ask anything you like.</div></div>', unsafe_allow_html=True)
    for message in messages:
        with st.chat_message(
            message["role"],
            avatar=assistant_avatar if message["role"] == "assistant" else "🧑",
        ):
            st.markdown(message["content"])
            if message["role"] == "assistant":
                render_citations(message.get("citations", []))
    st.markdown('</div>', unsafe_allow_html=True)
    prompt_cols = st.columns(3, gap="small")
    for index, suggestion in enumerate(data["suggestions"]):
        with prompt_cols[index]:
            if st.button(suggestion, key=f"prompt_{era}_{index}", use_container_width=True):
                st.session_state.pending_question = suggestion
                st.rerun()
    typed = st.chat_input(f"Ask {character} about life in {era}…")
    prompt = typed or st.session_state.pop("pending_question", None)
    if prompt:
        prompt = prompt.strip()
        if prompt:
            try:
                with st.spinner(f"{character} is considering your question..."):
                    conversation = ensure_conversation(era, character)
                    result = get_llm().generate_response(
                        user_prompt=prompt,
                        era_id=conversation.era_id,
                        persona_id=conversation.persona_id,
                        history=conversation.exchanges,
                    )
            except Exception:
                st.error(
                    "The archive could not be reached. Check the model configuration and try again."
                )
            else:
                reply = result["reply"]
                citations = [Citation(**item) for item in result.get("citations", [])]
                exchange = ConversationExchange(
                    conversation_id=conversation.conversation_id,
                    turn_number=len(conversation.exchanges) + 1,
                    era_id=conversation.era_id,
                    persona_id=conversation.persona_id,
                    prompt_version=conversation.prompt_version,
                    user_prompt=prompt,
                    response=reply,
                    source_ids=result.get("source_ids", []),
                    citations=citations,
                )
                conversation.exchanges = [*conversation.exchanges, exchange]
                st.session_state.conversation = conversation
                add_journal_note(era, character, prompt, reply)
                st.rerun()

st.caption("A short note from each exchange is added to your session journal automatically.")

st.markdown("<br><hr>", unsafe_allow_html=True)
st.caption("AEVUM  ·  AN INTERACTIVE HISTORY PROTOTYPE  ·  CHARACTER DIALOGUE IS AI-GENERATED · HISTORICAL FIGURES ARE IMAGINED")
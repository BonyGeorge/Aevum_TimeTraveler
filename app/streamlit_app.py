import random
from datetime import datetime

import streamlit as st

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

if "messages" not in st.session_state: st.session_state.messages = []
if "journal" not in st.session_state: st.session_state.journal = []
if "active_destination" not in st.session_state: st.session_state.active_destination = None
if "selected_character" not in st.session_state: st.session_state.selected_character = None


def demo_reply(era, character, question):
    """Offline UI preview until an AI model is configured."""
    name = character
    place = ERAS[era]["place"].lower()
    return random.choice([
        f"That is a thoughtful question. Here in {place}, the answer depends a little on who you ask. From where I stand, it is woven into the ordinary parts of the day. What part would you like to know more about?",
        f"Let me think about that. People around me have their own stories, and mine is only one of them. I can tell you what I have seen here in {place}, but I would not claim to speak for everyone.",
        f"I am glad you asked. The small details of a place often say as much as its grand events. From my life in {place}, I would start with the people and the routines we share. What else are you curious about?",
    ])

with st.sidebar:
    st.markdown('<div class="brand">aevum<span>.</span></div><div class="eyebrow">A small window through time</div>', unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<div class="section-label">YOUR DESTINATION</div>', unsafe_allow_html=True)
    era = st.selectbox("Time period", list(ERAS), label_visibility="collapsed")
    data = ERAS[era]
    st.markdown('<div class="section-label">CONVERSATION MOOD</div>', unsafe_allow_html=True)
    scene = st.selectbox("Conversation style", ["Just passing through", "Ask about daily life", "A curious what-if"], label_visibility="collapsed")
    st.markdown('<div class="journal-card"><span class="journal-time">A note from the archive</span><br><br>Each person is an imagined character. Their voice opens a door to the past; it is not a substitute for historical sources.</div>', unsafe_allow_html=True)
    if st.button("↺  Start a new journey", use_container_width=True):
        st.session_state.messages = []
        st.session_state.selected_character = None
        st.rerun()
    st.markdown('<div class="section-label">TRAVEL JOURNAL</div>', unsafe_allow_html=True)
    if st.session_state.journal:
        for item in reversed(st.session_state.journal[-3:]):
            st.markdown(f'<div class="journal-card"><span class="journal-time">{item["time"]} · {item["era"]}</span><br>{item["note"]}</div>', unsafe_allow_html=True)
    else:
        st.caption("Moments you save will appear here.")

st.markdown('<div class="hero"><div class="eyebrow">A living history experience &nbsp; / &nbsp; 03 destinations</div><h1>History has a<br>human side.</h1><p>Step into another time. Meet someone who lives there. Start with the question you have always wanted to ask.</p><div class="hero-mark">⌁</div></div>', unsafe_allow_html=True)
st.markdown(f'<div class="destination"><div class="destination-head"><span class="destination-icon">{data["icon"]}</span><div><div class="destination-title">{era}</div><div class="era-meta">{data["place"]} &nbsp; · &nbsp; {data["date"]}</div></div></div><div class="dest-line"></div><span class="count">CHOOSE A VOICE &nbsp; / &nbsp; THREE PEOPLE, THREE PERSPECTIVES</span></div>', unsafe_allow_html=True)

persona_cols = st.columns(3, gap="medium")
for index, (person, details) in enumerate(data["people"].items()):
    role, description, icon = details
    selected = st.session_state.selected_character == person
    with persona_cols[index]:
        st.markdown(f'<div class="persona-card {"selected" if selected else ""}"><div class="persona-icon">{icon}</div><div class="persona-name">{person}</div><div class="persona-role">{role}</div><div class="persona-desc">{description}</div></div>', unsafe_allow_html=True)
        if st.button("In conversation ✓" if selected else f"Meet {person}", key=f"persona_{era}_{person}", type="primary" if selected else "secondary", use_container_width=True):
            st.session_state.selected_character = person
            st.rerun()

character = st.session_state.selected_character
if character not in data["people"]:
    character = None
    st.markdown('<div class="chat-shell"><div class="chat-head"><div class="chat-title">Your conversation</div><div class="chat-status">● READY WHEN YOU ARE</div></div><div class="empty-state"><div class="empty-icon">⌁</div><div class="empty-title">Choose a voice to begin.</div><div class="empty-copy">Meet one of the people above and start your journey.</div></div></div>', unsafe_allow_html=True)
else:
    destination = (era, character)
    if st.session_state.active_destination != destination:
        st.session_state.messages = []
        st.session_state.active_destination = destination
    role = data["people"][character][0]
    st.markdown(f'<div class="chat-shell"><div class="chat-head"><div class="chat-title">In conversation with {character}</div><div class="chat-status">● {role.upper()}</div></div>', unsafe_allow_html=True)
    if not st.session_state.messages:
        st.markdown(f'<div class="empty-state"><div class="empty-icon">{data["people"][character][2]}</div><div class="empty-title">{character} is here.</div><div class="empty-copy">Try one of these, or ask anything you like.</div></div>', unsafe_allow_html=True)
    for message in st.session_state.messages:
        with st.chat_message(message["role"], avatar="◉" if message["role"] == "assistant" else "✦"):
            st.markdown(message["content"])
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
        st.session_state.messages.extend([
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": demo_reply(era, character, prompt)},
        ])
        st.rerun()

st.markdown('<div class="section-label">PIN A MOMENT TO YOUR TRAVEL JOURNAL</div>', unsafe_allow_html=True)
note_col, button_col = st.columns([4, 1])
with note_col:
    note = st.text_input("Journal note", placeholder="A detail from this journey you want to remember…", label_visibility="collapsed")
with button_col:
    save_disabled = not bool(character)
    if st.button("✦  Save moment", use_container_width=True, type="primary", disabled=save_disabled):
        if note.strip():
            st.session_state.journal.append({"era": era, "character": character, "note": note.strip(), "time": datetime.now().strftime("%b %d · %H:%M")})
            st.success("Saved to your travel journal.")
        else:
            st.warning("Write a short note first.")

st.markdown("<br><hr>", unsafe_allow_html=True)
st.caption("AEVUM  ·  AN INTERACTIVE HISTORY PROTOTYPE  ·  CHARACTER DIALOGUE IS AN OFFLINE UI PREVIEW")
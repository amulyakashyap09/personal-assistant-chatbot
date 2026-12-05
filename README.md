# Executive Assistant Bot

An AI executive assistant agent for Google Calendar and Gmail: chat UI, CRUD on both services with
optional human approval for risky actions, long-term memory, and a 9 AM morning brief.

## Architecture

```
[ Streamlit UI (app.py) ] <--> [ Agent Core: LangGraph (agent.py) ]
                                          |
      +-----------------------------------+------------------------------------+
      |                                   |                                    |
[ Tool layer (tools/) ]        [ Memory layer ]                      [ Scheduler (scheduler.py) ]
 Gmail: search/read/send/       Short-term: LangGraph SQLite           APScheduler background thread
  draft/mark/archive/trash       checkpointer (checkpoints.db)          - sync every 15 min
 Calendar: list/get/busy/       Long-term: ChromaDB vector store       - 09:00 brief -> UI + email
  create/update/delete           (chroma/) + SQLite facts/cache
 search_memory (semantic)        (assistant.db)
```

**Graph:** `START -> recall -> agent <-> tools -> memorize -> END`
- `recall` - semantic search in ChromaDB for past emails/events related to the message.
- `agent` - Claude (via `langchain-anthropic`) with 15 tools; prompt = rules + time + facts + cache + recall.
- `tools` - runs tool calls. With `AUTO_APPROVE=true` (default) every action runs immediately. With
  `AUTO_APPROVE=false`, sending email, creating/updating/deleting events and trashing email first pause the graph
  with `interrupt()`; the UI shows Approve/Decline and resumes it. Nothing runs before approval.
- `memorize` - extracts durable facts (people, preferences, projects, follow-ups) from the turn.

**Memory updates:** after every chat turn, and on every sync (new emails/events are embedded into
ChromaDB and mined for facts). Sync runs at startup, every 15 minutes, and before each brief.

**Brief:** at `BRIEF_HOUR:BRIEF_MINUTE` the day's meetings and important emails are ranked by Claude, pushed to
the UI (toast + sidebar), emailed to you (`BRIEF_EMAIL_TO`), and saved to `briefs/`.

## Run it locally

### Prerequisites
- Python **3.10+** (tested on 3.14)
- A Google account whose Gmail and Calendar the assistant will use
- An Anthropic API key from [console.anthropic.com](https://console.anthropic.com/settings/keys)

### 1. Clone and install
```bash
git clone git@github.com:amulyakashyap09/personal-assistant-chatbot.git
cd personal-assistant-chatbot
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Create Google OAuth credentials (one time, ~5 minutes)
1. Open [Google Cloud Console](https://console.cloud.google.com/) and create a project (or pick one).
2. **APIs & Services -> Library**: enable **Gmail API** and **Google Calendar API**.
3. **Google Auth Platform -> Branding** (older UI: *OAuth consent screen*): fill in an app name and
   your email. For **Audience**, choose **External**.
4. **Audience -> Test users -> Add users**: add the Gmail address you'll sign in with.
   *Skipping this gives `Error 403: access_denied` at sign-in.*
5. **Clients -> Create client -> Desktop app**. Download the JSON and save it in the project folder
   as **`credentials.json`**.

### 3. Configure
```bash
cp .env.example .env
```
Edit `.env`:

| Variable | Required | Meaning |
|---|---|---|
| `ANTHROPIC_API_KEY` | yes | Your Anthropic API key |
| `ANTHROPIC_WORKSPACE_ID` | only for `sk-ant-usr-` keys | Workspace ID (`wrkspc_...`) from the Console |
| `MODEL` | no | Claude model, default `claude-sonnet-5-5` |
| `TIMEZONE` | no | IANA name, e.g. `Asia/Kolkata`, `Europe/Dublin` |
| `AUTO_APPROVE` | no | `true`: send email / change events without asking. **`false` recommended when trying it out**: shows Approve/Decline first |
| `BRIEF_HOUR`, `BRIEF_MINUTE` | no | Time of the daily brief (default 09:00) |
| `BRIEF_EMAIL_TO` | no | `me` = email the brief to yourself; empty = don't email |

### 4. Run
```bash
streamlit run app.py
```
Open http://localhost:8501. On first run:
- a browser tab asks you to sign in to Google. You'll see "Google hasn't verified this app";
  click **Continue**, then allow Gmail and Calendar access. `token.json` is saved, so this happens once;
- the local embedding model (~80 MB) downloads once to `~/.cache/chroma`;
- the first Gmail/Calendar sync runs in the background (about 15 seconds).

Keep the terminal open: the 15-minute sync and the daily brief run inside this process. Stop with **Ctrl+C**.

### Troubleshooting
| Problem | Fix |
|---|---|
| `Error 403: access_denied` at Google sign-in | Add your account under **Audience -> Test users** (step 2.4) |
| `401 invalid x-api-key` | Check `ANTHROPIC_API_KEY` in `.env` |
| `400 ... anthropic-workspace-id header` | You have an `sk-ant-usr-` key: set `ANTHROPIC_WORKSPACE_ID` |
| Google errors after a while, or wrong account | Delete `token.json` and restart to sign in again (test-mode tokens expire after ~7 days) |
| `streamlit: command not found` | Activate the venv: `source .venv/bin/activate` |

### Reset chat history and memory
Stop the app, then:
```bash
rm -f checkpoints.db* assistant.db && rm -rf chroma briefs
```

### Privacy
Everything runs on your machine. Secrets (`.env`, `credentials.json`, `token.json`) and personal data
(`assistant.db`, `checkpoints.db*`, `chroma/`, `briefs/`) are git-ignored and never leave your computer,
except that Claude receives the email/event content needed to answer each request.

## Try it
- "What's on my calendar tomorrow?"
- "Any unread emails from Rahul?"
- "Schedule a 30 min sync with a@b.com Friday at 3pm"  (Approve/Decline if `AUTO_APPROVE=false`)
- "What did the recruiter say about the interview format?"  (semantic recall)
- "I prefer no meetings before 10am", then open the memory panel in the sidebar
- Sidebar **Brief now** runs the morning brief immediately.

## Files
| File | Role |
|---|---|
| `app.py` | Streamlit UI: chat, approvals, brief notifications |
| `agent.py` | LangGraph graph, checkpointer, approval interrupt |
| `tools/` | Google Calendar + Gmail CRUD, tool schemas, approval list |
| `memory.py` | SQLite facts, cache, notifications, fact extractor |
| `vector_store.py` | ChromaDB semantic memory (local embeddings) |
| `sync.py` / `scheduler.py` / `briefing.py` | Sync, background jobs, morning brief |
| `config.py` | Settings from `.env`, Claude client |

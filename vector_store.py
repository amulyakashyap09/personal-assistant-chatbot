"""Long-term semantic memory: every synced email/event is embedded into ChromaDB.

Embeddings are computed locally (Chroma's default all-MiniLM-L6-v2 ONNX model; downloaded once to
~/.cache/chroma), so nothing extra is sent to an API. Lets the agent recall things that have
already dropped out of the live cache ("what did the vendor say about pricing last week?").
"""
import json
import threading

from config import CHROMA_PATH

_lock = threading.Lock()
_collection = None


def _col():
    global _collection
    if _collection is None:
        import chromadb
        _collection = chromadb.PersistentClient(path=CHROMA_PATH).get_or_create_collection(
            "gmail_calendar", metadata={"hnsw:space": "cosine"})
    return _collection


def _email_doc(m: dict) -> str:
    return f"Email from {m['from']} to {m['to']} on {m['date']}\nSubject: {m['subject']}\n{m['snippet']}"


def _event_doc(e: dict) -> str:
    who = ", ".join(e["attendees"]) or "no attendees"
    return (f"Calendar event: {e['summary']} from {e['start']} to {e['end']} with {who}"
            f"{' at ' + e['location'] if e.get('location') else ''}\n{e.get('description') or ''}")


def index(events: list[dict], emails: list[dict]) -> int:
    """Embed items not yet stored. Returns how many were added."""
    items = {f"event:{e['id']}": (_event_doc(e), {"kind": "event", "when": str(e["start"]), "title": e["summary"]})
             for e in events}
    items |= {f"email:{m['id']}": (_email_doc(m), {"kind": "email", "when": m["date"], "title": m["subject"]})
              for m in emails}
    if not items:
        return 0
    with _lock:
        col = _col()
        existing = set(col.get(ids=list(items))["ids"])
        new = {k: v for k, v in items.items() if k not in existing}
        if new:
            col.add(ids=list(new), documents=[d for d, _ in new.values()], metadatas=[m for _, m in new.values()])
    return len(new)


def search(query: str, k: int = 5, kind: str | None = None) -> list[dict]:
    """Semantic search over past emails/events. kind: 'email' | 'event' | None (both)."""
    with _lock:
        col = _col()
        if col.count() == 0:
            return []
        r = col.query(query_texts=[query], n_results=min(k, col.count()),
                      where={"kind": kind} if kind else None)
    return [{"id": i, "relevance": round(1 - d, 2), "text": doc}
            for i, doc, d in zip(r["ids"][0], r["documents"][0], r["distances"][0])]


def recall_text(query: str, k: int = 5) -> str:
    hits = search(query, k)
    return "\n".join(f"- {json.dumps(h['text'])[1:-1][:400]}" for h in hits) or "(no related items)"

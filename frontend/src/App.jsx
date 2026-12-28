import { useEffect, useRef, useState } from "react";
import "./App.css";

const API = (import.meta.env.VITE_API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
const paths = {
  book: "M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14",
  add: "M12 5v14M5 12h14",
  upload: "M12 16V3m-5 5 5-5 5 5M4 15v5h16v-5",
  send: "M12 20V4m-7 7 7-7 7 7",
  file: "M5 2h9l5 5v15H5zM14 2v6h5M9 12h6m-6 4h6",
  arrow: "M6 18 18 6M6 6h12v12",
  menu: "M3 6h18M3 12h18M3 18h18",
  close: "M6 6l12 12M6 18 18 6",
  sun: "M7 12a5 5 0 1 0 10 0 5 5 0 1 0-10 0M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1 1m12 12 1 1M5 19l1-1M18 6l1-1",
  clock: "M3 12a9 9 0 1 0 18 0 9 9 0 1 0-18 0M12 7v5l3 2",
  bag: "M3 7h18v13H3zM8 7V4h8v3M3 12q9 4 18 0M12 12v4",
};
function Icon({ name }) {
  return <svg aria-hidden="true" width="19" height="19" viewBox="0 0 24 24" fill="none"
    stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">
    <path d={paths[name]} />
  </svg>;
}

function Books() {
  return <svg className="art" viewBox="0 0 220 132" aria-hidden="true">
    <ellipse cx="112" cy="115" rx="88" ry="8" fill="#eae7de"/>
    <circle cx="129" cy="60" r="50" fill="#fae9c7"/>
    <g stroke="#193f37" strokeWidth="2.4" strokeLinejoin="round">
      {["#235b51","#eda478","#9dc8b4"].map((fill,i) =>
        <g key={fill} transform={["translate(46 91)","translate(58 67)","translate(40 46) rotate(-7)"][i]}>
          <path fill={fill} d="M10 0h105v24H10Q-4 12 10 0Z"/>
          <path fill="#fffaf0" d="M23 4h90v16H23Q13 12 23 4Z"/>
          <path strokeWidth="1" opacity=".5" d="M27 10h80m-53 5h51"/>
          {i===1 && <path fill="#df6736" d="M80 12h12v22l-6-5-6 5z"/>}
        </g>)}
    </g>
    <path fill="#d56636" d="M174 13q1 15 14 16-13 2-14 16-2-14-15-16 13-1 15-16M30 59q1 9 9 10-8 1-9 10-1-9-9-10 8-1 9-10"/>
    <path stroke="#255b4e" strokeWidth="2" d="M49 31l-6-10m15 7 1-11M41 38l-10-4m154 26h12m-6-6v12"/>
  </svg>;
}

const examples = [
  ["sun", "How many days of annual leave do employees get?"],
  ["clock", "What are the office timings?"],
  ["bag", "Who approves business travel?"],
];

async function request(path, options) {
  const response = await fetch(API + path, options);
  const data = await response.json();
  if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Check the request and try again.");
  return data;
}

function Answer({ result }) {
  return <section className="answer">
    <b><Icon name="book"/> Folio</b>
    <p>{result.answer}</p>
    {result.sources.map(source => <details key={source.source_id}>
      <summary>{source.source_id} · {source.filename} {source.page_number ? " · p. " + source.page_number : ""}</summary>
      {source.section && <strong>{source.section}</strong>}
      <p>{source.text}</p>
    </details>)}
    <div className="metrics">
      {result.context_topic && <span>Topic · {result.context_topic}</span>}
      <span>Score {result.score?.toFixed(3) ?? "—"}</span>
      {result.sources.length > 0 && <span>Document excerpt</span>}
      <span>{Math.round(result.latency_ms)} ms</span>
    </div>
    <details><summary>Answer details</summary>
      <small>{result.reason?.replaceAll("_", " ")} | Search {result.retrieval_ms} ms | Excerpt selection {result.extraction_ms ?? 0} ms</small>
    </details>
  </section>;
}

export default function App() {
  const [documents, setDocuments] = useState([]);
  const [connected, setConnected] = useState(null);
  const [turns, setTurns] = useState([]);
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const [open, setOpen] = useState(false);
  const picker = useRef(null);
  const replace = useRef(null);
  const input = useRef(null);
  const feed = useRef(null);

  async function refresh(signal) {
    try {
      const timeout = AbortSignal.timeout(8000);
      const librarySignal = signal ? AbortSignal.any([signal, timeout]) : timeout;
      const data = await request("/documents/", {signal: librarySignal});
      if (!Array.isArray(data.documents)) throw new Error("Invalid document library response.");
      setDocuments(data.documents);
      setConnected(true);
    } catch {
      if (!signal?.aborted) setConnected(false);
    }
  }
  useEffect(() => {
    const controller = new AbortController();
    const timer = setTimeout(() => refresh(controller.signal), 0);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, []);
  useEffect(() => { feed.current.scrollTop = feed.current.scrollHeight; }, [turns, busy]);

  function pick(id = null) {
    replace.current = id;
    picker.current.multiple = !id;
    picker.current.click();
  }

  async function changeLibrary(files, id) {
    setBusy("library");
    setError("");
    const failures = [];
    if (files) {
      for (const file of files) {
        const body = new FormData();
        body.append("file", file);
        try {
          await request(id ? "/documents/" + id : "/upload", {method: id ? "PUT" : "POST", body});
        } catch (err) { failures.push(file.name + " · " + err.message); }
      }
    } else {
      try { await request("/documents/" + id, {method: "DELETE"}); }
      catch (err) { failures.push(err.message); }
    }
    await refresh();
    setError(failures.join(" "));
    setBusy("");
    if (!failures.length) setOpen(false);
  }

  async function ask(value) {
    const query = value.trim();
    if (!query || busy || !connected || !documents.length) return;
    const history = turns.slice(-8).map(turn => turn.question);
    setQuestion("");
    setBusy("chat");
    setError("");
    setTurns([...turns, {question: query}]);
    try {
      const result = await request("/chat/", {
        method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify({question: query, history}),
      });
      setTurns([...turns, {question: query, result}]);
    } catch (err) {
      setTurns(turns);
      setQuestion(query);
      setError(err.message);
    } finally { setBusy(""); }
  }

  return <main>
    {open && <button aria-label="Close library" className="shade" onClick={() => setOpen(false)}/>}
    <aside className={open ? "open" : ""}>
      <div className="brand"><Icon name="book"/>Folio
        <button className="mobile" aria-label="Hide library" onClick={() => setOpen(false)}><Icon name="close"/></button>
      </div>
      <button className="new" disabled={!!busy} onClick={() => {
        setTurns([]); setQuestion(""); setError(""); setOpen(false); input.current.focus();
      }}><Icon name="add"/>New chat</button>
      <div className="label">Document library <span>{documents.length}</span></div>
      <div className="library">
        {connected && !documents.length && <p>Upload your first document to start asking questions.</p>}
        {documents.map(doc => <details key={doc.document_id}>
          <summary><Icon name="file"/><span>{doc.filename}
            <small>{doc.effective ? "Effective " + doc.effective : doc.chunks + " chunks"} {doc.version} {doc.status}</small>
          </span></summary>
          <div className="actions">
            <button disabled={!!busy} onClick={() => pick(doc.document_id)}>Replace</button>
            <button disabled={!!busy} onClick={() => {
              if (window.confirm("Delete " + doc.filename + " and its index?")) changeLibrary(null, doc.document_id);
            }}>Delete</button>
          </div>
        </details>)}
      </div>
      <input hidden type="file" ref={picker} accept=".pdf,.docx,.txt" onChange={e => {
        const files = Array.from(e.target.files);
        if (files.length) changeLibrary(files, replace.current);
        e.target.value = "";
      }}/>
      <button className="upload" disabled={!!busy} onClick={() => pick()}><Icon name="upload"/>
        {busy === "library" ? "Updating library…" : "Add documents"}</button>
      <small>PDF, DOCX or TXT · 10 MB each</small>
      <button className="status" onClick={() => refresh()} title="Refresh library"><i className={connected ? "online" : ""}/>
        {connected === null ? "Connecting…" : connected ? "Library connected" : "Offline · Retry connection"}</button>
    </aside>
    <section className="workspace">
      <header><button className="mobile" aria-label="Show library" onClick={() => setOpen(true)}><Icon name="menu"/></button>
        <strong>Knowledge assistant</strong><span>Context · {Math.min(turns.filter(t => t.result).length,8)} / 8 questions</span>
      </header>
      {error && <div role="alert">{error}<button onClick={() => setError("")} aria-label="Dismiss"><Icon name="close"/></button></div>}
      <div className="feed" ref={feed} aria-live="polite">
        {!turns.length ? <div className="welcome">
          <Books/>
          <h1>Ask your <em>library.</em></h1>
          <p>Find answers in your documents and check the source.</p>
          {documents.length ? <div className="examples">{examples.map(([icon,text]) =>
            <button key={icon} disabled={!!busy || !connected} onClick={() => ask(text)}>
              <Icon name={icon}/>{text}<Icon name="arrow"/>
            </button>)}</div> : <button className="start" disabled={!!busy} onClick={() => connected ? pick() : refresh()}>
              <Icon name={connected ? "upload" : "book"}/>{connected ? "Upload documents" : "Connect to library"}</button>}
        </div> : <div className="thread">{turns.map((turn,i) => <article key={i}>
          <p className="user">{turn.question}</p>
          {turn.result ? <Answer result={turn.result}/> : <p className="loading">Searching your library…</p>}
        </article>)}</div>}
      </div>
      <footer>
        <form onSubmit={e => { e.preventDefault(); ask(question); }}>
          <textarea ref={input} aria-label="Question" rows="2" maxLength="2000" value={question}
            placeholder="Ask a question about your documents…" onChange={e => setQuestion(e.target.value)}
            onKeyDown={e => {
              if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
                e.preventDefault(); e.currentTarget.form.requestSubmit();
              }
            }}/>
          <div><button type="button" disabled={!!busy} onClick={() => pick()}><Icon name="add"/>Add files</button>
            <button className="send" aria-label="Send question" disabled={!!busy || !question.trim() || !connected || !documents.length}>
              <Icon name="send"/></button></div>
        </form>
        <small>Check cited passages before relying on an answer.</small>
      </footer>
    </section>
  </main>;
}

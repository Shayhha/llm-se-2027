"""A small local web app for Part 1 of the W7 lab: label the 24 items.

    uv run python label_app.py                # opens http://127.0.0.1:8765
    uv run python label_app.py --labeller dana --port 9000 --no-browser

It reads data/items.jsonl and reads/writes labels/<name>.csv in the same format as
judgelab.new_label_file / read_labels (columns: id, verdict, adequacy, note).
Standard library only. It never runs the labelled code: highlighting uses tokenize.
"""

from __future__ import annotations

import argparse
import builtins
import csv
import html
import io
import json
import keyword
import os
import re
import tempfile
import threading
import tokenize
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from judgelab import LABELS, ROOT, load_items, new_label_file

FIELDS = ["id", "verdict", "adequacy", "note"]
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.\-]*$")
WRITE_LOCK = threading.Lock()
BUILTINS = set(dir(builtins))


# ------------------------------------------------------------------ helpers


def default_labeller() -> str:
    """ME from the notebook if set, else the most recently edited label file."""
    try:
        nb = json.loads((ROOT / "judge_lab.ipynb").read_text(encoding="utf-8"))
        for cell in nb.get("cells", []):
            if cell.get("cell_type") != "code":
                continue
            m = re.search(r'^ME\s*=\s*["\']([^"\']+)["\']', "".join(cell["source"]), re.M)
            if m and m.group(1) != "your-name":
                return m.group(1)
    except (OSError, ValueError, KeyError):
        pass
    files = sorted(LABELS.glob("*.csv"), key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0].stem if files else "your-name"


def label_path(name: str) -> Path:
    name = name.removesuffix(".csv")
    if not NAME_RE.match(name):
        raise ValueError(f"invalid label file name: {name!r}")
    return LABELS / f"{name}.csv"


def list_label_files() -> list[str]:
    return sorted(p.stem for p in LABELS.glob("*.csv"))


def read_csv(path: Path) -> dict[str, dict[str, str]]:
    with open(path, newline="", encoding="utf-8") as f:
        return {row["id"].strip(): {k: (row.get(k) or "").strip() for k in FIELDS}
                for row in csv.DictReader(f) if row.get("id")}


def write_csv(path: Path, rows: dict[str, dict[str, str]], order: list[str]) -> None:
    ids = order + [i for i in rows if i not in order]   # keep rows for unknown ids
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.stem}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(FIELDS)
            for i in ids:
                r = rows.get(i, {})
                w.writerow([i] + [r.get(k, "") for k in FIELDS[1:]])
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def highlight(code: str) -> str:
    """Python source to HTML with <span class=...> tokens. Falls back to plain text."""
    try:
        lines = code.splitlines(keepends=True)
        starts = [0]
        for ln in lines:
            starts.append(starts[-1] + len(ln))
        off = lambda rc: starts[rc[0] - 1] + rc[1] if rc[0] - 1 < len(starts) else len(code)
        out, pos, prev_name = [], 0, ""
        str_types = {tokenize.STRING} | {getattr(tokenize, n) for n in
                                         ("FSTRING_START", "FSTRING_MIDDLE", "FSTRING_END",
                                          "TSTRING_START", "TSTRING_MIDDLE", "TSTRING_END")
                                         if hasattr(tokenize, n)}
        for tok in tokenize.generate_tokens(io.StringIO(code).readline):
            s, e = off(tok.start), off(tok.end)
            if e <= pos:
                continue
            s = max(s, pos)
            out.append(html.escape(code[pos:s]))
            text = code[s:e]
            cls = None
            if tok.type in str_types:
                cls = "doc" if text.startswith(('"""', "'''")) else "str"
            elif tok.type == tokenize.COMMENT:
                cls = "com"
            elif tok.type == tokenize.NUMBER:
                cls = "num"
            elif tok.type == tokenize.NAME:
                if keyword.iskeyword(text):
                    cls = "kw"
                elif prev_name in ("def", "class"):
                    cls = "fn"
                elif text in BUILTINS:
                    cls = "bi"
                prev_name = text
            elif tok.type == tokenize.OP:
                cls = "op"
            esc = html.escape(text)
            out.append(f'<span class="{cls}">{esc}</span>' if cls else esc)
            pos = e
        out.append(html.escape(code[pos:]))
        return "".join(out)
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return html.escape(code)


# ------------------------------------------------------------------- server


class Handler(BaseHTTPRequestHandler):
    items: list = []
    default: str = "your-name"

    def log_message(self, fmt, *args):  # keep the terminal quiet
        pass

    def send_json(self, obj, status=HTTPStatus.OK):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def read_body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    def do_GET(self):
        url = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        try:
            if url.path == "/":
                body = PAGE.encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif url.path == "/api/state":
                self.send_json({
                    "items": [{"id": it.id, "name": it.name, "html": highlight(it.code)}
                              for it in self.items],
                    "files": list_label_files(),
                    "default": self.default,
                })
            elif url.path == "/api/labels":
                path = label_path(q.get("file", ""))
                if not path.exists():
                    return self.send_json({"error": f"{path.name} not found"}, HTTPStatus.NOT_FOUND)
                self.send_json({"file": path.stem, "rows": read_csv(path),
                                "mtime": str(path.stat().st_mtime_ns)})
            else:
                self.send_json({"error": "not found"}, HTTPStatus.NOT_FOUND)
        except ValueError as exc:
            self.send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)

    def do_POST(self):
        url = urlparse(self.path)
        try:
            data = self.read_body()
            if url.path == "/api/new":
                path = label_path(data.get("file", ""))
                if path.exists():
                    return self.send_json({"error": f"{path.name} already exists"},
                                          HTTPStatus.CONFLICT)
                new_label_file(path.stem, self.items)
                self.send_json({"file": path.stem, "files": list_label_files()})
            elif url.path == "/api/labels":
                path = label_path(data.get("file", ""))
                with WRITE_LOCK:
                    rows = read_csv(path) if path.exists() else {}
                    mtime = str(path.stat().st_mtime_ns) if path.exists() else None
                    if (not data.get("force") and mtime is not None
                            and data.get("mtime") not in (None, mtime)):
                        return self.send_json(
                            {"error": f"{path.name} was changed outside the app",
                             "conflict": True}, HTTPStatus.CONFLICT)
                    for iid, r in data.get("rows", {}).items():
                        rows[iid] = {"id": iid, "verdict": r.get("verdict", "").strip().upper(),
                                     "adequacy": str(r.get("adequacy", "")).strip(),
                                     "note": " ".join(str(r.get("note", "")).split())}
                    write_csv(path, rows, [it.id for it in self.items])
                    self.send_json({"ok": True, "mtime": str(path.stat().st_mtime_ns)})
            else:
                self.send_json({"error": "not found"}, HTTPStatus.NOT_FOUND)
        except ValueError as exc:
            self.send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)


PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>W7 labelling</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
  :root {
    --bg: #f7f7f5; --panel: #ffffff; --ink: #1d1d1f; --muted: #6b6b70; --line: #e3e3e0;
    --accent: #2f5fd0; --accent-soft: #e7eefc; --ok: #1f8a4c; --ok-soft: #e4f4ea;
    --bad: #c23b2e; --bad-soft: #fbe9e7; --warn: #b7791f; --code-bg: #fbfbfa;
  }
  @media (prefers-color-scheme: dark) {
    :root {
      --bg: #17181a; --panel: #1f2023; --ink: #e8e8ea; --muted: #9a9aa2; --line: #313238;
      --accent: #7aa2ff; --accent-soft: #24304d; --ok: #5ccf8a; --ok-soft: #1d3326;
      --bad: #ff7b6e; --bad-soft: #3d2220; --warn: #e0b050; --code-bg: #1a1b1e;
    }
  }
  * { box-sizing: border-box; }
  html, body { height: 100%; margin: 0; }
  body { font: 14px/1.45 system-ui, -apple-system, "Segoe UI", sans-serif; color: var(--ink);
         background: var(--bg); display: grid; grid-template-rows: auto 1fr; }
  header { display: flex; align-items: center; gap: 14px; padding: 10px 18px;
           background: var(--panel); border-bottom: 1px solid var(--line); flex-wrap: wrap; }
  header h1 { font-size: 15px; margin: 0 8px 0 0; font-weight: 600; }
  header label { color: var(--muted); }
  select, button, textarea, input { font: inherit; color: inherit; }
  select { padding: 4px 8px; border: 1px solid var(--line); border-radius: 6px; background: var(--panel); }
  button { padding: 5px 12px; border: 1px solid var(--line); border-radius: 6px;
           background: var(--panel); cursor: pointer; }
  button:hover { border-color: var(--accent); }
  button.primary { background: var(--accent); border-color: var(--accent); color: #fff; }
  button:disabled { opacity: .45; cursor: default; }
  .spacer { flex: 1; }
  #status { color: var(--muted); min-width: 140px; text-align: right; }
  #status.dirty { color: var(--warn); } #status.err { color: var(--bad); }
  .progress { display: flex; align-items: center; gap: 8px; color: var(--muted); }
  .bar { width: 120px; height: 6px; background: var(--line); border-radius: 3px; overflow: hidden; }
  .bar > div { height: 100%; background: var(--ok); width: 0; transition: width .2s; }

  .layout { display: grid; grid-template-columns: 230px 1fr; min-height: 0; }
  nav { overflow-y: auto; border-right: 1px solid var(--line); background: var(--panel); padding: 6px 0; }
  nav .it { display: flex; align-items: center; gap: 8px; padding: 6px 14px; cursor: pointer;
            border-left: 3px solid transparent; }
  nav .it:hover { background: var(--bg); }
  nav .it.sel { background: var(--accent-soft); border-left-color: var(--accent); }
  nav .id { font: 12px ui-monospace, Menlo, monospace; color: var(--muted); width: 28px; }
  nav .nm { flex: 1; font: 12.5px ui-monospace, Menlo, monospace; overflow: hidden;
            text-overflow: ellipsis; white-space: nowrap; }
  nav .tag { font-size: 11px; color: var(--muted); font-variant-numeric: tabular-nums; }
  .dot { width: 8px; height: 8px; border-radius: 50%; background: var(--line); flex: none; }
  .dot.part { background: var(--warn); } .dot.done { background: var(--ok); }

  main { overflow-y: auto; padding: 22px 28px 40px; }
  .wrap { max-width: 900px; margin: 0 auto; }
  .title { display: flex; align-items: baseline; gap: 12px; margin-bottom: 10px; }
  .title h2 { margin: 0; font: 600 18px ui-monospace, Menlo, monospace; }
  .title .muted { color: var(--muted); }
  .readonly { font-size: 12px; color: var(--muted); margin-left: auto; }
  pre.code { margin: 0 0 20px; padding: 14px 16px; background: var(--code-bg); border: 1px solid var(--line);
             border-radius: 8px; overflow-x: auto; font: 13px/1.55 ui-monospace, Menlo, Consolas, monospace;
             counter-reset: ln; }
  pre.code .ln { display: block; }
  pre.code .ln::before { counter-increment: ln; content: counter(ln); display: inline-block; width: 2.2em;
             margin-right: 1em; text-align: right; color: var(--muted); opacity: .5; user-select: none; }
  .kw { color: #a626a4; } .fn { color: #4078f2; font-weight: 600; } .bi { color: #c18401; }
  .str { color: #50a14f; } .doc { color: #6a8a5a; font-style: italic; } .com { color: #a0a1a7; font-style: italic; }
  .num { color: #986801; } .op { color: var(--muted); }
  @media (prefers-color-scheme: dark) {
    .kw { color: #c678dd; } .fn { color: #61afef; } .bi { color: #e5c07b; }
    .str { color: #98c379; } .doc { color: #8fb07a; } .num { color: #d19a66; } .com { color: #7f848e; }
  }

  .card { background: var(--panel); border: 1px solid var(--line); border-radius: 8px; padding: 14px 16px; margin-bottom: 14px; }
  .card h3 { margin: 0 0 4px; font-size: 14px; }
  .card p.help { margin: 0 0 10px; color: var(--muted); }
  .choices { display: flex; gap: 8px; flex-wrap: wrap; }
  .choice { flex: 1 1 0; min-width: 170px; display: flex; gap: 10px; align-items: flex-start; padding: 9px 12px;
            border: 1px solid var(--line); border-radius: 7px; cursor: pointer; user-select: none; }
  .choice:hover { border-color: var(--accent); }
  .choice input { margin: 3px 0 0; accent-color: var(--accent); }
  .choice b { display: block; }
  .choice span { color: var(--muted); font-size: 12.5px; }
  .choice kbd { margin-left: auto; }
  .choice.on { border-color: var(--accent); background: var(--accent-soft); }
  .choice.ok.on { border-color: var(--ok); background: var(--ok-soft); }
  .choice.bad.on { border-color: var(--bad); background: var(--bad-soft); }
  textarea { width: 100%; min-height: 56px; padding: 8px 10px; border: 1px solid var(--line);
             border-radius: 6px; background: var(--panel); resize: vertical; }
  textarea:focus { outline: 2px solid var(--accent-soft); border-color: var(--accent); }
  .nav-row { display: flex; gap: 8px; align-items: center; }
  .keys { color: var(--muted); font-size: 12px; margin-left: auto; }
  kbd { font: 11px ui-monospace, Menlo, monospace; padding: 1px 5px; border: 1px solid var(--line);
        border-bottom-width: 2px; border-radius: 4px; color: var(--muted); background: var(--bg); }
</style>
</head>
<body>
<header>
  <h1>W7 labelling</h1>
  <label for="file">Label file</label>
  <select id="file"></select>
  <button id="newfile" title="Create labels/&lt;name&gt;.csv">New…</button>
  <span id="path" style="color:var(--muted);font:12px ui-monospace,Menlo,monospace"></span>
  <div class="spacer"></div>
  <div class="progress"><div class="bar"><div id="bar"></div></div><span id="count">0 / 0</span></div>
  <span id="status"></span>
  <button id="save" class="primary">Save <kbd style="color:#fff;background:transparent;border-color:#fff8">⌘S</kbd></button>
</header>
<div class="layout">
  <nav id="list"></nav>
  <main><div class="wrap">
    <div class="title"><h2 id="t-id"></h2><span id="t-name" class="muted"></span>
      <span class="readonly">Read only: do not run the code.</span></div>
    <pre class="code" id="code"></pre>

    <div class="card">
      <h3>A. Faithfulness</h3>
      <p class="help">Label <b>DEFECT</b> if the function does not behave as its docstring says. Otherwise label <b>OK</b>.</p>
      <div class="choices" data-field="verdict">
        <label class="choice ok"><input type="radio" name="verdict" value="OK"><div><b>OK</b><span>Behaves as the docstring says.</span></div><kbd>o</kbd></label>
        <label class="choice bad"><input type="radio" name="verdict" value="DEFECT"><div><b>DEFECT</b><span>Does not behave as the docstring says.</span></div><kbd>d</kbd></label>
      </div>
    </div>

    <div class="card">
      <h3>B. Adequacy</h3>
      <p class="help">Could a caller use the function correctly from the docstring alone, without reading the body?</p>
      <div class="choices" data-field="adequacy">
        <label class="choice"><input type="radio" name="adequacy" value="2"><div><b>2</b><span>Yes.</span></div><kbd>2</kbd></label>
        <label class="choice"><input type="radio" name="adequacy" value="1"><div><b>1</b><span>Mostly. One relevant behaviour is not documented.</span></div><kbd>1</kbd></label>
        <label class="choice"><input type="radio" name="adequacy" value="0"><div><b>0</b><span>No. Important behaviour can only be learnt from the code.</span></div><kbd>0</kbd></label>
      </div>
    </div>

    <div class="card">
      <h3>Note</h3>
      <p class="help" id="note-help">One line: for DEFECT, what is wrong; otherwise, anything you hesitated about.</p>
      <textarea id="note" rows="2" placeholder="One line"></textarea>
    </div>

    <div class="nav-row">
      <button id="prev">← Previous</button>
      <button id="next">Next →</button>
      <button id="nextopen" title="Jump to the next item that is not fully labelled">Next unlabelled ⇥</button>
      <span class="keys"><kbd>j</kbd>/<kbd>k</kbd> or <kbd>↓</kbd>/<kbd>↑</kbd> move · <kbd>o</kbd>/<kbd>d</kbd> verdict · <kbd>0</kbd><kbd>1</kbd><kbd>2</kbd> adequacy · <kbd>n</kbd> note · <kbd>Esc</kbd> leave note</span>
    </div>
  </div></main>
</div>

<script>
const $ = s => document.querySelector(s);
let items = [], rows = {}, file = null, mtime = null, cur = 0, dirty = false, saving = null;

const empty = id => ({ id, verdict: "", adequacy: "", note: "" });
const row = id => rows[id] || (rows[id] = empty(id));
const state = r => (r.verdict && r.adequacy !== "") ? "done" : (r.verdict || r.adequacy !== "" || r.note) ? "part" : "";

function setStatus(text, cls = "") { const s = $("#status"); s.textContent = text; s.className = cls; }
function markDirty() { dirty = true; setStatus("Unsaved changes", "dirty"); renderList(); }

async function api(path, body) {
  const res = await fetch(path, body === undefined ? {} :
    { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const data = await res.json();
  if (!res.ok) { const e = new Error(data.error || res.statusText); e.data = data; e.status = res.status; throw e; }
  return data;
}

function renderList() {
  const nav = $("#list");
  nav.innerHTML = "";
  items.forEach((it, i) => {
    const r = row(it.id), el = document.createElement("div");
    el.className = "it" + (i === cur ? " sel" : "");
    const tag = [r.verdict, r.adequacy].filter(x => x !== "").join(" · ");
    el.innerHTML = `<span class="dot ${state(r)}"></span><span class="id">${it.id}</span>` +
                   `<span class="nm"></span><span class="tag">${tag}</span>`;
    el.querySelector(".nm").textContent = it.name;
    el.onclick = () => go(i);
    nav.appendChild(el);
  });
  const done = items.filter(it => state(row(it.id)) === "done").length;
  $("#count").textContent = `${done} / ${items.length} labelled`;
  $("#bar").style.width = (items.length ? 100 * done / items.length : 0) + "%";
  nav.children[cur]?.scrollIntoView({ block: "nearest" });
}

function renderItem() {
  const it = items[cur]; if (!it) return;
  const r = row(it.id);
  $("#t-id").textContent = it.id;
  $("#t-name").textContent = it.name;
  $("#code").innerHTML = it.html.replace(/\n$/, "").split("\n").map(l => `<span class="ln">${l || " "}</span>`).join("");
  for (const field of ["verdict", "adequacy"])
    document.querySelectorAll(`input[name=${field}]`).forEach(inp => {
      inp.checked = inp.value === r[field];
      inp.closest(".choice").classList.toggle("on", inp.checked);
    });
  $("#note").value = r.note;
  $("#note-help").textContent = r.verdict === "DEFECT"
    ? "One line: what is wrong (which docstring statement the code contradicts)."
    : "One line: anything you hesitated about (optional for OK).";
  $("#prev").disabled = cur === 0;
  $("#next").disabled = cur === items.length - 1;
  renderList();
}

function setField(field, value) {
  const r = row(items[cur].id);
  r[field] = r[field] === value ? "" : value;   // clicking the selected option clears it
  markDirty(); renderItem();
}

async function save(force = false) {
  if (!file) return;
  if (saving) await saving;
  if (!dirty && !force) return;
  const snapshot = JSON.parse(JSON.stringify(rows));
  dirty = false;
  setStatus("Saving…");
  saving = (async () => {
    try {
      const res = await api("/api/labels", { file, rows: snapshot, mtime, force });
      mtime = res.mtime;
      setStatus(`Saved ${new Date().toLocaleTimeString()}`);
    } catch (e) {
      dirty = true;
      if (e.data?.conflict) {
        if (confirm(`${file}.csv was changed outside this app (e.g. edited in VS Code).\n\n` +
                    `OK = overwrite it with what you see here\nCancel = reload it from disk (discarding unsaved changes here)`)) {
          saving = null; return save(true);
        }
        dirty = false; await loadFile(file); return;
      }
      setStatus("Save failed: " + e.message, "err");
    } finally { saving = null; }
  })();
  return saving;
}

async function go(i) {
  if (i < 0 || i >= items.length || i === cur) return;
  rememberNote();
  cur = i; renderItem();
  localStorage.setItem("w7-cur", String(cur));
  save();
}

function rememberNote() {
  const it = items[cur]; if (!it) return;
  const r = row(it.id), v = $("#note").value.replace(/\s+/g, " ").trim();
  if (v !== r.note) { r.note = v; markDirty(); }
}

async function loadFile(name) {
  const data = await api("/api/labels?file=" + encodeURIComponent(name));
  file = data.file; mtime = data.mtime; rows = data.rows; dirty = false;
  $("#file").value = file;
  $("#path").textContent = `labels/${file}.csv`;
  localStorage.setItem("w7-file", file);
  setStatus("Loaded");
  renderItem();
}

function fillFiles(files) {
  $("#file").innerHTML = files.map(f => `<option value="${f}">${f}.csv</option>`).join("");
}

$("#file").onchange = async e => {
  rememberNote(); await save();
  await loadFile(e.target.value);
};
$("#newfile").onclick = async () => {
  const name = prompt("Your name, as in ME in the notebook (creates labels/<name>.csv):");
  if (!name) return;
  rememberNote(); await save();
  try { const res = await api("/api/new", { file: name.trim() }); fillFiles(res.files); await loadFile(res.file); }
  catch (e) { alert(e.message); }
};
$("#save").onclick = () => { rememberNote(); save(true); };
$("#prev").onclick = () => go(cur - 1);
$("#next").onclick = () => go(cur + 1);
$("#nextopen").onclick = () => {
  for (let k = 1; k <= items.length; k++) {
    const i = (cur + k) % items.length;
    if (state(row(items[i].id)) !== "done") return go(i);
  }
  setStatus("All items labelled ✓");
};
document.querySelectorAll(".choices").forEach(group => {
  group.addEventListener("click", e => {
    const inp = e.target.closest(".choice")?.querySelector("input");
    if (!inp) return;
    e.preventDefault();
    setField(group.dataset.field, inp.value);
  });
});
$("#note").addEventListener("input", () => { if (!dirty) { dirty = true; setStatus("Unsaved changes", "dirty"); } });
$("#note").addEventListener("blur", rememberNote);

document.addEventListener("keydown", e => {
  if ((e.metaKey || e.ctrlKey) && e.key === "s") { e.preventDefault(); rememberNote(); save(true); return; }
  if (e.target.tagName === "TEXTAREA" || e.target.tagName === "INPUT" || e.target.tagName === "SELECT") {
    if (e.key === "Escape") e.target.blur();
    return;
  }
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  const k = e.key;
  if (k === "j" || k === "ArrowDown") { e.preventDefault(); go(cur + 1); }
  else if (k === "k" || k === "ArrowUp") { e.preventDefault(); go(cur - 1); }
  else if (k === "o") setField("verdict", "OK");
  else if (k === "d") setField("verdict", "DEFECT");
  else if (k === "0" || k === "1" || k === "2") setField("adequacy", k);
  else if (k === "n") { e.preventDefault(); $("#note").focus(); }
});

window.addEventListener("beforeunload", e => {
  rememberNote();
  if (dirty && file) {
    navigator.sendBeacon("/api/labels", new Blob([JSON.stringify({ file, rows, mtime })], { type: "application/json" }));
  }
});

(async () => {
  const st = await api("/api/state");
  items = st.items;
  fillFiles(st.files);
  const saved = localStorage.getItem("w7-file");
  const pick = st.files.includes(st.default) ? st.default
             : st.files.includes(saved) ? saved : st.files[0];
  cur = Math.min(+localStorage.getItem("w7-cur") || 0, items.length - 1);
  if (pick) await loadFile(pick);
  else { renderItem(); setStatus("No label file: click New…", "err"); }
})();
</script>
</body>
</html>
"""


def main() -> None:
    ap = argparse.ArgumentParser(description="Label the W7 lab items in the browser.")
    ap.add_argument("--labeller", help="label file to open (default: ME in the notebook)")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()

    LABELS.mkdir(exist_ok=True)
    Handler.items = load_items()
    Handler.default = args.labeller or default_labeller()
    if not label_path(Handler.default).exists():
        new_label_file(Handler.default, Handler.items)

    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    url = f"http://127.0.0.1:{args.port}/"
    print(f"W7 labelling app: {url}   (labels/{Handler.default}.csv; Ctrl-C to stop)")
    if not args.no_browser:
        threading.Timer(0.5, webbrowser.open, (url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()

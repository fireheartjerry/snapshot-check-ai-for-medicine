"""Local-only editable demo for fictional registry metadata; no data is stored."""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from audit import audit

PAGE = """<!doctype html><meta charset=utf-8><title>Snapshot Check</title>
<style>body{font:17px system-ui;max-width:960px;margin:3rem auto;padding:0 1rem;background:#111827;color:#f1f5f9}textarea{display:block;width:98%;min-height:20em;margin:.5em 0 1em;background:#0f172a;color:#e2e8f0;padding:10px}button{padding:.65em;font:inherit}article{border:1px solid #475569;border-radius:8px;padding:0 1em;margin:1em 0}small{color:#cbd5e1}</style>
<h1>Snapshot Check</h1><p>Compare fictional registry metadata with a pinned snapshot. A match is not a current-status claim.</p>
<label for=input>Fictional claims and snapshot (JSON)</label><textarea id=input spellcheck=false></textarea>
<button id=run>Compare metadata</button> <button id=stale>Try a stale snapshot</button>
<section id=out aria-live=polite></section>
<script>
const input=document.querySelector('#input'),out=document.querySelector('#out');
let generation=0;
const clear=()=>{generation++;out.replaceChildren()};
input.addEventListener('input',clear);
function add(parent,tag,value){const node=document.createElement(tag);node.textContent=value;parent.append(node)}
document.querySelector('#stale').onclick=()=>{try{const data=JSON.parse(input.value);data.as_of='2026-12-31';input.value=JSON.stringify(data,null,2);clear();}catch{clear();add(out,'p','Fix the JSON before changing the date.')}};
document.querySelector('#run').onclick=async()=>{clear();const current=generation;
try{const res=await fetch('/audit',{method:'POST',headers:{'Content-Type':'application/json'},body:input.value});
const result=await res.json();if(current!==generation)return;if(!res.ok){add(out,'p',result.error);return;}
for(const [field,row] of Object.entries(result)){const card=document.createElement('article');add(card,'h2',field.replaceAll('_',' ')+': '+row.verdict);add(card,'p',row.reason);
if(row.provenance){add(card,'p','Claimed: '+JSON.stringify(row.claimed)+' · Recorded: '+JSON.stringify(row.recorded));add(card,'small',row.provenance.id+' · '+row.provenance.version+' · '+row.provenance.captured);}out.append(card);}
}catch{if(current===generation)add(out,'p','Comparison unavailable. No result was retained.');}};
fetch('/fixture').then(r=>r.json()).then(v=>{if(!input.value)input.value=JSON.stringify(v,null,2);});
</script>"""

def compare(value):
    if not isinstance(value, dict) or not isinstance(value.get("summary"), dict) or not isinstance(value.get("snapshot"), dict):
        raise ValueError("Supply a summary, snapshot, and as-of date.")
    snapshot = value["snapshot"]
    if "expected_version" in value and value["expected_version"] != snapshot.get("version"):
        return {field: {"verdict": "abstain", "reason": "snapshot version differs from pinned version"}
                for field in ("first_posted", "recruitment", "sites")}
    return audit(value["summary"], snapshot, value.get("as_of"))

class Handler(BaseHTTPRequestHandler):
    def send(self, code, mime, payload):
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.path == "/":
            self.send(200, "text/html; charset=utf-8", PAGE.encode())
        elif self.path == "/fixture":
            self.send(200, "application/json", Path(__file__).with_name("demo.json").read_bytes())
        else:
            self.send(404, "text/plain", b"Not found")

    def do_POST(self):
        if self.path != "/audit":
            self.send(404, "text/plain", b"Not found")
            return
        try:
            count = int(self.headers.get("Content-Length", "0"))
            if count <= 0 or count > 32768:
                raise ValueError
            result = compare(json.loads(self.rfile.read(count)))
            self.send(200, "application/json", json.dumps(result).encode())
        except (ValueError, TypeError):
            self.send(400, "application/json", b'{"error":"Use valid fictional JSON under 32 KB with a summary and snapshot."}')

if __name__ == "__main__":
    HTTPServer(("127.0.0.1", 8765), Handler).serve_forever()

"""Private, synthetic-only source review. No persistence or network inputs."""
import json
from copy import deepcopy
from http.server import HTTPServer
from review_app import Handler as BaseHandler
from source_review import compare_sources

def fixture(case):
    fields = {"first_posted":"2026-10-01","recruitment":"recruiting","sites":["Fictional Lab"]}
    source = {"source_id":"fiction-A","id":"fiction-03","version":"v3","updated_at":"2026-11-20T10:00:00Z",
              "retrieved_at":"2026-11-20T11:59:00Z","fields":deepcopy(fields)}
    data = {"review_at":"2026-11-20T12:00:00Z","expected_version":"v3","summary":{"id":"fiction-03",**fields},"sources":[source]}
    if case == "wrong-version":
        source["version"] = "v2"
    if case == "partial":
        source["fields"].pop("sites")
    if case == "stale":
        source["updated_at"] = "2026-11-18T12:00:00Z"
    if case == "disagreement":
        other = deepcopy(source)
        other["source_id"] = "fiction-B"
        other["fields"]["recruitment"] = "completed"
        data["sources"].append(other)
    return data

CASES = {"clean":"Current, matching sources","wrong-version":"Wrong snapshot version","partial":"Missing source field","stale":"Old update, recent retrieval","disagreement":"Peer sources disagree"}
PAGE = """<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Snapshot Check · Source review</title>
<style>
body{margin:2rem auto;padding:0 1rem;max-width:52rem;font:1.05rem/1.5 system-ui;color:#e2e8f0;background:#101827}
h1,h2{line-height:1.2}button,select,textarea{font:inherit}button,select{padding:.45em;margin:.4em}
textarea{display:block;box-sizing:border-box;width:100%;min-height:16rem;color:inherit;background:#162333;padding:.7rem}
article{padding:.6em 1em;margin:.6em 0;background:#192a3d;border-left:4px solid #93c5fd;overflow-wrap:anywhere}
[tabindex="-1"]:focus,:focus-visible{outline:3px solid #fbbf24}
</style>
<main><h1>Snapshot Check</h1><p>Review fictional metadata before copying a claim. A match never establishes current real-world status.</p>
<label for=case>Scenario</label><select id=case></select><button id=load>Load example</button>
<label for=input>Fictional sources and claims (editable JSON)</label><textarea id=input spellcheck=false></textarea>
<button id=run>Compare sources</button><p id=status role=status></p><section id=out aria-label="Field decisions"></section></main>
<script>
const scenarios = __SCENARIOS__;
const by=id=>document.getElementById(id);
for (const [id,label] of Object.entries(scenarios)) by('case').add(new Option(label[0],id));
const input=by('input'), status=by('status'), out=by('out');
let seq=0;
function reset(message=''){seq++;out.replaceChildren();status.textContent=message;return seq}
function add(parent,tag,value){const n=document.createElement(tag);n.textContent=value;parent.append(n)}
function load(){const id=by('case').value;reset(scenarios[id][0]+' loaded. Click Compare sources.');input.value=JSON.stringify(scenarios[id][1],null,2)}
by('load').onclick=load;
input.addEventListener('input',()=>reset('Input changed. Compare again.'));
by('run').onclick=async()=>{
const serial=reset('Comparing…');
try {
const response=await fetch('/compare',{method:'POST',headers:{'Content-Type':'application/json'},body:input.value});
const rows=await response.json();
if(serial!==seq)return;
if(!response.ok){status.textContent=rows.error;return}
for(const [field,row] of Object.entries(rows)){
const card=document.createElement('article');
add(card,'h2',field.replaceAll('_',' ')+': '+row.verdict);
if(row.verdict==='hold for review')add(card,'p','Conflict: review required. No value selected.');
add(card,'p',row.reason);
if(Object.hasOwn(row,'claimed'))add(card,'p','Claim: '+JSON.stringify(row.claimed));
for(const s of (row.sources??[]))add(card,'p',s.source_id+' · '+s.version+' · updated '+s.updated_at+' · '+JSON.stringify(s.value));
out.append(card);
}
status.textContent='Comparison finished. '+Object.values(rows).filter(r=>r.verdict!=='matches snapshot').length+' fields need attention.';
}catch{if(serial===seq)reset('Comparison unavailable. No previous result was retained.')}
};
load();
</script></html>""".replace("__SCENARIOS__",json.dumps({k:[d,fixture(k)] for k,d in CASES.items()}).replace("<", "\\u003c"))

class Handler(BaseHandler):
    def do_GET(self):
        if self.path == "/":
            self.send(200,"text/html; charset=utf-8",PAGE.encode())
        else:
            self.send(404,"text/plain",b"Not found")

    def do_POST(self):
        if self.path != "/compare":
            self.send(404,"text/plain",b"Not found")
            return
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 < n <= 32768 or self.headers.get_content_type() != "application/json":
                raise ValueError
            data = json.loads(self.rfile.read(n))
            if not isinstance(data,dict):
                raise ValueError
            self.send(200,"application/json",json.dumps(compare_sources(data)).encode())
        except (ValueError, TypeError, RecursionError):
            self.send(400,"application/json",b'{"error":"Use valid fictional JSON under 32 KB."}')

if __name__ == "__main__":
    HTTPServer(("127.0.0.1",8766),Handler).serve_forever()

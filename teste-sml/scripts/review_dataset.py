#!/usr/bin/env python3
"""UI local para revisar filas SEO/OCR antes de promover ao treino."""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import sys
import tempfile
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Mapping, Sequence
from urllib.parse import parse_qs, urlparse

_ROOT = Path(__file__).resolve().parents[1]
MAX_BODY = 2 * 1024 * 1024
STATUSES = {"pending", "approved", "rejected"}


class ReviewStore:
    def __init__(self, path: str | Path):
        self.path = Path(path).resolve()
        if not self.path.is_file():
            raise FileNotFoundError(self.path)
        self.items = [
            json.loads(line)
            for line in self.path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        if not self.items:
            raise ValueError("fila vazia")

    @staticmethod
    def task(item: Mapping[str, Any]) -> str:
        source = item.get("input", {})
        return "ocr" if isinstance(source, Mapping) and source.get("image") else "seo"

    def public_items(self) -> list[dict[str, Any]]:
        return [
            {
                "index": index,
                "id": item.get("id", str(index)),
                "task": self.task(item),
                "status": item.get("review_status", "pending"),
                "input": item.get("input", {}),
                "output": item.get("output", {}),
                "source": item.get("source"),
            }
            for index, item in enumerate(self.items)
        ]

    def image_path(self, index: int) -> Path:
        item = self.items[index]
        if self.task(item) != "ocr":
            raise ValueError("item não possui imagem")
        path = (self.path.parent / item["input"]["image"]).resolve()
        if path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp", ".bmp"}:
            raise ValueError("formato de imagem inválido")
        if not path.is_file():
            raise FileNotFoundError(path)
        return path

    def update(self, index: int, status: str, output: Mapping[str, Any]) -> None:
        if not 0 <= index < len(self.items):
            raise IndexError(index)
        if status not in STATUSES:
            raise ValueError("status inválido")
        if not isinstance(output, Mapping):
            raise ValueError("output deve ser objeto JSON")
        if status == "approved":
            from jsonschema import Draft202012Validator

            task = self.task(self.items[index])
            schema_name = "ocr_record" if task == "ocr" else "seo_article"
            schema = json.loads((_ROOT / "schemas" / f"{schema_name}.schema.json").read_text())
            errors = list(Draft202012Validator(schema).iter_errors(output))
            if errors:
                location = "/".join(map(str, errors[0].path)) or "<raiz>"
                raise ValueError(f"schema inválido em {location}: {errors[0].message}")
        self.items[index]["review_status"] = status
        self.items[index]["output"] = dict(output)
        self._save()

    def _save(self) -> None:
        content = "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in self.items)
        fd, temp_name = tempfile.mkstemp(prefix=self.path.name, dir=self.path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(content)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp_name, self.path)
        except Exception:
            try:
                os.unlink(temp_name)
            except FileNotFoundError:
                pass
            raise


HTML = """<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Revisão do dataset</title><style>
:root{--ink:#18221b;--paper:#f3efe5;--card:#fffdf7;--line:#b9b29e;--ok:#1f6b45;--bad:#9a3b2f;--wait:#af6b17}
*{box-sizing:border-box}body{margin:0;color:var(--ink);background:radial-gradient(circle at 10% 0,#fff8d6,transparent 35%),var(--paper);font:16px/1.45 Georgia,serif}
header{display:flex;gap:18px;align-items:center;padding:18px 24px;border-bottom:2px solid var(--ink);background:#e7dfca;position:sticky;top:0;z-index:2}
h1{font-size:22px;margin:0 auto 0 0}.counter{font:700 14px ui-monospace,monospace}
main{display:grid;grid-template-columns:minmax(320px,1fr) minmax(360px,1fr);gap:20px;padding:20px;max-width:1500px;margin:auto}
.panel{background:var(--card);border:1px solid var(--line);box-shadow:6px 6px 0 #d6cfbd;padding:18px;min-height:70vh}
img{width:100%;height:auto;display:block;background:#ddd}.image-viewport{max-height:66vh;overflow:auto;border:1px solid var(--line);background:#ddd}.zoom-tools{display:flex;align-items:center;gap:8px;margin-bottom:8px}.zoom-tools button{padding:7px 12px}.zoom-label{font:700 13px ui-monospace,monospace;min-width:48px;text-align:center}pre,textarea{width:100%;font:13px/1.45 ui-monospace,monospace;white-space:pre-wrap}
pre{background:#eee8da;padding:12px;max-height:60vh;overflow:auto}textarea{min-height:58vh;padding:12px;border:1px solid var(--line);background:#fff}
.actions{display:flex;gap:10px;margin-top:12px;flex-wrap:wrap}button{border:0;padding:11px 16px;font-weight:700;cursor:pointer;background:var(--ink);color:white}
button.ok{background:var(--ok)}button.bad{background:var(--bad)}button.wait{background:var(--wait)}#message{min-height:24px;font-weight:700}.approved{color:var(--ok)}.rejected{color:var(--bad)}.pending{color:var(--wait)}
@media(max-width:800px){main{grid-template-columns:1fr}.panel{min-height:auto}textarea{min-height:50vh}}
</style></head><body>
<header><h1>Revisão humana SEO + OCR</h1><span id="status"></span><span class="counter" id="counter"></span></header>
<main><section class="panel"><h2>Entrada</h2><div id="visual"></div><pre id="source"></pre></section>
<section class="panel"><h2>Gold editável</h2><textarea id="output"></textarea><div id="message"></div>
<div class="actions"><button onclick="move(-1)">← Anterior</button><button class="wait" onclick="save('pending')">Pendente</button><button class="bad" onclick="save('rejected')">Rejeitar</button><button class="ok" onclick="save('approved')">Aprovar</button><button onclick="move(1)">Próximo →</button></div></section></main>
<script>
let items=[], index=0, zoom=1;
async function init(){items=await (await fetch('/api/items')).json();show(0)}
function show(i){index=Math.max(0,Math.min(items.length-1,i));const x=items[index];
 document.querySelector('#counter').textContent=`${index+1} / ${items.length}`;
 const st=document.querySelector('#status');st.textContent=x.status;st.className=x.status;
 document.querySelector('#source').textContent=JSON.stringify(x.input,null,2);
 document.querySelector('#output').value=JSON.stringify(x.output,null,2);
 document.querySelector('#visual').innerHTML=x.task==='ocr'?`<div class="zoom-tools"><button onclick="zoomBy(-.25)">−</button><span class="zoom-label" id="zoomLabel">100%</span><button onclick="zoomBy(.25)">+</button><button onclick="resetZoom()">Ajustar</button><small>Ctrl + roda para zoom</small></div><div class="image-viewport" id="viewport"><img id="docImage" src="/api/image?index=${index}" alt="Documento para revisão" ondblclick="resetZoom()"></div>`:'';
 zoom=1;if(x.task==='ocr'){const viewport=document.querySelector('#viewport');viewport.addEventListener('wheel',event=>{if(!event.ctrlKey)return;event.preventDefault();zoomBy(event.deltaY<0?.25:-.25)},{passive:false})}
 document.querySelector('#message').textContent='';}
function applyZoom(){const image=document.querySelector('#docImage');if(!image)return;image.style.width=`${zoom*100}%`;document.querySelector('#zoomLabel').textContent=`${Math.round(zoom*100)}%`}
function zoomBy(delta){zoom=Math.max(.5,Math.min(4,zoom+delta));applyZoom()}
function resetZoom(){zoom=1;applyZoom();const viewport=document.querySelector('#viewport');if(viewport){viewport.scrollTop=0;viewport.scrollLeft=0}}
function move(delta){show(index+delta)}
async function save(status){const msg=document.querySelector('#message');try{const output=JSON.parse(document.querySelector('#output').value);
 const response=await fetch('/api/save',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({index,status,output})});
 const data=await response.json();if(!response.ok)throw new Error(data.error);items[index].status=status;items[index].output=output;msg.textContent='Salvo';show(index);if(status!=='pending')setTimeout(()=>move(1),250);
 }catch(error){msg.textContent=error.message}}
document.addEventListener('keydown',e=>{if(e.target.tagName==='TEXTAREA')return;if(e.key==='ArrowLeft')move(-1);if(e.key==='ArrowRight')move(1)})
init();
</script></body></html>"""


def make_handler(store: ReviewStore):
    class Handler(BaseHTTPRequestHandler):
        def _json(self, value: Any, status: int = 200) -> None:
            body = json.dumps(value, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path == "/":
                body = HTML.encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if parsed.path == "/api/items":
                self._json(store.public_items())
                return
            if parsed.path == "/api/image":
                try:
                    index = int(parse_qs(parsed.query)["index"][0])
                    image = store.image_path(index)
                    body = image.read_bytes()
                    self.send_response(200)
                    self.send_header("Content-Type", mimetypes.guess_type(image)[0] or "application/octet-stream")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                except Exception as exc:
                    self._json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
                return
            self.send_error(HTTPStatus.NOT_FOUND)

        def do_POST(self) -> None:  # noqa: N802
            if self.path != "/api/save":
                self.send_error(HTTPStatus.NOT_FOUND)
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > MAX_BODY:
                    raise ValueError("corpo vazio ou acima de 2 MB")
                data = json.loads(self.rfile.read(length))
                store.update(int(data["index"]), str(data["status"]), data["output"])
                self._json({"ok": True})
            except Exception as exc:
                self._json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)

        def log_message(self, format: str, *args: Any) -> None:
            pass

    return Handler


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", required=True, help="fila JSONL de review")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args(argv)
    try:
        store = ReviewStore(args.file)
        server = ThreadingHTTPServer((args.host, args.port), make_handler(store))
        url = f"http://{args.host}:{args.port}"
        print(f"[OK] revisando {len(store.items)} itens em {url}")
        if not args.no_browser:
            webbrowser.open(url)
        server.serve_forever()
    except KeyboardInterrupt:
        return 0
    except Exception as exc:
        print(f"[FALHA] {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

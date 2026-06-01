#!/usr/bin/env python3
"""F1.2 — Inferência do SLM local (Ollama) com a mesma assinatura de `llm_api`.

Atende os braços que rodam no perímetro local:
- **B (piso)**: SLM base sem fine-tuning (`SLM_MODEL`, ex. qwen3:4b-instruct-2507);
- **C**: o mesmo modelo servido com o adapter QLoRA aplicado (Modelfile/adapter);
- **E**: braço de escala (`SLM_MODEL_SCALE`, qwen3.5:9b).

Usa o endpoint compatível com OpenAI do Ollama (`/v1`), então reaproveita o
mesmo SDK `openai` de `llm_api.py` — só muda a base_url e o custo (local = 0,
contabilizado depois no modelo de TCO da F5, não por chamada). A decodificação
restrita (Outlines/XGrammar) é da F4.2; aqui é geração crua, para medir o piso
de SAS do SLM base honestamente.

Uso:
    python src/slm_local.py --ping
    python src/slm_local.py --scale "Gere um JSON ..."
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path
from typing import Any, Mapping

try:
    from dotenv import load_dotenv

    load_dotenv()
except Exception:  # noqa: BLE001 — dotenv é conveniência
    pass

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

DEFAULT_OLLAMA_HOST = "http://127.0.0.1:11434"


def _base_url() -> str:
    host = os.getenv("OLLAMA_HOST", DEFAULT_OLLAMA_HOST).rstrip("/")
    return host if host.endswith("/v1") else f"{host}/v1"


def model_name(scale: bool = False) -> str:
    """Slug do modelo local: base (`SLM_MODEL`) ou escala (`SLM_MODEL_SCALE`)."""
    if scale:
        return os.getenv("SLM_MODEL_SCALE", "qwen3.5:9b")
    return os.getenv("SLM_MODEL", "qwen3:4b-instruct-2507-q4_K_M")


def _client():
    """Cliente OpenAI apontado ao Ollama local (api_key é ignorada pelo Ollama)."""
    from openai import OpenAI

    return OpenAI(base_url=_base_url(), api_key=os.getenv("OLLAMA_API_KEY", "ollama"))


def vram_footprint_mb() -> dict[str, Any]:
    """VRAM dos modelos carregados no Ollama, via endpoint nativo `/api/ps`.

    Mede o footprint real do serving local (campo `size_vram` por modelo). Falha
    silenciosa -> dict vazio (não interrompe a coleta de latência/qualidade).
    """
    try:
        import json
        import urllib.request

        host = os.getenv("OLLAMA_HOST", DEFAULT_OLLAMA_HOST).rstrip("/").removesuffix("/v1")
        with urllib.request.urlopen(f"{host}/api/ps", timeout=5) as resp:
            data = json.loads(resp.read())
        return {
            m.get("name"): round(m.get("size_vram", 0) / (1024**2), 1)
            for m in data.get("models", [])
        }
    except Exception:  # noqa: BLE001 — métrica auxiliar; ausência não é erro
        return {}


def generate(
    prompt: str,
    *,
    scale: bool = False,
    model: str | None = None,
    system: str | None = None,
    temperature: float = 0.0,
    max_tokens: int = 4096,
    json_mode: bool = False,
    json_schema: Mapping[str, Any] | None = None,
    think: bool | None = None,
) -> dict[str, Any]:
    """Gera localmente e instrumenta tokens, latência (TTFT/TPOT) e VRAM.

    Mesma forma de retorno de `llm_api.generate` (`cost_usd` = 0 localmente).
    `json_mode`/`json_schema` ativam o formato JSON do Ollama (pista, não
    garantia — a garantia dura vem do constrained decoding na F4).

    `think`: alguns SLM (ex.: Qwen3.5-9B) raciocinam por padrão, gastando tokens
    antes do conteúdo. `think=False` desliga o raciocínio (campo `think` do
    Ollama) — usado no braço E para comparação justa com o 4B-Instruct-2507
    (não-thinking). Default lê env `SLM_THINK`; ausente = padrão do modelo.
    O raciocínio, quando ocorre, é capturado à parte; `output` é só o conteúdo.
    """
    if not model:
        model = model_name(scale=scale)
    if think is None:
        env_think = os.getenv("SLM_THINK")
        think = None if env_think is None else env_think.strip().lower() == "true"

    client = _client()
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    kwargs: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    if json_schema is not None:
        kwargs["response_format"] = {
            "type": "json_schema",
            "json_schema": {"name": "schema", "schema": json_schema, "strict": True},
        }
    elif json_mode:
        kwargs["response_format"] = {"type": "json_object"}
    if think is not None:
        kwargs["extra_body"] = {"think": think}

    t0 = time.perf_counter()
    ttft_ms: float | None = None  # 1º token de qualquer tipo (reasoning ou content)
    content: list[str] = []
    reasoning: list[str] = []
    usage = None
    stream = client.chat.completions.create(**kwargs)
    for chunk in stream:
        if chunk.choices:
            delta = chunk.choices[0].delta
            c_piece = getattr(delta, "content", None)
            r_piece = getattr(delta, "reasoning", None)
            if (c_piece or r_piece) and ttft_ms is None:
                ttft_ms = (time.perf_counter() - t0) * 1000
            if c_piece:
                content.append(c_piece)
            if r_piece:
                reasoning.append(r_piece)
        if getattr(chunk, "usage", None):
            usage = chunk.usage
    total_ms = (time.perf_counter() - t0) * 1000

    tokens_in = getattr(usage, "prompt_tokens", 0) if usage else 0
    tokens_out = getattr(usage, "completion_tokens", 0) if usage else 0
    if tokens_out and ttft_ms is not None and tokens_out > 1:
        tpot_ms = (total_ms - ttft_ms) / (tokens_out - 1)
    else:
        tpot_ms = 0.0

    return {
        "output": "".join(content),
        "reasoning": "".join(reasoning),
        "model": model,
        "tokens": {"in": tokens_in, "out": tokens_out},
        "cost_usd": 0.0,  # local: custo entra no modelo de TCO (F5), não por chamada
        "ttft_ms": round(ttft_ms, 2) if ttft_ms is not None else None,
        "tpot_ms": round(tpot_ms, 2),
        "latency_ms": round(total_ms, 2),
        "vram_mb": vram_footprint_mb(),
    }


def ping(scale: bool = False) -> dict[str, Any]:
    """Valida que o Ollama responde para o modelo configurado.

    `think=False` + budget folgado: modelos de raciocínio (ex.: Qwen3.5-9B)
    gastariam o orçamento curto no thinking e devolveriam conteúdo vazio.
    """
    return generate("responda apenas: ok", scale=scale, max_tokens=256, think=False)


def _main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description="Inferência SLM local (Ollama).")
    p.add_argument("prompt", nargs="?", help="prompt do usuário")
    p.add_argument("--ping", action="store_true", help="valida o serving local")
    p.add_argument("--scale", action="store_true", help="usa o modelo 7B (braço E)")
    p.add_argument("--model", help="slug explícito (precede --scale)")
    p.add_argument("--json", action="store_true", help="pede saída JSON")
    args = p.parse_args(argv)

    try:
        if args.ping:
            r = ping(args.scale)
            print(f"[OK] {r['model']} respondeu: {r['output']!r} "
                  f"(ttft={r['ttft_ms']}ms, vram={r['vram_mb']})")
            return 0
        if not args.prompt:
            p.error("informe um prompt ou use --ping")
        r = generate(args.prompt, scale=args.scale, model=args.model, json_mode=args.json)
        print(r["output"])
        print(
            f"\n--- {r['model']} | out={r['tokens']['out']} tok "
            f"| ttft={r['ttft_ms']}ms tpot={r['tpot_ms']}ms | vram={r['vram_mb']} ---",
            file=sys.stderr,
        )
        return 0
    except Exception as exc:  # noqa: BLE001 — CLI: erro legível
        print(f"[FALHA] {type(exc).__name__}: {exc}", file=sys.stderr)
        print("        O Ollama está rodando? (ollama serve / ollama pull <modelo>)",
              file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(_main(sys.argv[1:]))

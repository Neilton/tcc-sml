#!/usr/bin/env python3
"""F1.1 — Cliente do LLM de fronteira via OpenRouter (SDK `openai`).

Um único cliente atende os dois papéis do estudo, escolhidos por slug de modelo:
- **teto / braço A**: `LLM_CEILING_MODEL` (Gemini 3.7 Flash);
- **topo da cascata / braço D**: `LLM_CASCADE_MODEL` (DeepSeek v4 flash);
- **professor da destilação (F2.A1)**: `LLM_TEACHER_MODEL` (= teto).

Mede latência por streaming (TTFT = tempo até o 1º token; TPOT = tempo médio
por token de saída) e calcula custo a partir dos preços por milhão de tokens
declarados no `.env`. Não impõe formato aqui: a decodificação restrita do SLM
(braços C/D) é responsabilidade de `slm_local.py`; do lado da API pedimos JSON
quando o schema é fornecido (response_format), sem garantia dura.

Uso:
    python src/llm_api.py --ping                 # F0.4: valida a chave/rota
    python src/llm_api.py --model deepseek/deepseek-v4-flash "Gere um JSON ..."

Retorno de `generate(...)`:
    {output, model, tokens:{in,out}, cost_usd, ttft_ms, tpot_ms, latency_ms}
"""

from __future__ import annotations

import argparse
import base64
import os
import sys
import time
from pathlib import Path
from typing import Any, Mapping

# Permite rodar tanto `python src/llm_api.py` quanto `python -m src.llm_api`:
# garante a raiz do repo no sys.path para importar o pacote `src`.
_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

# Carrega .env cedo (sem sobrescrever variáveis já definidas no ambiente).
try:
    from dotenv import load_dotenv

    load_dotenv()
except Exception:  # noqa: BLE001 — dotenv é conveniência, não obrigatório
    pass

DEFAULT_BASE_URL = "https://openrouter.ai/api/v1"


class Roles:
    CEILING = "ceiling"   # braço A
    CASCADE = "cascade"   # topo da cascata (braço D)
    TEACHER = "teacher"   # destilação (F2.A1)


def model_for(role: str) -> str:
    """Resolve o slug do modelo a partir do papel, lendo o `.env`."""
    env = {
        Roles.CEILING: ("LLM_CEILING_MODEL", "google/gemini-3.7-flash"),
        Roles.CASCADE: ("LLM_CASCADE_MODEL", "deepseek/deepseek-v4-flash"),
        Roles.TEACHER: ("LLM_TEACHER_MODEL", "google/gemini-3.7-flash"),
    }
    if role not in env:
        raise ValueError(f"papel desconhecido: {role!r}")
    var, default = env[role]
    return os.getenv(var, default)


def _prices(role: str | None, model: str) -> tuple[float, float]:
    """Preço (in, out) por milhão de tokens. Por papel quando conhecido.

    Sem preço configurado -> (0, 0): custo 0 (ex.: rota local/gratuita). O custo
    real é sempre recalculável depois a partir dos tokens gravados.
    """
    # Cascata e professor usam o modelo barato (DeepSeek) -> preço da cascata.
    if role in (Roles.CASCADE, Roles.TEACHER):
        return (
            float(os.getenv("PRICE_CASCADE_IN", 0) or 0),
            float(os.getenv("PRICE_CASCADE_OUT", 0) or 0),
        )
    # teto (braço A).
    return (
        float(os.getenv("PRICE_CEILING_IN", 0) or 0),
        float(os.getenv("PRICE_CEILING_OUT", 0) or 0),
    )


def _client():
    """Instancia o cliente OpenAI apontado ao OpenRouter. Erro claro se sem chave."""
    from openai import OpenAI

    key = os.getenv("OPENROUTER_API_KEY")
    if not key:
        raise RuntimeError(
            "OPENROUTER_API_KEY ausente. Copie .env.example para .env e preencha a chave."
        )
    base_url = os.getenv("OPENROUTER_BASE_URL", DEFAULT_BASE_URL)
    # Cabeçalhos opcionais de atribuição do OpenRouter.
    headers = {}
    if os.getenv("OPENROUTER_REFERER"):
        headers["HTTP-Referer"] = os.environ["OPENROUTER_REFERER"]
    if os.getenv("OPENROUTER_TITLE"):
        headers["X-Title"] = os.environ["OPENROUTER_TITLE"]
    return OpenAI(
        api_key=key,
        base_url=base_url,
        default_headers=headers or None,
        timeout=float(os.getenv("OPENROUTER_TIMEOUT_SECONDS", "120")),
        max_retries=1,
    )


def generate(
    prompt: str,
    *,
    role: str | None = None,
    model: str | None = None,
    system: str | None = None,
    temperature: float = 0.0,
    max_tokens: int = 4096,
    json_schema: Mapping[str, Any] | None = None,
    image_bytes: bytes | None = None,
    image_media_type: str = "image/png",
    reasoning_effort: str | None = None,
    stream: bool = True,
) -> dict[str, Any]:
    """Gera uma resposta e instrumenta tokens, custo e latência (TTFT/TPOT).

    `role` OU `model` deve ser fornecido (model tem precedência). Usa streaming
    para medir o tempo até o primeiro token. Quando `json_schema` é dado, pede
    saída JSON ao provedor (best effort; a garantia dura é do constrained
    decoding do SLM, não desta API).

    Reasoning: Gemini 3.7 Flash **obriga** raciocínio (não pode ser desligado),
    o que consome tokens de saída antes do conteúdo. Controlamos o esforço por
    `reasoning_effort` (env `LLM_REASONING_EFFORT`, default 'low') para minimizar
    esse overhead e manter a comparação de custo/latência justa vs. o SLM. O
    campo `reasoning` (quando exposto) é capturado à parte; `output` é só o
    conteúdo final.
    """
    if not model:
        model = model_for(role or Roles.CEILING)
    if reasoning_effort is None:
        reasoning_effort = os.getenv("LLM_REASONING_EFFORT", "low")

    client = _client()
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    if image_bytes is None:
        user_content: Any = prompt
    else:
        encoded = base64.b64encode(image_bytes).decode("ascii")
        user_content = [
            {"type": "text", "text": prompt},
            {
                "type": "image_url",
                "image_url": {
                    "url": f"data:{image_media_type};base64,{encoded}",
                },
            },
        ]
    messages.append({"role": "user", "content": user_content})

    kwargs: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": stream,
    }
    if json_schema is not None:
        kwargs["response_format"] = {
            "type": "json_schema",
            "json_schema": {"name": "schema", "schema": json_schema, "strict": True},
        }
    extra_body: dict[str, Any] = {}
    if reasoning_effort and reasoning_effort.lower() != "none":
        extra_body["reasoning"] = {"effort": reasoning_effort}
    if extra_body:
        kwargs["extra_body"] = extra_body
    if stream:
        kwargs["stream_options"] = {"include_usage": True}

    t0 = time.perf_counter()
    ttft_ms: float | None = None  # 1º token de QUALQUER tipo (reasoning ou content)
    usage = None
    if stream:
        content: list[str] = []
        reasoning: list[str] = []
        response_stream = client.chat.completions.create(**kwargs)
        for chunk in response_stream:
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
        output = "".join(content)
        reasoning_output = "".join(reasoning)
    else:
        response = client.chat.completions.create(**kwargs)
        message = response.choices[0].message
        output = message.content or ""
        reasoning_output = getattr(message, "reasoning", None) or ""
        usage = response.usage
    total_ms = (time.perf_counter() - t0) * 1000

    tokens_in = getattr(usage, "prompt_tokens", 0) if usage else 0
    tokens_out = getattr(usage, "completion_tokens", 0) if usage else 0

    from src.metrics import token_cost_usd

    price_in, price_out = _prices(role, model)
    cost_usd = token_cost_usd(tokens_in, tokens_out, price_in, price_out)

    # TPOT: tempo de geração (após o 1º token) dividido pelos tokens restantes.
    if tokens_out and ttft_ms is not None and tokens_out > 1:
        tpot_ms = (total_ms - ttft_ms) / (tokens_out - 1)
    else:
        tpot_ms = 0.0

    return {
        "output": output,
        "reasoning": reasoning_output,
        "model": model,
        "tokens": {"in": tokens_in, "out": tokens_out},
        "cost_usd": cost_usd,
        "ttft_ms": round(ttft_ms, 2) if ttft_ms is not None else None,
        "tpot_ms": round(tpot_ms, 2),
        "latency_ms": round(total_ms, 2),
    }


def ping(role: str = Roles.CEILING) -> dict[str, Any]:
    """F0.4 — valida chave/rota com uma chamada mínima. Levanta em caso de erro.

    `max_tokens` folgado: modelos de raciocínio (Gemini) gastam tokens de saída
    no reasoning antes do conteúdo; budget curto retornaria conteúdo vazio.
    """
    return generate("responda apenas: ok", role=role, max_tokens=256)


def _main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description="Cliente LLM de fronteira (OpenRouter).")
    p.add_argument("prompt", nargs="?", help="prompt do usuário")
    p.add_argument("--ping", action="store_true", help="valida a chave/rota (F0.4)")
    p.add_argument("--role", choices=[Roles.CEILING, Roles.CASCADE, Roles.TEACHER],
                   default=Roles.CEILING)
    p.add_argument("--model", help="slug explícito (precede --role)")
    p.add_argument("--system", help="system prompt opcional")
    args = p.parse_args(argv)

    try:
        if args.ping:
            r = ping(args.role)
            print(f"[OK] {r['model']} respondeu: {r['output']!r} "
                  f"(ttft={r['ttft_ms']}ms, {r['tokens']['out']} tok)")
            return 0
        if not args.prompt:
            p.error("informe um prompt ou use --ping")
        r = generate(args.prompt, role=args.role, model=args.model, system=args.system)
        print(r["output"])
        print(
            f"\n--- {r['model']} | in={r['tokens']['in']} out={r['tokens']['out']} "
            f"| ${r['cost_usd']:.6f} | ttft={r['ttft_ms']}ms tpot={r['tpot_ms']}ms ---",
            file=sys.stderr,
        )
        return 0
    except Exception as exc:  # noqa: BLE001 — CLI: erro legível, sem traceback
        print(f"[FALHA] {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(_main(sys.argv[1:]))

"""Testes dos clientes (llm_api / slm_local) com streams simulados — sem rede.

Cobrem o parse de streaming (content vs reasoning), TTFT, contagem de tokens,
custo e construção de parâmetros. Foi exatamente aqui que apareceu o bug de
'content vazio' com modelos de raciocínio (Gemini), então fica travado por teste.
"""

import pytest

from src import llm_api as L
from src import slm_local as S


# --- fakes que imitam a estrutura de chunks do SDK openai -----------------------


class _Delta:
    def __init__(self, content=None, reasoning=None):
        self.content = content
        self.reasoning = reasoning


class _Choice:
    def __init__(self, delta):
        self.delta = delta


class _Usage:
    def __init__(self, pin, pout):
        self.prompt_tokens = pin
        self.completion_tokens = pout


class _Chunk:
    def __init__(self, *, content=None, reasoning=None, usage=None):
        if content is not None or reasoning is not None:
            self.choices = [_Choice(_Delta(content, reasoning))]
        else:
            self.choices = []
        self.usage = usage


class _Completions:
    def __init__(self, chunks):
        self._chunks = chunks
        self.last_kwargs = None

    def create(self, **kwargs):
        self.last_kwargs = kwargs
        return iter(self._chunks)


class _Chat:
    def __init__(self, chunks):
        self.completions = _Completions(chunks)


class _FakeClient:
    def __init__(self, chunks):
        self.chat = _Chat(chunks)


# --- llm_api --------------------------------------------------------------------


def test_llm_generate_parses_content_and_reasoning(monkeypatch):
    chunks = [
        _Chunk(reasoning="pensando..."),        # raciocínio primeiro (modelo reasoning)
        _Chunk(content="Olá"),
        _Chunk(content=" mundo"),
        _Chunk(usage=_Usage(10, 7)),            # usage chega no fim, choices=[]
    ]
    fake = _FakeClient(chunks)
    monkeypatch.setattr(L, "_client", lambda: fake)
    monkeypatch.setenv("PRICE_CEILING_IN", "1.0")
    monkeypatch.setenv("PRICE_CEILING_OUT", "2.0")

    r = L.generate("oi", role="ceiling", model="x/y")
    assert r["output"] == "Olá mundo"            # só o content, sem reasoning
    assert r["reasoning"] == "pensando..."
    assert r["tokens"] == {"in": 10, "out": 7}
    # custo = 10/1e6*1.0 + 7/1e6*2.0
    assert r["cost_usd"] == pytest.approx(10e-6 + 14e-6)
    assert r["ttft_ms"] is not None              # 1º token (reasoning) marcou o TTFT


def test_llm_generate_passes_reasoning_effort(monkeypatch):
    fake = _FakeClient([_Chunk(content="ok"), _Chunk(usage=_Usage(1, 1))])
    monkeypatch.setattr(L, "_client", lambda: fake)
    L.generate("oi", model="x/y", reasoning_effort="medium")
    assert fake.chat.completions.last_kwargs["extra_body"] == {"reasoning": {"effort": "medium"}}


def test_llm_generate_no_reasoning_when_none(monkeypatch):
    fake = _FakeClient([_Chunk(content="ok"), _Chunk(usage=_Usage(1, 1))])
    monkeypatch.setattr(L, "_client", lambda: fake)
    L.generate("oi", model="x/y", reasoning_effort="none")
    assert "extra_body" not in fake.chat.completions.last_kwargs


def test_llm_generate_json_schema_sets_response_format(monkeypatch):
    fake = _FakeClient([_Chunk(content="{}"), _Chunk(usage=_Usage(1, 1))])
    monkeypatch.setattr(L, "_client", lambda: fake)
    schema = {"type": "object"}
    L.generate("oi", model="x/y", json_schema=schema)
    rf = fake.chat.completions.last_kwargs["response_format"]
    assert rf["type"] == "json_schema"
    assert rf["json_schema"]["schema"] is schema


def test_llm_generate_builds_multimodal_image_message(monkeypatch):
    fake = _FakeClient([_Chunk(content="{}"), _Chunk(usage=_Usage(1, 1))])
    monkeypatch.setattr(L, "_client", lambda: fake)

    L.generate("extraia o recibo", model="google/gemini-3.7-flash", image_bytes=b"png")

    content = fake.chat.completions.last_kwargs["messages"][0]["content"]
    assert content[0] == {"type": "text", "text": "extraia o recibo"}
    assert content[1]["type"] == "image_url"
    assert content[1]["image_url"]["url"].startswith("data:image/png;base64,")


def test_llm_missing_key_raises(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    # _client lê a env diretamente; sem chave deve falhar com mensagem clara.
    with pytest.raises(RuntimeError, match="OPENROUTER_API_KEY"):
        L._client()


def test_model_for_roles(monkeypatch):
    monkeypatch.delenv("LLM_CEILING_MODEL", raising=False)
    monkeypatch.delenv("LLM_CASCADE_MODEL", raising=False)
    assert L.model_for("ceiling") == "google/gemini-3.7-flash"
    assert L.model_for("cascade") == "deepseek/deepseek-v4-flash"
    with pytest.raises(ValueError):
        L.model_for("inexistente")


# --- slm_local ------------------------------------------------------------------


def test_slm_generate_local_cost_zero(monkeypatch):
    chunks = [_Chunk(content="resp"), _Chunk(content="osta"), _Chunk(usage=_Usage(5, 3))]
    fake = _FakeClient(chunks)
    monkeypatch.setattr(S, "_client", lambda: fake)
    monkeypatch.setattr(S, "vram_footprint_mb", lambda: {})  # hermético
    r = S.generate("oi", model="qwen3:4b-instruct-2507-q4_K_M")
    assert r["output"] == "resposta"
    assert r["cost_usd"] == 0.0
    assert r["tokens"] == {"in": 5, "out": 3}


def test_slm_model_name(monkeypatch):
    monkeypatch.delenv("SLM_MODEL", raising=False)
    monkeypatch.delenv("SLM_MODEL_SCALE", raising=False)
    assert S.model_name() == "qwen3:4b-instruct-2507-q4_K_M"
    assert S.model_name(scale=True) == "qwen3.5:9b"


def test_slm_json_mode_sets_response_format(monkeypatch):
    fake = _FakeClient([_Chunk(content="{}"), _Chunk(usage=_Usage(1, 1))])
    monkeypatch.setattr(S, "_client", lambda: fake)
    monkeypatch.setattr(S, "vram_footprint_mb", lambda: {})
    S.generate("oi", model="m", json_mode=True)
    assert fake.chat.completions.last_kwargs["response_format"] == {"type": "json_object"}


def test_slm_think_false_sets_extra_body(monkeypatch):
    fake = _FakeClient([_Chunk(content="ok"), _Chunk(usage=_Usage(1, 1))])
    monkeypatch.setattr(S, "_client", lambda: fake)
    monkeypatch.setattr(S, "vram_footprint_mb", lambda: {})
    monkeypatch.delenv("SLM_THINK", raising=False)
    S.generate("oi", model="m", think=False)
    assert fake.chat.completions.last_kwargs["extra_body"] == {"think": False}


def test_slm_think_default_omits_extra_body(monkeypatch):
    fake = _FakeClient([_Chunk(content="ok"), _Chunk(usage=_Usage(1, 1))])
    monkeypatch.setattr(S, "_client", lambda: fake)
    monkeypatch.setattr(S, "vram_footprint_mb", lambda: {})
    monkeypatch.delenv("SLM_THINK", raising=False)
    S.generate("oi", model="m")  # think=None -> sem extra_body
    assert "extra_body" not in fake.chat.completions.last_kwargs


def test_slm_think_env_true(monkeypatch):
    fake = _FakeClient([_Chunk(content="ok"), _Chunk(usage=_Usage(1, 1))])
    monkeypatch.setattr(S, "_client", lambda: fake)
    monkeypatch.setattr(S, "vram_footprint_mb", lambda: {})
    monkeypatch.setenv("SLM_THINK", "true")
    S.generate("oi", model="m")
    assert fake.chat.completions.last_kwargs["extra_body"] == {"think": True}


def test_slm_captures_reasoning(monkeypatch):
    chunks = [_Chunk(reasoning="pensa..."), _Chunk(content="42"), _Chunk(usage=_Usage(3, 5))]
    fake = _FakeClient(chunks)
    monkeypatch.setattr(S, "_client", lambda: fake)
    monkeypatch.setattr(S, "vram_footprint_mb", lambda: {})
    monkeypatch.delenv("SLM_THINK", raising=False)
    r = S.generate("oi", model="m")
    assert r["output"] == "42" and r["reasoning"] == "pensa..."
    assert r["ttft_ms"] is not None  # TTFT marcado no 1º token (reasoning)


def test_slm_base_url(monkeypatch):
    monkeypatch.setenv("OLLAMA_HOST", "http://127.0.0.1:11434")
    assert S._base_url() == "http://127.0.0.1:11434/v1"
    monkeypatch.setenv("OLLAMA_HOST", "http://host:1234/v1")
    assert S._base_url() == "http://host:1234/v1"

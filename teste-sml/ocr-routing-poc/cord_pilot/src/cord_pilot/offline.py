from __future__ import annotations

import os


OFFLINE_ENVIRONMENT = {
    "HF_HUB_OFFLINE": "1",
    "TRANSFORMERS_OFFLINE": "1",
    "HF_HUB_DISABLE_TELEMETRY": "1",
    "DO_NOT_TRACK": "1",
}


def configure_offline_environment() -> dict[str, object]:
    os.environ.update(OFFLINE_ENVIRONMENT)
    return {
        "environment": dict(OFFLINE_ENVIRONMENT),
        "required_model_kwarg": {"local_files_only": True},
        "forbidden_integrations": ["openrouter", "ollama"],
    }

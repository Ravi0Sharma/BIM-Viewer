"""Workspace analysis provider."""
from __future__ import annotations

import os


def _client():
    if not os.getenv('OPENAI_API_KEY', '').strip():
        raise RuntimeError('OPENAI_API_KEY saknas. Konfigurera nyckeln och starta om API/worker.')
    from openai import OpenAI
    return OpenAI(timeout=90, max_retries=0)


def _model():
    return os.getenv('ANALYSIS_MODEL') or os.getenv('CHAT_MODEL') or 'gpt-5.5'

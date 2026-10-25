"""Workspace analysis provider."""
from __future__ import annotations

import os


def cloud_enabled():
    return os.getenv('WORKSPACE_AI_MODE', 'sources') == 'openai' and bool(os.getenv('OPENAI_API_KEY'))


def _client():
    from openai import OpenAI
    return OpenAI(timeout=90, max_retries=0)


def _model():
    return os.getenv('ANALYSIS_MODEL') or os.getenv('CHAT_MODEL') or 'gpt-5.5'

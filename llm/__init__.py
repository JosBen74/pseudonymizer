#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LLM module for pseudonymization
Provides Ollama client for local LLM-based text pseudonymization
"""

from .ollama_client import OllamaClient
from .prompts import build_pseudonymize_prompt, build_rules_description

__all__ = ['OllamaClient', 'build_pseudonymize_prompt', 'build_rules_description']

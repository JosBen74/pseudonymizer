#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Ollama Client för Pseudonymisering
Kommunicerar med lokal Ollama instance för att pseudonymisera text
"""

import logging
import ollama
from .prompts import build_pseudonymize_prompt

logger = logging.getLogger(__name__)


class OllamaClient:
    """
    Client for communicating with local Ollama LLM
    100% LOCAL - no data leaves your computer
    """

    def __init__(self, llm_config):
        """
        Initialize Ollama client

        Args:
            llm_config: Dict with 'model', 'api_url', 'temperature', 'max_tokens'
        """
        self.model = llm_config.get('model', 'mistral:latest')
        self.api_url = llm_config.get('api_url', 'http://localhost:11434')
        self.temperature = llm_config.get('temperature', 0.1)
        self.max_tokens = llm_config.get('max_tokens', 4000)
        self.timeout = llm_config.get('timeout', 120)

        # Configure ollama client with local URL
        ollama._client.base_url = self.api_url

        logger.info(f"Initialized OllamaClient with model={self.model}, url={self.api_url}")

    def test_connection(self):
        """
        Test connection to Ollama and verify model is available

        Returns:
            bool: True if connection successful

        Raises:
            ConnectionError: If Ollama is not running or model not found
        """
        try:
            # List available models
            models_response = ollama.list()

            # Handle both dict and object responses
            if hasattr(models_response, 'models'):
                models_list = models_response.models
            elif isinstance(models_response, dict):
                models_list = models_response.get('models', [])
            else:
                models_list = []

            # Extract model names, handling both dict and object formats
            model_names = []
            for m in models_list:
                if hasattr(m, 'model'):
                    model_names.append(m.model)
                elif isinstance(m, dict):
                    model_names.append(m.get('model', m.get('name', '')))

            if self.model not in model_names:
                raise ConnectionError(
                    f"Model '{self.model}' not found. Available models: {model_names}"
                )

            logger.info(f"[OK] Ollama connection successful. Model '{self.model}' is available.")
            return True

        except Exception as e:
            logger.error(f"Ollama connection test failed: {e}")
            raise ConnectionError(f"Failed to connect to Ollama at {self.api_url}: {e}")

    def pseudonymize(self, text, config):
        """
        Pseudonymize text using Mistral 7B via Ollama

        Args:
            text: Text to pseudonymize
            config: Full config dict with masking_rules and preserve_patterns

        Returns:
            tuple: (pseudonymized_text, metadata_dict)
        """
        if not text or not text.strip():
            return "", {"status": "empty_input"}

        # Build system prompt from config
        system_prompt = build_pseudonymize_prompt(config)

        logger.info(f"Pseudonymizing text ({len(text)} chars) with {self.model}")

        try:
            # Call Ollama chat API (LOCAL)
            response = ollama.chat(
                model=self.model,
                messages=[
                    {
                        'role': 'system',
                        'content': system_prompt
                    },
                    {
                        'role': 'user',
                        'content': text
                    }
                ],
                options={
                    'temperature': self.temperature,
                    'num_predict': self.max_tokens
                }
            )

            pseudonymized_text = response['message']['content']

            metadata = {
                'status': 'success',
                'model': response['model'],
                'input_chars': len(text),
                'output_chars': len(pseudonymized_text),
                'prompt_tokens': response.get('prompt_eval_count', 0),
                'completion_tokens': response.get('eval_count', 0)
            }

            logger.info(f"✓ Pseudonymization complete: {metadata}")

            return pseudonymized_text, metadata

        except Exception as e:
            logger.error(f"Pseudonymization failed: {e}")
            return text, {
                'status': 'error',
                'error': str(e)
            }

    def pseudonymize_batch(self, texts, config):
        """
        Pseudonymize multiple texts (processes sequentially for consistency)

        Args:
            texts: List of text strings
            config: Full config dict

        Returns:
            list: List of (pseudonymized_text, metadata) tuples
        """
        results = []
        for i, text in enumerate(texts, start=1):
            logger.info(f"Processing batch item {i}/{len(texts)}")
            result = self.pseudonymize(text, config)
            results.append(result)

        return results

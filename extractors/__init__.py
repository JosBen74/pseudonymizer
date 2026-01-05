#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Text extraction module for pseudonymization project
Provides unified interface for extracting text from various document formats
"""

from pathlib import Path
from .langextract_wrapper import SmartExtractor

# Global extractor instance
_extractor = None

def get_extractor():
    """Get or create the global SmartExtractor instance"""
    global _extractor
    if _extractor is None:
        _extractor = SmartExtractor(model="mistral:latest", provider="ollama")
    return _extractor

def extract_text(file_path) -> str:
    """
    Extract text from a document file

    Args:
        file_path: Path to document (str or Path)

    Returns:
        str: Extracted text

    Raises:
        ValueError: If file type is unsupported
        FileNotFoundError: If file doesn't exist
    """
    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    extractor = get_extractor()
    result = extractor.extract_from_file(file_path)

    if not result.get('text'):
        raise ValueError(f"No text extracted from {file_path}")

    return result['text']

__all__ = ['extract_text', 'SmartExtractor', 'get_extractor']

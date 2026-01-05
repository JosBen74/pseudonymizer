#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LangExtract wrapper för intelligent text-extraktion med Ollama
Baserat på Länsstyrelsens Metodbeskrivning för Pseudonymisering
"""

from pathlib import Path
import logging

logger = logging.getLogger(__name__)

class SmartExtractor:
    """
    Intelligent text extractor using LangExtract + Ollama
    Med fallback till PyMuPDF och python-docx för robust extraktion
    """

    def __init__(self, model="mistral:latest", provider="ollama"):
        """
        Initialize extractor with local Ollama model

        Args:
            model: Ollama model name (e.g., "mistral:latest")
            provider: Always "ollama" for local processing
        """
        self.model = model
        self.provider = provider
        self.extractor = None

        # Try to initialize LangExtract, but don't fail if it's not available
        try:
            from langextract import LangExtract
            self.extractor = LangExtract(
                model_name=model,
                provider=provider,
                base_url="http://localhost:11434"  # LOKAL - inte internet!
            )
            logger.info(f"Initialized LangExtract with {model} via Ollama (LOCAL)")
        except Exception as e:
            logger.warning(f"LangExtract not available, using fallback extractors only: {e}")

    def extract_from_file(self, file_path: Path) -> dict:
        """
        Extract text from document using LangExtract or fallback methods

        Args:
            file_path: Path to document (PDF, DOCX, TXT)

        Returns:
            dict with 'text', 'language', 'confidence', 'method'
        """
        file_path = Path(file_path)

        # Try LangExtract first if available
        if self.extractor:
            try:
                logger.info(f"Attempting LangExtract extraction for {file_path.name}")
                result = self.extractor.extract_from_file(str(file_path))

                # Validate language is Swedish
                if result.get('language') != 'sv':
                    logger.warning(f"Non-Swedish document detected: {result.get('language')}")

                return {
                    'text': result.get('text', ''),
                    'language': result.get('language', 'unknown'),
                    'confidence': result.get('confidence', 0.0),
                    'metadata': result.get('metadata', {}),
                    'method': 'langextract'
                }
            except Exception as e:
                logger.warning(f"LangExtract failed for {file_path}: {e}, falling back to traditional extractors")

        # Fallback to traditional extractors
        return self._fallback_extract(file_path)

    def _fallback_extract(self, file_path: Path) -> dict:
        """
        Fallback to traditional extraction methods

        Args:
            file_path: Path to document

        Returns:
            dict with extraction results
        """
        suffix = file_path.suffix.lower()

        try:
            if suffix == '.pdf':
                return self._extract_pdf(file_path)
            elif suffix in ['.docx', '.doc']:
                return self._extract_docx(file_path)
            elif suffix == '.txt':
                return self._extract_txt(file_path)
            else:
                raise ValueError(f"Unsupported file type: {suffix}")

        except Exception as e:
            logger.error(f"All extraction methods failed for {file_path}: {e}")
            return {
                'text': '',
                'language': 'unknown',
                'confidence': 0.0,
                'method': 'failed',
                'error': str(e)
            }

    def _extract_pdf(self, file_path: Path) -> dict:
        """Extract text from PDF using PyMuPDF"""
        try:
            import pymupdf  # PyMuPDF 1.26+ uses pymupdf instead of fitz
            logger.info(f"Extracting PDF with PyMuPDF: {file_path.name}")

            doc = pymupdf.open(file_path)
            text_parts = []

            for page_num, page in enumerate(doc, start=1):
                page_text = page.get_text()
                if page_text.strip():
                    text_parts.append(page_text)

            doc.close()
            text = "\n\n".join(text_parts)

            return {
                'text': text,
                'language': 'sv',  # Assume Swedish for now
                'confidence': 0.7,
                'method': 'pymupdf',
                'pages': len(text_parts)
            }
        except Exception as e:
            logger.error(f"PyMuPDF extraction failed: {e}")
            raise

    def _extract_docx(self, file_path: Path) -> dict:
        """Extract text from DOCX using python-docx"""
        try:
            from docx import Document
            logger.info(f"Extracting DOCX with python-docx: {file_path.name}")

            doc = Document(file_path)
            paragraphs = []

            for para in doc.paragraphs:
                if para.text.strip():
                    paragraphs.append(para.text)

            text = "\n\n".join(paragraphs)

            return {
                'text': text,
                'language': 'sv',  # Assume Swedish
                'confidence': 0.9,
                'method': 'python-docx',
                'paragraphs': len(paragraphs)
            }
        except Exception as e:
            logger.error(f"python-docx extraction failed: {e}")
            raise

    def _extract_txt(self, file_path: Path) -> dict:
        """Extract text from TXT file"""
        try:
            logger.info(f"Reading TXT file: {file_path.name}")

            # Try different encodings
            for encoding in ['utf-8', 'latin-1', 'cp1252']:
                try:
                    text = file_path.read_text(encoding=encoding)
                    return {
                        'text': text,
                        'language': 'sv',  # Assume Swedish
                        'confidence': 1.0,
                        'method': 'txt',
                        'encoding': encoding
                    }
                except UnicodeDecodeError:
                    continue

            raise ValueError("Could not decode text file with any common encoding")
        except Exception as e:
            logger.error(f"TXT extraction failed: {e}")
            raise

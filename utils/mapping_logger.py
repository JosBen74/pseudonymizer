#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mapping Logger för Pseudonymisering
Loggar statistik över pseudonymisering (ej individuella mappningar enligt generiska koder)
"""

import csv
import logging
from pathlib import Path
from datetime import datetime

logger = logging.getLogger(__name__)


class MappingLogger:
    """
    Logger for tracking pseudonymization statistics

    Since we use generic codes (X, Y, Z, A, F), we don't log individual mappings.
    Instead, we log which types of data were found and replaced in each document.
    """

    def __init__(self, output_path):
        """
        Initialize mapping logger

        Args:
            output_path: Path to CSV output file
        """
        self.output_path = Path(output_path)
        self.output_path.parent.mkdir(parents=True, exist_ok=True)

        # Initialize CSV file with headers
        if not self.output_path.exists():
            self._write_header()

    def _write_header(self):
        """Write CSV header"""
        with open(self.output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([
                'timestamp',
                'filename',
                'status',
                'input_chars',
                'output_chars',
                'model',
                'prompt_tokens',
                'completion_tokens',
                'error'
            ])

    def log(self, filename, metadata):
        """
        Log pseudonymization result for a file

        Args:
            filename: Name of processed file
            metadata: Dict with processing metadata from OllamaClient
        """
        timestamp = datetime.now().isoformat()
        status = metadata.get('status', 'unknown')
        input_chars = metadata.get('input_chars', 0)
        output_chars = metadata.get('output_chars', 0)
        model = metadata.get('model', '')
        prompt_tokens = metadata.get('prompt_tokens', 0)
        completion_tokens = metadata.get('completion_tokens', 0)
        error = metadata.get('error', '')

        with open(self.output_path, 'a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([
                timestamp,
                filename,
                status,
                input_chars,
                output_chars,
                model,
                prompt_tokens,
                completion_tokens,
                error
            ])

        logger.info(f"Logged result for {filename}: status={status}")

    def get_summary(self):
        """
        Get summary statistics from log file

        Returns:
            dict: Summary statistics
        """
        if not self.output_path.exists():
            return {}

        summary = {
            'total_files': 0,
            'successful': 0,
            'failed': 0,
            'total_input_chars': 0,
            'total_output_chars': 0,
            'total_prompt_tokens': 0,
            'total_completion_tokens': 0
        }

        with open(self.output_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                summary['total_files'] += 1

                if row['status'] == 'success':
                    summary['successful'] += 1
                else:
                    summary['failed'] += 1

                summary['total_input_chars'] += int(row.get('input_chars', 0) or 0)
                summary['total_output_chars'] += int(row.get('output_chars', 0) or 0)
                summary['total_prompt_tokens'] += int(row.get('prompt_tokens', 0) or 0)
                summary['total_completion_tokens'] += int(row.get('completion_tokens', 0) or 0)

        return summary

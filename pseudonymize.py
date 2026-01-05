#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pseudonymisering av Beslutshandlingar med Mistral 7B via Ollama
Baserat på Länsstyrelsens Metodbeskrivning

Usage:
    python pseudonymize.py --input data/input --output data/output
    python pseudonymize.py --input data/input --output data/output --config config.yaml
"""

import argparse
import logging
import sys
from pathlib import Path
import yaml
from tqdm import tqdm

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from extractors import extract_text
from llm import OllamaClient
from utils import MappingLogger


def setup_logging(log_level="INFO"):
    """Configure logging"""
    logging.basicConfig(
        level=getattr(logging, log_level),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('pseudonymize.log', encoding='utf-8')
        ]
    )


def load_config(config_path):
    """Load configuration from YAML file"""
    with open(config_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def find_documents(input_dir):
    """Find all supported document files"""
    input_path = Path(input_dir)
    supported_extensions = ['.pdf', '.docx', '.doc', '.txt']

    files = []
    for ext in supported_extensions:
        files.extend(input_path.glob(f'**/*{ext}'))

    return sorted(files)


def main():
    """Main pseudonymization pipeline"""
    parser = argparse.ArgumentParser(
        description='Pseudonymisera beslutshandlingar enligt Länsstyrelsens metodbeskrivning'
    )
    parser.add_argument('--input', help='Input directory with raw documents')
    parser.add_argument('--output', help='Output directory for pseudonymized files')
    parser.add_argument('--config', default='config.yaml', help='Config file (default: config.yaml)')
    parser.add_argument('--test-connection', action='store_true', help='Test Ollama connection and exit')
    args = parser.parse_args()

    # Check required arguments for normal operation
    if not args.test_connection and (not args.input or not args.output):
        parser.error('--input and --output are required unless using --test-connection')

    # Load configuration
    try:
        config = load_config(args.config)
    except FileNotFoundError:
        print(f"[ERROR] Config file not found: {args.config}")
        print(f"   Please ensure config.yaml exists in: {Path(args.config).parent.absolute()}")
        return 1
    except Exception as e:
        print(f"[ERROR] Error loading config: {e}")
        return 1

    # Setup logging
    log_level = config.get('processing', {}).get('log_level', 'INFO')
    setup_logging(log_level)
    logger = logging.getLogger(__name__)

    logger.info("=" * 80)
    logger.info("Pseudonymisering av Beslutshandlingar - Länsstyrelsens Metodbeskrivning")
    logger.info("=" * 80)

    # Initialize components
    try:
        llm_client = OllamaClient(config['llm'])
    except Exception as e:
        logger.error(f"Failed to initialize OllamaClient: {e}")
        return 1

    # Test connection if requested
    if args.test_connection:
        try:
            llm_client.test_connection()
            print("[OK] Ollama connection successful!")
            print(f"   Model: {llm_client.model}")
            print(f"   URL: {llm_client.api_url}")
            return 0
        except Exception as e:
            print(f"[ERROR] Ollama connection failed: {e}")
            print(f"\nTroubleshooting:")
            print(f"  1. Check that Ollama is running: ollama list")
            print(f"  2. Verify model is installed: ollama pull {llm_client.model}")
            print(f"  3. Check Ollama is listening on: {llm_client.api_url}")
            return 1

    # Test connection before processing
    try:
        llm_client.test_connection()
    except Exception as e:
        logger.error(f"Ollama connection failed: {e}")
        logger.error("Please start Ollama and ensure model is available")
        return 1

    # Setup output directory and logger
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    mapping_logger = MappingLogger(output_dir / 'processing_log.csv')

    # Find all documents
    input_dir = Path(args.input)
    if not input_dir.exists():
        logger.error(f"Input directory not found: {input_dir}")
        return 1

    files = find_documents(input_dir)

    if not files:
        logger.warning(f"No supported documents found in: {input_dir}")
        logger.warning(f"Supported formats: PDF, DOCX, TXT")
        return 0

    logger.info(f"Found {len(files)} documents to process")
    logger.info(f"Input: {input_dir.absolute()}")
    logger.info(f"Output: {output_dir.absolute()}")
    logger.info(f"Model: {config['llm']['model']}")

    # Process all files
    successful = 0
    failed = 0

    print(f"\nProcessing {len(files)} documents...")

    for file_path in tqdm(files, desc="Pseudonymizing", unit="file"):
        try:
            # Extract text
            logger.info(f"Extracting text from: {file_path.name}")
            text = extract_text(file_path)

            if not text.strip():
                logger.warning(f"No text extracted from {file_path.name}, skipping")
                mapping_logger.log(file_path.name, {'status': 'empty', 'error': 'No text extracted'})
                failed += 1
                continue

            # Pseudonymize with LLM
            logger.info(f"Pseudonymizing: {file_path.name}")
            masked_text, metadata = llm_client.pseudonymize(text, config)

            if metadata.get('status') != 'success':
                logger.error(f"Pseudonymization failed for {file_path.name}: {metadata.get('error')}")
                mapping_logger.log(file_path.name, metadata)
                failed += 1
                continue

            # Save output
            output_path = output_dir / file_path.relative_to(input_dir).with_suffix('.txt')
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(masked_text, encoding='utf-8')

            # Log success
            mapping_logger.log(file_path.name, metadata)
            successful += 1

            logger.info(f"[OK] Completed: {file_path.name}")

        except Exception as e:
            logger.error(f"Error processing {file_path.name}: {e}", exc_info=True)
            mapping_logger.log(file_path.name, {'status': 'error', 'error': str(e)})
            failed += 1
            continue

    # Summary
    logger.info("=" * 80)
    logger.info("PROCESSING COMPLETE")
    logger.info("=" * 80)
    logger.info(f"[OK] Successful: {successful}/{len(files)}")
    logger.info(f"[FAILED] Failed: {failed}/{len(files)}")
    logger.info(f"Output directory: {output_dir.absolute()}")
    logger.info(f"Processing log: {output_dir / 'processing_log.csv'}")

    # Get and display summary statistics
    summary = mapping_logger.get_summary()
    if summary:
        logger.info("\nStatistics:")
        logger.info(f"  Total input chars: {summary.get('total_input_chars', 0):,}")
        logger.info(f"  Total output chars: {summary.get('total_output_chars', 0):,}")
        logger.info(f"  Total tokens processed: {summary.get('total_prompt_tokens', 0) + summary.get('total_completion_tokens', 0):,}")

    print(f"\n[COMPLETE] Processing complete!")
    print(f"   Successful: {successful}/{len(files)}")
    print(f"   Failed: {failed}/{len(files)}")
    print(f"   Output: {output_dir.absolute()}")

    return 0 if failed == 0 else 1


if __name__ == '__main__':
    sys.exit(main())

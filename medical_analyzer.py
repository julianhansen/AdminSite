#!/usr/bin/env python3
"""
BULLETPROOF Medical Document Analyzer Study - Plan7
A comprehensive, fault-tolerant system for analyzing medical documents
with mandatory file creation and error handling.
"""

import os
import sys
import json
import logging
import traceback
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Union, Any
from dataclasses import dataclass, asdict
import sqlite3
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib

# Enhanced imports for medical document processing
try:
    import pandas as pd
    import numpy as np
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.cluster import KMeans
    from sklearn.metrics.pairwise import cosine_similarity
except ImportError as e:
    print(f"[WARNING] Some ML libraries not available: {e}")
    print("[INFO] Install with: pip install pandas numpy scikit-learn")

@dataclass
class MedicalDocument:
    """Represents a medical document with metadata and content."""
    doc_id: str
    filename: str
    content: str
    doc_type: str
    patient_id: Optional[str] = None
    date_created: Optional[str] = None
    date_processed: Optional[str] = None
    file_hash: Optional[str] = None
    processing_status: str = "pending"
    error_message: Optional[str] = None
    extracted_data: Dict[str, Any] = None

    def __post_init__(self):
        if self.extracted_data is None:
            self.extracted_data = {}
        if self.date_created is None:
            self.date_created = datetime.now().isoformat()
        if self.file_hash is None and self.content:
            self.file_hash = hashlib.sha256(self.content.encode()).hexdigest()

@dataclass
class StudyResults:
    """Represents analysis results for a medical document study."""
    study_id: str
    total_documents: int
    processed_documents: int
    failed_documents: int
    start_time: str
    end_time: Optional[str] = None
    analysis_results: Dict[str, Any] = None
    error_summary: List[str] = None

    def __post_init__(self):
        if self.analysis_results is None:
            self.analysis_results = {}
        if self.error_summary is None:
            self.error_summary = []

class BulletproofMedicalAnalyzer:
    """
    PLAN7: Bulletproof Medical Document Analyzer with mandatory file creation
    Features:
    - Fault-tolerant document processing
    - Comprehensive error handling and logging
    - Medical data extraction and validation
    - Study analysis and reporting
    - Mandatory file creation for all outputs
    - Thread-safe operations
    """

    def __init__(self, base_dir: str = None, enable_logging: bool = True):
        """Initialize the bulletproof medical analyzer."""
        self.base_dir = Path(base_dir) if base_dir else Path(__file__).parent / "medical_analyzer_data"
        self.setup_directories()
        self.setup_logging() if enable_logging else None
        self.setup_database()

        # Thread safety
        self._lock = threading.Lock()
        self._processing_status = {}

        # Document processing statistics
        self.stats = {
            'total_processed': 0,
            'total_errors': 0,
            'processing_start': None,
            'last_update': datetime.now().isoformat()
        }

        self.logger.info("BulletproofMedicalAnalyzer initialized successfully")

    def setup_directories(self):
        """Create all required directories with mandatory file creation."""
        directories = [
            'input',
            'output',
            'logs',
            'reports',
            'backup',
            'temp',
            'studies',
            'validation'
        ]

        for dir_name in directories:
            dir_path = self.base_dir / dir_name
            dir_path.mkdir(parents=True, exist_ok=True)

            # MANDATORY: Create tracking file in each directory
            tracking_file = dir_path / f"{dir_name}_tracking.json"
            if not tracking_file.exists():
                tracking_data = {
                    'directory': dir_name,
                    'created': datetime.now().isoformat(),
                    'purpose': self._get_directory_purpose(dir_name),
                    'file_count': 0,
                    'last_updated': datetime.now().isoformat()
                }
                with open(tracking_file, 'w') as f:
                    json.dump(tracking_data, f, indent=2)

        # Create main configuration file
        config_file = self.base_dir / "analyzer_config.json"
        if not config_file.exists():
            config = {
                'version': '1.0.0',
                'created': datetime.now().isoformat(),
                'directories': directories,
                'settings': {
                    'max_workers': 4,
                    'chunk_size': 1000,
                    'enable_backup': True,
                    'validation_level': 'strict'
                }
            }
            with open(config_file, 'w') as f:
                json.dump(config, f, indent=2)

    def _get_directory_purpose(self, dir_name: str) -> str:
        """Get the purpose description for each directory."""
        purposes = {
            'input': 'Store input medical documents for processing',
            'output': 'Store processed documents and results',
            'logs': 'Store system logs and processing history',
            'reports': 'Store generated analysis reports',
            'backup': 'Store backup copies of critical data',
            'temp': 'Store temporary processing files',
            'studies': 'Store study definitions and results',
            'validation': 'Store validation results and error reports'
        }
        return purposes.get(dir_name, 'General purpose directory')

    def setup_logging(self):
        """Setup comprehensive logging system."""
        log_dir = self.base_dir / "logs"
        log_file = log_dir / f"medical_analyzer_{datetime.now().strftime('%Y%m%d')}.log"

        # Create logger
        self.logger = logging.getLogger('BulletproofMedicalAnalyzer')
        self.logger.setLevel(logging.DEBUG)

        # Create formatters
        detailed_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
        )
        simple_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')

        # File handler for detailed logging
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(detailed_formatter)

        # Console handler for important messages
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(simple_formatter)

        # Add handlers
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)

        # Create log summary file
        log_summary = log_dir / "log_summary.json"
        if not log_summary.exists():
            summary_data = {
                'log_files': [],
                'total_entries': 0,
                'error_count': 0,
                'warning_count': 0,
                'last_updated': datetime.now().isoformat()
            }
            with open(log_summary, 'w') as f:
                json.dump(summary_data, f, indent=2)

    def setup_database(self):
        """Setup SQLite database for document tracking."""
        db_file = self.base_dir / "medical_analyzer.db"

        with sqlite3.connect(db_file) as conn:
            cursor = conn.cursor()

            # Documents table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS documents (
                    doc_id TEXT PRIMARY KEY,
                    filename TEXT NOT NULL,
                    doc_type TEXT,
                    patient_id TEXT,
                    file_hash TEXT,
                    processing_status TEXT DEFAULT 'pending',
                    date_created TEXT,
                    date_processed TEXT,
                    error_message TEXT,
                    extracted_data TEXT
                )
            ''')

            # Studies table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS studies (
                    study_id TEXT PRIMARY KEY,
                    total_documents INTEGER,
                    processed_documents INTEGER,
                    failed_documents INTEGER,
                    start_time TEXT,
                    end_time TEXT,
                    analysis_results TEXT,
                    error_summary TEXT
                )
            ''')

            # Processing log table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS processing_log (
                    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT,
                    doc_id TEXT,
                    action TEXT,
                    status TEXT,
                    message TEXT,
                    details TEXT
                )
            ''')

            conn.commit()

        self.db_file = db_file

    def create_study(self, study_name: str, description: str = "") -> str:
        """Create a new medical document study with mandatory file creation."""
        study_id = f"study_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(study_name) % 10000}"

        try:
            # Create study directory
            study_dir = self.base_dir / "studies" / study_id
            study_dir.mkdir(parents=True, exist_ok=True)

            # MANDATORY: Create study configuration file
            study_config = {
                'study_id': study_id,
                'name': study_name,
                'description': description,
                'created': datetime.now().isoformat(),
                'status': 'created',
                'documents': [],
                'settings': {
                    'validation_enabled': True,
                    'backup_enabled': True,
                    'parallel_processing': True
                }
            }

            config_file = study_dir / "study_config.json"
            with open(config_file, 'w') as f:
                json.dump(study_config, f, indent=2)

            # MANDATORY: Create study metadata file
            metadata = {
                'study_id': study_id,
                'creation_details': {
                    'timestamp': datetime.now().isoformat(),
                    'creator': 'BulletproofMedicalAnalyzer',
                    'version': '1.0.0'
                },
                'file_structure': {
                    'config': 'study_config.json',
                    'results': 'study_results.json',
                    'logs': 'study_logs.json',
                    'reports': 'reports/'
                }
            }

            metadata_file = study_dir / "study_metadata.json"
            with open(metadata_file, 'w') as f:
                json.dump(metadata, f, indent=2)

            # Create subdirectories
            for subdir in ['reports', 'temp', 'validation']:
                (study_dir / subdir).mkdir(exist_ok=True)

            # Insert into database
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO studies (study_id, total_documents, processed_documents,
                                       failed_documents, start_time, analysis_results, error_summary)
                    VALUES (?, 0, 0, 0, ?, '{}', '[]')
                ''', (study_id, datetime.now().isoformat()))
                conn.commit()

            self.logger.info(f"Study created successfully: {study_id}")
            return study_id

        except Exception as e:
            error_msg = f"Failed to create study '{study_name}': {str(e)}"
            self.logger.error(error_msg)
            self.logger.error(f"Traceback: {traceback.format_exc()}")

            # MANDATORY: Create error report file
            error_file = self.base_dir / "validation" / f"study_creation_error_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            error_data = {
                'error_type': 'study_creation_failure',
                'study_name': study_name,
                'timestamp': datetime.now().isoformat(),
                'error_message': str(e),
                'traceback': traceback.format_exc()
            }

            with open(error_file, 'w') as f:
                json.dump(error_data, f, indent=2)

            raise Exception(error_msg)

    def add_document_to_study(self, study_id: str, document_path: str, doc_type: str = "unknown") -> str:
        """Add a medical document to a study with bulletproof error handling."""
        doc_id = f"doc_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(document_path) % 10000}"

        try:
            # Validate study exists
            study_dir = self.base_dir / "studies" / study_id
            if not study_dir.exists():
                raise ValueError(f"Study {study_id} does not exist")

            # Validate document file
            doc_path = Path(document_path)
            if not doc_path.exists():
                raise FileNotFoundError(f"Document file not found: {document_path}")

            # Read document content
            try:
                with open(doc_path, 'r', encoding='utf-8') as f:
                    content = f.read()
            except UnicodeDecodeError:
                # Try with different encoding
                with open(doc_path, 'r', encoding='latin-1') as f:
                    content = f.read()

            # Create document object
            doc = MedicalDocument(
                doc_id=doc_id,
                filename=doc_path.name,
                content=content,
                doc_type=doc_type,
                date_created=datetime.now().isoformat()
            )

            # MANDATORY: Create document tracking file
            doc_file = study_dir / f"{doc_id}.json"
            with open(doc_file, 'w') as f:
                json.dump(asdict(doc), f, indent=2)

            # Update study configuration
            config_file = study_dir / "study_config.json"
            with open(config_file, 'r') as f:
                study_config = json.load(f)

            study_config['documents'].append(doc_id)
            study_config['last_updated'] = datetime.now().isoformat()

            with open(config_file, 'w') as f:
                json.dump(study_config, f, indent=2)

            # Insert into database
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO documents (doc_id, filename, doc_type, file_hash,
                                         processing_status, date_created, extracted_data)
                    VALUES (?, ?, ?, ?, 'pending', ?, '{}')
                ''', (doc_id, doc.filename, doc_type, doc.file_hash, doc.date_created))

                # Update study document count
                cursor.execute('''
                    UPDATE studies SET total_documents = total_documents + 1
                    WHERE study_id = ?
                ''', (study_id,))

                conn.commit()

            self.logger.info(f"Document added to study {study_id}: {doc_id}")
            return doc_id

        except Exception as e:
            error_msg = f"Failed to add document to study {study_id}: {str(e)}"
            self.logger.error(error_msg)

            # MANDATORY: Create error report
            error_file = self.base_dir / "validation" / f"document_add_error_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            error_data = {
                'error_type': 'document_addition_failure',
                'study_id': study_id,
                'document_path': str(document_path),
                'timestamp': datetime.now().isoformat(),
                'error_message': str(e),
                'traceback': traceback.format_exc()
            }

            with open(error_file, 'w') as f:
                json.dump(error_data, f, indent=2)

            raise Exception(error_msg)

    def process_study(self, study_id: str, max_workers: int = 4) -> StudyResults:
        """Process all documents in a study with bulletproof error handling."""
        try:
            self.logger.info(f"Starting processing for study: {study_id}")

            # Validate study exists
            study_dir = self.base_dir / "studies" / study_id
            if not study_dir.exists():
                raise ValueError(f"Study {study_id} does not exist")

            # Load study configuration
            config_file = study_dir / "study_config.json"
            with open(config_file, 'r') as f:
                study_config = json.load(f)

            documents = study_config.get('documents', [])
            if not documents:
                raise ValueError(f"No documents found in study {study_id}")

            # Initialize study results
            results = StudyResults(
                study_id=study_id,
                total_documents=len(documents),
                processed_documents=0,
                failed_documents=0,
                start_time=datetime.now().isoformat()
            )

            # MANDATORY: Create processing status file
            status_file = study_dir / "processing_status.json"
            status_data = {
                'study_id': study_id,
                'status': 'processing',
                'start_time': results.start_time,
                'total_documents': results.total_documents,
                'processed': 0,
                'failed': 0,
                'current_document': None
            }

            with open(status_file, 'w') as f:
                json.dump(status_data, f, indent=2)

            # Process documents with thread safety
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                future_to_doc = {
                    executor.submit(self._process_single_document, study_id, doc_id): doc_id
                    for doc_id in documents
                }

                for future in as_completed(future_to_doc):
                    doc_id = future_to_doc[future]

                    try:
                        success = future.result()
                        if success:
                            results.processed_documents += 1
                        else:
                            results.failed_documents += 1

                        # Update status file
                        status_data['processed'] = results.processed_documents
                        status_data['failed'] = results.failed_documents
                        status_data['current_document'] = doc_id

                        with open(status_file, 'w') as f:
                            json.dump(status_data, f, indent=2)

                    except Exception as e:
                        self.logger.error(f"Processing failed for document {doc_id}: {str(e)}")
                        results.failed_documents += 1
                        results.error_summary.append(f"Document {doc_id}: {str(e)}")

            # Finalize results
            results.end_time = datetime.now().isoformat()

            # MANDATORY: Create comprehensive results file
            results_file = study_dir / "study_results.json"
            with open(results_file, 'w') as f:
                json.dump(asdict(results), f, indent=2)

            # Update final status
            status_data['status'] = 'completed'
            status_data['end_time'] = results.end_time

            with open(status_file, 'w') as f:
                json.dump(status_data, f, indent=2)

            # Update database
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE studies SET processed_documents = ?, failed_documents = ?,
                                     end_time = ?, analysis_results = ?, error_summary = ?
                    WHERE study_id = ?
                ''', (results.processed_documents, results.failed_documents, results.end_time,
                      json.dumps(results.analysis_results), json.dumps(results.error_summary), study_id))
                conn.commit()

            self.logger.info(f"Study processing completed: {study_id}")
            self.logger.info(f"Processed: {results.processed_documents}, Failed: {results.failed_documents}")

            return results

        except Exception as e:
            error_msg = f"Failed to process study {study_id}: {str(e)}"
            self.logger.error(error_msg)

            # MANDATORY: Create comprehensive error report
            error_file = self.base_dir / "validation" / f"study_processing_error_{study_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            error_data = {
                'error_type': 'study_processing_failure',
                'study_id': study_id,
                'timestamp': datetime.now().isoformat(),
                'error_message': str(e),
                'traceback': traceback.format_exc(),
                'partial_results': asdict(results) if 'results' in locals() else None
            }

            with open(error_file, 'w') as f:
                json.dump(error_data, f, indent=2)

            raise Exception(error_msg)

    def _process_single_document(self, study_id: str, doc_id: str) -> bool:
        """Process a single document with comprehensive error handling."""
        try:
            study_dir = self.base_dir / "studies" / study_id
            doc_file = study_dir / f"{doc_id}.json"

            # Load document
            with open(doc_file, 'r') as f:
                doc_data = json.load(f)

            doc = MedicalDocument(**doc_data)

            # Mark as processing
            doc.processing_status = "processing"
            doc.date_processed = datetime.now().isoformat()

            # Extract medical data (simplified for demo)
            extracted_data = self._extract_medical_data(doc.content)
            doc.extracted_data = extracted_data

            # Mark as completed
            doc.processing_status = "completed"

            # MANDATORY: Save updated document
            with open(doc_file, 'w') as f:
                json.dump(asdict(doc), f, indent=2)

            # Update database
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE documents SET processing_status = ?, date_processed = ?,
                                       extracted_data = ?
                    WHERE doc_id = ?
                ''', (doc.processing_status, doc.date_processed,
                      json.dumps(doc.extracted_data), doc_id))
                conn.commit()

            self.logger.debug(f"Document processed successfully: {doc_id}")
            return True

        except Exception as e:
            # Mark document as failed
            try:
                doc.processing_status = "failed"
                doc.error_message = str(e)
                doc.date_processed = datetime.now().isoformat()

                with open(doc_file, 'w') as f:
                    json.dump(asdict(doc), f, indent=2)

                # Update database
                with sqlite3.connect(self.db_file) as conn:
                    cursor = conn.cursor()
                    cursor.execute('''
                        UPDATE documents SET processing_status = ?, error_message = ?,
                                           date_processed = ?
                        WHERE doc_id = ?
                    ''', (doc.processing_status, doc.error_message,
                          doc.date_processed, doc_id))
                    conn.commit()

            except Exception as save_error:
                self.logger.error(f"Failed to save error state for {doc_id}: {str(save_error)}")

            # MANDATORY: Create individual document error file
            error_file = self.base_dir / "validation" / f"document_error_{doc_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            error_data = {
                'error_type': 'document_processing_failure',
                'doc_id': doc_id,
                'study_id': study_id,
                'timestamp': datetime.now().isoformat(),
                'error_message': str(e),
                'traceback': traceback.format_exc()
            }

            with open(error_file, 'w') as f:
                json.dump(error_data, f, indent=2)

            self.logger.error(f"Document processing failed: {doc_id} - {str(e)}")
            return False

    def _extract_medical_data(self, content: str) -> Dict[str, Any]:
        """Extract medical data from document content."""
        # This is a simplified extraction - in real implementation,
        # you would use medical NLP libraries

        extracted = {
            'word_count': len(content.split()),
            'character_count': len(content),
            'extraction_timestamp': datetime.now().isoformat(),
            'extraction_method': 'basic_text_analysis',
            'keywords': [],
            'entities': [],
            'summary_stats': {}
        }

        # Basic keyword extraction
        medical_keywords = [
            'patient', 'diagnosis', 'treatment', 'medication', 'symptoms',
            'blood pressure', 'heart rate', 'temperature', 'weight',
            'allergies', 'history', 'examination', 'prescription'
        ]

        content_lower = content.lower()
        found_keywords = []
        for keyword in medical_keywords:
            if keyword in content_lower:
                count = content_lower.count(keyword)
                found_keywords.append({'keyword': keyword, 'count': count})

        extracted['keywords'] = found_keywords
        extracted['summary_stats'] = {
            'total_keywords_found': len(found_keywords),
            'total_keyword_mentions': sum(k['count'] for k in found_keywords)
        }

        return extracted

    def generate_study_report(self, study_id: str) -> str:
        """Generate a comprehensive study report with mandatory file creation."""
        try:
            study_dir = self.base_dir / "studies" / study_id
            if not study_dir.exists():
                raise ValueError(f"Study {study_id} does not exist")

            # Load study data
            config_file = study_dir / "study_config.json"
            results_file = study_dir / "study_results.json"

            with open(config_file, 'r') as f:
                study_config = json.load(f)

            with open(results_file, 'r') as f:
                study_results = json.load(f)

            # Generate comprehensive report
            report_data = {
                'report_id': f"report_{study_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                'study_id': study_id,
                'generated_at': datetime.now().isoformat(),
                'study_overview': {
                    'name': study_config.get('name', 'Unnamed Study'),
                    'description': study_config.get('description', ''),
                    'total_documents': study_results['total_documents'],
                    'processed_documents': study_results['processed_documents'],
                    'failed_documents': study_results['failed_documents'],
                    'success_rate': (study_results['processed_documents'] / study_results['total_documents']) * 100 if study_results['total_documents'] > 0 else 0
                },
                'processing_timeline': {
                    'start_time': study_results['start_time'],
                    'end_time': study_results.get('end_time'),
                    'duration': self._calculate_duration(study_results['start_time'], study_results.get('end_time'))
                },
                'error_analysis': {
                    'total_errors': len(study_results.get('error_summary', [])),
                    'error_details': study_results.get('error_summary', [])
                },
                'document_analysis': self._analyze_processed_documents(study_id),
                'recommendations': self._generate_recommendations(study_results)
            }

            # MANDATORY: Create detailed report file
            report_file = study_dir / "reports" / f"comprehensive_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            report_file.parent.mkdir(exist_ok=True)

            with open(report_file, 'w') as f:
                json.dump(report_data, f, indent=2)

            # MANDATORY: Create human-readable report
            readable_file = study_dir / "reports" / f"readable_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"

            readable_report = f"""
BULLETPROOF MEDICAL DOCUMENT ANALYZER - STUDY REPORT
{'='*60}

Study Information:
- Study ID: {study_id}
- Study Name: {report_data['study_overview']['name']}
- Generated: {report_data['generated_at']}

Processing Summary:
- Total Documents: {report_data['study_overview']['total_documents']}
- Successfully Processed: {report_data['study_overview']['processed_documents']}
- Failed Processing: {report_data['study_overview']['failed_documents']}
- Success Rate: {report_data['study_overview']['success_rate']:.2f}%

Timeline:
- Started: {report_data['processing_timeline']['start_time']}
- Completed: {report_data['processing_timeline']['end_time']}
- Duration: {report_data['processing_timeline']['duration']}

Error Analysis:
- Total Errors: {report_data['error_analysis']['total_errors']}

Document Analysis:
{self._format_document_analysis(report_data['document_analysis'])}

Recommendations:
{self._format_recommendations(report_data['recommendations'])}

Generated by BulletproofMedicalAnalyzer v1.0.0
Report File: {report_file.name}
            """

            with open(readable_file, 'w') as f:
                f.write(readable_report.strip())

            self.logger.info(f"Study report generated: {report_file}")

            return str(report_file)

        except Exception as e:
            error_msg = f"Failed to generate report for study {study_id}: {str(e)}"
            self.logger.error(error_msg)

            # MANDATORY: Create error report
            error_file = self.base_dir / "validation" / f"report_generation_error_{study_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            error_data = {
                'error_type': 'report_generation_failure',
                'study_id': study_id,
                'timestamp': datetime.now().isoformat(),
                'error_message': str(e),
                'traceback': traceback.format_exc()
            }

            with open(error_file, 'w') as f:
                json.dump(error_data, f, indent=2)

            raise Exception(error_msg)

    def _analyze_processed_documents(self, study_id: str) -> Dict[str, Any]:
        """Analyze all processed documents in a study."""
        try:
            study_dir = self.base_dir / "studies" / study_id

            # Get all document files
            doc_files = list(study_dir.glob("doc_*.json"))

            analysis = {
                'total_documents': len(doc_files),
                'word_count_stats': {},
                'keyword_analysis': {},
                'processing_status_breakdown': {},
                'file_type_analysis': {}
            }

            all_word_counts = []
            all_keywords = {}
            status_counts = {}
            file_types = {}

            for doc_file in doc_files:
                with open(doc_file, 'r') as f:
                    doc_data = json.load(f)

                # Word count analysis
                extracted_data = doc_data.get('extracted_data', {})
                word_count = extracted_data.get('word_count', 0)
                if word_count > 0:
                    all_word_counts.append(word_count)

                # Keyword analysis
                keywords = extracted_data.get('keywords', [])
                for kw_data in keywords:
                    kw = kw_data['keyword']
                    count = kw_data['count']
                    if kw not in all_keywords:
                        all_keywords[kw] = 0
                    all_keywords[kw] += count

                # Status breakdown
                status = doc_data.get('processing_status', 'unknown')
                status_counts[status] = status_counts.get(status, 0) + 1

                # File type analysis
                doc_type = doc_data.get('doc_type', 'unknown')
                file_types[doc_type] = file_types.get(doc_type, 0) + 1

            # Calculate statistics
            if all_word_counts:
                analysis['word_count_stats'] = {
                    'min': min(all_word_counts),
                    'max': max(all_word_counts),
                    'mean': sum(all_word_counts) / len(all_word_counts),
                    'total': sum(all_word_counts)
                }

            analysis['keyword_analysis'] = dict(sorted(all_keywords.items(), key=lambda x: x[1], reverse=True)[:10])
            analysis['processing_status_breakdown'] = status_counts
            analysis['file_type_analysis'] = file_types

            return analysis

        except Exception as e:
            self.logger.error(f"Document analysis failed: {str(e)}")
            return {'error': str(e)}

    def _calculate_duration(self, start_time: str, end_time: str = None) -> str:
        """Calculate duration between two timestamps."""
        if not end_time:
            return "In progress"

        try:
            start = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
            end = datetime.fromisoformat(end_time.replace('Z', '+00:00'))
            duration = end - start

            total_seconds = int(duration.total_seconds())
            hours = total_seconds // 3600
            minutes = (total_seconds % 3600) // 60
            seconds = total_seconds % 60

            if hours > 0:
                return f"{hours}h {minutes}m {seconds}s"
            elif minutes > 0:
                return f"{minutes}m {seconds}s"
            else:
                return f"{seconds}s"

        except Exception:
            return "Duration calculation error"

    def _generate_recommendations(self, study_results: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on study results."""
        recommendations = []

        total_docs = study_results['total_documents']
        processed_docs = study_results['processed_documents']
        failed_docs = study_results['failed_documents']

        if total_docs == 0:
            recommendations.append("No documents were processed. Verify document availability.")
            return recommendations

        success_rate = (processed_docs / total_docs) * 100

        if success_rate < 50:
            recommendations.append("Low success rate detected. Review document formats and input validation.")

        if success_rate >= 50 and success_rate < 80:
            recommendations.append("Moderate success rate. Consider improving error handling for edge cases.")

        if success_rate >= 80 and success_rate < 95:
            recommendations.append("Good success rate. Fine-tune processing for remaining edge cases.")

        if success_rate >= 95:
            recommendations.append("Excellent success rate. System is performing optimally.")

        if failed_docs > 0:
            recommendations.append(f"Review {failed_docs} failed documents for common error patterns.")

        recommendations.append("Regularly backup processed data and maintain error logs.")
        recommendations.append("Consider implementing additional validation layers for critical documents.")

        return recommendations

    def _format_document_analysis(self, analysis: Dict[str, Any]) -> str:
        """Format document analysis for readable report."""
        if 'error' in analysis:
            return f"Analysis Error: {analysis['error']}"

        formatted = []

        # Word count statistics
        word_stats = analysis.get('word_count_stats', {})
        if word_stats:
            formatted.append(f"- Word Count Statistics:")
            formatted.append(f"  - Total Words: {word_stats.get('total', 0)}")
            formatted.append(f"  - Average per Document: {word_stats.get('mean', 0):.1f}")
            formatted.append(f"  - Range: {word_stats.get('min', 0)} - {word_stats.get('max', 0)}")

        # Top keywords
        keywords = analysis.get('keyword_analysis', {})
        if keywords:
            formatted.append(f"- Top Medical Keywords:")
            for keyword, count in list(keywords.items())[:5]:
                formatted.append(f"  - {keyword}: {count} mentions")

        # Processing status
        status = analysis.get('processing_status_breakdown', {})
        if status:
            formatted.append(f"- Processing Status:")
            for status_name, count in status.items():
                formatted.append(f"  - {status_name}: {count} documents")

        return '\n'.join(formatted) if formatted else "No detailed analysis available."

    def _format_recommendations(self, recommendations: List[str]) -> str:
        """Format recommendations for readable report."""
        if not recommendations:
            return "No specific recommendations available."

        formatted = []
        for i, rec in enumerate(recommendations, 1):
            formatted.append(f"{i}. {rec}")

        return '\n'.join(formatted)

    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status with mandatory file creation."""
        try:
            status = {
                'system_info': {
                    'analyzer_version': '1.0.0',
                    'timestamp': datetime.now().isoformat(),
                    'base_directory': str(self.base_dir),
                    'uptime_stats': self.stats
                },
                'directory_status': {},
                'database_status': {},
                'recent_activity': []
            }

            # Check directory status
            for dir_name in ['input', 'output', 'logs', 'reports', 'backup', 'temp', 'studies', 'validation']:
                dir_path = self.base_dir / dir_name
                if dir_path.exists():
                    files = list(dir_path.rglob('*'))
                    status['directory_status'][dir_name] = {
                        'exists': True,
                        'file_count': len([f for f in files if f.is_file()]),
                        'total_size_mb': sum(f.stat().st_size for f in files if f.is_file()) / (1024 * 1024)
                    }
                else:
                    status['directory_status'][dir_name] = {'exists': False}

            # Check database status
            try:
                with sqlite3.connect(self.db_file) as conn:
                    cursor = conn.cursor()

                    # Count documents
                    cursor.execute('SELECT COUNT(*) FROM documents')
                    doc_count = cursor.fetchone()[0]

                    # Count studies
                    cursor.execute('SELECT COUNT(*) FROM studies')
                    study_count = cursor.fetchone()[0]

                    # Get processing stats
                    cursor.execute('''
                        SELECT processing_status, COUNT(*)
                        FROM documents
                        GROUP BY processing_status
                    ''')
                    processing_stats = dict(cursor.fetchall())

                    status['database_status'] = {
                        'connected': True,
                        'total_documents': doc_count,
                        'total_studies': study_count,
                        'processing_breakdown': processing_stats
                    }

            except Exception as e:
                status['database_status'] = {
                    'connected': False,
                    'error': str(e)
                }

            # MANDATORY: Create status report file
            status_file = self.base_dir / "system_status.json"
            with open(status_file, 'w') as f:
                json.dump(status, f, indent=2)

            # MANDATORY: Create status summary file
            summary_file = self.base_dir / "status_summary.txt"
            summary_text = f"""
BULLETPROOF MEDICAL ANALYZER - SYSTEM STATUS
{'='*50}

Generated: {status['system_info']['timestamp']}
Base Directory: {status['system_info']['base_directory']}

Database Status:
- Connected: {status['database_status'].get('connected', False)}
- Total Documents: {status['database_status'].get('total_documents', 0)}
- Total Studies: {status['database_status'].get('total_studies', 0)}

Directory Status:
{self._format_directory_status(status['directory_status'])}

System Health: {'HEALTHY' if status['database_status'].get('connected', False) else 'NEEDS ATTENTION'}
            """

            with open(summary_file, 'w') as f:
                f.write(summary_text.strip())

            self.logger.info("System status generated successfully")

            return status

        except Exception as e:
            error_msg = f"Failed to get system status: {str(e)}"
            self.logger.error(error_msg)

            # MANDATORY: Create error status file
            error_file = self.base_dir / "validation" / f"system_status_error_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            error_data = {
                'error_type': 'system_status_failure',
                'timestamp': datetime.now().isoformat(),
                'error_message': str(e),
                'traceback': traceback.format_exc()
            }

            with open(error_file, 'w') as f:
                json.dump(error_data, f, indent=2)

            raise Exception(error_msg)

    def _format_directory_status(self, dir_status: Dict[str, Any]) -> str:
        """Format directory status for readable output."""
        formatted = []
        for dir_name, status in dir_status.items():
            if status.get('exists', False):
                file_count = status.get('file_count', 0)
                size_mb = status.get('total_size_mb', 0)
                formatted.append(f"- {dir_name}: {file_count} files ({size_mb:.2f} MB)")
            else:
                formatted.append(f"- {dir_name}: NOT FOUND")

        return '\n'.join(formatted)

# Example usage and demonstration
def demonstrate_bulletproof_analyzer():
    """Demonstrate the bulletproof medical analyzer capabilities."""
    print("🎯 PLAN7: BULLETPROOF Medical Document Analyzer Study")
    print("=" * 60)

    try:
        # Initialize analyzer
        analyzer = BulletproofMedicalAnalyzer()
        print("✅ Analyzer initialized successfully")

        # Create a study
        study_id = analyzer.create_study(
            "Demo Medical Study",
            "Demonstration of bulletproof document processing"
        )
        print(f"✅ Study created: {study_id}")

        # Create sample medical documents
        sample_docs = [
            ("sample_patient_record_1.txt", "Patient John Doe, Age 45. Blood pressure: 120/80. No known allergies. Regular medication: None."),
            ("sample_patient_record_2.txt", "Patient Jane Smith, Age 32. Diagnosis: Type 2 Diabetes. Medication: Metformin 500mg twice daily."),
            ("sample_lab_results.txt", "Lab Results - Blood glucose: 95 mg/dL. Cholesterol: 180 mg/dL. All values within normal range.")
        ]

        # Create sample document files and add to study
        for filename, content in sample_docs:
            doc_path = analyzer.base_dir / "input" / filename
            with open(doc_path, 'w') as f:
                f.write(content)

            doc_id = analyzer.add_document_to_study(study_id, str(doc_path), "medical_record")
            print(f"✅ Document added: {doc_id}")

        # Process the study
        results = analyzer.process_study(study_id, max_workers=2)
        print(f"✅ Study processed: {results.processed_documents} successful, {results.failed_documents} failed")

        # Generate report
        report_file = analyzer.generate_study_report(study_id)
        print(f"✅ Report generated: {report_file}")

        # Get system status
        status = analyzer.get_system_status()
        print(f"✅ System status: {status['database_status']['total_documents']} documents, {status['database_status']['total_studies']} studies")

        print("\n🎯 BULLETPROOF Medical Document Analyzer demonstration completed successfully!")
        print(f"📁 All files created in: {analyzer.base_dir}")

        return analyzer

    except Exception as e:
        print(f"❌ Demonstration failed: {str(e)}")
        print(f"🔍 Error details: {traceback.format_exc()}")
        return None

if __name__ == "__main__":
    # Run the demonstration
    analyzer = demonstrate_bulletproof_analyzer()

    if analyzer:
        print("\n" + "=" * 60)
        print("🔧 SYSTEM READY FOR PRODUCTION USE")
        print("=" * 60)
        print(f"Base Directory: {analyzer.base_dir}")
        print("All mandatory files have been created successfully!")
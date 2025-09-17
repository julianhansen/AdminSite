#!/usr/bin/env python3
"""
🔄 PLAN8: TWO-STAGE Medical Document Research System (JSON Output)

A sophisticated two-stage system for medical document research:
Stage 1: Document Collection & Preprocessing
Stage 2: Analysis & Structured JSON Output

Features:
- Modular two-stage architecture
- Comprehensive JSON output format
- Medical entity extraction
- Research insight generation
- Error handling and validation
- Integration with existing medical analyzer
"""

import os
import sys
import json
import logging
import traceback
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Union, Any, Tuple
from dataclasses import dataclass, asdict
import hashlib
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

# Enhanced imports for medical document processing
try:
    import pandas as pd
    import numpy as np
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.cluster import KMeans
    from sklearn.metrics.pairwise import cosine_similarity
    import sqlite3
except ImportError as e:
    print(f"[WARNING] Some libraries not available: {e}")
    print("[INFO] Install with: pip install pandas numpy scikit-learn")

@dataclass
class ResearchStage:
    """Represents a research stage with metadata and results."""
    stage_id: str
    stage_name: str
    start_time: str
    end_time: Optional[str] = None
    status: str = "pending"
    input_data: Dict[str, Any] = None
    output_data: Dict[str, Any] = None
    error_message: Optional[str] = None
    processing_metrics: Dict[str, Any] = None

    def __post_init__(self):
        if self.input_data is None:
            self.input_data = {}
        if self.output_data is None:
            self.output_data = {}
        if self.processing_metrics is None:
            self.processing_metrics = {}

@dataclass
class ResearchResults:
    """Final research results with comprehensive JSON structure."""
    research_id: str
    research_name: str
    total_documents: int
    stage1_results: Dict[str, Any]
    stage2_results: Dict[str, Any]
    final_insights: Dict[str, Any]
    processing_timeline: Dict[str, str]
    error_summary: List[str] = None
    confidence_scores: Dict[str, float] = None

    def __post_init__(self):
        if self.error_summary is None:
            self.error_summary = []
        if self.confidence_scores is None:
            self.confidence_scores = {}

class TwoStageMedicalResearcher:
    """
    🔄 PLAN8: Two-Stage Medical Document Research System

    Stage 1: Document Collection & Preprocessing
    - Document discovery and validation
    - Content extraction and cleaning
    - Medical terminology detection
    - Document categorization

    Stage 2: Analysis & JSON Output
    - Medical entity extraction
    - Relationship mapping
    - Research insight generation
    - Structured JSON compilation
    """

    def __init__(self, base_dir: str = None, enable_logging: bool = True):
        """Initialize the two-stage medical researcher."""
        self.base_dir = Path(base_dir) if base_dir else Path(__file__).parent / "medical_research_data"
        self.setup_directories()
        self.setup_logging() if enable_logging else None
        self.setup_database()

        # Research processing components
        self.stage1_processor = Stage1Processor(self)
        self.stage2_processor = Stage2Processor(self)

        # Thread safety
        self._lock = threading.Lock()

        # Research statistics
        self.stats = {
            'total_researches': 0,
            'successful_completions': 0,
            'stage1_successes': 0,
            'stage2_successes': 0,
            'last_update': datetime.now().isoformat()
        }

        self.logger.info("TwoStageMedicalResearcher initialized successfully")

    def setup_directories(self):
        """Create required directories for two-stage research."""
        directories = [
            'input',
            'stage1_output',
            'stage2_output',
            'final_results',
            'logs',
            'temp',
            'validation',
            'research_cache'
        ]

        for dir_name in directories:
            dir_path = self.base_dir / dir_name
            dir_path.mkdir(parents=True, exist_ok=True)

            # Create directory tracking file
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

    def _get_directory_purpose(self, dir_name: str) -> str:
        """Get purpose description for each directory."""
        purposes = {
            'input': 'Store input medical documents for research',
            'stage1_output': 'Store Stage 1 preprocessing results',
            'stage2_output': 'Store Stage 2 analysis results',
            'final_results': 'Store final research results in JSON format',
            'logs': 'Store system logs and processing history',
            'temp': 'Store temporary processing files',
            'validation': 'Store validation results and error reports',
            'research_cache': 'Store cached research data for efficiency'
        }
        return purposes.get(dir_name, 'General purpose directory')

    def setup_logging(self):
        """Setup comprehensive logging system."""
        log_dir = self.base_dir / "logs"
        log_file = log_dir / f"medical_research_{datetime.now().strftime('%Y%m%d')}.log"

        self.logger = logging.getLogger('TwoStageMedicalResearcher')
        self.logger.setLevel(logging.DEBUG)

        detailed_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
        )

        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(detailed_formatter)

        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))

        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)

    def setup_database(self):
        """Setup SQLite database for research tracking."""
        db_file = self.base_dir / "medical_research.db"

        with sqlite3.connect(db_file) as conn:
            cursor = conn.cursor()

            # Research sessions table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS research_sessions (
                    research_id TEXT PRIMARY KEY,
                    research_name TEXT NOT NULL,
                    total_documents INTEGER,
                    stage1_status TEXT DEFAULT 'pending',
                    stage2_status TEXT DEFAULT 'pending',
                    start_time TEXT,
                    end_time TEXT,
                    results_json TEXT,
                    error_summary TEXT
                )
            ''')

            # Stages table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS processing_stages (
                    stage_id TEXT PRIMARY KEY,
                    research_id TEXT,
                    stage_name TEXT,
                    status TEXT,
                    start_time TEXT,
                    end_time TEXT,
                    input_data TEXT,
                    output_data TEXT,
                    error_message TEXT,
                    FOREIGN KEY (research_id) REFERENCES research_sessions(research_id)
                )
            ''')

            conn.commit()

        self.db_file = db_file

    def start_research(self, research_name: str, input_documents: List[str],
                      research_config: Dict[str, Any] = None) -> str:
        """Start a new two-stage medical research process."""
        research_id = f"research_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(research_name) % 10000}"

        try:
            self.logger.info(f"Starting research: {research_name}")

            if research_config is None:
                research_config = {}

            # Validate input documents
            validated_docs = []
            for doc_path in input_documents:
                doc_file = Path(doc_path)
                if doc_file.exists():
                    validated_docs.append(str(doc_file.absolute()))
                else:
                    self.logger.warning(f"Document not found: {doc_path}")

            if not validated_docs:
                raise ValueError("No valid input documents found")

            # Create research session record
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO research_sessions
                    (research_id, research_name, total_documents, start_time)
                    VALUES (?, ?, ?, ?)
                ''', (research_id, research_name, len(validated_docs), datetime.now().isoformat()))
                conn.commit()

            # Create research configuration file
            config_file = self.base_dir / f"research_config_{research_id}.json"
            config_data = {
                'research_id': research_id,
                'research_name': research_name,
                'input_documents': validated_docs,
                'research_config': research_config,
                'created': datetime.now().isoformat(),
                'status': 'initialized'
            }

            with open(config_file, 'w') as f:
                json.dump(config_data, f, indent=2)

            self.logger.info(f"Research initialized: {research_id}")
            return research_id

        except Exception as e:
            error_msg = f"Failed to start research '{research_name}': {str(e)}"
            self.logger.error(error_msg)

            # Create error report
            error_file = self.base_dir / "validation" / f"research_start_error_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            error_data = {
                'error_type': 'research_initialization_failure',
                'research_name': research_name,
                'timestamp': datetime.now().isoformat(),
                'error_message': str(e),
                'traceback': traceback.format_exc()
            }

            with open(error_file, 'w') as f:
                json.dump(error_data, f, indent=2)

            raise Exception(error_msg)

    def execute_research(self, research_id: str) -> ResearchResults:
        """Execute both stages of the research process."""
        try:
            self.logger.info(f"Executing two-stage research: {research_id}")

            # Load research configuration
            config_file = self.base_dir / f"research_config_{research_id}.json"
            with open(config_file, 'r') as f:
                config = json.load(f)

            # Execute Stage 1: Document Collection & Preprocessing
            self.logger.info("🔄 Starting Stage 1: Document Collection & Preprocessing")
            stage1_results = self.stage1_processor.process(research_id, config)

            # Execute Stage 2: Analysis & JSON Output
            self.logger.info("🔄 Starting Stage 2: Analysis & JSON Output")
            stage2_results = self.stage2_processor.process(research_id, stage1_results)

            # Compile final results
            final_results = ResearchResults(
                research_id=research_id,
                research_name=config['research_name'],
                total_documents=len(config['input_documents']),
                stage1_results=stage1_results,
                stage2_results=stage2_results,
                final_insights=self._generate_final_insights(stage1_results, stage2_results),
                processing_timeline={
                    'research_start': config['created'],
                    'stage1_completion': stage1_results.get('completion_time', ''),
                    'stage2_completion': stage2_results.get('completion_time', ''),
                    'final_completion': datetime.now().isoformat()
                }
            )

            # Save final results as JSON
            results_file = self.base_dir / "final_results" / f"{research_id}_complete_results.json"
            with open(results_file, 'w') as f:
                json.dump(asdict(final_results), f, indent=2)

            # Update database
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE research_sessions
                    SET end_time = ?, results_json = ?, stage1_status = 'completed', stage2_status = 'completed'
                    WHERE research_id = ?
                ''', (datetime.now().isoformat(), str(results_file), research_id))
                conn.commit()

            self.logger.info(f"Research completed successfully: {research_id}")
            self.stats['successful_completions'] += 1

            return final_results

        except Exception as e:
            error_msg = f"Research execution failed for {research_id}: {str(e)}"
            self.logger.error(error_msg)
            self.logger.error(f"Traceback: {traceback.format_exc()}")

            # Create comprehensive error report
            error_file = self.base_dir / "validation" / f"research_execution_error_{research_id}.json"
            error_data = {
                'error_type': 'research_execution_failure',
                'research_id': research_id,
                'timestamp': datetime.now().isoformat(),
                'error_message': str(e),
                'traceback': traceback.format_exc()
            }

            with open(error_file, 'w') as f:
                json.dump(error_data, f, indent=2)

            raise Exception(error_msg)

    def _generate_final_insights(self, stage1_results: Dict[str, Any],
                               stage2_results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate comprehensive final insights from both stages."""
        insights = {
            'document_analysis_summary': {
                'total_documents_processed': stage1_results.get('documents_processed', 0),
                'content_extraction_success_rate': stage1_results.get('success_rate', 0.0),
                'medical_terminology_density': stage1_results.get('medical_density', 0.0)
            },
            'medical_entity_insights': stage2_results.get('entity_analysis', {}),
            'research_findings': stage2_results.get('research_insights', {}),
            'confidence_assessment': {
                'overall_confidence': self._calculate_overall_confidence(stage1_results, stage2_results),
                'data_quality_score': stage1_results.get('data_quality_score', 0.0),
                'analysis_completeness': stage2_results.get('analysis_completeness', 0.0)
            },
            'recommendations': self._generate_recommendations(stage1_results, stage2_results)
        }

        return insights

    def _calculate_overall_confidence(self, stage1_results: Dict[str, Any],
                                    stage2_results: Dict[str, Any]) -> float:
        """Calculate overall confidence score for the research."""
        stage1_confidence = stage1_results.get('confidence_score', 0.5)
        stage2_confidence = stage2_results.get('confidence_score', 0.5)

        # Weighted average with stage2 having higher weight for analysis quality
        overall_confidence = (stage1_confidence * 0.4) + (stage2_confidence * 0.6)
        return round(overall_confidence, 3)

    def _generate_recommendations(self, stage1_results: Dict[str, Any],
                                stage2_results: Dict[str, Any]) -> List[str]:
        """Generate actionable recommendations based on research results."""
        recommendations = []

        # Stage 1 based recommendations
        success_rate = stage1_results.get('success_rate', 0.0)
        if success_rate < 0.8:
            recommendations.append("Consider improving document preprocessing quality")

        # Stage 2 based recommendations
        entity_count = len(stage2_results.get('extracted_entities', []))
        if entity_count < 10:
            recommendations.append("Expand medical entity extraction vocabulary")

        # General recommendations
        recommendations.extend([
            "Review and validate key medical findings",
            "Consider additional data sources for comprehensive analysis",
            "Implement regular research quality assessments"
        ])

        return recommendations

class Stage1Processor:
    """Stage 1: Document Collection & Preprocessing"""

    def __init__(self, parent_researcher):
        self.parent = parent_researcher
        self.logger = parent_researcher.logger

    def process(self, research_id: str, config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute Stage 1 processing."""
        stage_start = datetime.now()

        try:
            self.logger.info("🔄 Stage 1: Processing documents for collection and preprocessing")

            input_documents = config['input_documents']
            processed_documents = []
            extraction_metrics = {
                'total_documents': len(input_documents),
                'successful_extractions': 0,
                'failed_extractions': 0,
                'total_content_size': 0,
                'medical_keywords_found': 0
            }

            # Process each document
            for i, doc_path in enumerate(input_documents):
                try:
                    doc_result = self._process_single_document(doc_path, i)
                    processed_documents.append(doc_result)
                    extraction_metrics['successful_extractions'] += 1
                    extraction_metrics['total_content_size'] += len(doc_result.get('content', ''))
                    extraction_metrics['medical_keywords_found'] += len(doc_result.get('medical_keywords', []))

                except Exception as e:
                    self.logger.error(f"Failed to process document {doc_path}: {str(e)}")
                    extraction_metrics['failed_extractions'] += 1

            # Calculate metrics
            success_rate = extraction_metrics['successful_extractions'] / extraction_metrics['total_documents']
            medical_density = extraction_metrics['medical_keywords_found'] / max(extraction_metrics['total_content_size'], 1) * 1000

            # Prepare Stage 1 results
            stage1_results = {
                'stage_name': 'Document Collection & Preprocessing',
                'research_id': research_id,
                'processing_start': stage_start.isoformat(),
                'completion_time': datetime.now().isoformat(),
                'documents_processed': extraction_metrics['successful_extractions'],
                'documents_failed': extraction_metrics['failed_extractions'],
                'success_rate': round(success_rate, 3),
                'medical_density': round(medical_density, 3),
                'processed_documents': processed_documents,
                'extraction_metrics': extraction_metrics,
                'confidence_score': min(success_rate * 1.2, 1.0),  # Boost confidence slightly
                'data_quality_score': self._assess_data_quality(processed_documents)
            }

            # Save Stage 1 results
            stage1_file = self.parent.base_dir / "stage1_output" / f"{research_id}_stage1_results.json"
            with open(stage1_file, 'w') as f:
                json.dump(stage1_results, f, indent=2)

            self.logger.info(f"Stage 1 completed: {extraction_metrics['successful_extractions']}/{extraction_metrics['total_documents']} documents processed")
            return stage1_results

        except Exception as e:
            self.logger.error(f"Stage 1 processing failed: {str(e)}")
            raise

    def _process_single_document(self, doc_path: str, doc_index: int) -> Dict[str, Any]:
        """Process a single document in Stage 1."""
        try:
            # Read document content
            with open(doc_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except UnicodeDecodeError:
            with open(doc_path, 'r', encoding='latin-1') as f:
                content = f.read()

        # Extract basic information
        doc_info = {
            'document_id': f"doc_{doc_index:03d}",
            'file_path': doc_path,
            'file_name': Path(doc_path).name,
            'content': content,
            'content_length': len(content),
            'word_count': len(content.split()),
            'medical_keywords': self._extract_medical_keywords(content),
            'document_type': self._classify_document_type(content),
            'processing_timestamp': datetime.now().isoformat(),
            'content_hash': hashlib.sha256(content.encode()).hexdigest()[:16]
        }

        return doc_info

    def _extract_medical_keywords(self, content: str) -> List[Dict[str, Any]]:
        """Extract medical keywords from content."""
        medical_keywords = [
            'patient', 'diagnosis', 'treatment', 'medication', 'symptoms', 'disease',
            'blood pressure', 'heart rate', 'temperature', 'weight', 'height',
            'allergies', 'history', 'examination', 'prescription', 'therapy',
            'surgery', 'procedure', 'hospital', 'clinic', 'doctor', 'physician',
            'nurse', 'medical', 'health', 'condition', 'chronic', 'acute',
            'laboratory', 'test', 'result', 'normal', 'abnormal', 'positive', 'negative'
        ]

        content_lower = content.lower()
        found_keywords = []

        for keyword in medical_keywords:
            count = content_lower.count(keyword)
            if count > 0:
                found_keywords.append({
                    'keyword': keyword,
                    'count': count,
                    'relevance_score': min(count / 10.0, 1.0)
                })

        return sorted(found_keywords, key=lambda x: x['count'], reverse=True)

    def _classify_document_type(self, content: str) -> str:
        """Classify the type of medical document."""
        content_lower = content.lower()

        type_indicators = {
            'patient_record': ['patient', 'medical record', 'history', 'vital signs'],
            'lab_results': ['laboratory', 'test results', 'blood', 'normal', 'abnormal'],
            'prescription': ['prescription', 'medication', 'dosage', 'refill'],
            'progress_note': ['progress', 'follow-up', 'assessment', 'plan'],
            'radiology_report': ['radiology', 'x-ray', 'ct scan', 'mri', 'ultrasound'],
            'discharge_summary': ['discharge', 'summary', 'admission', 'hospital']
        }

        max_score = 0
        best_type = 'general_medical'

        for doc_type, indicators in type_indicators.items():
            score = sum(1 for indicator in indicators if indicator in content_lower)
            if score > max_score:
                max_score = score
                best_type = doc_type

        return best_type

    def _assess_data_quality(self, processed_documents: List[Dict[str, Any]]) -> float:
        """Assess overall data quality of processed documents."""
        if not processed_documents:
            return 0.0

        quality_metrics = []

        for doc in processed_documents:
            # Content completeness
            content_score = min(doc.get('word_count', 0) / 100.0, 1.0)

            # Medical relevance
            medical_score = min(len(doc.get('medical_keywords', [])) / 5.0, 1.0)

            # Document type clarity
            type_score = 1.0 if doc.get('document_type') != 'general_medical' else 0.5

            doc_quality = (content_score + medical_score + type_score) / 3.0
            quality_metrics.append(doc_quality)

        return round(sum(quality_metrics) / len(quality_metrics), 3)

class Stage2Processor:
    """Stage 2: Analysis & JSON Output"""

    def __init__(self, parent_researcher):
        self.parent = parent_researcher
        self.logger = parent_researcher.logger

    def process(self, research_id: str, stage1_results: Dict[str, Any]) -> Dict[str, Any]:
        """Execute Stage 2 processing."""
        stage_start = datetime.now()

        try:
            self.logger.info("🔄 Stage 2: Analyzing documents and generating structured output")

            processed_docs = stage1_results.get('processed_documents', [])

            # Extract medical entities
            entity_analysis = self._extract_medical_entities(processed_docs)

            # Analyze relationships
            relationship_analysis = self._analyze_relationships(processed_docs)

            # Generate research insights
            research_insights = self._generate_research_insights(processed_docs, entity_analysis)

            # Calculate analysis completeness
            analysis_completeness = self._calculate_analysis_completeness(
                entity_analysis, relationship_analysis, research_insights
            )

            # Prepare Stage 2 results
            stage2_results = {
                'stage_name': 'Analysis & JSON Output',
                'research_id': research_id,
                'processing_start': stage_start.isoformat(),
                'completion_time': datetime.now().isoformat(),
                'extracted_entities': entity_analysis,
                'relationship_analysis': relationship_analysis,
                'research_insights': research_insights,
                'analysis_completeness': analysis_completeness,
                'confidence_score': self._calculate_stage2_confidence(entity_analysis, research_insights),
                'output_format': 'structured_json',
                'processing_statistics': {
                    'entities_extracted': len(entity_analysis.get('entities', [])),
                    'relationships_identified': len(relationship_analysis.get('relationships', [])),
                    'insights_generated': len(research_insights.get('key_findings', []))
                }
            }

            # Save Stage 2 results
            stage2_file = self.parent.base_dir / "stage2_output" / f"{research_id}_stage2_results.json"
            with open(stage2_file, 'w') as f:
                json.dump(stage2_results, f, indent=2)

            self.logger.info("Stage 2 completed: Analysis and JSON output generated")
            return stage2_results

        except Exception as e:
            self.logger.error(f"Stage 2 processing failed: {str(e)}")
            raise

    def _extract_medical_entities(self, processed_docs: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Extract and categorize medical entities from processed documents."""
        entities = {
            'patients': [],
            'conditions': [],
            'medications': [],
            'procedures': [],
            'measurements': [],
            'healthcare_providers': []
        }

        # Common medical entity patterns
        entity_patterns = {
            'conditions': ['diabetes', 'hypertension', 'pneumonia', 'infection', 'cancer', 'disease'],
            'medications': ['metformin', 'lisinopril', 'atorvastatin', 'aspirin', 'insulin'],
            'procedures': ['surgery', 'biopsy', 'ultrasound', 'x-ray', 'ct scan', 'mri'],
            'measurements': ['blood pressure', 'heart rate', 'temperature', 'weight', 'glucose']
        }

        for doc in processed_docs:
            content = doc.get('content', '').lower()

            # Extract entities by category
            for category, patterns in entity_patterns.items():
                for pattern in patterns:
                    if pattern in content:
                        entities[category].append({
                            'entity': pattern,
                            'document_id': doc.get('document_id'),
                            'context': self._extract_context(content, pattern),
                            'confidence': 0.8
                        })

        # Remove duplicates and sort by confidence
        for category in entities:
            seen = set()
            unique_entities = []
            for entity in entities[category]:
                key = (entity['entity'], entity['document_id'])
                if key not in seen:
                    seen.add(key)
                    unique_entities.append(entity)
            entities[category] = sorted(unique_entities, key=lambda x: x['confidence'], reverse=True)

        return {
            'entities': entities,
            'extraction_summary': {
                'total_entities': sum(len(entities[cat]) for cat in entities),
                'categories_found': len([cat for cat in entities if entities[cat]]),
                'extraction_method': 'pattern_matching_with_context'
            }
        }

    def _extract_context(self, content: str, entity: str, context_window: int = 50) -> str:
        """Extract context around a found entity."""
        try:
            index = content.find(entity)
            if index == -1:
                return ""

            start = max(0, index - context_window)
            end = min(len(content), index + len(entity) + context_window)
            context = content[start:end].strip()

            return context
        except Exception:
            return ""

    def _analyze_relationships(self, processed_docs: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze relationships between medical entities."""
        relationships = []

        # Simple relationship patterns
        relationship_patterns = [
            ('patient', 'diagnosed with', 'condition'),
            ('patient', 'prescribed', 'medication'),
            ('patient', 'underwent', 'procedure'),
            ('medication', 'treats', 'condition')
        ]

        for doc in processed_docs:
            content = doc.get('content', '').lower()
            doc_id = doc.get('document_id')

            for subject, predicate, object_type in relationship_patterns:
                # This is a simplified relationship extraction
                if subject in content and predicate in content:
                    relationships.append({
                        'subject': subject,
                        'predicate': predicate,
                        'object': object_type,
                        'document_id': doc_id,
                        'confidence': 0.6,
                        'evidence': f"Found '{subject}' and '{predicate}' in document"
                    })

        return {
            'relationships': relationships,
            'relationship_summary': {
                'total_relationships': len(relationships),
                'unique_predicates': len(set(r['predicate'] for r in relationships)),
                'analysis_method': 'pattern_based_extraction'
            }
        }

    def _generate_research_insights(self, processed_docs: List[Dict[str, Any]],
                                  entity_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Generate research insights from the analyzed documents."""
        insights = {
            'key_findings': [],
            'document_distribution': {},
            'medical_focus_areas': {},
            'quality_assessment': {}
        }

        # Analyze document distribution by type
        doc_types = {}
        for doc in processed_docs:
            doc_type = doc.get('document_type', 'unknown')
            doc_types[doc_type] = doc_types.get(doc_type, 0) + 1

        insights['document_distribution'] = doc_types

        # Analyze medical focus areas
        entities = entity_analysis.get('entities', {})
        for category, entity_list in entities.items():
            if entity_list:
                insights['medical_focus_areas'][category] = {
                    'count': len(entity_list),
                    'top_entities': [e['entity'] for e in entity_list[:3]]
                }

        # Generate key findings
        total_docs = len(processed_docs)
        total_entities = sum(len(entities[cat]) for cat in entities)

        insights['key_findings'] = [
            f"Analyzed {total_docs} medical documents across {len(doc_types)} document types",
            f"Extracted {total_entities} medical entities across {len(entities)} categories",
            f"Most common document type: {max(doc_types, key=doc_types.get) if doc_types else 'unknown'}",
            f"Primary medical focus: {self._identify_primary_focus(entities)}"
        ]

        # Quality assessment
        avg_word_count = sum(doc.get('word_count', 0) for doc in processed_docs) / max(len(processed_docs), 1)
        avg_medical_keywords = sum(len(doc.get('medical_keywords', [])) for doc in processed_docs) / max(len(processed_docs), 1)

        insights['quality_assessment'] = {
            'average_document_length': round(avg_word_count, 1),
            'average_medical_keywords': round(avg_medical_keywords, 1),
            'content_richness_score': min((avg_word_count / 100) * (avg_medical_keywords / 10), 1.0)
        }

        return insights

    def _identify_primary_focus(self, entities: Dict[str, List]) -> str:
        """Identify the primary medical focus area."""
        if not entities:
            return "General medical documentation"

        focus_counts = {category: len(entity_list) for category, entity_list in entities.items()}
        primary_category = max(focus_counts, key=focus_counts.get)

        focus_mapping = {
            'conditions': 'Disease and condition management',
            'medications': 'Pharmaceutical therapy',
            'procedures': 'Medical procedures and interventions',
            'measurements': 'Clinical measurements and monitoring',
            'patients': 'Patient care and management',
            'healthcare_providers': 'Healthcare service delivery'
        }

        return focus_mapping.get(primary_category, f"{primary_category.title()} focused care")

    def _calculate_analysis_completeness(self, entity_analysis: Dict[str, Any],
                                       relationship_analysis: Dict[str, Any],
                                       research_insights: Dict[str, Any]) -> float:
        """Calculate how complete the analysis is."""
        completeness_factors = []

        # Entity extraction completeness
        entities_found = len(entity_analysis.get('entities', {}).get('conditions', []))
        entity_completeness = min(entities_found / 5.0, 1.0)  # Expect at least 5 entities
        completeness_factors.append(entity_completeness)

        # Relationship analysis completeness
        relationships_found = len(relationship_analysis.get('relationships', []))
        relationship_completeness = min(relationships_found / 3.0, 1.0)  # Expect at least 3 relationships
        completeness_factors.append(relationship_completeness)

        # Insights completeness
        findings_count = len(research_insights.get('key_findings', []))
        insights_completeness = min(findings_count / 4.0, 1.0)  # Expect at least 4 findings
        completeness_factors.append(insights_completeness)

        return round(sum(completeness_factors) / len(completeness_factors), 3)

    def _calculate_stage2_confidence(self, entity_analysis: Dict[str, Any],
                                   research_insights: Dict[str, Any]) -> float:
        """Calculate confidence score for Stage 2 analysis."""
        entity_count = len(entity_analysis.get('entities', {}).get('conditions', []))
        insights_count = len(research_insights.get('key_findings', []))

        # Base confidence on amount and quality of extracted information
        entity_confidence = min(entity_count / 10.0, 1.0)
        insights_confidence = min(insights_count / 5.0, 1.0)

        overall_confidence = (entity_confidence + insights_confidence) / 2.0
        return round(overall_confidence, 3)

# Example usage and demonstration
def demonstrate_two_stage_research():
    """Demonstrate the two-stage medical research system."""
    print("PLAN8: TWO-STAGE Medical Document Research System")
    print("=" * 70)

    try:
        # Initialize the researcher
        researcher = TwoStageMedicalResearcher()
        print("[SUCCESS] Two-stage medical researcher initialized")

        # Create sample medical documents if they don't exist
        sample_docs = []
        input_dir = researcher.base_dir / "input"

        # Sample documents with medical content
        sample_files = [
            ("sample_patient_record.txt", """
Patient: John Doe, Age 45
Diagnosis: Type 2 Diabetes Mellitus
Current Medications: Metformin 500mg twice daily
Blood pressure: 130/85 mmHg
Last HbA1c: 7.2%
Allergies: None known
"""),
            ("sample_lab_results.txt", """
Laboratory Results for Jane Smith
Glucose: 95 mg/dL (Normal: 70-100)
Cholesterol: 200 mg/dL
Blood pressure: 120/80 mmHg
All values within normal range
""")
        ]

        for filename, content in sample_files:
            file_path = input_dir / filename
            with open(file_path, 'w') as f:
                f.write(content.strip())
            sample_docs.append(str(file_path))

        print(f"📄 Created {len(sample_docs)} sample medical documents")

        # Start research
        research_id = researcher.start_research(
            "PLAN8 Two-Stage Medical Analysis Demo",
            sample_docs,
            {"analysis_depth": "comprehensive", "output_format": "structured_json"}
        )
        print(f"🔬 Research started: {research_id}")

        # Execute two-stage research
        results = researcher.execute_research(research_id)
        print(f"✅ Two-stage research completed successfully!")

        # Display results summary
        print("\n📊 RESEARCH RESULTS SUMMARY:")
        print(f"  📄 Documents Processed: {results.total_documents}")
        print(f"  📈 Stage 1 Success Rate: {results.stage1_results.get('success_rate', 0):.1%}")
        print(f"  🎯 Stage 2 Confidence: {results.stage2_results.get('confidence_score', 0):.1%}")
        print(f"  🔍 Entities Extracted: {len(results.stage2_results.get('extracted_entities', {}).get('entities', {}).get('conditions', []))}")
        print(f"  💡 Key Findings: {len(results.final_insights.get('research_findings', {}).get('key_findings', []))}")

        print(f"\n📁 Final Results JSON: {researcher.base_dir}/final_results/{research_id}_complete_results.json")

        return researcher, results

    except Exception as e:
        print(f"❌ Demonstration failed: {str(e)}")
        print(f"🔍 Error details: {traceback.format_exc()}")
        return None, None

if __name__ == "__main__":
    demonstrate_two_stage_research()
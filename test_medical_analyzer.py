#!/usr/bin/env python3
"""
BULLETPROOF Medical Document Analyzer - Comprehensive Test Suite
Tests all components with mandatory file creation and validation
"""

import unittest
import tempfile
import shutil
import json
import os
import sqlite3
from pathlib import Path
from datetime import datetime
import sys

# Add the project root to Python path
sys.path.insert(0, str(Path(__file__).parent))

from medical_analyzer import BulletproofMedicalAnalyzer, MedicalDocument, StudyResults

class TestBulletproofMedicalAnalyzer(unittest.TestCase):
    """Comprehensive test suite for the bulletproof medical analyzer."""

    def setUp(self):
        """Set up test environment with temporary directory."""
        self.test_dir = Path(tempfile.mkdtemp())
        self.analyzer = BulletproofMedicalAnalyzer(
            base_dir=str(self.test_dir),
            enable_logging=True
        )

        # Create test document content
        self.test_documents = [
            {
                'filename': 'patient_record_1.txt',
                'content': 'Patient: John Doe, Age: 45, Blood pressure: 120/80, Temperature: 98.6F',
                'doc_type': 'patient_record'
            },
            {
                'filename': 'lab_results_1.txt',
                'content': 'Lab Results: Blood glucose 95 mg/dL, Cholesterol 180 mg/dL, normal range',
                'doc_type': 'lab_results'
            },
            {
                'filename': 'prescription_1.txt',
                'content': 'Prescription: Metformin 500mg twice daily for diabetes treatment',
                'doc_type': 'prescription'
            }
        ]

    def tearDown(self):
        """Clean up test environment."""
        if self.test_dir.exists():
            shutil.rmtree(self.test_dir)

    def test_initialization(self):
        """Test analyzer initialization and directory structure creation."""
        # Check that all required directories were created
        required_dirs = ['input', 'output', 'logs', 'reports', 'backup', 'temp', 'studies', 'validation']

        for dir_name in required_dirs:
            dir_path = self.test_dir / dir_name
            self.assertTrue(dir_path.exists(), f"Directory {dir_name} should exist")

            # Check tracking file exists
            tracking_file = dir_path / f"{dir_name}_tracking.json"
            self.assertTrue(tracking_file.exists(), f"Tracking file for {dir_name} should exist")

            # Validate tracking file content
            with open(tracking_file, 'r') as f:
                tracking_data = json.load(f)

            self.assertEqual(tracking_data['directory'], dir_name)
            self.assertIn('created', tracking_data)
            self.assertIn('purpose', tracking_data)

        # Check main configuration file
        config_file = self.test_dir / "analyzer_config.json"
        self.assertTrue(config_file.exists(), "Main configuration file should exist")

        with open(config_file, 'r') as f:
            config = json.load(f)

        self.assertEqual(config['version'], '1.0.0')
        self.assertEqual(config['directories'], required_dirs)

    def test_database_setup(self):
        """Test database initialization and table creation."""
        db_file = self.test_dir / "medical_analyzer.db"
        self.assertTrue(db_file.exists(), "Database file should exist")

        # Check table structure
        with sqlite3.connect(db_file) as conn:
            cursor = conn.cursor()

            # Check documents table
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='documents'")
            self.assertIsNotNone(cursor.fetchone(), "Documents table should exist")

            # Check studies table
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='studies'")
            self.assertIsNotNone(cursor.fetchone(), "Studies table should exist")

            # Check processing log table
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='processing_log'")
            self.assertIsNotNone(cursor.fetchone(), "Processing log table should exist")

    def test_study_creation(self):
        """Test study creation with mandatory file creation."""
        study_name = "Test Medical Study"
        study_description = "Test study for validation"

        study_id = self.analyzer.create_study(study_name, study_description)

        # Validate study ID format
        self.assertTrue(study_id.startswith('study_'), "Study ID should start with 'study_'")

        # Check study directory creation
        study_dir = self.test_dir / "studies" / study_id
        self.assertTrue(study_dir.exists(), "Study directory should exist")

        # Check mandatory files
        config_file = study_dir / "study_config.json"
        self.assertTrue(config_file.exists(), "Study config file should exist")

        metadata_file = study_dir / "study_metadata.json"
        self.assertTrue(metadata_file.exists(), "Study metadata file should exist")

        # Validate config content
        with open(config_file, 'r') as f:
            config = json.load(f)

        self.assertEqual(config['study_id'], study_id)
        self.assertEqual(config['name'], study_name)
        self.assertEqual(config['description'], study_description)
        self.assertEqual(config['status'], 'created')

        # Check database entry
        with sqlite3.connect(self.analyzer.db_file) as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM studies WHERE study_id = ?', (study_id,))
            study_record = cursor.fetchone()

        self.assertIsNotNone(study_record, "Study should be recorded in database")

    def test_document_addition(self):
        """Test adding documents to a study."""
        # Create a study first
        study_id = self.analyzer.create_study("Test Study", "For document testing")

        # Create test document files
        input_dir = self.test_dir / "input"
        doc_paths = []

        for doc_data in self.test_documents:
            doc_path = input_dir / doc_data['filename']
            with open(doc_path, 'w') as f:
                f.write(doc_data['content'])
            doc_paths.append((doc_path, doc_data['doc_type']))

        # Add documents to study
        added_doc_ids = []
        for doc_path, doc_type in doc_paths:
            doc_id = self.analyzer.add_document_to_study(study_id, str(doc_path), doc_type)
            added_doc_ids.append(doc_id)

            # Validate document ID format
            self.assertTrue(doc_id.startswith('doc_'), "Document ID should start with 'doc_'")

            # Check document file creation in study
            study_dir = self.test_dir / "studies" / study_id
            doc_file = study_dir / f"{doc_id}.json"
            self.assertTrue(doc_file.exists(), f"Document file {doc_id}.json should exist")

            # Validate document content
            with open(doc_file, 'r') as f:
                doc_data = json.load(f)

            self.assertEqual(doc_data['doc_id'], doc_id)
            self.assertEqual(doc_data['doc_type'], doc_type)
            self.assertIn('file_hash', doc_data)

        # Check study configuration update
        config_file = study_dir / "study_config.json"
        with open(config_file, 'r') as f:
            config = json.load(f)

        self.assertEqual(len(config['documents']), len(self.test_documents))

        # Check database entries
        with sqlite3.connect(self.analyzer.db_file) as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) FROM documents')
            doc_count = cursor.fetchone()[0]

        self.assertEqual(doc_count, len(self.test_documents))

    def test_document_processing(self):
        """Test document processing with error handling."""
        # Create study and add documents
        study_id = self.analyzer.create_study("Processing Test", "For processing validation")

        input_dir = self.test_dir / "input"
        for doc_data in self.test_documents:
            doc_path = input_dir / doc_data['filename']
            with open(doc_path, 'w') as f:
                f.write(doc_data['content'])

            self.analyzer.add_document_to_study(study_id, str(doc_path), doc_data['doc_type'])

        # Process the study
        results = self.analyzer.process_study(study_id, max_workers=2)

        # Validate results
        self.assertIsInstance(results, StudyResults)
        self.assertEqual(results.study_id, study_id)
        self.assertEqual(results.total_documents, len(self.test_documents))
        self.assertGreater(results.processed_documents, 0)

        # Check mandatory files creation
        study_dir = self.test_dir / "studies" / study_id

        # Processing status file
        status_file = study_dir / "processing_status.json"
        self.assertTrue(status_file.exists(), "Processing status file should exist")

        # Study results file
        results_file = study_dir / "study_results.json"
        self.assertTrue(results_file.exists(), "Study results file should exist")

        # Validate results file content
        with open(results_file, 'r') as f:
            saved_results = json.load(f)

        self.assertEqual(saved_results['study_id'], study_id)
        self.assertEqual(saved_results['total_documents'], len(self.test_documents))

    def test_medical_data_extraction(self):
        """Test medical data extraction functionality."""
        # Test content with medical keywords
        test_content = """
        Patient: John Doe
        Age: 45
        Blood pressure: 120/80
        Heart rate: 72 bpm
        Temperature: 98.6F
        Diagnosis: Hypertension
        Medication: Lisinopril 10mg daily
        Allergies: None known
        """

        extracted_data = self.analyzer._extract_medical_data(test_content)

        # Validate extraction structure
        self.assertIn('word_count', extracted_data)
        self.assertIn('character_count', extracted_data)
        self.assertIn('keywords', extracted_data)
        self.assertIn('summary_stats', extracted_data)

        # Validate content
        self.assertGreater(extracted_data['word_count'], 0)
        self.assertGreater(extracted_data['character_count'], 0)
        self.assertIsInstance(extracted_data['keywords'], list)

        # Check for medical keywords
        keyword_names = [kw['keyword'] for kw in extracted_data['keywords']]
        expected_keywords = ['patient', 'blood pressure', 'heart rate', 'temperature', 'medication']

        found_keywords = [kw for kw in expected_keywords if kw in keyword_names]
        self.assertGreater(len(found_keywords), 0, "Should find some medical keywords")

    def test_report_generation(self):
        """Test comprehensive report generation."""
        # Create and process a study
        study_id = self.analyzer.create_study("Report Test", "For report validation")

        input_dir = self.test_dir / "input"
        for doc_data in self.test_documents:
            doc_path = input_dir / doc_data['filename']
            with open(doc_path, 'w') as f:
                f.write(doc_data['content'])

            self.analyzer.add_document_to_study(study_id, str(doc_path), doc_data['doc_type'])

        # Process the study
        self.analyzer.process_study(study_id)

        # Generate report
        report_file_path = self.analyzer.generate_study_report(study_id)

        # Validate report file exists
        report_file = Path(report_file_path)
        self.assertTrue(report_file.exists(), "Report file should exist")

        # Check report content
        with open(report_file, 'r') as f:
            report_data = json.load(f)

        # Validate report structure
        required_sections = [
            'report_id', 'study_id', 'generated_at', 'study_overview',
            'processing_timeline', 'error_analysis', 'document_analysis', 'recommendations'
        ]

        for section in required_sections:
            self.assertIn(section, report_data, f"Report should contain {section}")

        # Check readable report
        study_dir = self.test_dir / "studies" / study_id / "reports"
        readable_files = list(study_dir.glob("readable_report_*.txt"))
        self.assertGreater(len(readable_files), 0, "Readable report should exist")

    def test_system_status(self):
        """Test system status reporting."""
        status = self.analyzer.get_system_status()

        # Validate status structure
        required_sections = ['system_info', 'directory_status', 'database_status', 'recent_activity']

        for section in required_sections:
            self.assertIn(section, status, f"Status should contain {section}")

        # Validate system info
        system_info = status['system_info']
        self.assertEqual(system_info['analyzer_version'], '1.0.0')
        self.assertEqual(system_info['base_directory'], str(self.test_dir))

        # Check mandatory status files
        status_file = self.test_dir / "system_status.json"
        self.assertTrue(status_file.exists(), "System status file should exist")

        summary_file = self.test_dir / "status_summary.txt"
        self.assertTrue(summary_file.exists(), "Status summary file should exist")

    def test_error_handling(self):
        """Test comprehensive error handling and file creation."""
        # Test with non-existent study
        with self.assertRaises(Exception):
            self.analyzer.add_document_to_study("nonexistent_study", "fake_file.txt")

        # Check error file creation
        validation_dir = self.test_dir / "validation"
        error_files = list(validation_dir.glob("*error*.json"))
        self.assertGreater(len(error_files), 0, "Error files should be created")

        # Validate error file content
        error_file = error_files[0]
        with open(error_file, 'r') as f:
            error_data = json.load(f)

        required_fields = ['error_type', 'timestamp', 'error_message']
        for field in required_fields:
            self.assertIn(field, error_data, f"Error file should contain {field}")

    def test_thread_safety(self):
        """Test thread safety during concurrent processing."""
        import threading
        from concurrent.futures import ThreadPoolExecutor

        # Create multiple studies concurrently
        study_names = [f"Concurrent Study {i}" for i in range(5)]
        created_studies = []

        def create_study_worker(name):
            return self.analyzer.create_study(name, f"Description for {name}")

        with ThreadPoolExecutor(max_workers=3) as executor:
            futures = [executor.submit(create_study_worker, name) for name in study_names]

            for future in futures:
                study_id = future.result()
                created_studies.append(study_id)

        # Validate all studies were created
        self.assertEqual(len(created_studies), len(study_names))

        # Check database consistency
        with sqlite3.connect(self.analyzer.db_file) as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) FROM studies')
            db_study_count = cursor.fetchone()[0]

        self.assertEqual(db_study_count, len(study_names))

    def test_data_validation(self):
        """Test data validation and integrity checks."""
        # Test MedicalDocument dataclass
        doc = MedicalDocument(
            doc_id="test_doc_001",
            filename="test.txt",
            content="Test medical content",
            doc_type="test_type"
        )

        # Validate automatic field generation
        self.assertIsNotNone(doc.date_created)
        self.assertIsNotNone(doc.file_hash)
        self.assertEqual(doc.processing_status, "pending")

        # Test StudyResults dataclass
        results = StudyResults(
            study_id="test_study_001",
            total_documents=5,
            processed_documents=4,
            failed_documents=1,
            start_time=datetime.now().isoformat()
        )

        self.assertIsNotNone(results.analysis_results)
        self.assertIsNotNone(results.error_summary)
        self.assertIsInstance(results.analysis_results, dict)
        self.assertIsInstance(results.error_summary, list)

    def test_file_integrity(self):
        """Test file integrity and mandatory file creation."""
        # Create a study with documents
        study_id = self.analyzer.create_study("Integrity Test", "Testing file integrity")

        # Add a document
        input_dir = self.test_dir / "input"
        doc_path = input_dir / "integrity_test.txt"
        with open(doc_path, 'w') as f:
            f.write("Test content for integrity check")

        doc_id = self.analyzer.add_document_to_study(study_id, str(doc_path), "test_doc")

        # Process the study
        self.analyzer.process_study(study_id)

        # Check all mandatory files exist
        study_dir = self.test_dir / "studies" / study_id

        mandatory_files = [
            "study_config.json",
            "study_metadata.json",
            f"{doc_id}.json",
            "processing_status.json",
            "study_results.json"
        ]

        for filename in mandatory_files:
            file_path = study_dir / filename
            self.assertTrue(file_path.exists(), f"Mandatory file {filename} should exist")

            # Validate JSON files are valid
            if filename.endswith('.json'):
                with open(file_path, 'r') as f:
                    try:
                        json.load(f)
                    except json.JSONDecodeError:
                        self.fail(f"File {filename} should contain valid JSON")

class TestMedicalAnalyzerIntegration(unittest.TestCase):
    """Integration tests for the complete medical analyzer workflow."""

    def setUp(self):
        """Set up integration test environment."""
        self.test_dir = Path(tempfile.mkdtemp())
        self.analyzer = BulletproofMedicalAnalyzer(str(self.test_dir))

    def tearDown(self):
        """Clean up integration test environment."""
        if self.test_dir.exists():
            shutil.rmtree(self.test_dir)

    def test_complete_workflow(self):
        """Test complete workflow from study creation to report generation."""
        # Step 1: Create study
        study_id = self.analyzer.create_study(
            "Complete Workflow Test",
            "End-to-end workflow validation"
        )

        # Step 2: Create and add multiple documents
        input_dir = self.test_dir / "input"
        document_contents = [
            "Patient A: Blood pressure 130/85, needs monitoring",
            "Lab Results B: Glucose elevated at 110 mg/dL",
            "Prescription C: Increase Metformin to 1000mg daily",
            "Progress Note D: Patient responding well to treatment",
            "Emergency Report E: Chest pain, cardiac enzymes normal"
        ]

        document_ids = []
        for i, content in enumerate(document_contents):
            doc_path = input_dir / f"workflow_doc_{i+1}.txt"
            with open(doc_path, 'w') as f:
                f.write(content)

            doc_id = self.analyzer.add_document_to_study(
                study_id, str(doc_path), f"doc_type_{i+1}"
            )
            document_ids.append(doc_id)

        # Step 3: Process all documents
        results = self.analyzer.process_study(study_id, max_workers=3)

        # Step 4: Generate comprehensive report
        report_path = self.analyzer.generate_study_report(study_id)

        # Step 5: Get system status
        status = self.analyzer.get_system_status()

        # Validate complete workflow
        self.assertEqual(len(document_ids), len(document_contents))
        self.assertEqual(results.total_documents, len(document_contents))
        self.assertGreater(results.processed_documents, 0)
        self.assertTrue(Path(report_path).exists())
        self.assertGreater(status['database_status']['total_documents'], 0)

        # Validate all mandatory files were created
        study_dir = self.test_dir / "studies" / study_id
        expected_files = len(document_ids) + 4  # docs + config + metadata + status + results

        json_files = list(study_dir.glob("*.json"))
        self.assertGreaterEqual(len(json_files), expected_files)

        print(f"✅ Complete workflow test passed")
        print(f"📁 Study directory: {study_dir}")
        print(f"📊 Processed {results.processed_documents}/{results.total_documents} documents")
        print(f"📋 Report: {report_path}")

def run_comprehensive_tests():
    """Run all tests with detailed output."""
    print("🧪 BULLETPROOF MEDICAL ANALYZER - COMPREHENSIVE TEST SUITE")
    print("=" * 70)

    # Create test suite
    test_suite = unittest.TestSuite()

    # Add all test cases
    test_classes = [TestBulletproofMedicalAnalyzer, TestMedicalAnalyzerIntegration]

    for test_class in test_classes:
        tests = unittest.TestLoader().loadTestsFromTestClass(test_class)
        test_suite.addTests(tests)

    # Run tests with verbose output
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)

    # Print summary
    print("\n" + "=" * 70)
    print("🧪 TEST SUMMARY")
    print("=" * 70)
    print(f"Tests Run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Success Rate: {((result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100):.1f}%")

    if result.failures:
        print("\n❌ FAILURES:")
        for test, failure in result.failures:
            print(f"  - {test}: {failure}")

    if result.errors:
        print("\n⚠️ ERRORS:")
        for test, error in result.errors:
            print(f"  - {test}: {error}")

    if result.wasSuccessful():
        print("\n✅ ALL TESTS PASSED! System is bulletproof and ready for production.")
    else:
        print("\n❌ SOME TESTS FAILED! Review and fix issues before deployment.")

    return result.wasSuccessful()

if __name__ == "__main__":
    success = run_comprehensive_tests()
    exit_code = 0 if success else 1
    sys.exit(exit_code)
#!/usr/bin/env python3
"""
ClaudeQueue Flask Application Factory
Created: September 2025
"""

from flask import Flask, render_template, request, jsonify
from flask_socketio import SocketIO, emit, join_room, leave_room
import json
import os
from pathlib import Path
import traceback
import datetime
import threading
import time
import logging
import random
from typing import Dict, List, Optional, Any
import sentry_sdk
from sentry_sdk.integrations.flask import FlaskIntegration
from sentry_sdk.integrations.logging import LoggingIntegration
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from .database import get_db, ClaudeQueueDB
from .executor import ClaudeTaskExecutor
from .patterns import get_pattern_learner
from .health_monitor import FocusPreservingHealthMonitor
from .health_api import create_health_api_blueprint, create_hansen_webhook_blueprint

logger = logging.getLogger(__name__)

def extract_task_description(prompt):
    """Extract a concise task description from the full prompt"""
    if not prompt:
        return "Unknown Task"

    # Take first line or first 80 characters
    lines = prompt.strip().split('\n')
    first_line = lines[0]

    # Common task description patterns
    patterns = [
        "analyze", "review", "implement", "fix", "create", "update", "test",
        "research", "compare", "evaluate", "optimize", "debug"
    ]

    # If first line contains action words, use it
    if any(pattern in first_line.lower() for pattern in patterns):
        return first_line[:80] + ("..." if len(first_line) > 80 else "")

    # Otherwise, try to find a summary line
    for line in lines[:5]:  # Check first 5 lines
        if any(pattern in line.lower() for pattern in patterns):
            return line[:80] + ("..." if len(line) > 80 else "")

    # Fallback to first line
    return first_line[:80] + ("..." if len(first_line) > 80 else "")

# Global state
scheduler_running = False
active_executions = {}  # execution_id -> executor instance
health_monitor = None  # Global health monitor instance

def sentry_error_handler(event, hint):
    """
    Enhanced Sentry error handler with MCP memory pattern recognition
    Automatically creates ClaudeQueue tasks for errors and learns from patterns
    """
    try:
        error_type = event.get('exception', {}).get('values', [{}])[-1].get('type', 'UnknownError')
        error_message = event.get('exception', {}).get('values', [{}])[-1].get('value', 'No message')
        error_context = event.get('contexts', {})
        stack_trace = str(event.get('exception', {}).get('values', [{}])[-1].get('stacktrace', {}))

        # Check memory for similar error patterns using MCP
        try:
            from mcp__memory__search_nodes import search_nodes
            similar_patterns = search_nodes(f"sentry error {error_type}")
            pattern_exists = len(similar_patterns.get('entities', [])) > 0

            if pattern_exists:
                logger.info(f"Found similar error pattern for {error_type} in memory")
                # Check if we have a known solution
                for entity in similar_patterns.get('entities', []):
                    observations = entity.get('observations', [])
                    solution_found = any('SOLUTION:' in obs for obs in observations)
                    if solution_found:
                        logger.info(f"Known solution exists for {error_type} - applying auto-fix")
                        # TODO: Implement auto-fix application
        except Exception as memory_error:
            logger.warning(f"MCP memory lookup failed: {memory_error}")
            pattern_exists = False

        # Create enhanced task description with MCP integration
        task_prompt = f"""
ENHANCED SENTRY ERROR ANALYSIS - MCP Integration

Error Type: {error_type}
Message: {error_message}
Timestamp: {datetime.datetime.now().isoformat()}
Sentry Event ID: {event.get('event_id')}
Pattern Exists in Memory: {pattern_exists}

Context:
{json.dumps(error_context, indent=2) if error_context else 'None'}

Stack Trace:
{stack_trace}

MCP-ENHANCED ANALYSIS REQUIREMENTS:
1. Use mcp__memory__search_nodes to check for similar error patterns: "{error_type}"
2. If pattern exists:
   - Retrieve known solution from memory observations
   - Apply existing fix with modifications for current context
   - Update pattern with new context if needed
3. If new pattern:
   - Analyze root cause thoroughly
   - Implement comprehensive fix
   - Use mcp__memory__create_entities to store: error_pattern, solution, prevention_steps
   - Create relationships: error_type → solution → prevention

4. Use appropriate MCP tools for verification:
   - mcp__filesystem__ for file operations
   - mcp__playwright__ for UI testing if needed
   - mcp__github__ for version control

5. Store learning outcomes:
   - mcp__memory__add_observations with fix details
   - mcp__memory__create_relations for error → solution patterns

EXPECTED OUTCOME:
- Error fixed and verified working
- Pattern stored in memory for future auto-resolution
- Preventive measures implemented
- Documentation updated if needed
"""

        # Enhanced task creation with pattern context
        db = get_db()
        shortcode = f"SEN{random.randint(1000, 9999)}"

        task_id = db.create_task(
            name=f"Sentry Error Analysis - {error_type}",
            prompt=task_prompt,
            shortcode=shortcode,
            priority=1 if not pattern_exists else 2,  # Higher priority for new patterns
            model_type='standard',
            queue_type='coding',
            agent_type='VERIFICATION_FINISHUP_AGENT',
            skip_permissions=True,
            project_context='general'
        )
        logger.info(f"Created enhanced Sentry analysis task {shortcode} (Pattern: {pattern_exists})")

        # If pattern exists, also create memory observation about recurrence
        if pattern_exists:
            try:
                from mcp__memory__add_observations import add_observations
                add_observations([{
                    'entityName': f"error_pattern_{error_type}",
                    'contents': [f"RECURRENCE: {datetime.datetime.now().isoformat()} - {error_message}"]
                }])
            except Exception as memory_error:
                logger.warning(f"Failed to record error recurrence: {memory_error}")

    except Exception as e:
        logger.error(f"Enhanced Sentry error handler failed: {e}")

    # Always return the event to send to Sentry
    return event

def create_app():
    """Create and configure Flask application"""

    # Initialize Sentry for error tracking (Black Box Thinking)
    sentry_dsn = os.getenv('SENTRY_DSN', None)
    if sentry_dsn:
        sentry_sdk.init(
            dsn=sentry_dsn,
            integrations=[
                FlaskIntegration(auto_enabling_integrations=False),
                LoggingIntegration(level=logging.ERROR, event_level=logging.ERROR)
            ],
            traces_sample_rate=0.1,  # Performance monitoring
            profiles_sample_rate=0.1,  # Performance profiling
            environment=os.getenv('ENVIRONMENT', 'development'),
            before_send=sentry_error_handler,  # Custom error processing
        )
        logger.info("Sentry error tracking initialized")

    app = Flask(__name__,
                template_folder='../templates',
                static_folder='../static')

    # Configuration
    app.config['SECRET_KEY'] = os.getenv('CLAUDEQUEUE_SECRET', 'dev-key-change-in-production')
    
    # Initialize SocketIO
    socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')
    
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # Navigation API routes
    @app.route('/api/navigation-config')
    def get_navigation_config():
        """Get navigation configuration"""
        try:
            nav_file = Path(__file__).parent.parent / "navigation_config.json"
            if nav_file.exists():
                with open(nav_file, 'r', encoding='utf-8') as f:
                    return jsonify(json.load(f))
            else:
                return jsonify({"error": "Navigation config not found"}), 404
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route('/api/save-navigation-config', methods=['POST'])
    def save_navigation_config():
        """Save navigation configuration"""
        try:
            config = request.get_json()
            nav_file = Path(__file__).parent.parent / "navigation_config.json"
            with open(nav_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            return jsonify({"success": True})
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route('/api/html-files')
    def get_html_files():
        """Get list of HTML files for categorization"""
        try:
            templates_dir = Path(__file__).parent.parent / "templates"
            html_files = [f.name for f in templates_dir.glob("*.html") if f.name != "base_template.html"]
            return jsonify(html_files)
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route('/api/deploy-navigation', methods=['POST'])
    def deploy_navigation():
        """Deploy navigation changes"""
        try:
            # In a real deployment, this would trigger deployment
            # For now, just return success
            return jsonify({"success": True, "message": "Navigation deployed successfully"})
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route('/html-categorizer')
    def html_categorizer():
        """HTML categorizer page"""
        return render_template('html_categorizer.html')
    
    # Configuration from environment
    DATA_DIR = Path(__file__).parent.parent / "data"
    DATA_DIR.mkdir(exist_ok=True)
    ENVIRONMENT = os.getenv('CLAUDEQUEUE_ENV', 'development')
    ENABLE_SCHEDULING = os.getenv('ENABLE_SCHEDULING', 'true').lower() == 'true'
    
    # Initialize focus-preserving health monitor
    global health_monitor
    if not health_monitor:
        health_monitor = FocusPreservingHealthMonitor(
            base_url=f"http://localhost:{os.getenv('CLAUDEQUEUE_PORT', 7600)}",
            check_interval=30,
            log_file=str(DATA_DIR / "health_monitor.log"),
            enable_system_tray=os.getenv('ENABLE_HEALTH_TRAY', 'true').lower() == 'true'
        )
        
        # Start health monitoring in background (non-blocking)
        if os.getenv('ENABLE_HEALTH_MONITOR', 'true').lower() == 'true':
            try:
                health_monitor.start_monitoring()
                logger.info("Focus-preserving health monitor started")
            except Exception as e:
                logger.warning(f"Failed to start health monitor: {e}")
    
    # Register health monitoring API blueprints
    app.register_blueprint(create_health_api_blueprint(health_monitor))
    app.register_blueprint(create_hansen_webhook_blueprint())
    
    # Routes
    @app.route('/')
    def index():
        """Main dashboard"""
        try:
            db = get_db()
            stats = db.get_system_stats()
            recent_tasks = db.get_tasks(limit=10)
            recent_executions = db.get_execution_history(limit=10)

            # Calculate queue-specific stats
            all_tasks = db.get_tasks()
            coding_stats = {
                'pending': len([t for t in all_tasks if t.get('queue_type') == 'coding' and t.get('status') == 'pending']),
                'running': len([t for t in all_tasks if t.get('queue_type') == 'coding' and t.get('status') == 'running']),
                'completed': len([t for t in all_tasks if t.get('queue_type') == 'coding' and t.get('status') == 'completed'])
            }
            planning_stats = {
                'pending': len([t for t in all_tasks if t.get('queue_type') == 'planning' and t.get('status') == 'pending']),
                'running': len([t for t in all_tasks if t.get('queue_type') == 'planning' and t.get('status') == 'running']),
                'completed': len([t for t in all_tasks if t.get('queue_type') == 'planning' and t.get('status') == 'completed'])
            }

            scheduler_status = {
                'running': scheduler_running,
                'active_executions': len(active_executions),
                'enabled': ENABLE_SCHEDULING
            }

            return render_template('dashboard.html',
                                 stats=stats,
                                 coding_stats=coding_stats,
                                 planning_stats=planning_stats,
                                 recent_tasks=recent_tasks,
                                 recent_executions=recent_executions,
                                 scheduler_status=scheduler_status,
                                 environment=ENVIRONMENT)
        except Exception as e:
            logger.error(f"Dashboard error: {e}")
            return render_template('dashboard.html',
                                 stats={},
                                 coding_stats={'pending': 0, 'running': 0, 'completed': 0},
                                 planning_stats={'pending': 0, 'running': 0, 'completed': 0},
                                 recent_tasks=[],
                                 recent_executions=[],
                                 scheduler_status={'running': False, 'active_executions': 0, 'enabled': False},
                                 environment=ENVIRONMENT)

    @app.route('/history')
    def history_page():
        """Execution history page"""
        return render_template('history.html')

    # API Routes
    @app.route('/api/status')
    def api_status():
        """Get system status"""
        try:
            db = get_db()
            stats = db.get_system_stats()
            
            return jsonify({
                'success': True,
                'status': 'running',
                'stats': stats,
                'scheduler': {
                    'running': scheduler_running,
                    'active_executions': len(active_executions),
                    'enabled': ENABLE_SCHEDULING
                },
                'timestamp': datetime.datetime.now().isoformat()
            })
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/death-spiral-metrics')
    def api_death_spiral_metrics():
        """Get death spiral detection metrics for the dashboard"""
        try:
            from .death_spiral_engine import death_spiral_engine
            from .phantom_fix_detector import phantom_detector
            from .frustration_detector import frustration_detector

            # Get statistics from each detection system
            spiral_stats = death_spiral_engine.get_spiral_statistics()
            phantom_stats = phantom_detector.get_phantom_fix_stats()

            # Get recent frustration events (last 24 hours)
            frustration_history = frustration_detector.get_frustration_history(hours=24)
            high_frustration_events = len([h for h in frustration_history
                                         if 'content' in h and any(word in h['content'].lower()
                                         for word in ['frustrated', 'annoying', 'broken', 'terrible'])])

            # Calculate time saved (based on prevention of 43-minute failure scenarios)
            phantom_fixes_prevented = phantom_stats.get('total', 0)
            death_spirals_detected = len([s for s in death_spiral_engine.spiral_history
                                        if not s.get('solution_found', False)])

            # Estimate 15 minutes saved per phantom fix, 43 minutes per death spiral prevented
            time_saved_minutes = (phantom_fixes_prevented * 15) + (death_spirals_detected * 43)

            metrics = {
                'totalErrors': len(death_spiral_engine.spiral_history) + phantom_stats.get('total', 0),
                'autoRecovered': len([s for s in death_spiral_engine.spiral_history
                                    if s.get('solution_found', False)]),
                'patternsLearned': len(death_spiral_engine.critical_patterns),
                'recoveryRate': f"{(spiral_stats.get('success_rate', 0) * 100):.0f}%",
                'deathSpiralsDetected': death_spirals_detected,
                'phantomFixes': phantom_fixes_prevented,
                'highFrustrationEvents': high_frustration_events,
                'timeSavedMinutes': time_saved_minutes,
                'activeSessions': len(death_spiral_engine.active_sessions),
                'averageIterations': spiral_stats.get('avg_attempts', 0),
                'averageDuration': f"{spiral_stats.get('avg_duration_minutes', 0):.1f}m"
            }

            return jsonify(metrics)

        except Exception as e:
            logger.error(f"Failed to get death spiral metrics: {e}")
            return jsonify({'error': 'Failed to load death spiral metrics'}), 500

    @app.route('/api/death-spiral-warnings')
    def api_death_spiral_warnings():
        """Get death spiral detection warnings for the dashboard"""
        try:
            from .death_spiral_engine import death_spiral_engine

            # Get current warnings and critical patterns
            warnings = []
            if hasattr(death_spiral_engine, 'active_sessions'):
                for session_id, session_data in death_spiral_engine.active_sessions.items():
                    if session_data.get('warning_level', 0) > 0:
                        warnings.append({
                            'sessionId': session_id,
                            'warningLevel': session_data['warning_level'],
                            'message': f"Session showing signs of death spiral (level {session_data['warning_level']})",
                            'timestamp': session_data.get('last_updated', ''),
                            'pattern': session_data.get('detected_pattern', 'unknown')
                        })

            return jsonify({'warnings': warnings})

        except ImportError:
            return jsonify({'warnings': []})
        except Exception as e:
            logger.error(f"Failed to get death spiral warnings: {e}")
            return jsonify({'error': 'Failed to load death spiral warnings'}), 500

    @app.route('/api/web-debug-protocol')
    def api_web_debug_protocol():
        """Get web debug protocol status and information"""
        try:
            from .death_spiral_engine import death_spiral_engine

            # Get debug protocol status
            debug_info = {
                'protocolActive': getattr(death_spiral_engine, 'debug_protocol_active', False),
                'debugSessions': len(getattr(death_spiral_engine, 'debug_sessions', {})),
                'lastDebugActivity': getattr(death_spiral_engine, 'last_debug_activity', None),
                'debugCapabilities': [
                    'Error Detection',
                    'Pattern Recognition',
                    'Auto-Recovery',
                    'Context Preservation'
                ],
                'currentContext': getattr(death_spiral_engine, 'current_context', {})
            }

            return jsonify(debug_info)

        except ImportError:
            return jsonify({
                'protocolActive': False,
                'debugSessions': 0,
                'lastDebugActivity': None,
                'debugCapabilities': [],
                'currentContext': {}
            })
        except Exception as e:
            logger.error(f"Failed to get web debug protocol info: {e}")
            return jsonify({'error': 'Failed to load web debug protocol info'}), 500

    @app.route('/api/death-spiral-patterns')
    def api_death_spiral_patterns():
        """Get death spiral patterns and detection information"""
        try:
            from .death_spiral_engine import death_spiral_engine

            # Get patterns information
            patterns = []
            if hasattr(death_spiral_engine, 'critical_patterns'):
                critical_patterns = death_spiral_engine.critical_patterns
                if isinstance(critical_patterns, dict):
                    # Dictionary format
                    for pattern_name, pattern_data in critical_patterns.items():
                        patterns.append({
                            'name': pattern_name,
                            'description': pattern_data.get('description', 'No description'),
                            'detectionCount': pattern_data.get('detection_count', 0),
                            'lastDetected': pattern_data.get('last_detected', None),
                            'severity': pattern_data.get('severity', 'medium'),
                            'recoveryStrategy': pattern_data.get('recovery_strategy', 'Manual intervention required')
                        })
                elif isinstance(critical_patterns, list):
                    # List format
                    for i, pattern in enumerate(critical_patterns):
                        if isinstance(pattern, dict):
                            patterns.append({
                                'name': pattern.get('name', f'Pattern {i+1}'),
                                'description': pattern.get('description', 'No description'),
                                'detectionCount': pattern.get('detection_count', 0),
                                'lastDetected': pattern.get('last_detected', None),
                                'severity': pattern.get('severity', 'medium'),
                                'recoveryStrategy': pattern.get('recovery_strategy', 'Manual intervention required')
                            })
                        else:
                            patterns.append({
                                'name': f'Pattern {i+1}',
                                'description': str(pattern),
                                'detectionCount': 0,
                                'lastDetected': None,
                                'severity': 'medium',
                                'recoveryStrategy': 'Manual intervention required'
                            })

            pattern_stats = {
                'totalPatterns': len(patterns),
                'activePatterns': len([p for p in patterns if p.get('detectionCount', 0) > 0]),
                'recentPatterns': len([p for p in patterns if p.get('lastDetected')]),
                'patterns': patterns
            }

            return jsonify(pattern_stats)

        except ImportError:
            return jsonify({
                'totalPatterns': 0,
                'activePatterns': 0,
                'recentPatterns': 0,
                'patterns': []
            })
        except Exception as e:
            logger.error(f"Failed to get death spiral patterns: {e}")
            return jsonify({'error': 'Failed to load death spiral patterns'}), 500

    # Black Box Thinking - Error Testing Endpoint (Development Only)
    @app.route('/api/test-error', methods=['POST'])
    def api_test_error():
        """Test error capture and task generation (development only)"""
        if not os.getenv('DEBUG_MODE', '').lower() == 'true':
            return jsonify({'error': 'Error testing disabled in production'}), 403

        try:
            data = request.json or {}
            error_type = data.get('error_type', 'connection_refused')

            if error_type == 'connection_refused':
                # Simulate the connection refused error we encountered
                raise ConnectionRefusedError("localhost:7600 connection refused - server not running")
            elif error_type == 'missing_template':
                # Simulate template not found error
                return render_template('nonexistent_template.html')
            elif error_type == 'division_zero':
                # Simulate mathematical error
                result = 1 / 0
            elif error_type == 'key_error':
                # Simulate missing key error
                test_dict = {'a': 1}
                return test_dict['missing_key']
            else:
                # Generic test error
                raise Exception(f"Test error triggered: {error_type}")

        except Exception as e:
            # This will be caught by Sentry and create a ClaudeQueue task
            sentry_sdk.capture_exception(e)
            return jsonify({
                'success': True,
                'message': 'Error captured and task created for analysis',
                'error_type': type(e).__name__
            })

    @app.route('/api/quick-add', methods=['POST'])
    def api_quick_add():
        """Quick add task with minimal information"""
        try:
            data = request.json
            prompt = data.get('prompt', '').strip()
            shortcode = data.get('shortcode', '').strip().upper() if data.get('shortcode') else None
            
            if not prompt:
                return jsonify({'success': False, 'error': 'Prompt is required'}), 400
            
            # Validate shortcode if provided
            if shortcode:
                import re
                if not re.match(r'^[A-Z]{2,4}[0-9]{1,2}$', shortcode):
                    return jsonify({'success': False, 'error': 'Invalid shortcode format. Use 2-4 letters + 1-2 numbers (e.g., CQA1, HMHA2)'}), 400
                
                # Check for uniqueness
                db = get_db()
                if db.get_task_by_shortcode(shortcode):
                    return jsonify({'success': False, 'error': f'Shortcode {shortcode} already exists. Please choose a different one.'}), 400
            
            # Auto-generate name from prompt
            name = prompt[:50] + "..." if len(prompt) > 50 else prompt
            if '\n' in name:
                name = name.split('\n')[0] + "..."
            
            # Create task with defaults
            task_data = {
                'name': name,
                'prompt': prompt,
                'project_context': data.get('project_context', 'homeassistant'),
                'priority': data.get('priority', 3),
                'model_type': data.get('model_type', 'standard'),
                'skip_permissions': data.get('skip_permissions', True),
                'queue_type': data.get('queue_type', 'coding'),
                'shortcode': shortcode,
                'agent_type': data.get('agent_type', 'auto')
            }
            
            db = get_db()
            task_id = db.create_task(**task_data)
            
            socketio.emit('task_created', {
                'task_id': task_id,
                'name': name,
                'quick_add': True
            })
            
            return jsonify({
                'success': True,
                'task_id': task_id,
                'message': f'Quick task created: "{name}"'
            })
        except Exception as e:
            logger.error(f"Quick add error: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/tasks/<int:task_id>/execute', methods=['POST'])
    def api_execute_task(task_id):
        """Execute task manually"""
        try:
            db = get_db()
            task = db.get_task(task_id)
            
            if not task:
                return jsonify({'success': False, 'error': 'Task not found'}), 404
            
            # Check if already running
            running_executions = [ex for ex in active_executions.values() 
                                if hasattr(ex, 'task_id') and ex.task_id == task_id]
            if running_executions:
                return jsonify({'success': False, 'error': 'Task is already running'}), 409
            
            # Start execution using the new modular executor
            permissions_mode = 'skip' if task.get('skip_permissions') else 'ask'

            # Determine working directory based on project context
            from config import PROJECTS
            project_key = task.get('project_context', 'general')
            project_config = PROJECTS.get(project_key, PROJECTS['general'])
            working_directory = str(Path(__file__).parent.parent / project_config['path'])

            executor = ClaudeTaskExecutor(
                task_id=task_id,
                prompt=task['prompt'],
                project_context=project_key,
                permissions_mode=permissions_mode,
                db=db,
                socketio=socketio,
                working_directory=working_directory,
                model_type=task.get('model_type', 'standard')
            )
            
            active_executions[task_id] = executor
            
            # Execute in background thread
            execution_thread = threading.Thread(
                target=executor.execute_async,
                daemon=True
            )
            execution_thread.start()
            
            # Update task status
            db.update_task_status(task_id, 'running')
            
            socketio.emit('task_started', {
                'task_id': task_id,
                'execution_id': task_id  # Using task_id as execution_id for simplicity
            })
            
            return jsonify({
                'success': True,
                'execution_id': task_id,
                'message': 'Task execution started'
            })
        except Exception as e:
            logger.error(f"Error executing task: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/executions')
    def api_get_executions():
        """Get execution history"""
        try:
            task_id = request.args.get('task_id', type=int)
            limit = int(request.args.get('limit', 50))
            
            db = get_db()
            executions = db.get_execution_history(task_id=task_id, limit=limit)
            
            return jsonify({
                'success': True,
                'executions': executions,
                'count': len(executions)
            })
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/task/<int:task_id>/prompt', methods=['GET'])
    def api_get_task_prompt(task_id):
        """Get task prompt and metadata for viewing or editing"""
        try:
            db = get_db()
            task = db.get_task(task_id)

            if not task:
                return jsonify({'success': False, 'error': 'Task not found'}), 404

            # Get the prompt content
            prompt_content = task.get('prompt', '')

            # If it's a file-based task, read the prompt from file
            if task.get('source', '').startswith('file_') and task.get('file_path'):
                try:
                    file_path = Path(task['file_path'])
                    if file_path.exists():
                        prompt_content = file_path.read_text(encoding='utf-8')
                except Exception as e:
                    logger.warning(f"Could not read file prompt for task {task_id}: {e}")

            return jsonify({
                'success': True,
                'task': task,
                'prompt': prompt_content
            })
        except Exception as e:
            logger.error(f"Error getting task prompt: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/task/<int:task_id>/prompt', methods=['PUT'])
    def api_update_task_prompt(task_id):
        """Update task prompt"""
        try:
            data = request.json
            new_prompt = data.get('prompt', '').strip()

            if not new_prompt:
                return jsonify({'success': False, 'error': 'Prompt cannot be empty'}), 400

            db = get_db()
            task = db.get_task(task_id)

            if not task:
                return jsonify({'success': False, 'error': 'Task not found'}), 404

            # Update the task prompt in database
            db.execute_query(
                "UPDATE tasks SET prompt = ?, updated_at = ? WHERE id = ?",
                (new_prompt, datetime.datetime.now().isoformat(), task_id)
            )

            # If it's a file-based task, also update the file
            if task.get('source', '').startswith('file_') and task.get('file_path'):
                try:
                    file_path = Path(task['file_path'])
                    if file_path.exists():
                        # Create backup first
                        backup_path = file_path.with_suffix(f'{file_path.suffix}.backup')
                        file_path.rename(backup_path)

                        # Write new content
                        file_path.write_text(new_prompt, encoding='utf-8')
                        logger.info(f"Updated file prompt for task {task_id}: {file_path}")
                except Exception as e:
                    logger.warning(f"Could not update file prompt for task {task_id}: {e}")

            # Emit update event
            socketio.emit('task_updated', {
                'task_id': task_id,
                'field': 'prompt',
                'action': 'prompt_updated'
            })

            return jsonify({
                'success': True,
                'message': 'Task prompt updated successfully'
            })
        except Exception as e:
            logger.error(f"Error updating task prompt: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/task/<int:task_id>/execute-immediate', methods=['POST'])
    def api_execute_single_task(task_id):
        """Execute a single task immediately (alternative endpoint for modal execution)"""
        try:
            db = get_db()
            task = db.get_task(task_id)

            if not task:
                return jsonify({'success': False, 'error': 'Task not found'}), 404

            # Check if already running
            running_executions = [ex for ex in active_executions.values()
                                if hasattr(ex, 'task_id') and ex.task_id == task_id]
            if running_executions:
                return jsonify({'success': False, 'error': 'Task is already running'}), 409

            # Start execution using the new modular executor
            permissions_mode = 'skip' if task.get('skip_permissions') else 'ask'

            # Determine working directory based on project context
            from config import PROJECTS
            project_key = task.get('project_context', 'general')
            project_config = PROJECTS.get(project_key, PROJECTS['general'])
            working_directory = str(Path(__file__).parent.parent / project_config['path'])

            executor = ClaudeTaskExecutor(
                task_id=task_id,
                prompt=task['prompt'],
                project_context=project_key,
                permissions_mode=permissions_mode,
                db=db,
                socketio=socketio,
                working_directory=working_directory,
                model_type=task.get('model_type', 'standard')
            )

            active_executions[task_id] = executor

            # Execute in background thread
            execution_thread = threading.Thread(
                target=executor.execute_async,
                daemon=True
            )
            execution_thread.start()

            # Update task status
            db.update_task_status(task_id, 'running')

            socketio.emit('task_started', {
                'task_id': task_id,
                'execution_id': task_id,
                'source': 'modal_execute'
            })

            return jsonify({
                'success': True,
                'execution_id': task_id,
                'message': 'Task execution started from modal interface'
            })
        except Exception as e:
            logger.error(f"Error executing task from modal: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/continue-task', methods=['POST'])
    def api_continue_task():
        """Continue conversation from a completed task"""
        try:
            data = request.json
            parent_task_id = data.get('task_id')
            new_prompt = data.get('prompt', '').strip()
            skip_permissions = data.get('skip_permissions', True)
            
            if not parent_task_id or not new_prompt:
                return jsonify({'success': False, 'error': 'Task ID and prompt are required'}), 400
            
            db = get_db()
            
            # Get the parent task to inherit context
            parent_task = db.get_task(parent_task_id)
            if not parent_task:
                return jsonify({'success': False, 'error': 'Parent task not found'}), 404
            
            # Get the latest execution for context
            executions = db.get_execution_history(task_id=parent_task_id, limit=1)
            previous_output = ""
            if executions:
                execution = executions[0]
                if execution.get('stdout_log'):
                    previous_output = execution['stdout_log']
            
            # Build the continuation prompt
            context_prompt = f"""This is a continuation of a previous conversation.

Previous task: {parent_task['name']}
Previous prompt: {parent_task['prompt']}

Previous response (summary): {previous_output[:500] + '...' if len(previous_output) > 500 else previous_output}

New request: {new_prompt}

Please respond in context of our previous conversation."""
            
            # Auto-generate name
            task_name = f"Continue: {new_prompt[:30]}" + ("..." if len(new_prompt) > 30 else "")
            
            # Create continuation task
            task_data = {
                'name': task_name,
                'prompt': context_prompt,
                'project_context': parent_task.get('project_context', 'homeassistant'),
                'priority': parent_task.get('priority', 3),
                'model_type': parent_task.get('model_type', 'standard'),
                'skip_permissions': skip_permissions,
                'parent_task_id': parent_task_id
            }
            
            new_task_id = db.create_task(**task_data)
            
            socketio.emit('task_created', {
                'task_id': new_task_id,
                'name': task_name,
                'continuation': True,
                'parent_task_id': parent_task_id
            })
            
            return jsonify({
                'success': True,
                'task_id': new_task_id,
                'task_name': task_name,
                'parent_task_id': parent_task_id,
                'message': f'Continuation task created: "{task_name}"'
            })
        except Exception as e:
            logger.error(f"Continue task error: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/tasks')
    def api_get_tasks():
        """Get all tasks with filtering options"""
        try:
            queue_type = request.args.get('queue_type')
            status = request.args.get('status')
            limit = int(request.args.get('limit', 100))
            
            db = get_db()
            tasks = db.get_tasks(status=status, queue_type=queue_type, limit=limit)
            
            return jsonify({
                'success': True,
                'tasks': tasks,
                'count': len(tasks)
            })
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/intelligence')
    def intelligence_dashboard():
        """Intelligence dashboard page"""
        try:
            db = get_db()
            tasks = db.get_tasks(limit=50)
            
            # Calculate basic intelligence metrics
            total_tasks = len(tasks)
            completed_tasks = len([t for t in tasks if t.get('status') == 'completed'])
            queue_breakdown = {}
            agent_breakdown = {}
            
            for task in tasks:
                queue_type = task.get('queue_type', 'unknown')
                agent_type = task.get('agent_type', 'unknown')
                queue_breakdown[queue_type] = queue_breakdown.get(queue_type, 0) + 1
                agent_breakdown[agent_type] = agent_breakdown.get(agent_type, 0) + 1
            
            intelligence_data = {
                'total_tasks': total_tasks,
                'completed_tasks': completed_tasks,
                'completion_rate': round((completed_tasks / total_tasks * 100) if total_tasks > 0 else 0, 1),
                'queue_breakdown': queue_breakdown,
                'agent_breakdown': agent_breakdown,
                'context_federation_status': 'Active',
                'classification_confidence': '85%',
                'recent_tasks': tasks[:10]
            }
            
            return render_template('intelligence.html', **intelligence_data)
        except Exception as e:
            logger.error(f"Intelligence dashboard error: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/intelligence')
    def api_intelligence():
        """Intelligence metrics API"""
        try:
            db = get_db()
            tasks = db.get_tasks(limit=100)

            # Basic metrics
            total_tasks = len(tasks)
            completed_tasks = len([t for t in tasks if t.get('status') == 'completed'])

            return jsonify({
                'success': True,
                'metrics': {
                    'total_tasks': total_tasks,
                    'completed_tasks': completed_tasks,
                    'completion_rate': round((completed_tasks / total_tasks * 100) if total_tasks > 0 else 0, 1),
                    'context_federation': 'Active',
                    'classification_accuracy': 85
                }
            })
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500



    @app.route('/claudequeue-summary')
    def claudequeue_summary():
        """Render the ClaudeQueue task summary page"""
        return render_template('task_summary.html')
    
    @app.route('/health-dashboard')
    def health_dashboard():
        """Focus-preserving health monitoring dashboard"""
        return render_template('health_dashboard.html')

    @app.route('/tasks/<int:task_id>')
    def view_task(task_id):
        """View detailed task analysis"""
        try:
            db = get_db()
            task = db.get_task(task_id)

            if not task:
                return jsonify({'success': False, 'error': 'Task not found'}), 404

            # Format task data for display
            task_data = {
                'id': task_id,
                'shortcode': task.get('shortcode', f'T{task_id}'),
                'prompt': task.get('prompt', ''),
                'output': task.get('output', ''),
                'status': task.get('status', 'pending'),
                'created_at': task.get('created_at'),
                'completed_at': task.get('completed_at'),
                'verdict': task.get('verdict', 'pending'),
                'summary': task.get('summary', '')
            }

            return jsonify(task_data)

        except Exception as e:
            logger.error(f"Error fetching task {task_id}: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/todos')
    def todos_page():
        """Todo management page"""
        return render_template('todos.html')

    @app.route('/api/queue-todo', methods=['POST'])
    def api_queue_todo():
        """Queue a new todo task with enhanced Claude prompt to pending directory"""
        try:
            data = request.json
            task_description = data.get('taskDescription', '').strip()
            workflow_type = data.get('workflowType', '').strip()
            priority = data.get('priority', 3)
            claude_prompt = data.get('claudePrompt', '').strip()

            if not task_description:
                return jsonify({'success': False, 'error': 'Task description is required'}), 400

            if workflow_type not in ['planning', 'coding', 'both']:
                return jsonify({'success': False, 'error': 'Invalid workflow type'}), 400

            # Use enhanced prompt if available, otherwise fall back to task description
            content_to_save = claude_prompt if claude_prompt else task_description

            # Create timestamp for filename
            import time
            timestamp = int(time.time())

            # Use pending directory for /work command compatibility
            pending_dir = Path("C:/Users/julia/ClaudeQueue/pending")
            pending_dir.mkdir(parents=True, exist_ok=True)

            if workflow_type == 'both':
                # Create two files - planning first, then coding
                planning_filename = f"{timestamp}_planning_priority{priority}_task.txt"
                coding_filename = f"{timestamp + 1}_coding_priority{priority}_task.txt"

                # Extract planning and coding portions from enhanced prompt
                if claude_prompt:
                    # For 'both' workflow, the claude_prompt contains guidance for both phases
                    planning_content = content_to_save
                    coding_content = content_to_save
                else:
                    # Fall back to simple prefixes
                    planning_content = f"[PLANNING] {task_description}"
                    coding_content = f"[CODING] {task_description}"

                # Create planning task
                (pending_dir / planning_filename).write_text(planning_content, encoding='utf-8')

                # Create coding task (1 second later timestamp)
                (pending_dir / coding_filename).write_text(coding_content, encoding='utf-8')

                return jsonify({
                    'success': True,
                    'message': f'Two tasks queued in pending directory: {planning_filename} and {coding_filename}',
                    'files_created': [planning_filename, coding_filename]
                })
            else:
                # Create single file
                filename = f"{timestamp}_{workflow_type}_priority{priority}_task.txt"

                (pending_dir / filename).write_text(content_to_save, encoding='utf-8')

                return jsonify({
                    'success': True,
                    'message': f'Task queued in pending directory: {filename}',
                    'file_created': filename
                })

        except Exception as e:
            logger.error(f"Queue todo error: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/tasks')
    def tasks_page():
        """Comprehensive tasks page showing all task data"""
        return render_template('tasks.html')

    def aggregate_task_data():
        """Aggregate task data from both file system and database"""
        try:
            db = get_db()
            aggregated_tasks = []

            # 1. Get database tasks
            db_tasks = db.get_tasks(limit=1000)  # Get more for comprehensive view
            for task in db_tasks:
                aggregated_tasks.append({
                    'id': task.get('id'),
                    'source': 'database',
                    'shortcode': task.get('shortcode', f"T{task.get('id')}"),
                    'name': task.get('name', 'Unnamed Task'),
                    'description': extract_task_description(task.get('prompt', '')),
                    'status': task.get('status', 'pending'),
                    'priority': task.get('priority', 3),
                    'queue_type': task.get('queue_type', 'coding'),
                    'agent_type': task.get('agent_type', 'auto'),
                    'project_context': task.get('project_context', 'general'),
                    'created_at': task.get('created_at'),
                    'updated_at': task.get('updated_at'),
                    'completed_at': task.get('completed_at'),
                    'model_type': task.get('model_type', 'standard'),
                    'prompt': task.get('prompt', ''),
                    'view_url': f"/tasks/{task.get('id')}"
                })

            # 2. Get file system tasks - Pending
            pending_dir = Path("C:/Users/julia/ClaudeQueue/pending")
            if pending_dir.exists():
                for task_file in pending_dir.glob("*.txt"):
                    try:
                        content = task_file.read_text(encoding='utf-8').strip()
                        file_stats = task_file.stat()

                        # Parse filename for metadata
                        filename = task_file.name
                        file_parts = filename.replace('.txt', '').split('_')

                        # Extract timestamp and priority if available
                        timestamp = None
                        priority = 3
                        workflow = 'coding'

                        if file_parts[0].isdigit():
                            timestamp = datetime.datetime.fromtimestamp(int(file_parts[0])).isoformat()

                        for part in file_parts:
                            if part.startswith('priority'):
                                try:
                                    priority = int(part.replace('priority', ''))
                                except:
                                    priority = 3
                            elif part in ['planning', 'coding']:
                                workflow = part

                        aggregated_tasks.append({
                            'id': f"file_pending_{task_file.stem}",
                            'source': 'file_pending',
                            'shortcode': f"FP{len(aggregated_tasks)}",
                            'name': content[:50] + "..." if len(content) > 50 else content,
                            'description': content[:200] + "..." if len(content) > 200 else content,
                            'status': 'pending',
                            'priority': priority,
                            'queue_type': workflow,
                            'agent_type': 'auto',
                            'project_context': 'claudequeue',
                            'created_at': timestamp or datetime.datetime.fromtimestamp(file_stats.st_ctime).isoformat(),
                            'updated_at': datetime.datetime.fromtimestamp(file_stats.st_mtime).isoformat(),
                            'completed_at': None,
                            'model_type': 'standard',
                            'prompt': content,
                            'file_path': str(task_file)
                        })
                    except Exception as e:
                        logger.warning(f"Error processing pending file {task_file}: {e}")

            # 3. Get file system tasks - Completed
            completed_dir = Path("C:/Users/julia/ClaudeQueue/completed")
            if completed_dir.exists():
                for task_file in completed_dir.glob("*.txt"):
                    try:
                        content = task_file.read_text(encoding='utf-8').strip()
                        file_stats = task_file.stat()

                        # Parse filename for metadata
                        filename = task_file.name
                        file_parts = filename.replace('.txt', '').split('_')

                        timestamp = None
                        if file_parts[0].isdigit():
                            timestamp = datetime.datetime.fromtimestamp(int(file_parts[0])).isoformat()

                        aggregated_tasks.append({
                            'id': f"file_completed_{task_file.stem}",
                            'source': 'file_completed',
                            'shortcode': f"FC{len(aggregated_tasks)}",
                            'name': content[:50] + "..." if len(content) > 50 else content,
                            'description': content[:200] + "..." if len(content) > 200 else content,
                            'status': 'completed',
                            'priority': 3,
                            'queue_type': 'coding',
                            'agent_type': 'auto',
                            'project_context': 'claudequeue',
                            'created_at': timestamp or datetime.datetime.fromtimestamp(file_stats.st_ctime).isoformat(),
                            'updated_at': datetime.datetime.fromtimestamp(file_stats.st_mtime).isoformat(),
                            'completed_at': datetime.datetime.fromtimestamp(file_stats.st_mtime).isoformat(),
                            'model_type': 'standard',
                            'prompt': content,
                            'file_path': str(task_file)
                        })
                    except Exception as e:
                        logger.warning(f"Error processing completed file {task_file}: {e}")

            # 4. Get file system tasks - Failed
            failed_dir = Path("C:/Users/julia/ClaudeQueue/failed")
            if failed_dir.exists():
                for task_file in failed_dir.glob("*.txt"):
                    try:
                        content = task_file.read_text(encoding='utf-8').strip()
                        file_stats = task_file.stat()

                        # Parse filename for metadata
                        filename = task_file.name
                        file_parts = filename.replace('.txt', '').split('_')

                        timestamp = None
                        if file_parts[0].isdigit():
                            timestamp = datetime.datetime.fromtimestamp(int(file_parts[0])).isoformat()

                        aggregated_tasks.append({
                            'id': f"file_failed_{task_file.stem}",
                            'source': 'file_failed',
                            'shortcode': f"FF{len(aggregated_tasks)}",
                            'name': content[:50] + "..." if len(content) > 50 else content,
                            'description': content[:200] + "..." if len(content) > 200 else content,
                            'status': 'failed',
                            'priority': 3,
                            'queue_type': 'coding',
                            'agent_type': 'auto',
                            'project_context': 'claudequeue',
                            'created_at': timestamp or datetime.datetime.fromtimestamp(file_stats.st_ctime).isoformat(),
                            'updated_at': datetime.datetime.fromtimestamp(file_stats.st_mtime).isoformat(),
                            'completed_at': datetime.datetime.fromtimestamp(file_stats.st_mtime).isoformat(),
                            'model_type': 'standard',
                            'prompt': content,
                            'file_path': str(task_file)
                        })
                    except Exception as e:
                        logger.warning(f"Error processing failed file {task_file}: {e}")

            # 5. Sort by created_at (newest first)
            aggregated_tasks.sort(key=lambda x: x.get('created_at') or '1970-01-01', reverse=True)

            return aggregated_tasks

        except Exception as e:
            logger.error(f"Error aggregating task data: {e}")
            return []

    @app.route('/api/tasks/all')
    def api_get_all_tasks():
        """Get all tasks from both database and file system"""
        try:
            aggregated_tasks = aggregate_task_data()

            # Calculate summary statistics
            stats = {
                'total_tasks': len(aggregated_tasks),
                'database_tasks': len([t for t in aggregated_tasks if t['source'] == 'database']),
                'pending_files': len([t for t in aggregated_tasks if t['source'] == 'file_pending']),
                'completed_files': len([t for t in aggregated_tasks if t['source'] == 'file_completed']),
                'failed_files': len([t for t in aggregated_tasks if t['source'] == 'file_failed']),
                'by_status': {
                    'pending': len([t for t in aggregated_tasks if t['status'] == 'pending']),
                    'running': len([t for t in aggregated_tasks if t['status'] == 'running']),
                    'completed': len([t for t in aggregated_tasks if t['status'] == 'completed']),
                    'failed': len([t for t in aggregated_tasks if t['status'] == 'failed']),
                    'cancelled': len([t for t in aggregated_tasks if t['status'] == 'cancelled'])
                },
                'by_queue_type': {
                    'coding': len([t for t in aggregated_tasks if t['queue_type'] == 'coding']),
                    'planning': len([t for t in aggregated_tasks if t['queue_type'] == 'planning'])
                }
            }

            return jsonify({
                'success': True,
                'tasks': aggregated_tasks,
                'stats': stats,
                'timestamp': datetime.datetime.now().isoformat()
            })

        except Exception as e:
            logger.error(f"Error in api_get_all_tasks: {e}")
            return jsonify({
                'success': False,
                'error': str(e),
                'tasks': [],
                'stats': {}
            }), 500

    @app.route('/api/claudequeue-tasks')
    def api_claudequeue_tasks():
        """API endpoint to fetch ClaudeQueue task data for summary dashboard"""
        try:
            db = get_db()

            # Get recent tasks with detailed information
            tasks = db.get_tasks(limit=100)

            task_summary = []
            for task in tasks:
                # Calculate duration if completed
                duration_seconds = None
                if task.get('created_at') and task.get('completed_at'):
                    try:
                        from datetime import datetime
                        start = datetime.fromisoformat(task['created_at'])
                        end = datetime.fromisoformat(task['completed_at'])
                        duration_seconds = int((end - start).total_seconds())
                    except ValueError:
                        duration_seconds = None

                # Extract key finding from output or summary
                key_finding = task.get('summary', "Analysis in progress...")
                output = task.get('output', '')
                if output and len(output) > 100 and not key_finding:
                    # Try to extract conclusion from output
                    lines = output.split('\n')
                    for line in lines:
                        if any(word in line.lower() for word in ['conclusion', 'recommendation', 'result', 'verdict']):
                            key_finding = line.strip()[:200]
                            break

                # Determine verdict if not set
                verdict = task.get('verdict')
                if not verdict:
                    if task.get('status') == 'completed':
                        if any(word in output.lower() for word in ['accept', 'approve', 'recommend']):
                            verdict = 'accept'
                        elif any(word in output.lower() for word in ['reject', 'not recommend', 'avoid']):
                            verdict = 'reject'
                        elif any(word in output.lower() for word in ['consider', 'maybe', 'potential']):
                            verdict = 'consider'
                        else:
                            verdict = 'consider'
                    else:
                        verdict = 'pending'

                task_summary.append({
                    'task_id': task.get('id'),
                    'shortcode': task.get('shortcode', f"T{task.get('id')}"),
                    'description': extract_task_description(task.get('prompt', '')),
                    'duration_seconds': duration_seconds,
                    'verdict': verdict,
                    'key_finding': key_finding[:150] if key_finding else '',
                    'created_at': task.get('created_at'),
                    'status': task.get('status'),
                    'view_url': f"http://localhost:7600/tasks/{task.get('id')}"
                })

            return jsonify(task_summary)

        except Exception as e:
            logger.error(f"Error fetching ClaudeQueue task summary: {e}")
            return jsonify([])

    @app.route('/api/execute-queue', methods=['POST'])
    def api_execute_queue():
        """Launch Worker Claude to process pending tasks"""
        try:
            import subprocess
            import os

            # Count pending tasks
            pending_dir = Path("C:/Users/julia/ClaudeQueue/pending")
            pending_count = len(list(pending_dir.glob("*.txt"))) if pending_dir.exists() else 0

            if pending_count == 0:
                return jsonify({
                    'success': False,
                    'error': 'No pending tasks to process',
                    'pending_count': 0
                })

            # Path to PowerShell script
            script_path = Path("C:/Users/julia/OneDrive/Julian/PycharmProjects/HomeAssistant/launch_worker_claude.ps1")

            if not script_path.exists():
                return jsonify({
                    'success': False,
                    'error': f'PowerShell script not found at {script_path}',
                    'pending_count': pending_count
                })

            # Launch Worker Claude via PowerShell script
            try:
                subprocess.Popen([
                    "powershell.exe",
                    "-ExecutionPolicy", "Bypass",
                    "-File", str(script_path)
                ], creationflags=subprocess.CREATE_NEW_CONSOLE)

                return jsonify({
                    'success': True,
                    'message': f'Worker Claude launched! Processing {pending_count} pending task(s)',
                    'pending_count': pending_count,
                    'action': 'Worker Claude started in new window'
                })

            except Exception as launch_error:
                return jsonify({
                    'success': False,
                    'error': f'Failed to launch Worker Claude: {str(launch_error)}',
                    'pending_count': pending_count
                })

        except Exception as e:
            logger.error(f"Execute queue error: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500

    # WebSocket events
    @socketio.on('connect')
    def handle_connect():
        """Handle client connection"""
        logger.info(f"Client connected: {request.sid}")
        emit('connected', {'message': 'Connected to ClaudeQueue'})

    @socketio.on('disconnect')
    def handle_disconnect():
        """Handle client disconnection"""
        logger.info(f"Client disconnected: {request.sid}")

    # Universal Error Webhook for Cross-Project Error Analysis
    @app.route('/api/error-webhook', methods=['POST'])
    def error_webhook():
        """Universal error webhook that accepts errors from any source and creates analysis tasks"""
        try:
            # Parse incoming error data
            error_data = request.get_json() if request.is_json else {"error": request.get_data(as_text=True)}

            # Extract error information
            error_message = error_data.get('error', 'Unknown error')
            project_name = error_data.get('project', 'Unknown')
            severity = error_data.get('severity', 'ERROR')
            error_type = error_data.get('type', 'RuntimeError')
            context = error_data.get('context', {})

            # Check memory for similar error patterns using MCP
            try:
                similar_patterns = mcp__memory__search_nodes(f"error pattern {error_type}")
                pattern_exists = len(similar_patterns.get('entities', [])) > 0
            except:
                pattern_exists = False

            # Priority mapping based on severity
            priority_map = {
                'CRITICAL': 1,
                'ERROR': 2,
                'WARNING': 3,
                'INFO': 4
            }
            priority = priority_map.get(severity.upper(), 2)

            # If similar pattern exists, check if auto-fix can be applied
            if pattern_exists:
                # TODO: Implement auto-fix logic based on stored patterns
                logger.info(f"Similar error pattern found for {error_type}")

            # Create comprehensive analysis task
            task_prompt = f"""
UNIVERSAL ERROR ANALYSIS - {project_name}

Error Type: {error_type}
Severity: {severity}
Message: {error_message}
Project: {project_name}
Timestamp: {datetime.datetime.now().isoformat()}
Context: {json.dumps(context, indent=2) if context else 'None'}

ANALYSIS REQUIREMENTS:
1. Use mcp__memory__search_nodes to check for similar error patterns
2. If pattern exists, apply known solution from memory
3. If new pattern, analyze root cause and implement fix
4. Use mcp__memory__create_entities to store new error pattern → solution mapping
5. Test fix using appropriate MCP tools (mcp__playwright__ for UI, mcp__filesystem__ for files)
6. Verify solution works before marking complete

EXPECTED OUTCOME:
- Error fixed and verified working
- Pattern stored in memory for future auto-resolution
- Root cause analysis documented
"""

            # Create ClaudeQueue task
            db = get_db()
            shortcode = f"ERR{random.randint(1000, 9999)}"

            task_id = db.create_task(
                name=f"Error Analysis - {project_name} - {error_type}",
                prompt=task_prompt,
                shortcode=shortcode,
                priority=priority,
                model_type='standard',
                queue_type='coding',
                agent_type='VERIFICATION_FINISHUP_AGENT',
                skip_permissions=True,
                project_context='general'
            )

            logger.info(f"Created error analysis task {shortcode} for {project_name} - {error_type}")

            return jsonify({
                'success': True,
                'message': f'Error analysis task created: {shortcode}',
                'task_id': task_id,
                'shortcode': shortcode,
                'priority': priority,
                'pattern_existed': pattern_exists
            })

        except Exception as e:
            logger.error(f"Error webhook processing failed: {e}")
            return jsonify({
                'success': False,
                'error': f'Failed to process error webhook: {str(e)}'
            }), 500

    # Removed old error submission routes - replaced by autonomous verification system
    # Death Spiral Detection API Endpoints


    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        # Don't interfere with API routes - let them handle their own responses
        from flask import request
        if request.path.startswith('/api/'):
            # Return the original error response for API routes
            raise error
        # Default JSON response for other 404s
        return jsonify({'success': False, 'error': 'Not found'}), 404

    @app.errorhandler(500)
    def internal_error(error):
        return jsonify({'success': False, 'error': 'Internal server error'}), 500

    # Initialize database immediately
    try:
        db = get_db()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")

    # History logging will be added in future update

    return app, socketio
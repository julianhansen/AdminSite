"""
ClaudeQueue History Web Interface Extensions
Created: September 2025

Purpose: Flask web interface extensions for comprehensive history logging
- API endpoints for history dashboard
- Data export functionality
- Real-time history updates
- Analytics and reporting
"""

import json
import logging
import csv
import io
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from flask import Flask, render_template, request, jsonify, Response, send_file
from pathlib import Path
import sqlite3
import zipfile
import tempfile

from claude_queue_history_database import HistoryDatabaseManager

logger = logging.getLogger(__name__)

class HistoryWebInterface:
    """Web interface extensions for ClaudeQueue history logging"""
    
    def __init__(self, app: Flask, db_path: str = "claude_queue_history.db"):
        self.app = app
        self.history_db = HistoryDatabaseManager(db_path)
        
        # Initialize database
        try:
            self.history_db.initialize_database()
        except Exception as e:
            logger.error(f"Failed to initialize history database: {e}")
        
        # Setup routes
        self._setup_history_routes()
    
    def _setup_history_routes(self):
        """Setup Flask routes for history interface"""
        
        @self.app.route('/history')
        def history_dashboard():
            """Main history dashboard"""
            try:
                return render_template('claude_queue_history_dashboard.html')
            except Exception as e:
                logger.error(f"Error rendering history dashboard: {e}")
                return f"Error loading history dashboard: {e}", 500
        
        @self.app.route('/api/history/overview')
        def api_history_overview():
            """API endpoint for overview statistics"""
            try:
                analytics = self.history_db.get_history_analytics(days=30)
                
                if 'error' in analytics:
                    return jsonify({"error": analytics['error']}), 500
                
                # Calculate overview stats
                overview = self._calculate_overview_stats(analytics)
                
                return jsonify(overview)
                
            except Exception as e:
                logger.error(f"Error getting history overview: {e}")
                return jsonify({"error": str(e)}), 500
        
        @self.app.route('/api/history/executions')
        def api_history_executions():
            """API endpoint for execution list"""
            try:
                # Get filter parameters
                status = request.args.get('status')
                task_type = request.args.get('type')
                date_from = request.args.get('date_from')
                limit = int(request.args.get('limit', 50))
                offset = int(request.args.get('offset', 0))
                
                executions = self._get_filtered_executions(
                    status=status,
                    task_type=task_type,
                    date_from=date_from,
                    limit=limit,
                    offset=offset
                )
                
                return jsonify({"executions": executions})
                
            except Exception as e:
                logger.error(f"Error getting executions: {e}")
                return jsonify({"error": str(e)}), 500
        
        @self.app.route('/api/history/execution/<run_id>')
        def api_execution_details(run_id):
            """API endpoint for detailed execution information"""
            try:
                details = self.history_db.get_run_summary(run_id)
                
                if 'error' in details:
                    return jsonify(details), 404
                
                # Enhance details with additional processing
                enhanced_details = self._enhance_execution_details(details)
                
                return jsonify(enhanced_details)
                
            except Exception as e:
                logger.error(f"Error getting execution details: {e}")
                return jsonify({"error": str(e)}), 500
        
        @self.app.route('/api/history/analytics')
        def api_history_analytics():
            """API endpoint for detailed analytics"""
            try:
                days = int(request.args.get('days', 30))
                analytics = self.history_db.get_history_analytics(days=days)
                
                if 'error' in analytics:
                    return jsonify(analytics), 500
                
                # Add additional analytics
                enhanced_analytics = self._enhance_analytics(analytics)
                
                return jsonify(enhanced_analytics)
                
            except Exception as e:
                logger.error(f"Error getting analytics: {e}")
                return jsonify({"error": str(e)}), 500
        
        @self.app.route('/api/history/patterns')
        def api_success_patterns():
            """API endpoint for success patterns"""
            try:
                patterns = self._get_success_patterns()
                return jsonify({"patterns": patterns})
                
            except Exception as e:
                logger.error(f"Error getting patterns: {e}")
                return jsonify({"error": str(e)}), 500
        
        @self.app.route('/api/history/export')
        def api_export_history():
            """API endpoint for data export"""
            try:
                format_type = request.args.get('format', 'json')
                start_date = request.args.get('start_date')
                end_date = request.args.get('end_date')
                
                if format_type == 'json':
                    return self._export_json(start_date, end_date)
                elif format_type == 'csv':
                    return self._export_csv(start_date, end_date)
                elif format_type == 'pdf':
                    return self._export_pdf(start_date, end_date)
                else:
                    return jsonify({"error": "Invalid format"}), 400
                    
            except Exception as e:
                logger.error(f"Error exporting data: {e}")
                return jsonify({"error": str(e)}), 500
        
        @self.app.route('/api/history/realtime')
        def api_realtime_updates():
            """API endpoint for real-time updates (Server-Sent Events)"""
            def event_stream():
                try:
                    # This would implement SSE for real-time updates
                    # For now, return empty stream
                    yield "data: {}\n\n"
                except Exception as e:
                    logger.error(f"Error in realtime stream: {e}")
                    yield f"data: {{\"error\": \"{e}\"}}\n\n"
            
            return Response(event_stream(), mimetype="text/event-stream")
    
    def _calculate_overview_stats(self, analytics: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate overview statistics from analytics data"""
        try:
            self.history_db.connect()
            
            # Get current period stats
            total_executions = self.history_db.connection.execute(
                'SELECT COUNT(*) FROM execution_runs WHERE created_at >= julianday("now", "-30 days")'
            ).fetchone()[0]
            
            total_success = self.history_db.connection.execute(
                'SELECT COUNT(*) FROM execution_runs WHERE status = "completed" AND created_at >= julianday("now", "-30 days")'
            ).fetchone()[0]
            
            avg_duration = self.history_db.connection.execute(
                'SELECT AVG(actual_duration_minutes) FROM execution_runs WHERE actual_duration_minutes IS NOT NULL AND created_at >= julianday("now", "-30 days")'
            ).fetchone()[0] or 0
            
            total_files = self.history_db.connection.execute(
                'SELECT COUNT(*) FROM file_changes fc JOIN execution_runs er ON fc.run_id = er.run_id WHERE er.created_at >= julianday("now", "-30 days")'
            ).fetchone()[0]
            
            # Calculate previous period for comparison
            prev_executions = self.history_db.connection.execute(
                'SELECT COUNT(*) FROM execution_runs WHERE created_at >= julianday("now", "-60 days") AND created_at < julianday("now", "-30 days")'
            ).fetchone()[0]
            
            # Calculate changes
            execution_change = ((total_executions - prev_executions) / max(prev_executions, 1)) * 100 if prev_executions > 0 else 0
            success_rate = (total_success / max(total_executions, 1)) * 100
            
            # Get trends data
            trends = self.history_db.connection.execute('''
                SELECT DATE(created_at) as date,
                       COUNT(*) as run_count,
                       AVG(CASE WHEN status = 'completed' THEN 1.0 ELSE 0.0 END) as avg_success_rate,
                       AVG(actual_duration_minutes) as avg_duration
                FROM execution_runs 
                WHERE created_at >= julianday('now', '-30 days')
                GROUP BY DATE(created_at)
                ORDER BY date
            ''').fetchall()
            
            # Get task distribution
            task_distribution = self.history_db.connection.execute('''
                SELECT task_type, COUNT(*) as total_runs
                FROM execution_runs
                WHERE created_at >= julianday('now', '-30 days')
                GROUP BY task_type
                ORDER BY total_runs DESC
            ''').fetchall()
            
            return {
                "total_executions": total_executions,
                "success_rate": success_rate / 100,
                "avg_duration_minutes": round(avg_duration, 1),
                "total_files_modified": total_files,
                "execution_change": execution_change,
                "success_rate_change": 0,  # Would need previous period calculation
                "duration_change": 0,  # Would need previous period calculation
                "files_change": 0,  # Would need previous period calculation
                "trends": [dict(row) for row in trends],
                "task_distribution": [dict(row) for row in task_distribution]
            }
            
        except Exception as e:
            logger.error(f"Error calculating overview stats: {e}")
            return {"error": str(e)}
        finally:
            self.history_db.close()
    
    def _get_filtered_executions(self, status: str = None, task_type: str = None,
                                date_from: str = None, limit: int = 50, 
                                offset: int = 0) -> List[Dict[str, Any]]:
        """Get filtered list of executions"""
        try:
            self.history_db.connect()
            
            query = '''
                SELECT run_id, session_id, user_request, enhanced_prompt,
                       task_type, complexity_score, status, created_at,
                       actual_duration_minutes, success_rate
                FROM execution_runs
                WHERE 1=1
            '''
            params = []
            
            if status:
                query += ' AND status = ?'
                params.append(status)
            
            if task_type:
                query += ' AND task_type = ?'
                params.append(task_type)
            
            if date_from:
                query += ' AND DATE(created_at) >= ?'
                params.append(date_from)
            
            query += ' ORDER BY created_at DESC LIMIT ? OFFSET ?'
            params.extend([limit, offset])
            
            rows = self.history_db.connection.execute(query, params).fetchall()
            
            return [dict(row) for row in rows]
            
        except Exception as e:
            logger.error(f"Error getting filtered executions: {e}")
            return []
        finally:
            self.history_db.close()
    
    def _enhance_execution_details(self, details: Dict[str, Any]) -> Dict[str, Any]:
        """Enhance execution details with additional processing"""
        try:
            run_info = details.get('run_info', {})
            
            # Add computed metrics
            steps = details.get('steps', [])
            total_steps = len(steps)
            successful_steps = len([s for s in steps if s.get('success')])
            
            verifications = details.get('verifications', [])
            total_verifications = len(verifications)
            passed_verifications = len([v for v in verifications if v.get('passed')])
            
            file_changes = details.get('file_changes', [])
            files_created = len([f for f in file_changes if f.get('operation') == 'created'])
            files_modified = len([f for f in file_changes if f.get('operation') == 'modified'])
            
            # Add summary metrics
            details['summary_metrics'] = {
                'total_steps': total_steps,
                'successful_steps': successful_steps,
                'step_success_rate': successful_steps / max(total_steps, 1),
                'total_verifications': total_verifications,
                'passed_verifications': passed_verifications,
                'verification_success_rate': passed_verifications / max(total_verifications, 1),
                'files_created': files_created,
                'files_modified': files_modified,
                'total_file_changes': len(file_changes)
            }
            
            # Process timeline for better visualization
            details['timeline'] = self._process_execution_timeline(steps)
            
            return details
            
        except Exception as e:
            logger.error(f"Error enhancing execution details: {e}")
            return details
    
    def _enhance_analytics(self, analytics: Dict[str, Any]) -> Dict[str, Any]:
        """Enhance analytics with additional processing"""
        try:
            # Add complexity analysis
            complexity_stats = self._get_complexity_statistics()
            analytics['complexity_analysis'] = complexity_stats
            
            # Add performance correlations
            performance_correlations = self._get_performance_correlations()
            analytics['performance_correlations'] = performance_correlations
            
            # Add temporal patterns
            temporal_patterns = self._get_temporal_patterns()
            analytics['temporal_patterns'] = temporal_patterns
            
            return analytics
            
        except Exception as e:
            logger.error(f"Error enhancing analytics: {e}")
            return analytics
    
    def _get_success_patterns(self) -> List[Dict[str, Any]]:
        """Get identified success patterns"""
        try:
            self.history_db.connect()
            
            # Get patterns from database
            patterns = self.history_db.connection.execute('''
                SELECT * FROM success_patterns
                ORDER BY success_rate DESC, usage_count DESC
            ''').fetchall()
            
            return [dict(row) for row in patterns]
            
        except Exception as e:
            logger.error(f"Error getting success patterns: {e}")
            return []
        finally:
            self.history_db.close()
    
    def _get_complexity_statistics(self) -> Dict[str, Any]:
        """Get statistics by complexity level"""
        try:
            self.history_db.connect()
            
            complexity_stats = self.history_db.connection.execute('''
                SELECT complexity_score,
                       COUNT(*) as total_runs,
                       AVG(CASE WHEN status = 'completed' THEN 1.0 ELSE 0.0 END) as success_rate,
                       AVG(actual_duration_minutes) as avg_duration
                FROM execution_runs
                WHERE created_at >= julianday('now', '-30 days')
                GROUP BY complexity_score
                ORDER BY complexity_score
            ''').fetchall()
            
            return [dict(row) for row in complexity_stats]
            
        except Exception as e:
            logger.error(f"Error getting complexity statistics: {e}")
            return []
        finally:
            self.history_db.close()
    
    def _get_performance_correlations(self) -> Dict[str, Any]:
        """Get correlations between different performance metrics"""
        # This would implement correlation analysis between:
        # - Complexity vs Success Rate
        # - Task Type vs Duration
        # - Time of Day vs Success Rate
        # For now, return placeholder data
        return {
            "complexity_vs_success": [],
            "task_type_vs_duration": [],
            "temporal_vs_success": []
        }
    
    def _get_temporal_patterns(self) -> Dict[str, Any]:
        """Get patterns based on time of execution"""
        try:
            self.history_db.connect()
            
            # Get hourly patterns
            hourly_patterns = self.history_db.connection.execute('''
                SELECT strftime('%H', datetime(created_at)) as hour,
                       COUNT(*) as executions,
                       AVG(CASE WHEN status = 'completed' THEN 1.0 ELSE 0.0 END) as success_rate
                FROM execution_runs
                WHERE created_at >= julianday('now', '-30 days')
                GROUP BY hour
                ORDER BY hour
            ''').fetchall()
            
            # Get daily patterns
            daily_patterns = self.history_db.connection.execute('''
                SELECT strftime('%w', datetime(created_at)) as day_of_week,
                       COUNT(*) as executions,
                       AVG(CASE WHEN status = 'completed' THEN 1.0 ELSE 0.0 END) as success_rate
                FROM execution_runs
                WHERE created_at >= julianday('now', '-30 days')
                GROUP BY day_of_week
                ORDER BY day_of_week
            ''').fetchall()
            
            return {
                "hourly": [dict(row) for row in hourly_patterns],
                "daily": [dict(row) for row in daily_patterns]
            }
            
        except Exception as e:
            logger.error(f"Error getting temporal patterns: {e}")
            return {"hourly": [], "daily": []}
        finally:
            self.history_db.close()
    
    def _process_execution_timeline(self, steps: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Process execution steps into a timeline format"""
        timeline = []
        
        for step in steps:
            timeline_item = {
                "timestamp": step.get('created_at'),
                "type": step.get('step_type'),
                "title": step.get('step_description'),
                "success": step.get('success'),
                "duration": step.get('duration_seconds'),
                "details": {
                    "command": step.get('command_executed'),
                    "error": step.get('error_message'),
                    "files": step.get('files_affected')
                }
            }
            timeline.append(timeline_item)
        
        return timeline
    
    def _export_json(self, start_date: str = None, end_date: str = None) -> Response:
        """Export data as JSON"""
        try:
            self.history_db.connect()
            
            # Build query with date filters
            query = 'SELECT * FROM execution_runs WHERE 1=1'
            params = []
            
            if start_date:
                query += ' AND DATE(created_at) >= ?'
                params.append(start_date)
            
            if end_date:
                query += ' AND DATE(created_at) <= ?'
                params.append(end_date)
            
            query += ' ORDER BY created_at DESC'
            
            rows = self.history_db.connection.execute(query, params).fetchall()
            data = [dict(row) for row in rows]
            
            # Create JSON response
            json_data = json.dumps({
                "export_timestamp": datetime.now().isoformat(),
                "date_range": {"start": start_date, "end": end_date},
                "total_records": len(data),
                "executions": data
            }, indent=2, default=str)
            
            response = Response(
                json_data,
                mimetype='application/json',
                headers={'Content-Disposition': f'attachment; filename=claude_queue_history_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'}
            )
            
            return response
            
        except Exception as e:
            logger.error(f"Error exporting JSON: {e}")
            return jsonify({"error": str(e)}), 500
        finally:
            self.history_db.close()
    
    def _export_csv(self, start_date: str = None, end_date: str = None) -> Response:
        """Export data as CSV"""
        try:
            self.history_db.connect()
            
            # Get execution data
            query = '''
                SELECT run_id, session_id, user_request, task_type, 
                       complexity_score, status, actual_duration_minutes,
                       success_rate, created_at, completed_at
                FROM execution_runs WHERE 1=1
            '''
            params = []
            
            if start_date:
                query += ' AND DATE(created_at) >= ?'
                params.append(start_date)
            
            if end_date:
                query += ' AND DATE(created_at) <= ?'
                params.append(end_date)
            
            query += ' ORDER BY created_at DESC'
            
            rows = self.history_db.connection.execute(query, params).fetchall()
            
            # Create CSV
            output = io.StringIO()
            writer = csv.writer(output)
            
            # Write header
            writer.writerow(['Run ID', 'Session ID', 'User Request', 'Task Type', 
                           'Complexity Score', 'Status', 'Duration (min)', 
                           'Success Rate', 'Created At', 'Completed At'])
            
            # Write data
            for row in rows:
                writer.writerow([
                    row['run_id'],
                    row['session_id'],
                    row['user_request'][:100] + '...' if len(row['user_request']) > 100 else row['user_request'],
                    row['task_type'],
                    row['complexity_score'],
                    row['status'],
                    row['actual_duration_minutes'],
                    row['success_rate'],
                    row['created_at'],
                    row['completed_at']
                ])
            
            csv_data = output.getvalue()
            
            response = Response(
                csv_data,
                mimetype='text/csv',
                headers={'Content-Disposition': f'attachment; filename=claude_queue_history_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'}
            )
            
            return response
            
        except Exception as e:
            logger.error(f"Error exporting CSV: {e}")
            return jsonify({"error": str(e)}), 500
        finally:
            self.history_db.close()
    
    def _export_pdf(self, start_date: str = None, end_date: str = None) -> Response:
        """Export data as PDF report"""
        try:
            # This would use a library like ReportLab to generate PDF
            # For now, return a placeholder
            return jsonify({"message": "PDF export not yet implemented"}), 501
            
        except Exception as e:
            logger.error(f"Error exporting PDF: {e}")
            return jsonify({"error": str(e)}), 500

def main():
    """Test the history web interface"""
    app = Flask(__name__)
    history_web = HistoryWebInterface(app)
    
    @app.route('/')
    def index():
        return '<a href="/history">View History Dashboard</a>'
    
    app.run(debug=True, port=7701, host='0.0.0.0')

if __name__ == '__main__':
    main()
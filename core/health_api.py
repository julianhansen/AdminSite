#!/usr/bin/env python3
"""
ClaudeQueue Health Monitor API Integration
Provides REST endpoints for health status dashboard integration
"""

from flask import Blueprint, jsonify, request
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

# Global health monitor instance (set by main application)
health_monitor_instance = None

def create_health_api_blueprint(health_monitor) -> Blueprint:
    """Create Flask Blueprint for health monitoring API endpoints"""
    global health_monitor_instance
    health_monitor_instance = health_monitor
    
    health_api = Blueprint('health_api', __name__, url_prefix='/api/health')
    
    @health_api.route('/status', methods=['GET'])
    def get_health_status():
        """Get current health status"""
        try:
            if not health_monitor_instance:
                return jsonify({
                    'error': 'Health monitor not initialized',
                    'status': 'offline'
                }), 503
            
            status = health_monitor_instance.get_health_status()
            return jsonify(status)
        
        except Exception as e:
            logger.error(f"Health status API error: {e}")
            return jsonify({
                'error': str(e),
                'status': 'error'
            }), 500
    
    @health_api.route('/metrics', methods=['GET'])
    def get_health_metrics():
        """Get detailed health metrics"""
        try:
            if not health_monitor_instance:
                return jsonify({'error': 'Health monitor not initialized'}), 503
            
            status = health_monitor_instance.get_health_status()
            return jsonify({
                'metrics': status.get('metrics', {}),
                'timestamp': datetime.now().isoformat()
            })
        
        except Exception as e:
            logger.error(f"Health metrics API error: {e}")
            return jsonify({'error': str(e)}), 500
    
    @health_api.route('/history', methods=['GET'])
    def get_health_history():
        """Get health status history"""
        try:
            if not health_monitor_instance:
                return jsonify({'error': 'Health monitor not initialized'}), 503
            
            # Get query parameters
            limit = request.args.get('limit', 50, type=int)
            hours = request.args.get('hours', type=int)
            
            status = health_monitor_instance.get_health_status()
            history = status.get('history', [])
            
            # Filter by time if hours parameter provided
            if hours:
                cutoff_time = datetime.now() - timedelta(hours=hours)
                history = [
                    h for h in history 
                    if datetime.fromisoformat(h['timestamp']) > cutoff_time
                ]
            
            # Apply limit
            if limit and len(history) > limit:
                history = history[-limit:]
            
            return jsonify({
                'history': history,
                'total_records': len(history),
                'timestamp': datetime.now().isoformat()
            })
        
        except Exception as e:
            logger.error(f"Health history API error: {e}")
            return jsonify({'error': str(e)}), 500
    
    @health_api.route('/alerts', methods=['GET'])
    def get_health_alerts():
        """Get current health alerts/warnings"""
        try:
            if not health_monitor_instance:
                return jsonify({'error': 'Health monitor not initialized'}), 503
            
            status = health_monitor_instance.get_health_status()
            metrics = status.get('metrics', {})
            
            # Extract warnings and critical alerts
            warnings = []
            critical = []
            
            for name, metric in metrics.items():
                if metric['status'] == 'warning':
                    warnings.append({
                        'metric': name,
                        'message': metric['message'],
                        'value': metric['value'],
                        'timestamp': metric['timestamp']
                    })
                elif metric['status'] == 'critical':
                    critical.append({
                        'metric': name,
                        'message': metric['message'],
                        'value': metric['value'],
                        'timestamp': metric['timestamp']
                    })
            
            return jsonify({
                'critical': critical,
                'warnings': warnings,
                'total_alerts': len(critical) + len(warnings),
                'timestamp': datetime.now().isoformat()
            })
        
        except Exception as e:
            logger.error(f"Health alerts API error: {e}")
            return jsonify({'error': str(e)}), 500
    
    @health_api.route('/summary', methods=['GET'])
    def get_health_summary():
        """Get summarized health information for dashboard widgets"""
        try:
            if not health_monitor_instance:
                return jsonify({
                    'status': 'offline',
                    'message': 'Health monitor not initialized'
                }), 503
            
            status = health_monitor_instance.get_health_status()
            metrics = status.get('metrics', {})
            
            # Create summary
            summary = {
                'overall_status': status.get('status', 'unknown'),
                'last_check': status.get('last_check', {}).get('timestamp'),
                'monitoring_active': status.get('monitoring', False),
                'metrics_count': len(metrics),
                'alerts': {
                    'critical': len([m for m in metrics.values() if m['status'] == 'critical']),
                    'warnings': len([m for m in metrics.values() if m['status'] == 'warning']),
                    'healthy': len([m for m in metrics.values() if m['status'] == 'healthy'])
                },
                'key_metrics': {}
            }
            
            # Extract key metrics for dashboard display
            key_metric_names = ['api_health', 'cpu_usage', 'memory_usage', 'queue_backlog']
            for name in key_metric_names:
                if name in metrics:
                    summary['key_metrics'][name] = {
                        'value': metrics[name]['value'],
                        'status': metrics[name]['status'],
                        'message': metrics[name]['message']
                    }
            
            return jsonify(summary)
        
        except Exception as e:
            logger.error(f"Health summary API error: {e}")
            return jsonify({
                'status': 'error',
                'message': str(e)
            }), 500
    
    return health_api

def create_hansen_health_integration() -> Dict[str, Any]:
    """
    Create Hansen Health ecosystem integration data
    Returns standardized health data for HansenHealth dashboard
    """
    try:
        if not health_monitor_instance:
            return {
                'service': 'ClaudeQueue',
                'status': 'offline',
                'message': 'Health monitor not initialized',
                'timestamp': datetime.now().isoformat()
            }
        
        status = health_monitor_instance.get_health_status()
        metrics = status.get('metrics', {})
        
        # Convert to Hansen Health standard format
        hansen_data = {
            'service': 'ClaudeQueue',
            'status': status.get('status', 'unknown'),
            'timestamp': datetime.now().isoformat(),
            'uptime': True if status.get('status') != 'offline' else False,
            'metrics': {
                'response_time': metrics.get('api_health', {}).get('value', 0),
                'cpu_usage': metrics.get('cpu_usage', {}).get('value', 0),
                'memory_usage': metrics.get('memory_usage', {}).get('value', 0),
                'disk_usage': metrics.get('disk_usage', {}).get('value', 0),
                'queue_backlog': metrics.get('queue_backlog', {}).get('value', 0),
                'task_failure_rate': metrics.get('task_failure_rate', {}).get('value', 0)
            },
            'alerts': [],
            'last_check': status.get('last_check', {}).get('timestamp')
        }
        
        # Add alerts
        for name, metric in metrics.items():
            if metric['status'] in ['warning', 'critical']:
                hansen_data['alerts'].append({
                    'severity': metric['status'],
                    'metric': name,
                    'message': metric['message'],
                    'value': metric['value']
                })
        
        return hansen_data
    
    except Exception as e:
        logger.error(f"Hansen Health integration error: {e}")
        return {
            'service': 'ClaudeQueue',
            'status': 'error',
            'message': f'Integration error: {e}',
            'timestamp': datetime.now().isoformat()
        }

# Hansen Health webhook endpoint (if needed)
def create_hansen_webhook_blueprint() -> Blueprint:
    """Create webhook endpoint for Hansen Health integration"""
    
    hansen_webhook = Blueprint('hansen_webhook', __name__, url_prefix='/api/hansen')
    
    @hansen_webhook.route('/health', methods=['GET'])
    def hansen_health_endpoint():
        """Hansen Health integration endpoint"""
        try:
            data = create_hansen_health_integration()
            return jsonify(data)
        except Exception as e:
            logger.error(f"Hansen webhook error: {e}")
            return jsonify({
                'service': 'ClaudeQueue',
                'status': 'error',
                'message': str(e),
                'timestamp': datetime.now().isoformat()
            }), 500
    
    return hansen_webhook
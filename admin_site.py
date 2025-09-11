#!/usr/bin/env python3
"""
Unified Admin Portal for Hansen Projects
Port: 9000 | Domain: paultons.us.kg
Purpose: Centralized admin interface for HansenHealth, HomeAssistant, HansenEmail
"""

from flask import Flask, render_template, request, session, redirect, url_for, jsonify
import requests
import os
import sqlite3
from datetime import datetime
import logging

# Initialize Flask app
app = Flask(__name__)
app.secret_key = os.environ.get('ADMIN_SECRET_KEY', 'dev-secret-change-in-production')

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [ADMIN] %(levelname)s: %(message)s',
    handlers=[
        logging.FileHandler('admin_actions.log'),
        logging.StreamHandler()
    ]
)

# Project configurations
PROJECTS = {
    'hansenhealth': {
        'name': 'HansenHealth',
        'production_port': 8080,
        'development_port': 8081,
        'public_url': 'https://hansenhealth.uk/',
        'description': 'Medical Data System',
        'db_path': 'C:\\HansenHealth\\medical_history.db'
    },
    'homeassistant': {
        'name': 'HomeAssistant',
        'production_port': 7500,
        'development_port': 7501,
        'public_url': 'https://p.rayolvilla.com/',
        'description': 'Home Automation System',
        'db_path': 'C:\\HomeAssistant\\home_assistant.db'
    },
    'hansenemail': {
        'name': 'HansenEmail',
        'production_port': 8000,
        'development_port': 8001,
        'public_url': 'https://email.hansenhealth.uk/',
        'description': 'Email Management System',
        'db_path': 'C:\\HansenEmail\\email_manager.db'
    }
}

def check_service_status(port, host='localhost'):
    """Check if a service is running on the specified port"""
    try:
        response = requests.get(f'http://{host}:{port}/', timeout=3)
        return {
            'status': 'running',
            'status_code': response.status_code,
            'response_time': response.elapsed.total_seconds()
        }
    except requests.exceptions.RequestException as e:
        return {
            'status': 'down',
            'error': str(e),
            'response_time': None
        }

def check_public_url(url):
    """Check if public URL is accessible"""
    try:
        response = requests.get(url, timeout=5, allow_redirects=False)
        return {
            'status': 'accessible',
            'status_code': response.status_code,
            'response_time': response.elapsed.total_seconds()
        }
    except requests.exceptions.RequestException as e:
        return {
            'status': 'inaccessible',
            'error': str(e),
            'response_time': None
        }

@app.route('/')
def unified_dashboard():
    """Main admin dashboard showing all three projects"""
    project_status = {}
    
    for project_id, config in PROJECTS.items():
        project_status[project_id] = {
            'config': config,
            'production': check_service_status(config['production_port']),
            'development': check_service_status(config['development_port']),
            'public': check_public_url(config['public_url'])
        }
    
    return render_template('unified_dashboard.html', 
                         projects=project_status,
                         current_time=datetime.now().strftime('%Y-%m-%d %H:%M:%S'))

@app.route('/api/status')
def api_status():
    """API endpoint for real-time status updates"""
    status = {}
    for project_id, config in PROJECTS.items():
        status[project_id] = {
            'production': check_service_status(config['production_port']),
            'development': check_service_status(config['development_port']),
            'public': check_public_url(config['public_url'])
        }
    return jsonify(status)

@app.route('/admin/<project>')
def project_admin(project):
    """Project-specific admin interface"""
    if project not in PROJECTS:
        return "Project not found", 404
        
    config = PROJECTS[project]
    project_status = {
        'production': check_service_status(config['production_port']),
        'development': check_service_status(config['development_port']),
        'public': check_public_url(config['public_url'])
    }
    
    return render_template(f'project_admin/{project}_admin.html',
                         project=config,
                         status=project_status)

@app.route('/admin/hansenhealth/html-categorizer')
def hansenhealth_html_categorizer():
    """Proxy to HansenHealth HTML categorizer - enhanced version with API path correction"""
    try:
        # Try development port first (enhanced version)
        dev_response = requests.get('http://localhost:8081/html-categorizer', timeout=3)
        if dev_response.status_code == 200:
            content = dev_response.text
            # Rewrite API paths for admin portal
            content = content.replace('"/api/html-files"', '"/admin/hansenhealth/api/html-files"')
            content = content.replace("'/api/html-files'", "'/admin/hansenhealth/api/html-files'")
            content = content.replace('"/api/save-navigation-config"', '"/admin/hansenhealth/api/save-navigation-config"')
            content = content.replace("'/api/save-navigation-config'", "'/admin/hansenhealth/api/save-navigation-config'")
            content = content.replace('"/api/deploy-navigation"', '"/admin/hansenhealth/api/deploy-navigation"')
            content = content.replace("'/api/deploy-navigation'", "'/admin/hansenhealth/api/deploy-navigation'")
            content = content.replace('"/api/navigation-config"', '"/admin/hansenhealth/api/navigation-config"')
            content = content.replace("'/api/navigation-config'", "'/admin/hansenhealth/api/navigation-config'")
            return content
    except:
        pass
    
    try:
        # Fallback to production port
        prod_response = requests.get('http://localhost:8080/html-categorizer', timeout=3)
        content = prod_response.text
        # Rewrite API paths for admin portal
        content = content.replace('"/api/html-files"', '"/admin/hansenhealth/api/html-files"')
        content = content.replace("'/api/html-files'", "'/admin/hansenhealth/api/html-files'")
        content = content.replace('"/api/save-navigation-config"', '"/admin/hansenhealth/api/save-navigation-config"')
        content = content.replace("'/api/save-navigation-config'", "'/admin/hansenhealth/api/save-navigation-config'")
        content = content.replace('"/api/deploy-navigation"', '"/admin/hansenhealth/api/deploy-navigation"')
        content = content.replace("'/api/deploy-navigation'", "'/admin/hansenhealth/api/deploy-navigation'")
        content = content.replace('"/api/navigation-config"', '"/admin/hansenhealth/api/navigation-config"')
        content = content.replace("'/api/navigation-config'", "'/admin/hansenhealth/api/navigation-config'")
        return content
    except Exception as e:
        return f"HTML Categorizer unavailable: {str(e)}", 503

@app.route('/admin/hansenhealth/claude-agents')
def hansenhealth_claude_agents():
    """Proxy to HansenHealth Claude agents dashboard"""
    try:
        response = requests.get('http://localhost:8081/claude-agents', timeout=5)
        return response.content
    except Exception as e:
        return f"Claude Agents dashboard unavailable: {str(e)}", 503

# API Proxy endpoints for HansenHealth HTML Categorizer
# These must be under /admin/hansenhealth/api/ path to match the admin portal structure
@app.route('/admin/hansenhealth/api/html-files')
def proxy_html_files():
    """Proxy to HansenHealth HTML files API for categorizer"""
    try:
        # Try development port first (enhanced version)
        response = requests.get('http://localhost:8081/api/html-files', timeout=5)
        if response.status_code == 200:
            return response.json()
    except:
        pass
    
    try:
        # Fallback to production port
        response = requests.get('http://localhost:8080/api/html-files', timeout=5)
        return response.json()
    except Exception as e:
        return jsonify({'error': f'HTML files API unavailable: {str(e)}'}), 503

@app.route('/admin/hansenhealth/api/save-navigation-config', methods=['POST'])
def proxy_save_navigation_config():
    """Proxy to HansenHealth save navigation config API"""
    try:
        # Try development port first
        response = requests.post(
            'http://localhost:8081/api/save-navigation-config',
            json=request.get_json(),
            headers={'Content-Type': 'application/json'},
            timeout=10
        )
        if response.status_code == 200:
            return response.json()
    except:
        pass
    
    try:
        # Fallback to production port
        response = requests.post(
            'http://localhost:8080/api/save-navigation-config',
            json=request.get_json(),
            headers={'Content-Type': 'application/json'},
            timeout=10
        )
        return response.json()
    except Exception as e:
        return jsonify({'error': f'Save config API unavailable: {str(e)}'}), 503

@app.route('/admin/hansenhealth/api/deploy-navigation', methods=['POST'])
def proxy_deploy_navigation():
    """Proxy to HansenHealth deploy navigation API"""
    try:
        # Try development port first
        response = requests.post(
            'http://localhost:8081/api/deploy-navigation',
            json=request.get_json(),
            headers={'Content-Type': 'application/json'},
            timeout=30  # Longer timeout for deployment
        )
        if response.status_code == 200:
            return response.json()
    except:
        pass
    
    try:
        # Fallback to production port
        response = requests.post(
            'http://localhost:8080/api/deploy-navigation',
            json=request.get_json(),
            headers={'Content-Type': 'application/json'},
            timeout=30
        )
        return response.json()
    except Exception as e:
        return jsonify({'error': f'Deploy API unavailable: {str(e)}'}), 503

@app.route('/admin/hansenhealth/api/navigation-config')
def proxy_navigation_config():
    """Proxy to HansenHealth navigation config API"""
    try:
        # Try development port first
        response = requests.get('http://localhost:8081/api/navigation-config', timeout=5)
        if response.status_code == 200:
            return response.json()
    except:
        pass
    
    try:
        # Fallback to production port
        response = requests.get('http://localhost:8080/api/navigation-config', timeout=5)
        return response.json()
    except Exception as e:
        return jsonify({'error': f'Navigation config API unavailable: {str(e)}'}), 503

@app.route('/logs')
def view_logs():
    """View admin portal logs"""
    try:
        with open('admin_actions.log', 'r') as log_file:
            logs = log_file.readlines()[-100:]  # Last 100 lines
        return render_template('logs.html', logs=logs)
    except FileNotFoundError:
        return render_template('logs.html', logs=["No log file found"])

@app.route('/system-info')
def system_info():
    """System information and diagnostics"""
    import psutil
    import platform
    
    system_data = {
        'platform': platform.system(),
        'platform_version': platform.version(),
        'python_version': platform.python_version(),
        'cpu_percent': psutil.cpu_percent(),
        'memory_percent': psutil.virtual_memory().percent,
        'disk_usage': psutil.disk_usage('C:\\').percent if platform.system() == 'Windows' else psutil.disk_usage('/').percent
    }
    
    return render_template('system_info.html', system=system_data)

@app.route('/health')
def health_check():
    """Health check endpoint for monitoring"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '1.0.0'
    })

if __name__ == '__main__':
    # Log startup
    logging.info("Starting Unified Admin Portal on port 9000")
    logging.info(f"Projects configured: {list(PROJECTS.keys())}")
    
    # Run on port 9000 for admin access
    app.run(
        host='0.0.0.0',  # Allow external access for Cloudflare tunnel
        port=9000,
        debug=False,  # Production-like mode for admin
        threaded=True
    )
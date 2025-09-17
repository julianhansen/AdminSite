# ClaudeQueue - Hansen Project Management Hub

## Overview

ClaudeQueue is the fourth official Hansen PyCharm project, serving as the central administration and management portal for all Hansen services and projects. It provides a unified dashboard for monitoring, managing, and coordinating the three core Hansen projects.

## Core Hansen Projects Managed

1. **HansenHealth** - Medical data monitoring and analysis system
2. **HomeAssistant** - Home automation and IoT management
3. **HansenEmail** - Email processing and management system

## Features

- **Unified Dashboard** - Central monitoring interface for all Hansen services
- **System Information** - Real-time system health and performance metrics
- **HTML Categorizer** - Advanced HTML content classification and processing
- **Log Management** - Centralized logging and audit trail functionality
- **API Proxy** - Secure routing and proxy functionality to other Hansen services
- **Service Monitoring** - Health checks and status monitoring for all projects

## Technology Stack

- **Backend**: Python Flask (v2.3.3)
- **HTTP Client**: Requests (v2.31.0)
- **System Monitoring**: psutil (v5.9.5)
- **Frontend**: HTML5, CSS3, JavaScript
- **Port**: 9000

## Installation and Setup

### Prerequisites
- Python 3.8+
- Virtual environment (recommended)

### Installation Steps

1. **Clone or migrate to PyCharm project directory:**
   ```bash
   cd C:/Users/julia/OneDrive/Julian/PycharmProjects/ClaudeQueue
   ```

2. **Create and activate virtual environment:**
   ```bash
   python -m venv venv
   venv\Scripts\activate  # Windows
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application:**
   ```bash
   python admin_site.py
   ```

5. **Access the dashboard:**
   - URL: http://localhost:9000
   - Admin features available at various endpoints

## Project Structure

```
ClaudeQueue/
├── admin_site.py          # Main Flask application
├── requirements.txt       # Python dependencies
├── admin_actions.log      # Application logs
├── templates/             # HTML templates
│   ├── admin_base.html   # Base template
│   ├── unified_dashboard.html
│   ├── system_info.html
│   ├── logs.html
│   └── project_admin/    # Project-specific templates
└── static/               # Static assets (CSS, JS, images)
```

## API Endpoints

- `/` - Main dashboard
- `/api/status` - Service status API
- `/system-info` - System information page
- `/logs` - Log viewer
- `/categorize_html` - HTML categorization tool
- Various proxy endpoints for Hansen projects

## Integration with Other Hansen Projects

ClaudeQueue acts as the central hub, providing:
- Status monitoring for HansenHealth (port 8080)
- HomeAssistant integration (port 5001) 
- HansenEmail management (port 8000)
- Unified logging and audit trails
- Cross-project analytics and reporting

## Development

### Running in Development Mode
```bash
FLASK_ENV=development python admin_site.py
```

### Adding New Features
1. Create feature branch
2. Add templates to `templates/` directory
3. Update routes in `admin_site.py`
4. Test thoroughly across all Hansen projects
5. Update this README with new features

## Security Considerations

- ClaudeQueue has privileged access to other Hansen services
- Log files contain sensitive operational data
- All API endpoints should be properly secured in production
- Consider implementing authentication for production deployment

## Migration History

**Phase 1 (September 2025):** Migrated from G:/My Drive/AdminSite/ to proper PyCharm project structure at C:/Users/julia/OneDrive/Julian/PycharmProjects/ClaudeQueue

## Future Enhancements

- [ ] GitHub Actions integration for CI/CD
- [ ] Production deployment configuration
- [ ] Enhanced security and authentication
- [ ] Advanced analytics dashboard
- [ ] Automated health checks and alerts
- [ ] Integration with additional Hansen services

## Support

For issues or questions related to ClaudeQueue, refer to the Hansen project documentation or contact the development team.

---

**Project**: ClaudeQueue  
**Version**: 1.0  
**Author**: Julian Hansen  
**Date**: September 2025
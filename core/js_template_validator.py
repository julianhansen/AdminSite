#!/usr/bin/env python3
"""
JavaScript Template Validator for Python Contexts
Validates JavaScript code embedded in Python templates (HTML, Jinja2, etc.)
Specifically designed to catch template literal and escape sequence issues
"""

import re
import json
import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class ValidationIssue:
    """JavaScript validation issue found in template"""
    issue_type: str
    severity: str  # "error", "warning", "info"
    line_number: int
    column: int
    message: str
    suggestion: str
    code_snippet: str

@dataclass
class ValidationResult:
    """Result of JavaScript template validation"""
    is_valid: bool
    issues: List[ValidationIssue]
    total_errors: int
    total_warnings: int
    likely_causes: List[str]

class JavaScriptTemplateValidator:
    """Validates JavaScript code embedded in Python templates"""

    def __init__(self):
        self.common_patterns = self._init_validation_patterns()
        self.template_literal_patterns = self._init_template_literal_patterns()
        self.escape_sequence_patterns = self._init_escape_patterns()

    def _init_validation_patterns(self) -> Dict:
        """Initialize common JavaScript validation patterns"""
        return {
            # Syntax errors
            "unclosed_string": {
                "pattern": r"['\"][^'\"]*$",
                "severity": "error",
                "message": "Unclosed string literal",
                "suggestion": "Add closing quote"
            },
            "unclosed_brace": {
                "pattern": r"\{[^}]*$",
                "severity": "error",
                "message": "Unclosed brace",
                "suggestion": "Add closing brace }"
            },
            "unclosed_bracket": {
                "pattern": r"\[[^\]]*$",
                "severity": "error",
                "message": "Unclosed bracket",
                "suggestion": "Add closing bracket ]"
            },
            "unclosed_paren": {
                "pattern": r"\([^)]*$",
                "severity": "error",
                "message": "Unclosed parenthesis",
                "suggestion": "Add closing parenthesis )"
            },

            # Common typos
            "missing_semicolon": {
                "pattern": r"}\s*\n\s*[a-zA-Z]",
                "severity": "warning",
                "message": "Possible missing semicolon",
                "suggestion": "Add semicolon after statement"
            },
            "double_equals": {
                "pattern": r"[^!=]==(?!=)",
                "severity": "warning",
                "message": "Use === for strict equality",
                "suggestion": "Replace == with ==="
            },

            # Template specific issues
            "invalid_variable_name": {
                "pattern": r"\b\d+[a-zA-Z]",
                "severity": "error",
                "message": "Invalid variable name starting with number",
                "suggestion": "Variable names cannot start with numbers"
            }
        }

    def _init_template_literal_patterns(self) -> Dict:
        """Initialize template literal specific patterns - the root cause of the 43-minute failure"""
        return {
            # Double backslash issues (main culprit)
            "double_backslash_newline": {
                "pattern": r"\\\\n",
                "severity": "error",
                "message": "Double backslash before newline - likely template literal issue",
                "suggestion": "Replace \\\\n with \\n or use raw string in Python template"
            },
            "double_backslash_tab": {
                "pattern": r"\\\\t",
                "severity": "error",
                "message": "Double backslash before tab - likely template literal issue",
                "suggestion": "Replace \\\\t with \\t or use raw string in Python template"
            },
            "double_backslash_quote": {
                "pattern": r"\\\\['\"]",
                "severity": "error",
                "message": "Double backslash before quote - likely template literal issue",
                "suggestion": "Replace \\\\\" with \\\" or use raw string in Python template"
            },

            # Template literal syntax in wrong context
            "template_literal_in_quotes": {
                "pattern": r"['\"].*`.*`.*['\"]",
                "severity": "error",
                "message": "Template literal syntax inside quoted string",
                "suggestion": "Use template literals directly or escape backticks"
            },
            "invalid_template_interpolation": {
                "pattern": r"`[^`]*\$\{[^}]*\}[^`]*`",
                "severity": "warning",
                "message": "Template literal interpolation - verify variables exist",
                "suggestion": "Ensure interpolated variables are defined"
            },

            # Python template context issues
            "python_variable_in_js": {
                "pattern": r"\{\{\s*[a-zA-Z_][a-zA-Z0-9_]*\s*\}\}",
                "severity": "warning",
                "message": "Python template variable in JavaScript context",
                "suggestion": "Ensure variable is properly escaped for JavaScript"
            },
            "jinja_filter_in_js": {
                "pattern": r"\{\{\s*[^}]*\|[^}]*\}\}",
                "severity": "warning",
                "message": "Jinja2 filter in JavaScript context",
                "suggestion": "Apply JSON encoding or safe filter for JavaScript"
            }
        }

    def _init_escape_patterns(self) -> Dict:
        """Initialize escape sequence validation patterns"""
        return {
            "invalid_escape": {
                "pattern": r"\\[^'\"\\nrtbfuv0]",
                "severity": "error",
                "message": "Invalid escape sequence",
                "suggestion": "Use valid escape sequences or double backslash"
            },
            "unicode_escape": {
                "pattern": r"\\u[0-9a-fA-F]{0,3}(?![0-9a-fA-F])",
                "severity": "error",
                "message": "Incomplete Unicode escape sequence",
                "suggestion": "Unicode escapes must be 4 hex digits: \\uXXXX"
            },
            "hex_escape": {
                "pattern": r"\\x[0-9a-fA-F]{0,1}(?![0-9a-fA-F])",
                "severity": "error",
                "message": "Incomplete hex escape sequence",
                "suggestion": "Hex escapes must be 2 hex digits: \\xXX"
            }
        }

    def validate_template_javascript(self, content: str, template_type: str = "html") -> ValidationResult:
        """
        Validate JavaScript code within a template

        Args:
            content: Template content containing JavaScript
            template_type: Type of template ("html", "jinja2", "django", etc.)

        Returns:
            ValidationResult with all detected issues
        """
        issues = []

        # Extract JavaScript blocks from template
        js_blocks = self._extract_javascript_blocks(content, template_type)

        for block in js_blocks:
            block_issues = self._validate_javascript_block(
                block["code"],
                block["start_line"],
                block["context"]
            )
            issues.extend(block_issues)

        # Count issues by severity
        total_errors = sum(1 for issue in issues if issue.severity == "error")
        total_warnings = sum(1 for issue in issues if issue.severity == "warning")

        # Determine likely causes
        likely_causes = self._analyze_likely_causes(issues)

        return ValidationResult(
            is_valid=total_errors == 0,
            issues=issues,
            total_errors=total_errors,
            total_warnings=total_warnings,
            likely_causes=likely_causes
        )

    def _extract_javascript_blocks(self, content: str, template_type: str) -> List[Dict]:
        """Extract JavaScript code blocks from template"""
        js_blocks = []
        lines = content.split('\n')

        # Pattern for script tags
        script_pattern = re.compile(r'<script[^>]*>(.*?)</script>', re.DOTALL | re.IGNORECASE)
        inline_js_pattern = re.compile(r'on\w+\s*=\s*["\']([^"\']*)["\']', re.IGNORECASE)

        current_line = 0
        for i, line in enumerate(lines):
            current_line = i + 1

            # Find script blocks
            for match in script_pattern.finditer(line):
                js_code = match.group(1).strip()
                if js_code:
                    js_blocks.append({
                        "code": js_code,
                        "start_line": current_line,
                        "context": "script_block",
                        "raw_match": match.group(0)
                    })

            # Find inline event handlers
            for match in inline_js_pattern.finditer(line):
                js_code = match.group(1).strip()
                if js_code:
                    js_blocks.append({
                        "code": js_code,
                        "start_line": current_line,
                        "context": "inline_handler",
                        "raw_match": match.group(0)
                    })

        # Handle multi-line script blocks more carefully
        in_script = False
        script_content = []
        script_start_line = 0

        for i, line in enumerate(lines):
            if '<script' in line.lower():
                in_script = True
                script_start_line = i + 1
                script_content = []

                # Check if script closes on same line
                if '</script>' in line.lower():
                    script_match = re.search(r'<script[^>]*>(.*?)</script>', line, re.DOTALL | re.IGNORECASE)
                    if script_match:
                        js_code = script_match.group(1).strip()
                        if js_code:
                            js_blocks.append({
                                "code": js_code,
                                "start_line": script_start_line,
                                "context": "script_block",
                                "raw_match": script_match.group(0)
                            })
                    in_script = False
                continue

            if in_script:
                if '</script>' in line.lower():
                    js_code = '\n'.join(script_content).strip()
                    if js_code:
                        js_blocks.append({
                            "code": js_code,
                            "start_line": script_start_line,
                            "context": "script_block",
                            "raw_match": js_code
                        })
                    in_script = False
                    script_content = []
                else:
                    script_content.append(line)

        return js_blocks

    def _validate_javascript_block(self, js_code: str, start_line: int, context: str) -> List[ValidationIssue]:
        """Validate a single JavaScript code block"""
        issues = []
        lines = js_code.split('\n')

        for line_idx, line in enumerate(lines):
            line_number = start_line + line_idx

            # Check common patterns
            for pattern_name, pattern_info in self.common_patterns.items():
                matches = re.finditer(pattern_info["pattern"], line)
                for match in matches:
                    issue = ValidationIssue(
                        issue_type=pattern_name,
                        severity=pattern_info["severity"],
                        line_number=line_number,
                        column=match.start() + 1,
                        message=pattern_info["message"],
                        suggestion=pattern_info["suggestion"],
                        code_snippet=line.strip()
                    )
                    issues.append(issue)

            # Check template literal patterns (CRITICAL for Julian's projects)
            for pattern_name, pattern_info in self.template_literal_patterns.items():
                matches = re.finditer(pattern_info["pattern"], line)
                for match in matches:
                    issue = ValidationIssue(
                        issue_type=pattern_name,
                        severity=pattern_info["severity"],
                        line_number=line_number,
                        column=match.start() + 1,
                        message=pattern_info["message"],
                        suggestion=pattern_info["suggestion"],
                        code_snippet=line.strip()
                    )
                    issues.append(issue)

            # Check escape sequence patterns
            for pattern_name, pattern_info in self.escape_sequence_patterns.items():
                matches = re.finditer(pattern_info["pattern"], line)
                for match in matches:
                    issue = ValidationIssue(
                        issue_type=pattern_name,
                        severity=pattern_info["severity"],
                        line_number=line_number,
                        column=match.start() + 1,
                        message=pattern_info["message"],
                        suggestion=pattern_info["suggestion"],
                        code_snippet=line.strip()
                    )
                    issues.append(issue)

        return issues

    def _analyze_likely_causes(self, issues: List[ValidationIssue]) -> List[str]:
        """Analyze issues to determine likely root causes"""
        causes = []

        # Count issue types
        issue_counts = {}
        for issue in issues:
            issue_counts[issue.issue_type] = issue_counts.get(issue.issue_type, 0) + 1

        # Template literal issues (main culprit from failure analysis)
        template_literal_issues = [
            "double_backslash_newline", "double_backslash_tab", "double_backslash_quote",
            "template_literal_in_quotes", "invalid_template_interpolation"
        ]

        if any(issue_type in issue_counts for issue_type in template_literal_issues):
            causes.append("Template literal syntax issues - likely Python template context problems")

        # Python template context issues
        python_context_issues = ["python_variable_in_js", "jinja_filter_in_js"]
        if any(issue_type in issue_counts for issue_type in python_context_issues):
            causes.append("Python template variables not properly escaped for JavaScript")

        # Escape sequence issues
        escape_issues = ["invalid_escape", "unicode_escape", "hex_escape"]
        if any(issue_type in issue_counts for issue_type in escape_issues):
            causes.append("Escape sequence problems - check string literals and raw strings")

        # Syntax errors
        syntax_issues = ["unclosed_string", "unclosed_brace", "unclosed_bracket", "unclosed_paren"]
        if any(issue_type in issue_counts for issue_type in syntax_issues):
            causes.append("Basic JavaScript syntax errors - check for missing closing characters")

        # If many double backslash issues, specifically flag the 43-minute failure pattern
        double_backslash_count = sum(issue_counts.get(issue_type, 0) for issue_type in
                                   ["double_backslash_newline", "double_backslash_tab", "double_backslash_quote"])
        if double_backslash_count >= 2:
            causes.append("CRITICAL: Double backslash pattern detected - this was the root cause of the 43-minute debugging failure")

        return causes

    def get_specific_fixes(self, issues: List[ValidationIssue]) -> List[str]:
        """Get specific fix recommendations based on detected issues"""
        fixes = []

        for issue in issues:
            if issue.issue_type.startswith("double_backslash"):
                fixes.append(f"Line {issue.line_number}: {issue.suggestion}")
                fixes.append("IMPORTANT: Use raw strings in Python templates or single backslashes")

            elif issue.issue_type == "python_variable_in_js":
                fixes.append(f"Line {issue.line_number}: Use |tojson filter for JavaScript context")

            elif issue.issue_type == "template_literal_in_quotes":
                fixes.append(f"Line {issue.line_number}: Remove quotes around template literal or escape backticks")

        return list(set(fixes))  # Remove duplicates

# Global validator instance
js_template_validator = JavaScriptTemplateValidator()

def validate_template_file(file_path: str) -> ValidationResult:
    """Validate JavaScript in a template file"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Determine template type from file extension
        template_type = "html"
        if file_path.endswith('.j2') or file_path.endswith('.jinja2'):
            template_type = "jinja2"
        elif file_path.endswith('.django'):
            template_type = "django"

        return js_template_validator.validate_template_javascript(content, template_type)

    except Exception as e:
        logger.error(f"Failed to validate template file {file_path}: {e}")
        return ValidationResult(
            is_valid=False,
            issues=[],
            total_errors=1,
            total_warnings=0,
            likely_causes=[f"File read error: {str(e)}"]
        )

def quick_validate_js_snippet(js_code: str) -> ValidationResult:
    """Quick validation of a JavaScript code snippet"""
    return js_template_validator.validate_template_javascript(f"<script>{js_code}</script>", "html")

# Example usage:
# result = validate_template_file("templates/navigation.html")
# if not result.is_valid:
#     print(f"Found {result.total_errors} errors, {result.total_warnings} warnings")
#     for cause in result.likely_causes:
#         print(f"Likely cause: {cause}")
#     for issue in result.issues:
#         print(f"Line {issue.line_number}: {issue.message} - {issue.suggestion}")
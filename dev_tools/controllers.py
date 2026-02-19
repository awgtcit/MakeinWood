"""
MakeinWood — Developer Tools Controllers
REST API endpoints for file operations, backups, and code modifications.
"""
import os
import json
from pathlib import Path
from datetime import datetime, timezone
from flask import request, jsonify, g
import structlog

from dev_tools import dev_tools_bp
from dev_tools.services import FileModificationService
from auth.decorators import require_permissions
from common.audit import AuditLogger
from common.responses import success_response, error_response

logger = structlog.get_logger(__name__)


@dev_tools_bp.route('/files/read', methods=['POST'])
@require_permissions('developer.tools')
def read_file():
    """
    Read file content for editing.
    
    Request:
        {
            "path": "templates/admin/analytics.html"
        }
    
    Response:
        {
            "success": true,
            "data": {
                "path": "templates/admin/analytics.html",
                "content": "...",
                "size_bytes": 15420,
                "last_modified": "2026-02-17T10:30:00Z",
                "encoding": "utf-8",
                "line_count": 342
            }
        }
    """
    try:
        data = request.get_json()
        file_path = data.get('path') if data else None
        
        if not file_path:
            return error_response("Missing 'path' parameter", status_code=400)
        
        file_service = FileModificationService()
        result = file_service.read_file(file_path)
        
        if 'error' in result:
            return error_response(result['error'], status_code=400)
        
        # Audit log
        AuditLogger.log(
            action='file.read',
            resource_type='file',
            resource_id=file_path,
            details={'operation': 'read', 'size': result['size_bytes']}
        )
        
        return success_response(result)
    
    except Exception as e:
        logger.error("file_read_failed", error=str(e), path=file_path if 'file_path' in locals() else 'unknown')
        return error_response(f"Failed to read file: {str(e)}", status_code=500)


@dev_tools_bp.route('/files/write', methods=['POST'])
@require_permissions('developer.tools')
def write_file():
    """
    Write file content with automatic backup.
    
    Request:
        {
            "path": "templates/admin/analytics.html",
            "content": "<!DOCTYPE html>...",
            "create_backup": true,
            "change_description": "Added Chart.js visualizations"
        }
    
    Response:
        {
            "success": true,
            "data": {
                "path": "templates/admin/analytics.html",
                "backup_created": true,
                "backup_path": ".backups/templates/admin/analytics.html/2026-02-17_14-30-15.backup",
                "bytes_written": 15420,
                "template_cache_cleared": true
            }
        }
    """
    try:
        data = request.get_json()
        file_path = data.get('path') if data else None
        content = data.get('content') if data else None
        create_backup = data.get('create_backup', True) if data else True
        change_description = data.get('change_description', 'AI modification') if data else 'AI modification'
        
        if not file_path or content is None:
            return error_response("Missing 'path' or 'content' parameter", status_code=400)
        
        file_service = FileModificationService()
        result = file_service.write_file(
            file_path=file_path,
            content=content,
            create_backup=create_backup,
            change_description=change_description
        )
        
        if 'error' in result:
            return error_response(result['error'], status_code=400)
        
        # Audit log
        AuditLogger.log(
            action='file.modified',
            resource_type='file',
            resource_id=file_path,
            details={
                'operation': 'write',
                'bytes_written': result['bytes_written'],
                'backup_created': result['backup_created'],
                'description': change_description
            }
        )
        
        logger.info("file_modified", 
                   path=file_path, 
                   bytes=result['bytes_written'],
                   backup=result['backup_created'])
        
        return success_response(result)
    
    except Exception as e:
        logger.error("file_write_failed", error=str(e), path=file_path if 'file_path' in locals() else 'unknown')
        return error_response(f"Failed to write file: {str(e)}", status_code=500)


@dev_tools_bp.route('/files/backups', methods=['GET'])
@require_permissions('developer.tools')
def list_backups():
    """
    List all backups for a file.
    
    Query Params:
        ?path=templates/admin/analytics.html
    
    Response:
        {
            "success": true,
            "data": {
                "file_path": "templates/admin/analytics.html",
                "backups": [
                    {
                        "timestamp": "2026-02-17T14:30:15Z",
                        "backup_path": ".backups/...",
                        "description": "AI: Added Chart.js",
                        "size_bytes": 14200,
                        "can_rollback": true
                    }
                ],
                "total_count": 5,
                "total_size_bytes": 71000
            }
        }
    """
    try:
        file_path = request.args.get('path')
        
        if not file_path:
            return error_response("Missing 'path' parameter", status_code=400)
        
        file_service = FileModificationService()
        result = file_service.list_backups(file_path)
        
        if 'error' in result:
            return error_response(result['error'], status_code=400)
        
        return success_response(result)
    
    except Exception as e:
        logger.error("list_backups_failed", error=str(e), path=file_path if 'file_path' in locals() else 'unknown')
        return error_response(f"Failed to list backups: {str(e)}", status_code=500)


@dev_tools_bp.route('/files/rollback', methods=['POST'])
@require_permissions('developer.tools')
def rollback_file():
    """
    Rollback file to a previous backup.
    
    Request:
        {
            "path": "templates/admin/analytics.html",
            "backup_timestamp": "2026-02-17T14:30:15Z"
        }
    
    Response:
        {
            "success": true,
            "data": {
                "path": "templates/admin/analytics.html",
                "restored_from": ".backups/...",
                "backup_of_current": ".backups/...backup",
                "message": "File restored successfully"
            }
        }
    """
    try:
        data = request.get_json()
        file_path = data.get('path') if data else None
        backup_timestamp = data.get('backup_timestamp') if data else None
        
        if not file_path or not backup_timestamp:
            return error_response("Missing 'path' or 'backup_timestamp' parameter", status_code=400)
        
        file_service = FileModificationService()
        result = file_service.rollback_file(file_path, backup_timestamp)
        
        if 'error' in result:
            return error_response(result['error'], status_code=400)
        
        # Audit log
        AuditLogger.log(
            action='file.rollback',
            resource_type='file',
            resource_id=file_path,
            details={
                'operation': 'rollback',
                'backup_timestamp': backup_timestamp,
                'restored_from': result['restored_from']
            }
        )
        
        logger.info("file_rolled_back", path=file_path, backup=backup_timestamp)
        
        return success_response(result)
    
    except Exception as e:
        logger.error("rollback_failed", error=str(e), path=file_path if 'file_path' in locals() else 'unknown')
        return error_response(f"Failed to rollback file: {str(e)}", status_code=500)


@dev_tools_bp.route('/preview', methods=['POST'])
@require_permissions('developer.tools')
def preview_changes():
    """
    Preview template changes without saving.
    Renders template content in-memory and returns rendered HTML.
    
    Request:
        {
            "template_path": "admin/analytics.html",
            "content": "{% extends 'base.html' %}...",
            "context": {"title": "Analytics", "data": [...]}
        }
    
    Response:
        {
            "success": true,
            "data": {
                "rendered_html": "<!DOCTYPE html>...",
                "render_time_ms": 45,
                "warnings": []
            }
        }
    """
    try:
        data = request.get_json()
        template_path = data.get('template_path') if data else None
        content = data.get('content') if data else None
        context = data.get('context', {}) if data else {}
        
        if not template_path or content is None:
            return error_response("Missing 'template_path' or 'content' parameter", status_code=400)
        
        file_service = FileModificationService()
        result = file_service.preview_template(template_path, content, context)
        
        if 'error' in result:
            return error_response(result['error'], status_code=400)
        
        return success_response(result)
    
    except Exception as e:
        logger.error("preview_failed", error=str(e), template=template_path if 'template_path' in locals() else 'unknown')
        return error_response(f"Failed to preview: {str(e)}", status_code=500)

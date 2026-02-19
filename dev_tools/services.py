"""
MakeinWood — File Modification Service
Handles safe file operations with validation, backup, and rollback.
"""
import os
import json
import hashlib
import shutil
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional, Dict, Any
import structlog
from flask import current_app
from jinja2 import Environment, FileSystemLoader, TemplateSyntaxError

logger = structlog.get_logger(__name__)


class FileModificationService:
    """
    Service for safe file modifications with automatic backup and validation.
    """
    
    # Whitelist: Only these directories can be modified
    ALLOWED_DIRS = ['templates', 'static/css', 'static/js']
    
    # Blacklist: Never allow these file types
    FORBIDDEN_EXTENSIONS = ['.py', '.pyc', '.pyo', '.so', '.dll', '.exe', '.sh', '.bat', '.env']
    
    # Blacklist: Never allow these specific files
    FORBIDDEN_FILES = ['config.py', 'wsgi.py', 'app.py', '.env', 'requirements.txt']
    
    # Maximum file size (5MB)
    MAX_FILE_SIZE = 5 * 1024 * 1024
    
    def __init__(self):
        self.base_path = Path(current_app.root_path)
        self.backup_dir = self.base_path / '.backups'
        self.backup_dir.mkdir(exist_ok=True)
    
    def _validate_path(self, file_path: str) -> Dict[str, Any]:
        """
        Validate file path against security rules.
        
        Returns dict with 'valid' bool and optional 'error' message.
        """
        # Normalize path
        try:
            full_path = (self.base_path / file_path).resolve()
        except Exception as e:
            return {'valid': False, 'error': f"Invalid path: {str(e)}"}
        
        # Check if path is within base directory
        if not str(full_path).startswith(str(self.base_path)):
            return {'valid': False, 'error': "Path traversal detected"}
        
        # Get relative path from base
        try:
            rel_path = full_path.relative_to(self.base_path)
        except ValueError:
            return {'valid': False, 'error': "Path outside project directory"}
        
        # Check if in allowed directory
        path_parts = rel_path.parts
        if not path_parts or path_parts[0] not in self.ALLOWED_DIRS:
            if len(path_parts) >= 2 and f"{path_parts[0]}/{path_parts[1]}" not in self.ALLOWED_DIRS:
                return {'valid': False, 'error': f"Directory '{path_parts[0]}' not in whitelist. Allowed: {self.ALLOWED_DIRS}"}
        
        # Check forbidden file extensions
        if any(str(full_path).endswith(ext) for ext in self.FORBIDDEN_EXTENSIONS):
            return {'valid': False, 'error': f"File extension not allowed. Forbidden: {self.FORBIDDEN_EXTENSIONS}"}
        
        # Check forbidden specific files
        if full_path.name in self.FORBIDDEN_FILES:
            return {'valid': False, 'error': f"Cannot modify system file: {full_path.name}"}
        
        return {'valid': True, 'full_path': full_path, 'rel_path': rel_path}
    
    def read_file(self, file_path: str) -> Dict[str, Any]:
        """
        Read file content safely.
        
        Returns:
            {
                'path': str,
                'content': str,
                'size_bytes': int,
                'last_modified': str (ISO format),
                'encoding': str,
                'line_count': int
            }
        """
        validation = self._validate_path(file_path)
        if not validation['valid']:
            return {'error': validation['error']}
        
        full_path = validation['full_path']
        
        if not full_path.exists():
            return {'error': f"File not found: {file_path}"}
        
        if not full_path.is_file():
            return {'error': f"Path is not a file: {file_path}"}
        
        # Check file size
        file_size = full_path.stat().st_size
        if file_size > self.MAX_FILE_SIZE:
            return {'error': f"File too large: {file_size} bytes (max: {self.MAX_FILE_SIZE})"}
        
        try:
            # Try UTF-8 first
            content = full_path.read_text(encoding='utf-8')
            encoding = 'utf-8'
        except UnicodeDecodeError:
            try:
                # Fallback to latin-1
                content = full_path.read_text(encoding='latin-1')
                encoding = 'latin-1'
            except Exception as e:
                return {'error': f"Cannot decode file: {str(e)}"}
        
        last_modified = datetime.fromtimestamp(full_path.stat().st_mtime, tz=timezone.utc)
        
        return {
            'path': file_path,
            'content': content,
            'size_bytes': file_size,
            'last_modified': last_modified.isoformat(),
            'encoding': encoding,
            'line_count': content.count('\n') + 1
        }
    
    def write_file(
        self, 
        file_path: str, 
        content: str, 
        create_backup: bool = True,
        change_description: str = "AI modification"
    ) -> Dict[str, Any]:
        """
        Write file content with optional backup.
        
        Returns:
            {
                'path': str,
                'backup_created': bool,
                'backup_path': str (if backup created),
                'bytes_written': int,
                'template_cache_cleared': bool
            }
        """
        validation = self._validate_path(file_path)
        if not validation['valid']:
            return {'error': validation['error']}
        
        full_path = validation['full_path']
        
        # Check content size
        content_bytes = content.encode('utf-8')
        if len(content_bytes) > self.MAX_FILE_SIZE:
            return {'error': f"Content too large: {len(content_bytes)} bytes (max: {self.MAX_FILE_SIZE})"}
        
        backup_path = None
        backup_created = False
        
        # Create backup if file exists and backup requested
        if create_backup and full_path.exists():
            backup_result = self._create_backup(full_path, validation['rel_path'], change_description)
            if 'error' in backup_result:
                return backup_result
            backup_path = backup_result['backup_path']
            backup_created = True
        
        # Ensure parent directory exists
        full_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Write atomically: write to temp file, then rename
        temp_path = full_path.with_suffix(full_path.suffix + '.tmp')
        try:
            temp_path.write_text(content, encoding='utf-8')
            
            # Atomic rename
            if full_path.exists():
                full_path.unlink()
            temp_path.rename(full_path)
            
            logger.info("file_written", path=str(file_path), bytes=len(content_bytes), backup=backup_created)
            
            # Clear Jinja2 template cache if template modified
            template_cache_cleared = False
            if str(validation['rel_path']).startswith('templates'):
                try:
                    from flask import current_app
                    if hasattr(current_app, 'jinja_env') and current_app.jinja_env.cache:
                        current_app.jinja_env.cache.clear()
                        template_cache_cleared = True
                        logger.debug("template_cache_cleared", path=file_path)
                except Exception as e:
                    logger.warning("template_cache_clear_failed", error=str(e))
            
            result = {
                'path': file_path,
                'backup_created': backup_created,
                'bytes_written': len(content_bytes),
                'template_cache_cleared': template_cache_cleared
            }
            
            if backup_path:
                result['backup_path'] = str(backup_path)
            
            return result
        
        except Exception as e:
            # Clean up temp file on error
            if temp_path.exists():
                temp_path.unlink()
            return {'error': f"Failed to write file: {str(e)}"}
    
    def _create_backup(self, full_path: Path, rel_path: Path, description: str) -> Dict[str, Any]:
        """Create timestamped backup of file."""
        try:
            # Create backup directory structure
            backup_file_dir = self.backup_dir / rel_path.parent / rel_path.name
            backup_file_dir.mkdir(parents=True, exist_ok=True)
            
            # Generate backup filename with timestamp
            timestamp = datetime.now(timezone.utc).strftime('%Y-%m-%d_%H-%M-%S')
            backup_filename = f"{timestamp}.backup"
            backup_path = backup_file_dir / backup_filename
            
            # Copy file to backup
            shutil.copy2(full_path, backup_path)
            
            # Update metadata
            metadata_path = backup_file_dir / 'metadata.json'
            metadata = self._load_metadata(metadata_path)
            
            # Calculate file hash
            file_hash = hashlib.sha256(full_path.read_bytes()).hexdigest()[:16]
            
            metadata['file_path'] = str(rel_path)
            if 'backups' not in metadata:
                metadata['backups'] = []
            
            metadata['backups'].append({
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'backup_file': str(backup_path.relative_to(self.base_path)),
                'description': description,
                'size_bytes': full_path.stat().st_size,
                'file_hash': file_hash,
                'can_rollback': True
            })
            
            # Keep only last 10 backups
            if len(metadata['backups']) > 10:
                old_backup = metadata['backups'].pop(0)
                old_backup_path = self.base_path / old_backup['backup_file']
                if old_backup_path.exists():
                    old_backup_path.unlink()
            
            metadata['last_backup'] = datetime.now(timezone.utc).isoformat()
            self._save_metadata(metadata_path, metadata)
            
            return {'backup_path': backup_path}
        
        except Exception as e:
            logger.error("backup_creation_failed", error=str(e), path=str(full_path))
            return {'error': f"Backup failed: {str(e)}"}
    
    def list_backups(self, file_path: str) -> Dict[str, Any]:
        """List all backups for a file."""
        validation = self._validate_path(file_path)
        if not validation['valid']:
            return {'error': validation['error']}
        
        rel_path = validation['rel_path']
        backup_file_dir = self.backup_dir / rel_path.parent / rel_path.name
        metadata_path = backup_file_dir / 'metadata.json'
        
        if not metadata_path.exists():
            return {
                'file_path': file_path,
                'backups': [],
                'total_count': 0,
                'total_size_bytes': 0
            }
        
        metadata = self._load_metadata(metadata_path)
        backups = metadata.get('backups', [])
        
        total_size = sum(b.get('size_bytes', 0) for b in backups)
        
        return {
            'file_path': file_path,
            'backups': backups,
            'total_count': len(backups),
            'total_size_bytes': total_size
        }
    
    def rollback_file(self, file_path: str, backup_timestamp: str) -> Dict[str, Any]:
        """Rollback file to a specific backup."""
        validation = self._validate_path(file_path)
        if not validation['valid']:
            return {'error': validation['error']}
        
        full_path = validation['full_path']
        rel_path = validation['rel_path']
        
        # Find backup
        backups_result = self.list_backups(file_path)
        if 'error' in backups_result:
            return backups_result
        
        target_backup = None
        for backup in backups_result['backups']:
            if backup['timestamp'] == backup_timestamp:
                target_backup = backup
                break
        
        if not target_backup:
            return {'error': f"Backup not found for timestamp: {backup_timestamp}"}
        
        backup_file_path = self.base_path / target_backup['backup_file']
        if not backup_file_path.exists():
            return {'error': f"Backup file missing: {backup_file_path}"}
        
        try:
            # Backup current file before rollback
            current_backup = None
            if full_path.exists():
                current_backup = self._create_backup(full_path, rel_path, f"Pre-rollback backup (rolling back to {backup_timestamp})")
                if 'error' in current_backup:
                    return current_backup
            
            # Copy backup to original location
            shutil.copy2(backup_file_path, full_path)
            
            logger.info("file_rolled_back", path=file_path, backup=backup_timestamp)
            
            return {
                'path': file_path,
                'restored_from': str(backup_file_path),
                'backup_of_current': current_backup.get('backup_path', 'N/A') if current_backup else 'N/A',
                'message': 'File restored successfully'
            }
        
        except Exception as e:
            return {'error': f"Rollback failed: {str(e)}"}
    
    def preview_template(self, template_path: str, content: str, context: Optional[Dict] = None) -> Dict[str, Any]:
        """Render template content without saving to disk."""
        if context is None:
            context = {}
        
        try:
            import time
            start_time = time.time()
            
            # Create temporary Jinja2 environment
            env = Environment(
                loader=FileSystemLoader(self.base_path / 'templates'),
                autoescape=True
            )
            
            # Compile template from string
            template = env.from_string(content)
            
            # Render
            rendered_html = template.render(**context)
            
            render_time_ms = int((time.time() - start_time) * 1000)
            
            return {
                'rendered_html': rendered_html,
                'render_time_ms': render_time_ms,
                'warnings': []
            }
        
        except TemplateSyntaxError as e:
            return {
                'error': f"Template syntax error: {str(e)}",
                'line': e.lineno,
                'message': e.message
            }
        except Exception as e:
            return {'error': f"Preview failed: {str(e)}"}
    
    def _load_metadata(self, metadata_path: Path) -> Dict:
        """Load backup metadata JSON."""
        if not metadata_path.exists():
            return {}
        try:
            return json.loads(metadata_path.read_text())
        except:
            return {}
    
    def _save_metadata(self, metadata_path: Path, metadata: Dict):
        """Save backup metadata JSON."""
        metadata_path.write_text(json.dumps(metadata, indent=2))

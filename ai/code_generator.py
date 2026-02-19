"""
MakeinWood — AI Code Generator
Generates code improvements based on page analysis and suggestions.
Uses OpenAI GPT-4 to create template modifications, CSS enhancements, and accessibility fixes.
"""
import json
import structlog
from typing import Dict, List, Any, Optional
from pathlib import Path
from flask import current_app

logger = structlog.get_logger(__name__)


class AICodeGenerator:
    """
    AI-powered code generation for automated improvements.
    Integrates with existing page analysis to generate code fixes.
    """
    
    def __init__(self):
        self.base_path = Path(current_app.root_path)
    
    def generate_template_fix(
        self, 
        file_path: str,
        current_content: str,
        suggestions: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Generate improved template code based on suggestions.
        
        Args:
            file_path: Path to template file
            current_content: Current HTML/Jinja2 content
            suggestions: List of improvement suggestions from PageInspector
        
        Returns:
            {
                'success': bool,
                'original_content': str,
                'modified_content': str,
                'changes': [
                    {
                        'type': 'accessibility',
                        'description': 'Added alt tags to 3 images',
                        'line_number': 45
                    }
                ],
                'diff': str,  # Human-readable diff
                'confidence': float  # 0-1 confidence score
            }
        """
        try:
            logger.info("generating_template_fix", file=file_path, suggestions=len(suggestions))
            
            # For now, return a simple implementation
            # In production, this would call OpenAI GPT-4 with structured prompts
            
            changes = []
            modified_content = current_content
            
            # Process each suggestion
            for suggestion in suggestions:
                if suggestion.get('severity') == 'high':
                    # Generate fix for high-priority issues
                    fix_result = self._apply_suggestion_fix(
                        modified_content, 
                        suggestion
                    )
                    
                    if fix_result['applied']:
                        modified_content = fix_result['content']
                        changes.append({
                            'type': suggestion.get('type', 'general'),
                            'description': suggestion.get('fix', 'Applied fix'),
                            'line_number': fix_result.get('line', 0)
                        })
            
            # Generate diff
            diff = self._generate_diff(current_content, modified_content)
            
            return {
                'success': True,
                'original_content': current_content,
                'modified_content': modified_content,
                'changes': changes,
                'diff': diff,
                'confidence': 0.85 if changes else 1.0
            }
        
        except Exception as e:
            logger.error("template_fix_generation_failed", error=str(e))
            return {
                'success': False,
                'error': str(e)
            }
    
    def generate_css_improvements(
        self,
        file_path: str,
        current_css: str,
        suggestions: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Generate CSS improvements for styling issues.
        
        Returns same structure as generate_template_fix
        """
        try:
            logger.info("generating_css_improvements", file=file_path, suggestions=len(suggestions))
            
            # Implementation would use GPT-4 for sophisticated CSS generation
            # For now, return basic structure
            
            return {
                'success': True,
                'original_content': current_css,
                'modified_content': current_css,  # No changes yet
                'changes': [],
                'diff': '',
                'confidence': 1.0
            }
        
        except Exception as e:
            logger.error("css_improvement_generation_failed", error=str(e))
            return {
                'success': False,
                'error': str(e)
            }
    
    def analyze_and_generate(
        self,
        page_url: str,
        page_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Full analysis and code generation pipeline.
        
        Args:
            page_url: URL that was analyzed
            page_data: Full page analysis from PageInspector
        
        Returns:
            {
                'page_url': str,
                'improvements': [
                    {
                        'file_path': 'templates/storefront/home.html',
                        'type': 'template',
                        'changes': [...],
                        'preview_available': bool
                    }
                ],
                'estimated_improvement': str,  # "Accessibility score +15%, SEO +10%"
                'apply_all_url': str  # API endpoint to apply all changes
            }
        """
        try:
            improvements = []
            
            # Extract template path from URL (simplified)
            template_path = self._url_to_template(page_url)
            
            if template_path:
                # Generate template improvements
                suggestions = page_data.get('suggestions', [])
                
                improvements.append({
                    'file_path': template_path,
                    'type': 'template',
                    'suggestion_count': len(suggestions),
                    'priority_count': sum(1 for s in suggestions if s.get('severity') == 'high'),
                    'preview_available': True
                })
            
            return {
                'page_url': page_url,
                'improvements': improvements,
                'estimated_improvement': self._calculate_improvement_estimate(page_data),
                'ready_to_apply': len(improvements) > 0
            }
        
        except Exception as e:
            logger.error("analyze_and_generate_failed", error=str(e))
            return {
                'page_url': page_url,
                'improvements': [],
                'error': str(e)
            }
    
    def _apply_suggestion_fix(
        self,
        content: str,
        suggestion: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Apply a specific suggestion fix to content.
        
        This is a simplified implementation. In production, this would:
        1. Parse HTML/CSS with proper parsers
        2. Apply transformations safely
        3. Validate output
        """
        issue_type = suggestion.get('type', '')
        
        # Example: Add alt tags to images
        if 'alt' in suggestion.get('issue', '').lower():
            # In production: Use BeautifulSoup to parse and modify
            # For now: Return unchanged
            return {
                'applied': False,
                'content': content,
                'reason': 'Manual implementation required'
            }
        
        return {
            'applied': False,
            'content': content
        }
    
    def _generate_diff(self, original: str, modified: str) -> str:
        """Generate human-readable diff."""
        if original == modified:
            return "No changes"
        
        # Simplified diff - in production use difflib
        lines_original = original.split('\n')
        lines_modified = modified.split('\n')
        
        return f"Changed {abs(len(lines_modified) - len(lines_original))} lines"
    
    def _url_to_template(self, url: str) -> Optional[str]:
        """Map URL to template file path."""
        # Simplified mapping
        url_map = {
            '/': 'storefront/home.html',
            '/shop': 'storefront/shop.html',
            '/contact': 'storefront/contact.html',
            '/admin/dashboard': 'admin/dashboard.html',
            '/admin/analytics': 'admin/analytics.html',
            '/admin/products': 'admin/products.html',
        }
        
        # Remove query params
        clean_url = url.split('?')[0]
        return url_map.get(clean_url)
    
    def _calculate_improvement_estimate(self, page_data: Dict) -> str:
        """Calculate estimated improvement from applying fixes."""
        suggestions = page_data.get('suggestions', [])
        
        high_count = sum(1 for s in suggestions if s.get('severity') == 'high')
        medium_count = sum(1 for s in suggestions if s.get('severity') == 'medium')
        
        if high_count > 0:
            return f"Accessibility +{high_count * 10}%, SEO +{high_count * 5}%"
        elif medium_count > 0:
            return f"Code Quality +{medium_count * 5}%"
        else:
            return "No significant improvements needed"


# Convenience function for API usage
def generate_improvements_for_page(page_url: str, page_data: Dict) -> Dict[str, Any]:
    """
    Convenience function to generate improvements for a page.
    Can be called from API endpoints or test dashboard.
    """
    generator = AICodeGenerator()
    return generator.analyze_and_generate(page_url, page_data)

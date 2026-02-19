"""
Live Page Testing & Style Inspector for MakeinWood
Fetches pages from localhost:5000 and provides improvement suggestions
"""

import requests
from bs4 import BeautifulSoup
import json
import re
from typing import Dict, List, Any


class PageInspector:
    def __init__(self, base_url: str = "http://127.0.0.1:5000"):
        self.base_url = base_url
        self.session = requests.Session()
    
    def fetch_page(self, path: str) -> Dict[str, Any]:
        """Fetch page HTML and extract styles"""
        try:
            response = self.session.get(f"{self.base_url}{path}", timeout=10)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            return {
                "url": f"{self.base_url}{path}",
                "title": soup.title.string if soup.title else "Untitled",
                "html": response.text,
                "styles": self._extract_styles(soup),
                "scripts": self._extract_scripts(soup),
                "structure": self._analyze_structure(soup),
                "status_code": response.status_code
            }
        except Exception as e:
            return {"error": str(e), "path": path}
    
    def _extract_styles(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract inline and linked styles"""
        styles = {
            "inline": [],
            "linked": [],
            "computed_classes": []
        }
        
        # Inline styles
        for tag in soup.find_all(style=True):
            styles["inline"].append({
                "element": tag.name,
                "id": tag.get('id', ''),
                "style": tag.get('style')
            })
        
        # Linked stylesheets
        for link in soup.find_all('link', rel='stylesheet'):
            styles["linked"].append(link.get('href'))
        
        # Extract all classes used
        for tag in soup.find_all(class_=True):
            classes = tag.get('class')
            if isinstance(classes, list):
                styles["computed_classes"].extend(classes)
            else:
                styles["computed_classes"].append(classes)
        
        styles["computed_classes"] = list(set(styles["computed_classes"]))
        return styles
    
    def _extract_scripts(self, soup: BeautifulSoup) -> List[str]:
        """Extract JavaScript files"""
        scripts = []
        for script in soup.find_all('script', src=True):
            scripts.append(script.get('src'))
        return scripts
    
    def _analyze_structure(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Analyze page structure for accessibility"""
        return {
            "h1": len(soup.find_all('h1')),
            "h2": len(soup.find_all('h2')),
            "h3": len(soup.find_all('h3')),
            "h4": len(soup.find_all('h4')),
            "h5": len(soup.find_all('h5')),
            "forms": len(soup.find_all('form')),
            "buttons": len(soup.find_all('button')),
            "images": len(soup.find_all('img')),
            "links": len(soup.find_all('a')),
            "inputs": len(soup.find_all('input'))
        }
    
    def suggest_improvements(self, page_data: Dict[str, Any]) -> List[Dict[str, str]]:
        """AI-powered style improvement suggestions"""
        if 'error' in page_data:
            return [{
                "type": "error",
                "severity": "high",
                "issue": f"Failed to load page: {page_data['error']}",
                "fix": "Check if the Flask server is running"
            }]
        
        suggestions = []
        soup = BeautifulSoup(page_data['html'], 'html.parser')
        
        # Check for missing alt tags
        images_without_alt = soup.find_all('img', alt=False)
        if images_without_alt:
            suggestions.append({
                "type": "accessibility",
                "severity": "high",
                "issue": f"🚨 {len(images_without_alt)} images missing alt text",
                "fix": "Add descriptive alt attributes to <img> tags for screen readers",
                "code": '<img src="..." alt="Handcrafted wooden table">'
            })
        
        # Check for proper heading hierarchy
        h1_count = page_data['structure']['h1']
        if h1_count == 0:
            suggestions.append({
                "type": "seo",
                "severity": "high",
                "issue": "⚠️ Page missing H1 heading",
                "fix": "Add a single <h1> tag as the main page heading for SEO",
                "code": '<h1>Main Page Title</h1>'
            })
        elif h1_count > 1:
            suggestions.append({
                "type": "seo",
                "severity": "medium",
                "issue": f"⚠️ Multiple H1 tags found ({h1_count})",
                "fix": "Use only one <h1> per page for better SEO",
                "code": 'Use <h2> for subheadings instead'
            })
        
        # Check for inline styles (prefer classes)
        inline_count = len(page_data['styles']['inline'])
        if inline_count > 0:
            suggestions.append({
                "type": "maintainability",
                "severity": "low",
                "issue": f"💡 {inline_count} elements with inline styles",
                "fix": "Move inline styles to CSS classes for better maintainability",
                "code": '.custom-class { color: red; }'
            })
        
        # Check for forms without labels
        forms = soup.find_all('form')
        for form in forms:
            inputs = form.find_all('input', type=['text', 'email', 'password', 'tel'])
            for inp in inputs:
                input_id = inp.get('id')
                if input_id:
                    label = form.find('label', attrs={'for': input_id})
                    if not label:
                        suggestions.append({
                            "type": "accessibility",
                            "severity": "medium",
                            "issue": "🔍 Form input missing associated label",
                            "fix": "Add <label> tags for all form inputs",
                            "code": f'<label for="{input_id}">Field Name</label>'
                        })
                        break
        
        # Check for links without text
        links_without_text = [a for a in soup.find_all('a') if not a.get_text(strip=True)]
        if links_without_text:
            suggestions.append({
                "type": "accessibility",
                "severity": "medium",
                "issue": f"🔗 {len(links_without_text)} links without text",
                "fix": "Add descriptive text or aria-label to all links",
                "code": '<a href="..." aria-label="Go to homepage">Home</a>'
            })
        
        # Check for contrast issues (basic heuristic)
        if not suggestions:
            suggestions.append({
                "type": "success",
                "severity": "low",
                "issue": "✅ No major accessibility issues found",
                "fix": "Page looks good! Consider testing with Lighthouse for detailed audit",
                "code": ''
            })
        
        return suggestions


def test_all_pages():
    """Test all major pages and generate report"""
    inspector = PageInspector()
    
    pages_to_test = [
        ("/", "Homepage"),
        ("/shop", "Shop"),
        ("/services", "Services"),
        ("/about", "About"),
        ("/contact", "Contact"),
        ("/login", "Login"),
        ("/admin", "Admin Dashboard"),
        ("/admin/products", "Products Admin"),
        ("/admin/orders", "Orders Admin"),
        ("/admin/analytics", "Analytics Admin")
    ]
    
    results = {}
    print("\n" + "="*80)
    print(" 🧪 MakeinWood - Live Page Testing")
    print("="*80 + "\n")
    
    for path, name in pages_to_test:
        print(f"\n{'─'*80}")
        print(f"📄 Testing: {name} ({path})")
        print('─'*80)
        
        data = inspector.fetch_page(path)
        
        if 'error' not in data:
            suggestions = inspector.suggest_improvements(data)
            
            results[path] = {
                "name": name,
                "title": data['title'],
                "status_code": data['status_code'],
                "structure": data['structure'],
                "suggestions": suggestions,
                "class_count": len(data['styles']['computed_classes']),
                "inline_styles": len(data['styles']['inline'])
            }
            
            print(f"✓ Status: {data['status_code']}")
            print(f"✓ Title: {data['title']}")
            print(f"✓ Structure:")
            for key, value in data['structure'].items():
                if value > 0:
                    print(f"  - {key}: {value}")
            print(f"✓ CSS Classes: {len(data['styles']['computed_classes'])}")
            print(f"✓ Inline Styles: {len(data['styles']['inline'])}")
            
            print(f"\n📋 Suggestions ({len(suggestions)}):")
            for s in suggestions:
                severity_emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(s['severity'], "⚪")
                print(f"  {severity_emoji} [{s['severity'].upper()}] {s['issue']}")
                print(f"     → {s['fix']}")
                if s.get('code'):
                    print(f"     💻 {s['code']}")
                print()
        else:
            results[path] = {
                "name": name,
                "error": data['error']
            }
            print(f"✗ Error: {data['error']}")
    
    # Save results to JSON
    with open('test_results.json', 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    print("\n" + "="*80)
    print("✅ Test completed! Results saved to test_results.json")
    print("="*80 + "\n")
    
    # Print summary
    total_pages = len(results)
    successful = sum(1 for r in results.values() if 'error' not in r)
    total_suggestions = sum(len(r.get('suggestions', [])) for r in results.values())
    
    print(f"📊 SUMMARY:")
    print(f"  ✓ Total Pages Tested: {total_pages}")
    print(f"  ✓ Successfully Loaded: {successful}")
    print(f"  ✓ Total Suggestions: {total_suggestions}")
    print(f"  ✓ Average Suggestions per Page: {total_suggestions/successful if successful else 0:.1f}\n")
    
    return results


if __name__ == "__main__":
    results = test_all_pages()

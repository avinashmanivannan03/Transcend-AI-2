from typing import Dict, Any
import json

def format_agent_response(response: Dict[str, Any]) -> str:
    """Format agent response for display"""
    if not response:
        return "No response"
    
    if isinstance(response, str):
        try:
            response = json.loads(response)
        except:
            return response
    
    if isinstance(response, dict):
        formatted = []
        for key, value in response.items():
            if isinstance(value, list):
                value = "\n- " + "\n- ".join(str(i) for i in value)
            formatted.append(f"**{key.replace('_', ' ').title()}**: {value}")
        return "\n\n".join(formatted)
    
    return str(response)

def get_language_name(code: str) -> str:
    """Convert language code to full name"""
    languages = {
        "en": "English",
        "hi": "Hindi",
        "ta": "Tamil",
        "ru": "Russian",
        "fr": "French",
        "auto": "Auto-detect"
    }
    return languages.get(code.lower(), code)

def calculate_processing_time(start: float, end: float) -> str:
    """Format processing time"""
    seconds = end - start
    if seconds < 1:
        return f"{seconds*1000:.0f}ms"
    elif seconds < 60:
        return f"{seconds:.1f}s"
    else:
        return f"{seconds//60:.0f}m {seconds%60:.0f}s"

def sanitize_text(text: str) -> str:
    """Basic text sanitization"""
    if not text:
        return ""
    return text.replace("\x00", "").strip()
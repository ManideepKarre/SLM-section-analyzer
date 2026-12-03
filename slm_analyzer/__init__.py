"""SLM research-paper section analyzer."""
from .analyzer import SectionAnalyzer, parse_review
from .quotes import check_quote, verify_review

__all__ = ["SectionAnalyzer", "parse_review", "check_quote", "verify_review"]
__version__ = "0.1.0"

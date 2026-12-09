"""SLM research-paper section analyzer.

This file makes the folder `slm_analyzer` a Python package and lists the main things other code may import:
    from slm_analyzer import SectionAnalyzer
SectionAnalyzer writes the review; check_quote / verify_review check that quotes are really in the paper;
parse_review reads a model answer into a checked review.
"""
from .analyzer import SectionAnalyzer, parse_review
from .quotes import check_quote, verify_review

# __all__ = the public names; anything else in the package is an internal detail.
__all__ = ["SectionAnalyzer", "parse_review", "check_quote", "verify_review"]
__version__ = "0.1.0"

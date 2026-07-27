"""
Package initialization for the src module.

This module serves as the root package for the West Side expense splitting application.
It exposes the main application factory and version information.
"""

__version__ = "0.1.0"
__author__ = "West Side Team"
__description__ = "Team Expense Splitter - A web application for tracking shared expenses"

from typing import List

# Package metadata
__all__: List[str] = [
    "__version__",
    "__author__",
    "__description__",
]
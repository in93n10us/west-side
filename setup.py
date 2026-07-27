"""
Setup configuration for the West Side Team Expense Splitter project.

This setup.py enables editable installs and provides project metadata
for package distribution and development workflows.
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read the contents of README file
this_directory = Path(__file__).parent
long_description = ""
readme_path = this_directory / "README.md"
if readme_path.exists():
    long_description = readme_path.read_text(encoding="utf-8")

# Read requirements from requirements.txt
requirements = []
requirements_path = this_directory / "requirements.txt"
if requirements_path.exists():
    with open(requirements_path, "r", encoding="utf-8") as f:
        requirements = [
            line.strip()
            for line in f
            if line.strip() and not line.startswith("#")
        ]

# Read dev requirements from requirements-dev.txt
dev_requirements = []
dev_requirements_path = this_directory / "requirements-dev.txt"
if dev_requirements_path.exists():
    with open(dev_requirements_path, "r", encoding="utf-8") as f:
        dev_requirements = [
            line.strip()
            for line in f
            if line.strip() and not line.startswith("#")
        ]

setup(
    name="west-side-expense-splitter",
    version="0.1.0",
    author="West Side Team",
    author_email="team@westside.example.com",
    description="A web application for tracking shared expenses and calculating settlements",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/westside/expense-splitter",
    project_urls={
        "Bug Tracker": "https://github.com/westside/expense-splitter/issues",
        "Documentation": "https://github.com/westside/expense-splitter/wiki",
        "Source Code": "https://github.com/westside/expense-splitter",
    },
    packages=find_packages(where=".", include=["src", "src.*"]),
    package_dir={"": "."},
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "Topic :: Office/Business :: Financial",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Framework :: FastAPI",
        "Framework :: Pytest",
        "Typing :: Typed",
    ],
    python_requires=">=3.9",
    install_requires=requirements,
    extras_require={
        "dev": dev_requirements,
        "test": [
            "pytest>=7.4.3",
            "pytest-asyncio>=0.21.1",
            "pytest-cov>=4.1.0",
            "httpx>=0.25.2",
        ],
        "lint": [
            "black>=23.11.0",
            "flake8>=6.1.0",
            "mypy>=1.7.1",
            "isort>=5.12.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "west-side=src.main:main",
            "west-side-init-db=scripts.init_db:main",
        ],
    },
    include_package_data=True,
    package_data={
        "src": ["py.typed"],
    },
    zip_safe=False,
    keywords=[
        "expense",
        "splitter",
        "finance",
        "team",
        "fastapi",
        "sqlalchemy",
    ],
    platforms=["any"],
)
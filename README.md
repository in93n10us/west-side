# West Side - Team Expense Splitter

A production-ready web application for tracking shared expenses and calculating optimal settlements within teams.

## Overview

West Side helps small teams, friend groups, and households manage shared expenses efficiently. The application tracks who paid for what, calculates individual balances, and determines the minimum number of transfers needed to settle all debts.

## Features

- **Group Management**: Create and manage expense-sharing groups
- **Member Management**: Add unlimited members to groups with unique names
- **Expense Tracking**: Record expenses with detailed information (description, amount, payer, participants, date)
- **Smart Settlement**: Calculate minimum transfers required to settle all balances
- **RESTful API**: Clean, well-documented API endpoints
- **Type Safety**: Full type hints and validation using Pydantic
- **Database Migrations**: Alembic-powered schema versioning
- **Comprehensive Testing**: Unit and integration tests with >80% coverage

## Architecture

```
west-side/
├── src/                      # Application source code
│   ├── main.py              # FastAPI application entry point
│   ├── config.py            # Configuration management
│   ├── database.py          # Database connection and session management
│   ├── exceptions.py        # Custom exceptions and handlers
│   ├── models/              # SQLAlchemy ORM models
│   │   ├── __init__.py
│   │   └── base.py          # Base model with common mixins
│   ├── routes/              # API route handlers
│   │   ├── __init__.py
│   │   └── health.py        # Health check endpoint
│   ├── services/            # Business logic layer
│   │   └── __init__.py
│   └── schemas/             # Pydantic request/response schemas
│       └── __init__.py
├── tests/                   # Test suite
│   ├── conftest.py          # Pytest fixtures
│   ├── unit/                # Unit tests
│   └── integration/         # Integration tests
├── migrations/              # Alembic database migrations
├── scripts/                 # Utility scripts
│   └── init_db.py          # Database initialization
├── requirements.txt         # Production dependencies
├── requirements-dev.txt     # Development dependencies
├── pyproject.toml          # Project configuration
├── .flake8                 # Linting configuration
├── .env.example            # Environment variable template
└── Makefile                # Development commands
```

## Technology Stack

- **Framework**: FastAPI 0.104.1 (async-capable, automatic API documentation)
- **ORM**: SQLAlchemy 2.0.23 (modern async support)
- **Database**: PostgreSQL (via psycopg2-binary)
- **Migrations**: Alembic 1.12.1
- **Validation**: Pydantic 2.5.0
- **Testing**: pytest 7.4.3 with async support
- **Code Quality**: black, flake8, mypy, isort
- **Server**: Uvicorn with standard extras

## Setup Instructions

### Prerequisites

- Python 3.11 or higher
- PostgreSQL 14 or higher
- pip and virtualenv

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd west-side
   ```

2. **Create and activate virtual environment**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Upgrade pip and install dependencies**
   ```bash
   pip install --upgrade pip setuptools wheel
   pip install -r requirements.txt
   pip install -r requirements-dev.txt
   pip install -e .
   ```

4. **Configure environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your database credentials and settings
   ```

5. **Initialize database**
   ```bash
   python scripts/init_db.py
   alembic upgrade head
   ```

6. **Verify installation**
   ```bash
   make test
   make lint
   ```

### Quick Start with Makefile

```bash
make setup      # Complete setup (venv, deps, db)
make run        # Start development server
make test       # Run test suite
make lint       # Run all linters
make format     # Format code with black and isort
make clean      # Remove cache and build files
```

## Configuration

Configuration is managed through environment variables with validation via Pydantic Settings.

### Required Environment Variables

```bash
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/westside

# Application
APP_ENV=development  # development, staging, production
SECRET_KEY=your-secret-key-here
DEBUG=true

# Server
HOST=0.0.0.0
PORT=8000

# CORS (comma-separated origins)
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8000
```

See `.env.example` for complete configuration options with documentation.

## Running the Application

### Development Server

```bash
# Using Makefile
make run

# Or directly with uvicorn
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at:
- **Application**: http://localhost:8000
- **Interactive API Docs**: http://localhost:8000/docs
- **Alternative API Docs**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/health

### Production Server

```bash
uvicorn src.main:app --host 0.0.0.0 --port 8000 --workers 4
```

## API Endpoints

### Health Check
```
GET /health
Response: {"status": "healthy", "timestamp": "2024-01-01T00:00:00Z"}
```

### Groups (Coming Soon)
```
POST   /api/v1/groups          # Create group
GET    /api/v1/groups          # List groups
GET    /api/v1/groups/{id}     # Get group details
PUT    /api/v1/groups/{id}     # Update group
DELETE /api/v1/groups/{id}     # Delete group
```

### Members (Coming Soon)
```
POST   /api/v1/groups/{id}/members     # Add member
GET    /api/v1/groups/{id}/members     # List members
DELETE /api/v1/groups/{id}/members/{member_id}  # Remove member
```

### Expenses (Coming Soon)
```
POST   /api/v1/groups/{id}/expenses    # Record expense
GET    /api/v1/groups/{id}/expenses    # List expenses
GET    /api/v1/expenses/{id}           # Get expense details
PUT    /api/v1/expenses/{id}           # Update expense
DELETE /api/v1/expenses/{id}           # Delete expense
```

### Settlements (Coming Soon)
```
GET    /api/v1/groups/{id}/balances    # Get member balances
GET    /api/v1/groups/{id}/settlements # Calculate optimal settlements
```

## Testing

### Run All Tests
```bash
make test
# Or: pytest
```

### Run with Coverage
```bash
pytest --cov=src --cov-report=html --cov-report=term
# View HTML report: open htmlcov/index.html
```

### Run Specific Test Types
```bash
pytest tests/unit/              # Unit tests only
pytest tests/integration/       # Integration tests only
pytest tests/test_health.py     # Specific test file
pytest -k "test_health"         # Tests matching pattern
```

### Test Structure
- **Unit Tests**: Test individual functions and classes in isolation
- **Integration Tests**: Test API endpoints and database interactions
- **Fixtures**: Reusable test data and setup in `tests/conftest.py`

## Code Quality

### Linting
```bash
make lint           # Run all linters
flake8 src tests    # Python style guide enforcement
mypy src            # Static type checking
```

### Formatting
```bash
make format         # Auto-format code
black src tests     # Code formatter
isort src tests     # Import sorter
```

### Pre-commit Checks
Before committing, ensure:
```bash
make lint && make test
```

## Database Migrations

### Create Migration
```bash
alembic revision --autogenerate -m "Description of changes"
```

### Apply Migrations
```bash
alembic upgrade head        # Apply all pending migrations
alembic upgrade +1          # Apply next migration
alembic downgrade -1        # Rollback last migration
```

### Migration History
```bash
alembic history             # Show migration history
alembic current             # Show current revision
```

## Development Workflow

1. **Create feature branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make changes with TDD approach**
   - Write failing test
   - Implement feature
   - Ensure test passes
   - Refactor if needed

3. **Run quality checks**
   ```bash
   make format
   make lint
   make test
   ```

4. **Commit changes**
   ```bash
   git add .
   git commit -m "feat: descriptive commit message"
   ```

5. **Push and create pull request**
   ```bash
   git push origin feature/your-feature-name
   ```

## Project Conventions

### Code Style
- **Line Length**: 88 characters (black default)
- **Imports**: Sorted with isort (stdlib, third-party, local)
- **Type Hints**: Required on all function signatures
- **Docstrings**: Google-style for all public functions/classes

### Naming Conventions
- **Files**: `snake_case.py`
- **Classes**: `PascalCase`
- **Functions/Variables**: `snake_case`
- **Constants**: `UPPER_SNAKE_CASE`
- **Private**: `_leading_underscore`

### Git Commit Messages
Follow conventional commits:
- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation changes
- `test:` Test additions/changes
- `refactor:` Code refactoring
- `chore:` Maintenance tasks

## Security Considerations

- **Environment Variables**: Never commit `.env` files
- **Secret Key**: Generate strong random keys for production
- **SQL Injection**: Use SQLAlchemy ORM (parameterized queries)
- **Input Validation**: Pydantic schemas validate all inputs
- **CORS**: Configure allowed origins appropriately
- **Dependencies**: Regularly update and audit with `pip-audit`

## Troubleshooting

### Database Connection Issues
```bash
# Verify PostgreSQL is running
pg_isready

# Check connection string in .env
echo $DATABASE_URL

# Test connection
python scripts/init_db.py
```

### Import Errors
```bash
# Reinstall in editable mode
pip install -e .

# Verify PYTHONPATH
echo $PYTHONPATH
```

### Migration Conflicts
```bash
# Reset to clean state (development only!)
alembic downgrade base
alembic upgrade head
```

## Contributing

1. Follow the development workflow above
2. Ensure all tests pass and coverage remains >80%
3. Add tests for new features
4. Update documentation as needed
5. Follow code style conventions
6. Write clear commit messages

## License

[Specify your license here]

## Support

For issues, questions, or contributions, please [create an issue](link-to-issues) or contact the development team.

---

**Version**: 0.1.0  
**Last Updated**: 2024-01-01  
**Python Version**: 3.11+
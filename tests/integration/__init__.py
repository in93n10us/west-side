"""Integration tests package marker.

This package contains integration tests that verify the interaction between
multiple components of the application, including:
- API endpoints with database operations
- Service layer integration with models and database
- End-to-end request/response flows
- External service integrations

Integration tests use a test database and may be slower than unit tests.
They should be run before deployment to ensure all components work together.
"""
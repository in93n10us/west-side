"""
SQLAlchemy declarative base and common model mixins.

This module provides the foundational components for all database models:
- Declarative base for SQLAlchemy ORM
- TimestampMixin for automatic created_at/updated_at tracking
- SoftDeleteMixin for soft delete functionality
- Base model class combining common functionality
"""

from datetime import datetime
from typing import Any

from sqlalchemy import Column, DateTime, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import declared_attr


# Create the declarative base for all models
Base = declarative_base()


class TimestampMixin:
    """
    Mixin that adds created_at and updated_at timestamp columns.
    
    Automatically sets created_at on insert and updates updated_at on modification.
    """
    
    created_at = Column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        doc="Timestamp when the record was created"
    )
    
    updated_at = Column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        doc="Timestamp when the record was last updated"
    )


class SoftDeleteMixin:
    """
    Mixin that adds soft delete functionality.
    
    Instead of physically deleting records, marks them as deleted with a timestamp.
    This preserves data integrity and allows for audit trails.
    """
    
    deleted_at = Column(
        DateTime,
        nullable=True,
        default=None,
        doc="Timestamp when the record was soft deleted, NULL if active"
    )
    
    is_deleted = Column(
        Boolean,
        nullable=False,
        default=False,
        index=True,
        doc="Flag indicating if the record is soft deleted"
    )
    
    def soft_delete(self) -> None:
        """
        Mark this record as deleted.
        
        Sets is_deleted to True and records the deletion timestamp.
        Does not commit the transaction.
        """
        self.is_deleted = True
        self.deleted_at = datetime.utcnow()
    
    def restore(self) -> None:
        """
        Restore a soft-deleted record.
        
        Sets is_deleted to False and clears the deletion timestamp.
        Does not commit the transaction.
        """
        self.is_deleted = False
        self.deleted_at = None
    
    @property
    def is_active(self) -> bool:
        """Check if the record is active (not soft deleted)."""
        return not self.is_deleted


class BaseModel(Base, TimestampMixin, SoftDeleteMixin):
    """
    Abstract base model that all application models should inherit from.
    
    Provides:
    - Automatic timestamp tracking (created_at, updated_at)
    - Soft delete functionality (deleted_at, is_deleted)
    - Common utility methods
    - Consistent table naming convention
    
    This is an abstract class and should not be instantiated directly.
    """
    
    __abstract__ = True
    
    @declared_attr
    def __tablename__(cls) -> str:
        """
        Generate table name from class name.
        
        Converts CamelCase to snake_case and pluralizes.
        Example: ExpenseItem -> expense_items
        """
        import re
        # Convert CamelCase to snake_case
        name = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', cls.__name__)
        name = re.sub('([a-z0-9])([A-Z])', r'\1_\2', name).lower()
        # Add 's' for plural (simple pluralization)
        if not name.endswith('s'):
            name += 's'
        return name
    
    def to_dict(self, exclude: set[str] | None = None) -> dict[str, Any]:
        """
        Convert model instance to dictionary.
        
        Args:
            exclude: Set of column names to exclude from the result
            
        Returns:
            Dictionary representation of the model instance
            
        Note:
            - Excludes soft delete fields by default if record is active
            - Converts datetime objects to ISO format strings
            - Does not include relationships (only columns)
        """
        if exclude is None:
            exclude = set()
        
        # Exclude soft delete fields if record is active
        if self.is_active:
            exclude.update({'deleted_at', 'is_deleted'})
        
        result = {}
        for column in self.__table__.columns:
            if column.name not in exclude:
                value = getattr(self, column.name)
                # Convert datetime to ISO format string
                if isinstance(value, datetime):
                    value = value.isoformat()
                result[column.name] = value
        
        return result
    
    def update_from_dict(self, data: dict[str, Any], exclude: set[str] | None = None) -> None:
        """
        Update model instance from dictionary.
        
        Args:
            data: Dictionary of column names and values
            exclude: Set of column names that should not be updated
            
        Note:
            - Automatically excludes id, created_at, updated_at, deleted_at, is_deleted
            - Only updates columns that exist on the model
            - Does not commit the transaction
        """
        if exclude is None:
            exclude = set()
        
        # Always exclude these fields from updates
        protected_fields = {'id', 'created_at', 'updated_at', 'deleted_at', 'is_deleted'}
        exclude.update(protected_fields)
        
        for key, value in data.items():
            if key not in exclude and hasattr(self, key):
                setattr(self, key, value)
    
    def __repr__(self) -> str:
        """
        String representation of the model instance.
        
        Returns:
            String showing class name and primary key if available
        """
        if hasattr(self, 'id'):
            return f"<{self.__class__.__name__}(id={self.id})>"
        return f"<{self.__class__.__name__}()>"
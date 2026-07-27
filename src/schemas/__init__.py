"""
Pydantic schemas for request/response validation.

This module exports all Pydantic schemas used for API request validation
and response serialization. Schemas are organized by domain entity.
"""

from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


# Base Schemas with common configuration
class BaseSchema(BaseModel):
    """Base schema with common configuration for all schemas."""

    model_config = ConfigDict(
        from_attributes=True,
        str_strip_whitespace=True,
        validate_assignment=True,
    )


# Health Check Schemas
class HealthResponse(BaseSchema):
    """Response schema for health check endpoint."""

    status: str = Field(..., description="Service health status")
    timestamp: datetime = Field(..., description="Current server timestamp")
    version: str = Field(default="1.0.0", description="API version")


# Group Schemas
class GroupBase(BaseSchema):
    """Base schema for group data."""

    name: str = Field(..., min_length=1, max_length=100, description="Group name")

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        """Validate group name is not empty after stripping whitespace."""
        if not v.strip():
            raise ValueError("Group name cannot be empty")
        return v.strip()


class GroupCreate(GroupBase):
    """Schema for creating a new group."""

    pass


class GroupUpdate(BaseSchema):
    """Schema for updating an existing group."""

    name: Optional[str] = Field(
        None, min_length=1, max_length=100, description="Updated group name"
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: Optional[str]) -> Optional[str]:
        """Validate group name if provided."""
        if v is not None and not v.strip():
            raise ValueError("Group name cannot be empty")
        return v.strip() if v else None


class GroupResponse(GroupBase):
    """Schema for group response."""

    id: int = Field(..., description="Unique group identifier")
    created_at: datetime = Field(..., description="Group creation timestamp")
    updated_at: Optional[datetime] = Field(None, description="Last update timestamp")


class GroupDetailResponse(GroupResponse):
    """Detailed group response including members and expenses."""

    members: List["MemberResponse"] = Field(
        default_factory=list, description="Group members"
    )
    total_expenses: Decimal = Field(
        default=Decimal("0.00"), description="Total group expenses"
    )


# Member Schemas
class MemberBase(BaseSchema):
    """Base schema for member data."""

    name: str = Field(..., min_length=1, max_length=100, description="Member name")

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        """Validate member name is not empty after stripping whitespace."""
        if not v.strip():
            raise ValueError("Member name cannot be empty")
        return v.strip()


class MemberCreate(MemberBase):
    """Schema for adding a member to a group."""

    group_id: int = Field(..., description="Group ID to add member to")


class MemberUpdate(BaseSchema):
    """Schema for updating a member."""

    name: Optional[str] = Field(
        None, min_length=1, max_length=100, description="Updated member name"
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: Optional[str]) -> Optional[str]:
        """Validate member name if provided."""
        if v is not None and not v.strip():
            raise ValueError("Member name cannot be empty")
        return v.strip() if v else None


class MemberResponse(MemberBase):
    """Schema for member response."""

    id: int = Field(..., description="Unique member identifier")
    group_id: int = Field(..., description="Associated group ID")
    created_at: datetime = Field(..., description="Member creation timestamp")
    balance: Decimal = Field(
        default=Decimal("0.00"), description="Current balance in group"
    )


# Expense Schemas
class ExpenseBase(BaseSchema):
    """Base schema for expense data."""

    description: str = Field(
        ..., min_length=1, max_length=255, description="Expense description"
    )
    amount: Decimal = Field(..., gt=0, description="Expense amount (must be positive)")
    date: datetime = Field(..., description="Expense date")

    @field_validator("description")
    @classmethod
    def validate_description(cls, v: str) -> str:
        """Validate description is not empty after stripping whitespace."""
        if not v.strip():
            raise ValueError("Description cannot be empty")
        return v.strip()

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, v: Decimal) -> Decimal:
        """Validate amount has at most 2 decimal places."""
        if v.as_tuple().exponent < -2:
            raise ValueError("Amount cannot have more than 2 decimal places")
        return v.quantize(Decimal("0.01"))


class ExpenseCreate(ExpenseBase):
    """Schema for creating a new expense."""

    group_id: int = Field(..., description="Group ID for the expense")
    paid_by_id: int = Field(..., description="Member ID who paid the expense")
    participant_ids: List[int] = Field(
        ..., min_length=1, description="List of member IDs who share the expense"
    )

    @field_validator("participant_ids")
    @classmethod
    def validate_participants(cls, v: List[int]) -> List[int]:
        """Validate participants list is not empty and has no duplicates."""
        if not v:
            raise ValueError("At least one participant is required")
        if len(v) != len(set(v)):
            raise ValueError("Duplicate participant IDs are not allowed")
        return v


class ExpenseUpdate(BaseSchema):
    """Schema for updating an existing expense."""

    description: Optional[str] = Field(
        None, min_length=1, max_length=255, description="Updated description"
    )
    amount: Optional[Decimal] = Field(
        None, gt=0, description="Updated amount (must be positive)"
    )
    date: Optional[datetime] = Field(None, description="Updated expense date")
    paid_by_id: Optional[int] = Field(None, description="Updated payer member ID")
    participant_ids: Optional[List[int]] = Field(
        None, min_length=1, description="Updated participant member IDs"
    )

    @field_validator("description")
    @classmethod
    def validate_description(cls, v: Optional[str]) -> Optional[str]:
        """Validate description if provided."""
        if v is not None and not v.strip():
            raise ValueError("Description cannot be empty")
        return v.strip() if v else None

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, v: Optional[Decimal]) -> Optional[Decimal]:
        """Validate amount if provided."""
        if v is not None and v.as_tuple().exponent < -2:
            raise ValueError("Amount cannot have more than 2 decimal places")
        return v.quantize(Decimal("0.01")) if v else None

    @field_validator("participant_ids")
    @classmethod
    def validate_participants(cls, v: Optional[List[int]]) -> Optional[List[int]]:
        """Validate participants if provided."""
        if v is not None:
            if not v:
                raise ValueError("At least one participant is required")
            if len(v) != len(set(v)):
                raise ValueError("Duplicate participant IDs are not allowed")
        return v


class ExpenseParticipant(BaseSchema):
    """Schema for expense participant details."""

    member_id: int = Field(..., description="Member ID")
    member_name: str = Field(..., description="Member name")
    share_amount: Decimal = Field(..., description="Amount owed by this participant")


class ExpenseResponse(ExpenseBase):
    """Schema for expense response."""

    id: int = Field(..., description="Unique expense identifier")
    group_id: int = Field(..., description="Associated group ID")
    paid_by_id: int = Field(..., description="Member ID who paid")
    paid_by_name: str = Field(..., description="Name of member who paid")
    created_at: datetime = Field(..., description="Expense creation timestamp")
    updated_at: Optional[datetime] = Field(None, description="Last update timestamp")


class ExpenseDetailResponse(ExpenseResponse):
    """Detailed expense response including participants."""

    participants: List[ExpenseParticipant] = Field(
        default_factory=list, description="Expense participants with share amounts"
    )


# Settlement Schemas
class Settlement(BaseSchema):
    """Schema for a settlement transaction between two members."""

    from_member_id: int = Field(..., description="Member ID who owes money")
    from_member_name: str = Field(..., description="Name of member who owes")
    to_member_id: int = Field(..., description="Member ID who is owed money")
    to_member_name: str = Field(..., description="Name of member who is owed")
    amount: Decimal = Field(..., gt=0, description="Amount to be transferred")


class SettlementResponse(BaseSchema):
    """Schema for settlement calculation response."""

    group_id: int = Field(..., description="Group ID")
    settlements: List[Settlement] = Field(
        default_factory=list,
        description="Minimum set of transfers to settle all balances",
    )
    total_amount: Decimal = Field(
        default=Decimal("0.00"), description="Total amount in settlements"
    )


# Error Schemas
class ErrorDetail(BaseSchema):
    """Schema for error detail."""

    field: Optional[str] = Field(None, description="Field that caused the error")
    message: str = Field(..., description="Error message")


class ErrorResponse(BaseSchema):
    """Schema for error response."""

    error: str = Field(..., description="Error type or code")
    message: str = Field(..., description="Human-readable error message")
    details: Optional[List[ErrorDetail]] = Field(
        None, description="Detailed error information"
    )


# Pagination Schemas
class PaginationParams(BaseSchema):
    """Schema for pagination query parameters."""

    page: int = Field(default=1, ge=1, description="Page number (1-indexed)")
    page_size: int = Field(
        default=20, ge=1, le=100, description="Number of items per page"
    )


class PaginatedResponse(BaseSchema):
    """Base schema for paginated responses."""

    total: int = Field(..., description="Total number of items")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total number of pages")


class PaginatedGroupsResponse(PaginatedResponse):
    """Paginated response for groups."""

    items: List[GroupResponse] = Field(default_factory=list, description="Group items")


class PaginatedExpensesResponse(PaginatedResponse):
    """Paginated response for expenses."""

    items: List[ExpenseResponse] = Field(
        default_factory=list, description="Expense items"
    )


# Export all schemas
__all__ = [
    "BaseSchema",
    "HealthResponse",
    "GroupBase",
    "GroupCreate",
    "GroupUpdate",
    "GroupResponse",
    "GroupDetailResponse",
    "MemberBase",
    "MemberCreate",
    "MemberUpdate",
    "MemberResponse",
    "ExpenseBase",
    "ExpenseCreate",
    "ExpenseUpdate",
    "ExpenseParticipant",
    "ExpenseResponse",
    "ExpenseDetailResponse",
    "Settlement",
    "SettlementResponse",
    "ErrorDetail",
    "ErrorResponse",
    "PaginationParams",
    "PaginatedResponse",
    "PaginatedGroupsResponse",
    "PaginatedExpensesResponse",
]
```
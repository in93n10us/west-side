"""
Service layer exports for business logic.

This module serves as the central export point for all service classes,
providing a clean interface for importing business logic components
throughout the application.

Services encapsulate business logic and orchestrate operations between
routes (controllers) and models (data layer), following the separation
of concerns principle.
"""

from typing import List

# Service classes will be imported here as they are created
# Example structure:
# from src.services.group_service import GroupService
# from src.services.expense_service import ExpenseService
# from src.services.member_service import MemberService
# from src.services.settlement_service import SettlementService

__all__: List[str] = [
    # Service class names will be added here as they are implemented
    # "GroupService",
    # "ExpenseService",
    # "MemberService",
    # "SettlementService",
]

# Version information for the service layer
__version__ = "0.1.0"
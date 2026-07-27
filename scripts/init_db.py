#!/usr/bin/env python3
"""
Database initialization script for development setup.

This script creates all database tables based on SQLAlchemy models
and optionally seeds the database with initial development data.

Usage:
    python scripts/init_db.py [--drop] [--seed]

Options:
    --drop: Drop all existing tables before creating new ones
    --seed: Populate database with sample development data
"""

import argparse
import sys
from pathlib import Path

# Add src directory to Python path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from src.config import settings
from src.database import engine, SessionLocal
from src.models.base import Base


def drop_all_tables() -> None:
    """
    Drop all existing database tables.
    
    WARNING: This will delete all data in the database.
    Should only be used in development environments.
    
    Raises:
        SQLAlchemyError: If database operation fails
    """
    print("⚠️  Dropping all existing tables...")
    try:
        Base.metadata.drop_all(bind=engine)
        print("✓ All tables dropped successfully")
    except SQLAlchemyError as e:
        print(f"✗ Error dropping tables: {e}")
        raise


def create_all_tables() -> None:
    """
    Create all database tables based on SQLAlchemy models.
    
    Tables are created according to the metadata defined in Base
    and all imported model classes.
    
    Raises:
        SQLAlchemyError: If database operation fails
    """
    print("Creating database tables...")
    try:
        Base.metadata.create_all(bind=engine)
        print("✓ All tables created successfully")
    except SQLAlchemyError as e:
        print(f"✗ Error creating tables: {e}")
        raise


def verify_database_connection() -> bool:
    """
    Verify that database connection is working.
    
    Returns:
        bool: True if connection successful, False otherwise
    """
    print("Verifying database connection...")
    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1"))
            result.fetchone()
        print("✓ Database connection successful")
        return True
    except SQLAlchemyError as e:
        print(f"✗ Database connection failed: {e}")
        return False


def seed_development_data() -> None:
    """
    Seed database with sample development data.
    
    Creates sample groups, members, and expenses for testing
    and development purposes.
    
    Raises:
        SQLAlchemyError: If database operation fails
    """
    print("Seeding database with development data...")
    
    db = SessionLocal()
    try:
        # Import models here to avoid circular imports
        from src.models.group import Group
        from src.models.member import Member
        from src.models.expense import Expense
        from datetime import datetime, timedelta
        from decimal import Decimal
        
        # Check if data already exists
        existing_groups = db.query(Group).count()
        if existing_groups > 0:
            print("⚠️  Database already contains data. Skipping seed.")
            return
        
        # Create sample group
        group = Group(
            name="Weekend Trip",
            description="Camping trip expenses"
        )
        db.add(group)
        db.flush()  # Get group.id without committing
        
        # Create sample members
        alice = Member(
            group_id=group.id,
            name="Alice",
            email="alice@example.com"
        )
        bob = Member(
            group_id=group.id,
            name="Bob",
            email="bob@example.com"
        )
        charlie = Member(
            group_id=group.id,
            name="Charlie",
            email="charlie@example.com"
        )
        
        db.add_all([alice, bob, charlie])
        db.flush()
        
        # Create sample expenses
        expense1 = Expense(
            group_id=group.id,
            description="Dinner at restaurant",
            amount=Decimal("120.00"),
            paid_by_id=alice.id,
            date=datetime.utcnow() - timedelta(days=2)
        )
        
        expense2 = Expense(
            group_id=group.id,
            description="Drinks and snacks",
            amount=Decimal("60.00"),
            paid_by_id=bob.id,
            date=datetime.utcnow() - timedelta(days=1)
        )
        
        expense3 = Expense(
            group_id=group.id,
            description="Parking fees",
            amount=Decimal("30.00"),
            paid_by_id=charlie.id,
            date=datetime.utcnow()
        )
        
        db.add_all([expense1, expense2, expense3])
        
        # Add participants to expenses (all members split equally)
        from src.models.expense_participant import ExpenseParticipant
        
        for expense in [expense1, expense2, expense3]:
            for member in [alice, bob, charlie]:
                participant = ExpenseParticipant(
                    expense_id=expense.id,
                    member_id=member.id,
                    share=Decimal("1.0")  # Equal split
                )
                db.add(participant)
        
        db.commit()
        print("✓ Development data seeded successfully")
        print(f"  - Created group: {group.name}")
        print(f"  - Created {len([alice, bob, charlie])} members")
        print(f"  - Created {len([expense1, expense2, expense3])} expenses")
        
    except SQLAlchemyError as e:
        db.rollback()
        print(f"✗ Error seeding data: {e}")
        raise
    except ImportError as e:
        print(f"⚠️  Could not import models for seeding: {e}")
        print("   This is expected if models haven't been created yet.")
    finally:
        db.close()


def print_database_info() -> None:
    """Print database configuration information."""
    print("\n" + "=" * 60)
    print("Database Initialization")
    print("=" * 60)
    print(f"Database URL: {settings.DATABASE_URL.split('@')[-1]}")  # Hide credentials
    print(f"Environment: {settings.ENVIRONMENT}")
    print("=" * 60 + "\n")


def main() -> int:
    """
    Main entry point for database initialization script.
    
    Returns:
        int: Exit code (0 for success, 1 for failure)
    """
    parser = argparse.ArgumentParser(
        description="Initialize database for development",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python scripts/init_db.py                    # Create tables only
  python scripts/init_db.py --drop             # Drop and recreate tables
  python scripts/init_db.py --drop --seed      # Full reset with sample data
  python scripts/init_db.py --seed             # Add sample data to existing DB
        """
    )
    parser.add_argument(
        "--drop",
        action="store_true",
        help="Drop all existing tables before creating new ones (DESTRUCTIVE)"
    )
    parser.add_argument(
        "--seed",
        action="store_true",
        help="Populate database with sample development data"
    )
    
    args = parser.parse_args()
    
    # Safety check for production environment
    if settings.ENVIRONMENT == "production" and args.drop:
        print("✗ ERROR: Cannot use --drop flag in production environment")
        return 1
    
    try:
        print_database_info()
        
        # Verify database connection first
        if not verify_database_connection():
            print("\n✗ Database initialization failed: Cannot connect to database")
            print("  Please check your DATABASE_URL configuration")
            return 1
        
        # Drop tables if requested
        if args.drop:
            confirmation = input(
                "\n⚠️  WARNING: This will delete all data. Continue? (yes/no): "
            )
            if confirmation.lower() != "yes":
                print("Aborted.")
                return 0
            drop_all_tables()
        
        # Create tables
        create_all_tables()
        
        # Seed data if requested
        if args.seed:
            seed_development_data()
        
        print("\n" + "=" * 60)
        print("✓ Database initialization completed successfully!")
        print("=" * 60 + "\n")
        
        return 0
        
    except SQLAlchemyError as e:
        print(f"\n✗ Database initialization failed: {e}")
        return 1
    except KeyboardInterrupt:
        print("\n\nAborted by user.")
        return 1
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
```
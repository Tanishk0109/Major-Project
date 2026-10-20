#!/usr/bin/env python3
"""
BlockIntel Initial Administrator Provisioning Script
Safely provisions the initial application administrator in MongoDB with Argon2id password hashing.

Usage:
  python scripts/create_admin.py --name "Admin User" --email admin@blockintel.org
  (prompts securely for password if not passed via ADMIN_PASSWORD environment variable)
"""

import argparse
import asyncio
import getpass
import os
import sys
from pathlib import Path

# Add backend directory to sys.path so app imports work
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from dotenv import load_dotenv
load_dotenv(backend_dir / ".env")

from app.database.connection import init_db, close_db, get_db
from app.auth.security import hash_password
from app.database.repositories import UserRepository


async def create_or_update_admin(name: str, email: str, password: str) -> None:
    await init_db()
    db = get_db()

    normalized_email = email.strip().lower()
    existing_user = await UserRepository.get_by_email(normalized_email)

    hashed_password = hash_password(password)

    if existing_user:
        # Update existing user to admin with new password
        await db.users.update_one(
            {"email": normalized_email},
            {
                "$set": {
                    "name": name.strip(),
                    "password_hash": hashed_password,
                    "role": "admin",
                    "is_active": True,
                }
            },
        )
        print(f"\n[OK] Administrator account '{normalized_email}' has been successfully updated.")
    else:
        # Create new admin user
        await UserRepository.create_user(
            name=name.strip(),
            email=normalized_email,
            password_hash=hashed_password,
            role="admin",
            is_active=True,
        )
        print(f"\n[OK] Administrator account '{normalized_email}' created successfully.")

    await close_db()


def main():
    parser = argparse.ArgumentParser(description="Provision initial BlockIntel administrator")
    parser.add_argument("--name", default="System Administrator", help="Admin display name")
    parser.add_argument("--email", default=os.getenv("ADMIN_EMAIL", "admin@blockintel.org"), help="Admin email address")
    parser.add_argument("--password", default=os.getenv("ADMIN_PASSWORD"), help="Admin password (or enter interactively)")

    args = parser.parse_args()

    password = args.password
    if not password:
        password = getpass.getpass(f"Enter password for admin account ({args.email}): ")
        confirm_password = getpass.getpass("Confirm password: ")
        if password != confirm_password:
            print("[ERROR] Passwords do not match. Aborting.", file=sys.stderr)
            sys.exit(1)

    if len(password) < 8:
        print("[ERROR] Password must be at least 8 characters long.", file=sys.stderr)
        sys.exit(1)

    asyncio.run(create_or_update_admin(args.name, args.email, password))


if __name__ == "__main__":
    main()

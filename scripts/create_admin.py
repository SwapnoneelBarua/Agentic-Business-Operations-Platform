"""Create an initial administrative user."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select

from app.core.security import hash_password
from app.db.models import User
from app.db.session import SessionLocal, init_db


def main() -> None:
    parser = argparse.ArgumentParser(description="Create an OpsPilot user.")
    parser.add_argument("--username", default="admin")
    parser.add_argument("--email", default="admin@example.com")
    parser.add_argument("--password", required=True)
    parser.add_argument("--role", default="admin")
    args = parser.parse_args()

    init_db()
    with SessionLocal() as db:
        existing = db.scalar(select(User).where(User.username == args.username))
        if existing:
            print(f"User '{args.username}' already exists.")
            return
        db.add(
            User(
                username=args.username,
                email=args.email,
                password_hash=hash_password(args.password),
                role=args.role,
            )
        )
        db.commit()
    print(f"Created user '{args.username}' with role '{args.role}'.")


if __name__ == "__main__":
    main()

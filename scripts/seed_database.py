"""Seed the development database with realistic synthetic business data."""

from __future__ import annotations

import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Customer, Ticket
from app.db.session import SessionLocal, init_db

RNG = random.Random(42)

FIRST_NAMES = [
    "Aarav", "Maya", "Liam", "Sofia", "Noah", "Priya", "Ethan", "Chloe", "Lucas", "Hannah",
    "Owen", "Elena", "Mason", "Zoe", "Aiden", "Leah", "Caleb", "Nora", "Julian", "Amara",
]
LAST_NAMES = [
    "Patel", "Nguyen", "Brooks", "Reyes", "Kim", "Sharma", "Foster", "Lopez", "Bennett", "Cole",
    "Hughes", "Bauer", "Rossi", "Ward", "Sato", "Ibrahim", "Murphy", "Silva", "Turner", "Okafor",
]
COMPANIES = [
    "Northwind Logistics", "Bluepeak Retail", "Helix Manufacturing", "Cedar & Co",
    "Pulse Fitness", "Brightline Travel", "Orbit Software", "Greenfield Foods",
    "Summit Legal", "Riverstone Energy", "Lumen Health", "Kestrel Analytics",
    "Copperleaf Studio", "Harbor Freight Co", "Mosaic Media", "Terra Build",
    "Vertex Labs", "Willow Finance", "Nimbus Cloud", "Anchor Marine",
    "Quartz Telecom", "Ember Hospitality", "Slate Education", "Pinnacle Sports",
]
PLANS = ["starter", "standard", "business", "enterprise"]
COUNTRIES = ["United States", "Canada", "United Kingdom", "Germany", "Australia", "India", "Singapore"]
ASSIGNEES = ["Alex Morgan", "Priya Nair", "Daniel Cho", "Maria Gomez", "Sam Patel", ""]

TICKET_TEMPLATES = {
    "billing": [
        (
            "Invoice shows duplicate charge",
            "Customer reports being billed twice for the same monthly invoice. Requested refund or credit note.",
        ),
        ("Unable to update payment method", "Payment method update fails with a generic card error at checkout."),
        (
            "Unexpected charge after plan change",
            "Customer upgraded mid-cycle and was charged full amount instead of prorated total.",
        ),
        (
            "Receipt not received for last payment",
            "Payment succeeded but no receipt email arrived and portal shows pending invoice.",
        ),
    ],
    "authentication": [
        (
            "Login fails with SSO redirect loop",
            "Users are redirected back to the login page repeatedly after signing in with SSO.",
        ),
        (
            "Password reset email not arriving",
            "Multiple users requested password reset and no email arrives, including spam folder.",
        ),
        (
            "Two-factor authentication code rejected",
            "Authenticator codes are rejected as invalid despite correct time on device.",
        ),
        (
            "Account locked after failed login attempts",
            "Account locked after three attempts and unlock flow returns an error.",
        ),
    ],
    "performance": [
        ("Dashboard loads very slowly", "Main dashboard takes over 30 seconds to render during business hours."),
        ("Reports time out on large date range", "Exporting reports for more than 90 days times out with 504 error."),
        (
            "API responses slow during peak hours",
            "Customer integration sees p95 latency above 5 seconds every afternoon.",
        ),
        (
            "Search results take too long to return",
            "Ticket and customer search spins for 20+ seconds before showing results.",
        ),
    ],
    "data_export": [
        ("CSV export missing columns", "Exported CSV omits billing reference and assigned owner columns."),
        ("Bulk export fails with server error", "Exporting more than 5000 rows returns a server error page."),
        ("Scheduled export not running", "Weekly scheduled export has not delivered a file for two weeks."),
        (
            "Exported dates use wrong timezone",
            "CSV export timestamps are shifted by several hours from account timezone.",
        ),
    ],
    "integrations": [
        (
            "Webhook deliveries failing with 401",
            "Incoming webhook calls are rejected after recent credential rotation.",
        ),
        (
            "Slack integration stops posting updates",
            "Slack channel stopped receiving ticket notifications three days ago.",
        ),
        ("CRM sync duplicates contacts", "Contact records are duplicated on every sync cycle."),
        ("API key rotation breaks integration", "Rotating the API key did not propagate to the connected integration."),
    ],
    "onboarding": [
        ("New team members cannot be invited", "Invite emails fail with validation error for new team members."),
        ("Onboarding checklist does not save progress", "Completed onboarding steps reset after page refresh."),
        (
            "Workspace setup stuck at final step",
            "Setup wizard shows spinner indefinitely on the final configuration step.",
        ),
        ("Trial workspace missing sample data", "New trial workspace is empty and does not load sample tickets."),
    ],
    "bug": [
        ("Filter resets after pagination", "Selected status filter clears when moving to the next page of results."),
        ("Ticket comments appear out of order", "Newest comments are displayed at the bottom instead of top."),
        ("Attachment upload fails for PDF files", "PDF attachments over 5MB are rejected with generic error."),
        ("Notification badge count incorrect", "Unread count keeps increasing even after opening tickets."),
    ],
    "feature_request": [
        ("Request for bulk ticket assignment", "Manager wants to assign multiple tickets to one agent at once."),
        ("Need custom ticket statuses", "Customer asks for configurable workflow statuses beyond default list."),
        ("Request for weekly digest email", "Team lead asks for an automated weekly summary email of ticket trends."),
        (
            "Support for saved report templates",
            "Customer requests ability to save and reuse report filter combinations.",
        ),
    ],
    "security": [
        (
            "Suspicious login alert from unknown location",
            "User received login alert from an unrecognized country and asks for review.",
        ),
        ("Audit log missing admin changes", "Security reviewer noticed admin permission changes are not logged."),
        (
            "Session does not expire after logout",
            "Old session token remains valid after user logs out on another device.",
        ),
        (
            "API endpoint exposes another workspace",
            "Customer reports an endpoint returns records belonging to another workspace.",
        ),
    ],
}

RESOLUTION_SUMMARIES = [
    "Root cause identified and patch deployed.",
    "Configuration corrected and verified with customer.",
    "Credentials rotated and integration restored.",
    "Workaround provided; permanent fix tracked in backlog.",
    "Reproduced in staging and fixed in production.",
]

PRIORITIES = ["low", "medium", "high", "urgent"]
PRIORITY_WEIGHTS = [15, 40, 30, 15]
STATUSES = ["open", "in_progress", "pending_customer", "resolved", "closed"]
STATUS_WEIGHTS = [25, 20, 10, 30, 15]


def _make_customers(count: int = 24) -> list[Customer]:
    customers: list[Customer] = []
    used_names: set[str] = set()
    for index in range(1, count + 1):
        while True:
            first = RNG.choice(FIRST_NAMES)
            last = RNG.choice(LAST_NAMES)
            full_name = f"{first} {last}"
            if full_name not in used_names:
                used_names.add(full_name)
                break
        company = COMPANIES[index - 1] if index - 1 < len(COMPANIES) else f"Company {index}"
        plan = RNG.choice(PLANS)
        status = "active" if index % 9 else "churned"
        code = f"C-{index:03d}"
        customers.append(
            Customer(
                customer_code=code,
                name=full_name,
                email=f"{first.lower()}.{last.lower()}{index}@example.com",
                company=company,
                plan=plan,
                status=status,
                country=RNG.choice(COUNTRIES),
                phone=f"+1-555-01{index:02d}",
                notes=f"Synthetic sample customer ({plan} plan, {status}).",
                last_contact_at=datetime(2026, 12, 1) - timedelta(days=RNG.randint(0, 60)),
            )
        )
    return customers


def _make_tickets(customers: list[Customer], count: int = 120) -> list[Ticket]:
    tickets: list[Ticket] = []
    now = datetime(2026, 12, 15, 12, 0, 0)
    categories = list(TICKET_TEMPLATES)
    for index in range(1, count + 1):
        customer = RNG.choice(customers)
        category = RNG.choice(categories)
        subject, description = RNG.choice(TICKET_TEMPLATES[category])
        priority = RNG.choices(PRIORITIES, weights=PRIORITY_WEIGHTS, k=1)[0]
        status = RNG.choices(STATUSES, weights=STATUS_WEIGHTS, k=1)[0]
        created_at = now - timedelta(days=RNG.randint(0, 150), hours=RNG.randint(0, 23))
        updated_at = created_at + timedelta(hours=RNG.randint(1, 72))
        if updated_at > now:
            updated_at = now
        resolved_at = None
        resolution = ""
        if status in ("resolved", "closed"):
            resolved_at = updated_at
            resolution = RNG.choice(RESOLUTION_SUMMARIES)
        tickets.append(
            Ticket(
                ticket_code=f"T-{1000 + index}",
                customer_id=customer.id,
                subject=subject,
                description=f"{description} Reported by {customer.name} ({customer.company}).",
                priority=priority,
                status=status,
                category=category,
                assignee=RNG.choice(ASSIGNEES),
                created_at=created_at,
                updated_at=updated_at,
                resolved_at=resolved_at,
                resolution_summary=resolution,
            )
        )
    return tickets


def seed_database(db: Session, *, force: bool = False) -> dict[str, int]:
    """Populate database with synthetic customers and tickets. Idempotent by default."""
    existing_customers = db.scalar(select(Customer).limit(1))
    if existing_customers and not force:
        return {
            "customers": len(db.scalars(select(Customer)).all()),
            "tickets": len(db.scalars(select(Ticket)).all()),
            "skipped": 1,
        }
    if force:
        for ticket in db.scalars(select(Ticket)).all():
            db.delete(ticket)
        for customer in db.scalars(select(Customer)).all():
            db.delete(customer)
        db.commit()

    customers = _make_customers()
    db.add_all(customers)
    db.flush()
    tickets = _make_tickets(customers)
    db.add_all(tickets)
    db.commit()
    return {"customers": len(customers), "tickets": len(tickets), "skipped": 0}


def main() -> None:
    init_db()
    with SessionLocal() as db:
        result = seed_database(db, force="--force" in sys.argv)
    if result["skipped"]:
        print("Database already seeded. Use --force to reseed.")
    else:
        print(f"Seeded {result['customers']} customers and {result['tickets']} tickets.")


if __name__ == "__main__":
    main()

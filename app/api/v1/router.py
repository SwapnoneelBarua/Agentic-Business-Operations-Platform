"""API v1 router."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    approvals,
    customers,
    health,
    reports,
    tickets,
    workflows,
)

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(tickets.router, tags=["tickets"])
api_router.include_router(customers.router, tags=["customers"])
api_router.include_router(approvals.router, tags=["approvals"])
api_router.include_router(workflows.router, tags=["workflows"])
api_router.include_router(reports.router, tags=["reports"])

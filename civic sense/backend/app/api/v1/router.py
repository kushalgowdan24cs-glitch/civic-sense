from fastapi import APIRouter

from app.api.v1 import admin, auth, complaints, notifications, officer, reference

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(reference.router)
api_router.include_router(complaints.router)
api_router.include_router(officer.router)
api_router.include_router(admin.router)
api_router.include_router(notifications.router)

from fastapi import APIRouter

from app.api.v1 import approvals, assistant, documents, health, incidents, infrastructure, knowledge, llm, tools

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(health.router)
api_v1_router.include_router(infrastructure.router)
api_v1_router.include_router(incidents.router)
api_v1_router.include_router(tools.router)
api_v1_router.include_router(assistant.router)
api_v1_router.include_router(approvals.router)
api_v1_router.include_router(llm.router)
api_v1_router.include_router(documents.router)
api_v1_router.include_router(knowledge.router)

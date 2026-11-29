from fastapi import APIRouter, Depends, Request, Header
from fastapi.sse import EventSourceResponse
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Annotated

from app.infra.database import get_session
from app.modules.chat.schema import ChatRequest
from app.modules.chat.service import ChatService

router = APIRouter(prefix="/api/v1/chat", tags=["与AI的会话接口"])

def get_chat_service(
        http_request: Request,
        session: AsyncSession = Depends(get_session)
):
    agent = http_request.app.state.agent
    return ChatService(agent, session)

@router.post("", response_class=EventSourceResponse)
async def chat(
        user_id: Annotated[int, Header(alias="x-user-id")],
        request: ChatRequest,
        service: ChatService = Depends(get_chat_service)
):
    async for event in service.chat(request, user_id):
        yield event
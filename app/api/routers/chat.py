import uuid

from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.responses import StreamingResponse

from app.api.dependencies.document_catalog import get_document_catalog
from app.api.schemas.chat import ChatRequest
from app.application.service_chat import ChatService
from app.application.service_retrieval import RetrievalService
from app.infrastructure.anthropic.anthropic_client import AnthropicLLMClient
from app.infrastructure.openai.openai_embedding_provider import OpenAIEmbeddingProvider
from app.infrastructure.pinecone.pinecone_vector_store import PineconeVectorStore
from app.infrastructure.pinecone.pinecone_client import get_pinecone_index
from app.infrastructure.supabase.supabase_message_repository import SupabaseMessageRepository
from functools import lru_cache


router = APIRouter()

@lru_cache #to implement singleton pattern for the chat service
def get_chat_service() -> ChatService:
    return ChatService(
        document_catalog=get_document_catalog(),
        llm_client=AnthropicLLMClient(),
        retrieval_service=RetrievalService(embedding=OpenAIEmbeddingProvider(),vector_store=PineconeVectorStore(get_pinecone_index())),
        message_repository=SupabaseMessageRepository(),
    )


# Plain `def` (not `async def`): send_message does blocking I/O (Supabase, Pinecone)
# before streaming starts, so FastAPI must run this route in its threadpool.
@router.post("/chat")
def chat(
    request: ChatRequest,
    x_conversation_id: str | None = Header(default=None),
    chat_service: ChatService = Depends(get_chat_service),
):
    conversation_id = None
    if x_conversation_id is not None:
        try:
            conversation_id = str(uuid.UUID(x_conversation_id))
        except ValueError:
            raise HTTPException(status_code=400, detail="X-Conversation-Id must be a valid UUID")

    conversation_id, stream = chat_service.send_message(request.message, conversation_id)
    return StreamingResponse(
        stream,
        media_type="text/event-stream",
        headers={"X-Conversation-Id": conversation_id},
    )

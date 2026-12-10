from fastapi import APIRouter, BackgroundTasks, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from app.api.dependencies.document_catalog import get_document_catalog
from app.application.service_upload_document import UploadDocumentService
from app.application.service_process_document import ProcessDocumentService
from app.infrastructure.memory.in_memory_document_notifier import get_document_notifier
from app.infrastructure.supabase.supabase_document_storage import SupabaseDocumentStorage
from app.infrastructure.supabase.supabase_document_repository import SupabaseDocumentRepository
from app.infrastructure.anthropic.anthropic_document_summarizer import AnthropicDocumentSummarizer
from app.infrastructure.extractors.extractor_factory import get_extractor
from app.infrastructure.openai.openai_embedding_provider import OpenAIEmbeddingProvider
from app.infrastructure.pinecone.pinecone_client import get_pinecone_index
from app.infrastructure.pinecone.pinecone_vector_store import PineconeVectorStore
from app.api.schemas.document import DocumentResponse

router = APIRouter()

ALLOWED_TYPES = ["application/pdf", "text/plain"]

def process_document(document_id: str, file_bytes: bytes, content_type: str, document_filename: str) -> None:
    service = ProcessDocumentService(
        extractor=get_extractor(content_type),
        embedding=OpenAIEmbeddingProvider(),
        vector_store=PineconeVectorStore(get_pinecone_index()),
        repository=SupabaseDocumentRepository(),
        notifier=get_document_notifier(),
        document_catalog=get_document_catalog(),
        summarizer=AnthropicDocumentSummarizer()
    )
    service.execute(file_bytes, document_id, document_filename)

@router.get("/documents")
async def list_documents() -> list[DocumentResponse]:
    repository = SupabaseDocumentRepository()
    documents = repository.list_all()
    return [DocumentResponse(**doc.__dict__) for doc in documents]

@router.post("/documents")
async def upload_document(file: UploadFile, background_tasks: BackgroundTasks) -> DocumentResponse:
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="Only PDF and text files are allowed")
    
    file_bytes = await file.read()

    service = UploadDocumentService(
        storage=SupabaseDocumentStorage(),
        repository=SupabaseDocumentRepository()
    )
    try:
        document = service.execute(file.filename, file_bytes, file.content_type)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
    
    background_tasks.add_task(process_document, document.id, file_bytes, file.content_type, document.filename)

    return DocumentResponse(**document.__dict__)


@router.get("/documents/{document_id}/status")
async def get_document_status(document_id: str):
    notifier = get_document_notifier()
    return StreamingResponse(
        content=notifier.subscribe(document_id),
        media_type="text/event-stream"
    )
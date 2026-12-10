# infrastructure/supabase/supabase_document_repository.py

from app.domain.documents.entity_document import Document
from app.domain.documents.port_document_repository import DocumentRepository
from app.infrastructure.supabase.supabase_client import get_supabase_client

class SupabaseDocumentRepository(DocumentRepository):
    def __init__(self):
        self._client = get_supabase_client()

    def exists_by_filename(self, filename: str) -> bool:
        response = self._client.table("documents").select("id").eq("filename", filename).execute()
        return len(response.data) > 0
   
    def save(self, filename: str, storage_path: str) -> Document:
        response = self._client.table("documents").insert({
            "filename": filename,
            "storage_path": storage_path,
            "status": "processing"
        }).execute()
        row = response.data[0]
        return Document(
            id=row["id"],
            filename=row["filename"],
            storage_path=row["storage_path"],
            status=row["status"],
            created_at=row["created_at"],
            summary=row.get("summary")
        )

    def update_status(self, document_id: str, status: str) -> None:
        self._client.table("documents").update({"status": status}).eq("id", document_id).execute()

    def update_summary(self, document_id: str, summary: str) -> None:
        self._client.table("documents").update({"summary": summary}).eq("id", document_id).execute()

    def list_all(self) -> list[Document]:
        response = self._client.table("documents").select("*").order("created_at", desc=True).execute()
        return [
            Document(
                id=row["id"],
                filename=row["filename"],
                storage_path=row["storage_path"],
                status=row["status"],
                created_at=row["created_at"],
                summary=row.get("summary")
            )
            for row in response.data
        ]

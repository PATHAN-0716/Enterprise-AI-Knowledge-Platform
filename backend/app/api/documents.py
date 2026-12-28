
from uuid import UUID

from fastapi import APIRouter, HTTPException, UploadFile

from backend.app.services.document_processor import extract_document
from backend.app.services.storage_service import UPLOAD_DIR
from backend.app.services.rag_service import load_chunks, index_lock, collection
from backend.app.api.upload import ingest, remove_original

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.get("/")
def list_documents():
    with index_lock:
        chunks = load_chunks()
    documents = {}

    for chunk in chunks:
        doc_id = chunk["document_id"]
        documents.setdefault(doc_id, {
            "document_id": doc_id,
            "filename": chunk["filename"],
            "chunks": 0,
            "status": chunk.get("status"),
            "version": chunk.get("version"),
            "policy": chunk.get("policy"),
            "effective": chunk.get("effective"),
        })
        documents[doc_id]["chunks"] += 1

    return {"documents": list(documents.values())}


@router.get("/{document_id}/text")
def get_document_text(document_id: UUID):
    matches = list(UPLOAD_DIR.glob(f"{document_id}.*"))

    if not matches:
        raise HTTPException(status_code=404, detail="Document not found.")

    return extract_document(matches[0])


@router.put("/{document_id}")
async def update_document(document_id: UUID, file: UploadFile):
    return await ingest(file, str(document_id))


@router.delete("/{document_id}")
def delete_document(document_id: UUID):
    doc_id = str(document_id)
    with index_lock:
        if not collection.get(where={"document_id": doc_id}, limit=1)["ids"]:
            raise HTTPException(404, "Document not found.")
        collection.delete(where={"document_id": doc_id})
        remove_original(doc_id)
    return {"message": "Document deleted successfully", "document_id": doc_id}

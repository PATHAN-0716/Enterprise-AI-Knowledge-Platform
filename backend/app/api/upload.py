import logging
from fastapi import APIRouter, File, HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool

from backend.app.services.storage_service import save_document, UPLOAD_DIR
from backend.app.services.rag_service import Conflict, index_document

router = APIRouter()
logger = logging.getLogger(__name__)


def remove_original(document_id):
    for path in UPLOAD_DIR.glob(f"{document_id}.*"):
        try:
            path.unlink(missing_ok=True)
        except OSError:
            logger.warning("Could not remove original for %s", document_id)


async def ingest(file, replaces=None):
    result = await save_document(file)
    path = UPLOAD_DIR / result["stored_name"]
    try:
        indexed = await run_in_threadpool(
            index_document, path, result["document_id"], result["filename"], replaces
        )
    except Exception as exc:
        remove_original(result["document_id"])
        if isinstance(exc, HTTPException):
            raise
        if isinstance(exc, Conflict):
            raise HTTPException(409, str(exc)) from exc
        if isinstance(exc, LookupError):
            raise HTTPException(404, "Document not found.") from exc
        logger.warning("Indexing failed (%s)", type(exc).__name__)
        raise HTTPException(422, "Could not index document. Check text and policy headers.") from exc
    if replaces:
        remove_original(replaces)
    return {"message": "Document uploaded and indexed successfully", **result, **indexed}


@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    return await ingest(file)

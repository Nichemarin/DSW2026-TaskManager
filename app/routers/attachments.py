import uuid
from datetime import UTC, datetime
from pathlib import Path as FilePath
from typing import Annotated

from fastapi import APIRouter, File, HTTPException, Path, UploadFile, status

from app.annotates import AttachmentIdPath, TaskIdPath
from app.config import get_settings
from app.dependencies import TaskDep
from app.mock_db import TASKS
from app.schemas import AttachmentPublic

router = APIRouter(
    prefix="/tasks",
    tags=["Attachments"],
    responses={404: {"description": "Task or attachment not found"}},
)

settings = get_settings()


@router.post(
    "/{task_id}/attachments",
    response_model=AttachmentPublic,
    status_code=status.HTTP_201_CREATED,
)
async def upload_task_attachment(
    task: TaskDep,
    file: Annotated[
        UploadFile,
        File(description="PDF document (technical spec or evidence, max 5 MB)"),
    ],
) -> dict:
    """Validate and attach a PDF document to an existing task."""
    target_task = task

    safe_original_name = FilePath(file.filename or "document.pdf").name
    if (
        file.content_type != "application/pdf"
        or not safe_original_name.lower().endswith(".pdf")
    ):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only valid PDF files (application/pdf) are allowed",
        )

    content = await file.read()
    file_size = len(content)

    if file_size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded PDF file cannot be empty",
        )
    if file_size > settings.max_upload_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds the maximum allowed size of {settings.max_upload_size_mb} MB",
        )
    if not content.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid PDF file signature (corrupted or spoofed file)",
        )

    stored_filename = f"task_{task["id"]}_{uuid.uuid4().hex}.pdf"
    (settings.upload_dir / stored_filename).write_bytes(content)

    attachment_id = (
        max(
            (attachment["id"] for attachment in target_task["attachments"]),
            default=0,
        )
        + 1
    )
    attachment_record = {
        "id": attachment_id,
        "task_id": task["id"],
        "original_filename": safe_original_name,
        "stored_filename": stored_filename,
        "content_type": file.content_type,
        "file_size_bytes": file_size,
        "uploaded_at": datetime.now(UTC),
    }
    target_task["attachments"].append(attachment_record)
    return attachment_record


@router.get("/{task_id}/attachments", response_model=list[AttachmentPublic])
async def get_task_attachments(task: TaskDep) -> list[dict]:
    """List PDF metadata attached to an existing task."""
    target_task = task

    return target_task["attachments"]


@router.delete(
    "/{task_id}/attachments/{attachment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_task_attachment(
    task: TaskDep,
    attachment_id: AttachmentIdPath,
) -> None:
    """Remove attachment metadata and its stored PDF file."""
    target_task = task

    attachment_index = next(
        (
            index
            for index, attachment in enumerate(target_task["attachments"])
            if attachment["id"] == attachment_id
        ),
        None,
    )
    if attachment_index is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Attachment {attachment_id} not found in task {task["id"]}",
        )

    attachment = target_task["attachments"].pop(attachment_index)
    (settings.upload_dir / attachment["stored_filename"]).unlink(missing_ok=True)

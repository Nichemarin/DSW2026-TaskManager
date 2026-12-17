from typing import Annotated

from fastapi import Path

TaskIdPath = Annotated[
    int,
    Path(
        gt=0,
        title="Task ID",
        description="Unique positive integer identifier of the task",
    ),
]

AttachmentIdPath = Annotated[
    int,
    Path(gt=0, title="Attachment ID", description="Unique positive attachment ID"),
]

ProjectIdPath = Annotated[int, Path(gt=0, description="Unique positive project ID")]

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Author:
    id: int
    name: str


@dataclass(frozen=True)
class Attachment:
    id: int
    filename: str
    content_type: str
    content_url: str

    @property
    def is_image(self) -> bool:
        return (self.content_type or "").lower().startswith("image/")


@dataclass(frozen=True)
class IssueSummary:
    id: int
    subject: str
    status: str
    updated_on: str

    @classmethod
    def from_api(cls, payload: dict) -> "IssueSummary":
        return cls(
            id=int(payload["id"]),
            subject=payload.get("subject", ""),
            status=payload.get("status", {}).get("name", ""),
            updated_on=payload.get("updated_on", ""),
        )


@dataclass(frozen=True)
class Issue:
    id: int
    subject: str
    description: str
    status: str
    author: Author
    attachments: list[Attachment] = field(default_factory=list)

    @classmethod
    def from_api(cls, payload: dict) -> "Issue":
        author_payload = payload.get("author") or {}
        attachments_payload = payload.get("attachments") or []
        return cls(
            id=int(payload["id"]),
            subject=payload.get("subject", ""),
            description=payload.get("description", "") or "",
            status=payload.get("status", {}).get("name", ""),
            author=Author(
                id=int(author_payload.get("id", 0)),
                name=author_payload.get("name", ""),
            ),
            attachments=[
                Attachment(
                    id=int(a["id"]),
                    filename=a.get("filename", ""),
                    content_type=a.get("content_type", "") or "",
                    content_url=a.get("content_url", ""),
                )
                for a in attachments_payload
            ],
        )

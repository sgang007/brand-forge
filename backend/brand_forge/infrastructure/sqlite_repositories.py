from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from brand_forge.domain.entities import (
    Campaign,
    ContentDraft,
    CreditLedgerEntry,
    DraftStatus,
    LedgerEntryType,
    Persona,
    Platform,
    Tenant,
    User,
    VideoBrief,
    VisualBrief,
)
from brand_forge.infrastructure.serialization import to_jsonable


class SQLiteStore:
    def __init__(self, path: str = "brand_forge.db"):
        self.path = path
        Path(path).parent.mkdir(parents=True, exist_ok=True) if "/" in path else None
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.migrate()

    def migrate(self) -> None:
        self.conn.executescript(
            """
            create table if not exists tenants (
                id text primary key,
                slug text unique not null,
                data text not null
            );
            create table if not exists users (
                id text primary key,
                email text unique not null,
                tenant_id text not null,
                data text not null
            );
            create table if not exists campaigns (
                id text primary key,
                tenant_id text not null,
                data text not null
            );
            create table if not exists drafts (
                id text primary key,
                tenant_id text not null,
                data text not null
            );
            create table if not exists credit_ledger (
                id text primary key,
                tenant_id text not null,
                data text not null
            );
            create table if not exists engine_records (
                collection text not null,
                id text not null,
                tenant_id text not null,
                data text not null,
                primary key (collection, id)
            );
            """
        )
        self.conn.commit()


def _dt(value: str) -> datetime:
    return datetime.fromisoformat(value)


def _tenant(data: dict[str, Any]) -> Tenant:
    personas = [
        Persona(
            key=item["key"],
            name=item["name"],
            description=item["description"],
            preferred_platforms=tuple(Platform(p) for p in item["preferred_platforms"]),
            conversion_triggers=tuple(item["conversion_triggers"]),
        )
        for item in data["personas"]
    ]
    return Tenant(
        id=data["id"],
        name=data["name"],
        slug=data["slug"],
        brand_voice=data["brand_voice"],
        personas=personas,
        llm_margin_percent=float(data["llm_margin_percent"]),
        auto_approve_rules=data.get("auto_approve_rules", {}),
        created_at=_dt(data["created_at"]),
    )


def _campaign(data: dict[str, Any]) -> Campaign:
    return Campaign(
        id=data["id"],
        tenant_id=data["tenant_id"],
        name=data["name"],
        objective=data["objective"],
        platforms=[Platform(p) for p in data["platforms"]],
        start_at=_dt(data["start_at"]),
        end_at=_dt(data["end_at"]),
        created_at=_dt(data["created_at"]),
    )


def _draft(data: dict[str, Any]) -> ContentDraft:
    video = data.get("video_brief")
    return ContentDraft(
        id=data["id"],
        tenant_id=data["tenant_id"],
        campaign_id=data["campaign_id"],
        platform=Platform(data["platform"]),
        target_persona=data["target_persona"],
        body_copy=data["body_copy"],
        hashtags=data["hashtags"],
        cta_text=data["cta_text"],
        cta_url=data.get("cta_url"),
        visual_brief=VisualBrief(**data["visual_brief"]),
        video_brief=VideoBrief(**video) if video else None,
        status=DraftStatus(data["status"]),
        scheduled_at=_dt(data["scheduled_at"]) if data.get("scheduled_at") else None,
        created_at=_dt(data["created_at"]),
    )


class SQLiteTenantRepository:
    def __init__(self, store: SQLiteStore):
        self.store = store

    def save(self, tenant: Tenant) -> None:
        self.store.conn.execute(
            "insert or replace into tenants (id, slug, data) values (?, ?, ?)",
            (tenant.id, tenant.slug, json.dumps(to_jsonable(tenant))),
        )
        self.store.conn.commit()

    def get(self, tenant_id: str) -> Tenant | None:
        row = self.store.conn.execute("select data from tenants where id = ?", (tenant_id,)).fetchone()
        return _tenant(json.loads(row["data"])) if row else None

    def get_by_slug(self, slug: str) -> Tenant | None:
        row = self.store.conn.execute("select data from tenants where slug = ?", (slug,)).fetchone()
        return _tenant(json.loads(row["data"])) if row else None


class SQLiteUserRepository:
    def __init__(self, store: SQLiteStore):
        self.store = store

    def save(self, user: User) -> None:
        self.store.conn.execute(
            "insert or replace into users (id, email, tenant_id, data) values (?, ?, ?, ?)",
            (user.id, user.email, user.tenant_id, json.dumps(to_jsonable(user))),
        )
        self.store.conn.commit()

    def get_by_email(self, email: str) -> User | None:
        row = self.store.conn.execute("select data from users where email = ?", (email.lower().strip(),)).fetchone()
        if not row:
            return None
        data = json.loads(row["data"])
        return User(
            id=data["id"],
            tenant_id=data["tenant_id"],
            email=data["email"],
            password_hash=data["password_hash"],
            role=data["role"],
            created_at=_dt(data["created_at"]),
        )


class SQLiteCampaignRepository:
    def __init__(self, store: SQLiteStore):
        self.store = store

    def save(self, campaign: Campaign) -> None:
        self.store.conn.execute(
            "insert or replace into campaigns (id, tenant_id, data) values (?, ?, ?)",
            (campaign.id, campaign.tenant_id, json.dumps(to_jsonable(campaign))),
        )
        self.store.conn.commit()

    def list_for_tenant(self, tenant_id: str) -> list[Campaign]:
        rows = self.store.conn.execute("select data from campaigns where tenant_id = ?", (tenant_id,)).fetchall()
        return [_campaign(json.loads(row["data"])) for row in rows]


class SQLiteDraftRepository:
    def __init__(self, store: SQLiteStore):
        self.store = store

    def save(self, draft: ContentDraft) -> None:
        self.store.conn.execute(
            "insert or replace into drafts (id, tenant_id, data) values (?, ?, ?)",
            (draft.id, draft.tenant_id, json.dumps(to_jsonable(draft))),
        )
        self.store.conn.commit()

    def get(self, draft_id: str) -> ContentDraft | None:
        row = self.store.conn.execute("select data from drafts where id = ?", (draft_id,)).fetchone()
        return _draft(json.loads(row["data"])) if row else None

    def list_for_tenant(self, tenant_id: str) -> list[ContentDraft]:
        rows = self.store.conn.execute("select data from drafts where tenant_id = ?", (tenant_id,)).fetchall()
        return [_draft(json.loads(row["data"])) for row in rows]


class SQLiteCreditLedgerRepository:
    def __init__(self, store: SQLiteStore):
        self.store = store

    def append(self, entry: CreditLedgerEntry) -> None:
        self.store.conn.execute(
            "insert into credit_ledger (id, tenant_id, data) values (?, ?, ?)",
            (entry.id, entry.tenant_id, json.dumps(to_jsonable(entry))),
        )
        self.store.conn.commit()

    def list_for_tenant(self, tenant_id: str) -> list[CreditLedgerEntry]:
        rows = self.store.conn.execute("select data from credit_ledger where tenant_id = ?", (tenant_id,)).fetchall()
        entries = []
        for row in rows:
            data = json.loads(row["data"])
            entries.append(
                CreditLedgerEntry(
                    id=data["id"],
                    tenant_id=data["tenant_id"],
                    entry_type=LedgerEntryType(data["entry_type"]),
                    credits=int(data["credits"]),
                    description=data["description"],
                    provider_reference=data.get("provider_reference"),
                    created_at=_dt(data["created_at"]),
                )
            )
        return entries


class SQLiteEngineRecordRepository:
    def __init__(self, store: SQLiteStore):
        self.store = store

    def upsert(self, collection: str, record_id: str, tenant_id: str, data: dict) -> None:
        self.store.conn.execute(
            "insert or replace into engine_records (collection, id, tenant_id, data) values (?, ?, ?, ?)",
            (collection, record_id, tenant_id, json.dumps(data)),
        )
        self.store.conn.commit()

    def get(self, collection: str, record_id: str) -> dict | None:
        row = self.store.conn.execute(
            "select data from engine_records where collection = ? and id = ?",
            (collection, record_id),
        ).fetchone()
        return json.loads(row["data"]) if row else None

    def list_for_tenant(self, collection: str, tenant_id: str) -> list[dict]:
        rows = self.store.conn.execute(
            "select data from engine_records where collection = ? and tenant_id = ?",
            (collection, tenant_id),
        ).fetchall()
        return [json.loads(row["data"]) for row in rows]

    def list_all(self, collection: str) -> list[dict]:
        rows = self.store.conn.execute("select data from engine_records where collection = ?", (collection,)).fetchall()
        return [json.loads(row["data"]) for row in rows]

    def delete(self, collection: str, record_id: str) -> None:
        self.store.conn.execute("delete from engine_records where collection = ? and id = ?", (collection, record_id))
        self.store.conn.commit()

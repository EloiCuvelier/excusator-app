"""Accès aux données.

- AzureRepository : Table Storage (excuses), Queue Storage (demandes de certificat)
  et Blob Storage (certificats), authentifié par identité managée.
- MemoryRepository : utilisé en local et dans les tests, sans Azure.

Le choix se fait par variables d'environnement (12-Factor : config dans l'environnement).
"""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone

PARTITION = "excuse"


def new_excuse(text: str, situation: str, level: str) -> dict:
    return {
        "PartitionKey": PARTITION,
        "RowKey": uuid.uuid4().hex,
        "text": text,
        "situation": situation,
        "level": level,
        "up": 0,
        "down": 0,
        "certificate_status": "none",  # none | pending | ready
        "created_at": datetime.now(timezone.utc).isoformat(),
    }


def score(excuse: dict) -> int:
    return int(excuse.get("up", 0)) - int(excuse.get("down", 0))


class MemoryRepository:
    def __init__(self) -> None:
        self.excuses: dict[str, dict] = {}
        self.queue: list[str] = []
        self.blobs: dict[str, bytes] = {}

    def save(self, excuse: dict) -> None:
        self.excuses[excuse["RowKey"]] = dict(excuse)

    def get(self, excuse_id: str) -> dict | None:
        found = self.excuses.get(excuse_id)
        return dict(found) if found else None

    def update(self, excuse: dict) -> None:
        self.excuses[excuse["RowKey"]].update(excuse)

    def top(self, limit: int = 10) -> list[dict]:
        return sorted(self.excuses.values(), key=score, reverse=True)[:limit]

    def request_certificate(self, excuse_id: str) -> None:
        self.queue.append(json.dumps({"id": excuse_id}))

    def get_certificate(self, excuse_id: str) -> bytes | None:
        return self.blobs.get(f"{excuse_id}.png")


class AzureRepository:
    def __init__(self, account: str, table: str, queue: str, container: str) -> None:
        # Imports locaux : les tests n'ont pas besoin des SDK Azure.
        from azure.core.exceptions import ResourceNotFoundError
        from azure.data.tables import TableClient, UpdateMode
        from azure.identity import DefaultAzureCredential
        from azure.storage.blob import BlobServiceClient
        from azure.storage.queue import QueueClient, TextBase64EncodePolicy

        # AZURE_CLIENT_ID (identité managée) est lu automatiquement.
        credential = DefaultAzureCredential()
        self._not_found = ResourceNotFoundError
        self._merge = UpdateMode.MERGE
        self._table = TableClient(
            endpoint=f"https://{account}.table.core.windows.net",
            table_name=table,
            credential=credential,
        )
        # Encodage base64 : format attendu par le déclencheur Azure Functions.
        self._queue = QueueClient(
            account_url=f"https://{account}.queue.core.windows.net",
            queue_name=queue,
            credential=credential,
            message_encode_policy=TextBase64EncodePolicy(),
        )
        self._container = BlobServiceClient(
            account_url=f"https://{account}.blob.core.windows.net",
            credential=credential,
        ).get_container_client(container)

    def save(self, excuse: dict) -> None:
        self._table.create_entity(excuse)

    def get(self, excuse_id: str) -> dict | None:
        try:
            return dict(self._table.get_entity(PARTITION, excuse_id))
        except self._not_found:
            return None

    def update(self, excuse: dict) -> None:
        self._table.update_entity(excuse, mode=self._merge)

    def top(self, limit: int = 10) -> list[dict]:
        entities = self._table.query_entities(f"PartitionKey eq '{PARTITION}'")
        return sorted((dict(e) for e in entities), key=score, reverse=True)[:limit]

    def request_certificate(self, excuse_id: str) -> None:
        self._queue.send_message(json.dumps({"id": excuse_id}))

    def get_certificate(self, excuse_id: str) -> bytes | None:
        try:
            return self._container.download_blob(f"{excuse_id}.png").readall()
        except self._not_found:
            return None


def repository_from_env():
    account = os.getenv("STORAGE_ACCOUNT_NAME")
    if not account:
        return MemoryRepository()
    return AzureRepository(
        account=account,
        table=os.getenv("TABLE_NAME", "excuses"),
        queue=os.getenv("QUEUE_NAME", "certificate-requests"),
        container=os.getenv("BLOB_CONTAINER_NAME", "certificates"),
    )

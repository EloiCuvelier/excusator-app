"""Excusator - worker Azure Functions.

Déclenché par un message dans la file "certificate-requests" :
1. lit l'excuse dans Table Storage ;
2. génère l'image du certificat ;
3. l'enregistre dans Blob Storage ;
4. passe l'excuse au statut "ready".

En cas d'erreur, l'exception remonte : le runtime réessaie, puis place le
message dans la file "certificate-requests-poison".
"""

import json
import logging
import os

import azure.functions as func
from azure.data.tables import TableClient, UpdateMode
from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobServiceClient, ContentSettings

from certificate import render_certificate

SITUATIONS = {
    "retard": "Retard en cours",
    "rendu": "Rendu oublié",
    "absence": "Absence à un partiel",
    "anniversaire": "Anniversaire oublié",
    "reunion": "Réunion de projet ratée",
}
LEVELS = {"plausible": "Plausible", "douteux": "Douteux", "absurde": "Totalement absurde"}

app = func.FunctionApp()


def _clients():
    account = os.environ["STORAGE_ACCOUNT_NAME"]
    credential = DefaultAzureCredential()  # AZURE_CLIENT_ID -> identité managée
    table = TableClient(
        endpoint=f"https://{account}.table.core.windows.net",
        table_name=os.getenv("TABLE_NAME", "excuses"),
        credential=credential,
    )
    container = BlobServiceClient(
        account_url=f"https://{account}.blob.core.windows.net",
        credential=credential,
    ).get_container_client(os.getenv("BLOB_CONTAINER_NAME", "certificates"))
    return table, container


@app.queue_trigger(arg_name="msg", queue_name="%QUEUE_NAME%", connection="QueueStorage")
def generate_certificate(msg: func.QueueMessage) -> None:
    excuse_id = json.loads(msg.get_body().decode("utf-8"))["id"]
    logging.info("Génération du certificat id=%s", excuse_id)

    table, container = _clients()
    excuse = table.get_entity("excuse", excuse_id)

    png = render_certificate(
        excuse_id=excuse_id,
        text=excuse["text"],
        situation=SITUATIONS.get(excuse["situation"], excuse["situation"]),
        level=LEVELS.get(excuse["level"], excuse["level"]),
    )
    container.upload_blob(
        name=f"{excuse_id}.png",
        data=png,
        overwrite=True,
        content_settings=ContentSettings(content_type="image/png"),
    )
    table.update_entity(
        {"PartitionKey": "excuse", "RowKey": excuse_id, "certificate_status": "ready"},
        mode=UpdateMode.MERGE,
    )
    logging.info("Certificat prêt id=%s (%d octets)", excuse_id, len(png))

"""Excusator - application web Flask."""

from __future__ import annotations

import logging
import os

# Télémétrie Application Insights, activée seulement si la chaîne de connexion
# est fournie (elle vient du Key Vault en production).
if os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING"):
    from azure.monitor.opentelemetry import configure_azure_monitor

    configure_azure_monitor()

from flask import Flask, Response, abort, redirect, render_template, request, url_for

from generator import LEVELS, SITUATIONS, generate_excuse
from repository import new_excuse, repository_from_env, score

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("excusator")


def create_app(repo=None) -> Flask:
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-only-not-secret")
    app.config["REPO"] = repo if repo is not None else repository_from_env()

    def repo_():
        return app.config["REPO"]

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/")
    def index():
        return render_template("index.html", situations=SITUATIONS, levels=LEVELS)

    @app.post("/generate")
    def generate():
        situation = request.form.get("situation", "")
        level = request.form.get("level", "")
        if situation not in SITUATIONS or level not in LEVELS:
            abort(400)
        excuse = new_excuse(generate_excuse(situation, level), situation, level)
        repo_().save(excuse)
        log.info("Excuse générée situation=%s level=%s", situation, level)
        return redirect(url_for("show", excuse_id=excuse["RowKey"]))

    @app.get("/excuse/<excuse_id>")
    def show(excuse_id: str):
        excuse = repo_().get(excuse_id) or abort(404)
        return render_template(
            "excuse.html",
            excuse=excuse,
            score=score(excuse),
            situation=SITUATIONS.get(excuse["situation"], ""),
            level=LEVELS.get(excuse["level"], ""),
        )

    @app.post("/excuse/<excuse_id>/vote")
    def vote(excuse_id: str):
        excuse = repo_().get(excuse_id) or abort(404)
        direction = request.form.get("direction")
        if direction not in ("up", "down"):
            abort(400)
        repo_().update({
            "PartitionKey": excuse["PartitionKey"],
            "RowKey": excuse_id,
            direction: int(excuse.get(direction, 0)) + 1,
        })
        return redirect(url_for("show", excuse_id=excuse_id))

    @app.post("/excuse/<excuse_id>/certificate")
    def request_certificate(excuse_id: str):
        excuse = repo_().get(excuse_id) or abort(404)
        if excuse.get("certificate_status") == "none":
            repo_().update({
                "PartitionKey": excuse["PartitionKey"],
                "RowKey": excuse_id,
                "certificate_status": "pending",
            })
            repo_().request_certificate(excuse_id)
            log.info("Certificat demandé id=%s", excuse_id)
        return redirect(url_for("show", excuse_id=excuse_id))

    @app.get("/excuse/<excuse_id>/certificate.png")
    def download_certificate(excuse_id: str):
        data = repo_().get_certificate(excuse_id) or abort(404)
        return Response(
            data,
            mimetype="image/png",
            headers={"Content-Disposition": f'inline; filename="certificat-{excuse_id[:8]}.png"'},
        )

    @app.get("/hall-of-fame")
    def hall_of_fame():
        excuses = [dict(e, score=score(e)) for e in repo_().top(10)]
        return render_template("hall_of_fame.html", excuses=excuses)

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "8000")), debug=True)

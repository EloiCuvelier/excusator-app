import random

import pytest

from app import create_app
from generator import LEVELS, SITUATIONS, generate_excuse
from repository import MemoryRepository


@pytest.fixture
def repo():
    return MemoryRepository()


@pytest.fixture
def client(repo):
    app = create_app(repo)
    app.config["TESTING"] = True
    return app.test_client()


def make_excuse(client):
    resp = client.post("/generate", data={"situation": "retard", "level": "absurde"})
    assert resp.status_code == 302
    return resp.headers["Location"].rsplit("/", 1)[-1]


# --- Générateur ---------------------------------------------------------------

@pytest.mark.parametrize("situation", SITUATIONS)
@pytest.mark.parametrize("level", LEVELS)
def test_generate_excuse_all_combinations(situation, level):
    text = generate_excuse(situation, level, random.Random(42))
    assert len(text) > 40
    assert text.endswith(".")


def test_generate_excuse_is_reproducible_with_seed():
    a = generate_excuse("rendu", "douteux", random.Random(1))
    b = generate_excuse("rendu", "douteux", random.Random(1))
    assert a == b


def test_generate_excuse_rejects_unknown_values():
    with pytest.raises(ValueError):
        generate_excuse("inconnu", "plausible")
    with pytest.raises(ValueError):
        generate_excuse("retard", "inconnu")


# --- Routes -------------------------------------------------------------------

def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok"}


def test_index_lists_situations(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert "Anniversaire oublié" in resp.get_data(as_text=True)


def test_generate_saves_and_shows_excuse(client, repo):
    excuse_id = make_excuse(client)
    assert excuse_id in repo.excuses
    page = client.get(f"/excuse/{excuse_id}").get_data(as_text=True)
    assert repo.excuses[excuse_id]["text"].split(":")[0] in page


def test_generate_rejects_invalid_input(client):
    resp = client.post("/generate", data={"situation": "x", "level": "y"})
    assert resp.status_code == 400


def test_unknown_excuse_returns_404(client):
    assert client.get("/excuse/nexistepas").status_code == 404


def test_vote_increments_counter(client, repo):
    excuse_id = make_excuse(client)
    client.post(f"/excuse/{excuse_id}/vote", data={"direction": "up"})
    client.post(f"/excuse/{excuse_id}/vote", data={"direction": "up"})
    client.post(f"/excuse/{excuse_id}/vote", data={"direction": "down"})
    assert repo.excuses[excuse_id]["up"] == 2
    assert repo.excuses[excuse_id]["down"] == 1


def test_certificate_request_enqueues_once(client, repo):
    excuse_id = make_excuse(client)
    client.post(f"/excuse/{excuse_id}/certificate")
    client.post(f"/excuse/{excuse_id}/certificate")
    assert repo.excuses[excuse_id]["certificate_status"] == "pending"
    assert len(repo.queue) == 1
    assert excuse_id in repo.queue[0]


def test_certificate_download(client, repo):
    excuse_id = make_excuse(client)
    assert client.get(f"/excuse/{excuse_id}/certificate.png").status_code == 404
    repo.blobs[f"{excuse_id}.png"] = b"\x89PNG fake"
    resp = client.get(f"/excuse/{excuse_id}/certificate.png")
    assert resp.status_code == 200
    assert resp.mimetype == "image/png"


def test_hall_of_fame_sorted_by_score(client, repo):
    low = make_excuse(client)
    high = make_excuse(client)
    client.post(f"/excuse/{high}/vote", data={"direction": "up"})
    client.post(f"/excuse/{low}/vote", data={"direction": "down"})
    page = client.get("/hall-of-fame").get_data(as_text=True)
    assert page.index(high) < page.index(low)

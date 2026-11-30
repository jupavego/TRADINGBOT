"""T229: una variable con un marcador tapaba la clave buena del archivo y Google respondía
400 `API_KEY_INVALID`, que el latido mostraba solo como `badRequest`.

La respuesta de error es real: se grabó el 2026-11-29 con la clave redactada.
"""

import json

import httpx

from eim.data.video import service
from eim.data.video.discover import (
    KEY_ENV,
    KEY_FILE_ENV,
    QuotaGuard,
    YouTubeApi,
    discover,
    find_key,
    load_key,
)
from eim.data.video.pipeline import quota_guard
from eim.data.video.service import serve
from tests.video.helpers import FakeYouTube, fixture, test_watchlist

GOOD = "AIza" + "Sy" + "0123456789abcdefghijABCDEFGHIJ_-x"   # forma de clave, inventada
PLACEHOLDER = "PEGA_AQUI_TU_CLAVE_DE_YT"                     # 24 caracteres, como el del equipo


def _env(tmp_path, var: str | None, file: str | None) -> dict:
    f = tmp_path / ("youtube_api_key.txt" if file is not None else "falta.txt")
    if file is not None:
        f.write_text(file, encoding="utf-8")
    return {KEY_FILE_ENV: str(f)} | ({KEY_ENV: var} if var is not None else {})


def test_a_placeholder_variable_no_longer_hides_the_key_in_the_file(tmp_path):
    c = find_key(_env(tmp_path, PLACEHOLDER, GOOD))
    assert c.key == GOOD and c.source == "archivo youtube_api_key.txt"
    assert f"variable {KEY_ENV}" in c.warning and "se usa archivo" in c.warning
    assert PLACEHOLDER not in c.warning and PLACEHOLDER not in repr(c) and GOOD not in repr(c)


def test_a_key_shaped_variable_still_wins_and_without_a_good_one_the_order_stays(tmp_path):
    other = GOOD[:-1] + "Z"
    c = find_key(_env(tmp_path, other, GOOD))
    assert c.key == other and c.source == f"variable {KEY_ENV}" and c.warning is None
    c = find_key(_env(tmp_path, PLACEHOLDER, None))   # sin otra candidata: decide Google
    assert c.key == PLACEHOLDER and "se usa" not in c.warning
    assert load_key(_env(tmp_path, None, None)) is None


def test_recorded_api_key_invalid_stops_the_pass_and_says_why(tmp_path):
    calls = []

    def handler(request):
        calls.append(request.url.path)
        return httpx.Response(400, json=fixture("api_key_invalid.json"))

    spent = []
    api = YouTubeApi.from_env(QuotaGuard(100, lambda: sum(spent), spent.append),
                              env=_env(tmp_path, PLACEHOLDER, None),
                              client=httpx.Client(transport=httpx.MockTransport(handler)),
                              min_interval_s=0, sleep=lambda s: None)
    chans = [f"UC{c * 22}" for c in "abcd"]
    res = discover(chans, api, None, max_pages=1)
    assert len(calls) == 1 and [r.units for r in res] == [1, 0, 0, 0]
    assert not any(r.ok for r in res)
    for r in res:   # el motivo concreto, de dónde sale la clave y nunca la clave
        assert "HTTP 400 API_KEY_INVALID" in r.error and f"variable {KEY_ENV}" in r.error
        assert PLACEHOLDER not in r.error


def test_heartbeat_says_where_the_key_comes_from_but_never_the_key(tmp_path, monkeypatch):
    fake = FakeYouTube()

    def sources(cat, wl, now, client=None):
        api = fake.api(quota_guard(cat, wl, now))
        api.key_source, api.key_warning = "archivo youtube_api_key.txt", "variable sin forma"
        return api, None

    monkeypatch.setattr(service, "sources", sources)
    assert serve(tmp_path, test_watchlist(), every_s=60, once=True) == 0
    raw = (tmp_path / "video" / "heartbeat.json").read_text(encoding="utf-8")
    beat = json.loads(raw)
    assert beat["state"] == "ok" and beat["key_source"] == "archivo youtube_api_key.txt"
    assert beat["key_warning"] == "variable sin forma" and "clave-de-prueba" not in raw

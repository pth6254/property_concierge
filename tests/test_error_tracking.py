"""Sentry 초기화 회귀 — CI에는 DSN이 없어 기동 경로가 검증되지 않았다.

sentry-sdk 3에서 send_default_pii가 제거되어 DSN을 넣은 운영에서만 기동이 실패하는 문제가 있었다.
가짜 DSN으로 실제 init을 실행하고 개인정보 수집이 모두 꺼졌는지 확인한다(이벤트는 보내지 않는다).
"""

import sentry_sdk

from api.error_tracking import init_error_tracking


def test_init_without_dsn_is_noop(monkeypatch):
    monkeypatch.delenv("SENTRY_DSN", raising=False)
    assert init_error_tracking("api") is False


def test_init_with_dsn_disables_personal_data(monkeypatch):
    monkeypatch.setenv("SENTRY_DSN", "https://abc123@o0.ingest.sentry.io/1")
    try:
        assert init_error_tracking("api") is True
        collection = sentry_sdk.get_client().options["data_collection"]
        assert collection["user_info"] is False
        assert collection["cookies"] == {"mode": "off"}
        assert collection["http_headers"]["request"] == {"mode": "off"}
        assert collection["http_bodies"] == []
        assert collection["url_query_params"] == {"mode": "off"}
        assert collection["gen_ai"] == {"inputs": False, "outputs": False}
        assert collection["database_query_data"] is False
        assert collection["stack_frame_variables"] is False
    finally:
        sentry_sdk.get_client().close()
        sentry_sdk.init()

"""Woo recovery is opt-in and cannot override a Shopify installation."""
from unittest.mock import Mock

import pytest

from app import commerce_config, woocommerce_connection as woo
from test_phase3_woo_publish_preview import preview_app, _client
from test_shopify_foundation import setup_app


@pytest.mark.parametrize("flag", [None, "", "false", "1", "TRUE"])
def test_legacy_credentials_do_not_enable_network(preview_app, monkeypatch, flag):
    if flag is None:
        monkeypatch.delenv("TLC_WOO_RECOVERY_ENABLED", raising=False)
    else:
        monkeypatch.setenv("TLC_WOO_RECOVERY_ENABLED", flag)
    client = _client(preview_app)
    session = Mock()
    with preview_app.app_context():
        assert commerce_config.active_platform() == "woocommerce"
        transport = woo.ReadOnlyWooClient(woo.effective_configuration(), session=session)
        with pytest.raises(woo.WooConnectionError, match="recovery access"):
            transport.request_json("GET", transport.base_url)
        session.request.assert_not_called()
    for path in ("/woocommerce/test", "/woocommerce/preview/generate",
                 "/woocommerce/publish/start", "/woo-sync/state/1", "/taxonomy/sync/confirm"):
        assert client.post(path).status_code == 409
    assert client.get("/api/woocommerce/preview/products/1").status_code == 409
    assert client.get("/woocommerce").location.endswith("/settings/commerce")


def test_recovery_never_overrides_shopify(preview_app, monkeypatch):
    monkeypatch.setenv("TLC_WOO_RECOVERY_ENABLED", "true")
    with preview_app.app_context():
        assert commerce_config.woo_recovery_enabled()
        monkeypatch.setitem(preview_app.config, "TLC_DEPLOYMENT_PROOF", True)
        assert not commerce_config.woo_recovery_enabled()
        monkeypatch.delitem(preview_app.config, "TLC_DEPLOYMENT_PROOF")
        monkeypatch.setattr(commerce_config, "active_platform", lambda: "shopify")
        assert not commerce_config.woo_recovery_enabled()
    assert _client(preview_app).post("/woocommerce/test").status_code == 409


def test_new_install_defaults_to_shopify(setup_app, monkeypatch):
    monkeypatch.delenv("TLC_WOO_RECOVERY_ENABLED", raising=False)
    app, _ = setup_app
    client = app.test_client()
    assert b'value="woocommerce"' not in client.get("/setup").data
    fields = dict(email="admin@example.com", username="admin", password="fictional-password")
    client.post("/setup", data=dict(fields, commerce_platform="woocommerce"))
    with app.app_context():
        from app.models import User
        assert User.query.count() == 0
    assert client.post("/setup", data=fields).status_code == 302
    with app.app_context():
        assert commerce_config.active_platform() == "shopify"

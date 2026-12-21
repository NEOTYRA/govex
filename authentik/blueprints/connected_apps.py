APPS = [
    (
        "wintersehn",
        "GOVEX_WINTERSEHN_CLIENT_ID",
        {
            "deleted": "GOVEX_WINTERSEHN_ACCOUNT_DELETED_URL",
            "updated": "GOVEX_WINTERSEHN_ACCOUNT_UPDATED_URL",
        },
    ),
    (
        "swissfy",
        "GOVEX_SWISSFY_CLIENT_ID",
        {
            "deleted": "GOVEX_SWISSFY_ACCOUNT_DELETED_URL",
            "updated": "GOVEX_SWISSFY_ACCOUNT_UPDATED_URL",
        },
    ),
    (
        "neotyra",
        "GOVEX_NEOTYRA_CLIENT_ID",
        {
            "deleted": "GOVEX_NEOTYRA_ACCOUNT_DELETED_URL",
            "updated": "GOVEX_NEOTYRA_ACCOUNT_UPDATED_URL",
        },
    ),
]


def notify_connected_apps(user, event):
    import hashlib
    import hmac
    import json
    import os
    import time

    from authentik.core.models import User
    from authentik.lib.utils.http import get_http_session
    from authentik.providers.oauth2.models import OAuth2Provider

    user = User.objects.get(pk=user.pk)
    payload = {"sub": str(user.uuid), "govex_id": user.attributes.get("govex_id")}
    if event == "updated":
        payload.update(
            username=user.username,
            email=user.email,
            meta=user.attributes.get("settings", {}).get("meta", {}),
        )
    body = json.dumps(payload, separators=(",", ":"))

    failed = []
    for name, client_id_env, url_envs in APPS:
        url = os.environ.get(url_envs[event])
        if not url:
            continue
        provider = OAuth2Provider.objects.filter(client_id=os.environ.get(client_id_env)).first()
        if provider is None:
            failed.append(name)
            continue
        timestamp = str(int(time.time()))
        signature = hmac.new(
            provider.client_secret.encode(),
            f"{timestamp}.{body}".encode(),
            hashlib.sha256,
        ).hexdigest()
        try:
            response = get_http_session().post(
                url,
                data=body,
                headers={
                    "Content-Type": "application/json",
                    "X-Govex-Timestamp": timestamp,
                    "X-Govex-Signature": signature,
                },
                timeout=10,
            )
            response.raise_for_status()
        except Exception:
            failed.append(name)
    return failed

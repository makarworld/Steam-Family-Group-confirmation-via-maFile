# -*- coding: utf-8 -*-
"""
Steam Mobile Confirmation API.
Получение списка подтверждений и подтверждение (трейды, маркет, семейная группа).
Требуется сессия steamcommunity.com (cookies) и maFile с identity_secret.
"""
import base64
import hmac
import struct
import time
from hashlib import sha1

import requests

MOBILECONF_BASE = "https://steamcommunity.com/mobileconf"


def generate_confirmation_key(identity_secret: str, tag: str, timestamp: int = None) -> str:
    """
    Ключ подтверждения для запросов к mobileconf.
    :param identity_secret: identity_secret из maFile (base64)
    :param tag: 'conf' — getlist, 'allow' — принять, 'cancel' — отклонить
    :param timestamp: Unix время (по умолчанию текущее)
    :return: ключ в base64
    """
    if timestamp is None:
        timestamp = int(time.time())
    secret = base64.b64decode(identity_secret)
    data = struct.pack(">Q", timestamp) + tag.encode("ascii")
    digest = hmac.new(secret, data, digestmod=sha1).digest()
    return base64.b64encode(digest).decode("ascii")


def generate_device_id(steam_id: str) -> str:
    """
    Device ID в формате Android (как в официальном приложении).
    :param steam_id: SteamID64 (строка или число)
    """
    h = sha1(str(steam_id).encode("ascii")).hexdigest()
    return "android:%s-%s-%s-%s-%s" % (h[:8], h[8:12], h[12:16], h[16:20], h[20:32])


def get_confirmations(session: requests.Session, device_id: str, steam_id: str,
                      identity_secret: str) -> list:
    """
    Получить список ожидающих подтверждений (трейды, маркет, семейная группа и т.д.).
    """
    timestamp = int(time.time())
    key = generate_confirmation_key(identity_secret, "conf", timestamp)
    params = {
        "p": device_id,
        "a": steam_id,
        "k": key,
        "t": timestamp,
        "m": "android",
        "tag": "conf",
    }
    r = session.get("%s/getlist" % MOBILECONF_BASE, params=params, timeout=15)
    r.raise_for_status()
    data = r.json()
    if not data.get("success"):
        if data.get("needauth"):
            raise RuntimeError("Нет авторизации Steam Community. Залогиньтесь и сохраните cookies.")
        raise RuntimeError(data.get("message") or data.get("detail") or "Не удалось получить список подтверждений")
    return data.get("conf") or []


def allow_confirmation(session: requests.Session, device_id: str, steam_id: str,
                      identity_secret: str, conf_id: str, conf_key: str) -> bool:
    """Подтвердить одно подтверждение. Возвращает True при успехе."""
    timestamp = int(time.time())
    key = generate_confirmation_key(identity_secret, "allow", timestamp)
    params = {
        "op": "allow",
        "p": device_id,
        "a": steam_id,
        "k": key,
        "t": timestamp,
        "m": "android",
        "tag": "allow",
        "cid": conf_id,
        "ck": conf_key,
    }
    r = session.get("%s/ajaxop" % MOBILECONF_BASE, params=params, timeout=15)
    r.raise_for_status()
    data = r.json()
    return data.get("success", False)


def allow_all_confirmations(session: requests.Session, device_id: str, steam_id: str,
                             identity_secret: str, confirmations: list) -> list:
    """Подтвердить несколько подтверждений одним запросом. Возвращает список (conf_id, success)."""
    if not confirmations:
        return []
    timestamp = int(time.time())
    key = generate_confirmation_key(identity_secret, "allow", timestamp)
    form = {
        "op": "allow",
        "p": device_id,
        "a": steam_id,
        "k": key,
        "t": timestamp,
        "m": "android",
        "tag": "allow",
        "cid[]": [str(c["id"]) for c in confirmations],
        "ck[]": [str(c["nonce"]) for c in confirmations],
    }
    r = session.post("%s/multiajaxop" % MOBILECONF_BASE, data=form, timeout=15)
    r.raise_for_status()
    data = r.json()
    ok = data.get("success", False)
    return [(c["id"], ok) for c in confirmations]

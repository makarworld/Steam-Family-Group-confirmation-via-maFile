# -*- coding: utf-8 -*-
"""
Подтверждение вступления в семейную группу Steam по maFile и cookies сессии.
Запуск: python confirm_family.py
"""
import json
import os
import sys

import requests

from steam_confirmation import (
    allow_all_confirmations,
    generate_device_id,
    get_confirmations,
)

COOKIES_FILE = "cookies.json"
MAFILES_DIR = "mafiles"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


def get_mafiles_list():
    """Список имён .maFile в папке mafiles."""
    path = os.path.join(SCRIPT_DIR, MAFILES_DIR)
    if not os.path.isdir(path):
        return []
    return [f for f in os.listdir(path) if f.endswith(".maFile") and os.path.isfile(os.path.join(path, f))]


def load_mafile(filename: str) -> dict:
    """Загрузить один maFile."""
    path = os.path.join(SCRIPT_DIR, MAFILES_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def find_account(name: str, mafiles: list, mafiles_dict: dict):
    """Найти maFile по имени аккаунта или номеру в списке. Возвращает имя файла или False."""
    name_lower = name.lower().strip()
    for mafile in mafiles:
        if name_lower == mafile.replace(".maFile", "").lower():
            return mafile
    for mafile in mafiles_dict:
        data = mafiles_dict[mafile]
        if name_lower == (data.get("account_name") or "").lower():
            return mafile
        if name_lower == mafile.replace(".maFile", "").lower():
            return mafile
    try:
        idx = int(name.strip())
        if 1 <= idx <= len(mafiles):
            return mafiles[idx - 1]
    except ValueError:
        pass
    return False


def get_steam_id_from_mafile(mafile_data: dict) -> str:
    """SteamID64 из maFile (Session.SteamID, steamid или SteamId)."""
    session = mafile_data.get("Session")
    if isinstance(session, dict) and session.get("SteamID"):
        return str(session["SteamID"])
    sid = mafile_data.get("steamid") or mafile_data.get("SteamId")
    if sid is not None:
        return str(sid)
    raise ValueError("В maFile нет steamid, SteamId или Session.SteamID.")


def load_session_from_cookies(cookies_path: str) -> requests.Session:
    """Сессия из cookies.json (ключ steamLoginSecure)."""
    path = os.path.join(SCRIPT_DIR, cookies_path)
    if not os.path.isfile(path):
        raise FileNotFoundError(
            "Файл cookies не найден: %s\n"
            'Создайте %s с содержимым: {"steamLoginSecure": "ВАШ_КООК_ИЗ_БРАУЗЕРА"}\n'
            "Как получить: залогиньтесь на steamcommunity.com → F12 → Application → Cookies → steamcommunity.com → steamLoginSecure → скопируйте Value."
            % (path, path)
        )
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    value = data.get("steamLoginSecure") or data.get("steamLogin")
    if not value:
        raise ValueError("В %s должен быть ключ steamLoginSecure (или steamLogin)." % path)
    session = requests.Session()
    session.cookies.set(
        "steamLoginSecure",
        value,
        domain=".steamcommunity.com",
        path="/",
    )
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Referer": "https://steamcommunity.com/mobileconf",
    })
    return session


def main():
    mafiles = get_mafiles_list()
    if not mafiles:
        print("В папке %s нет .maFile. Добавьте maFile аккаунта." % MAFILES_DIR)
        sys.exit(1)

    mafiles_dict = {f: load_mafile(f) for f in mafiles}

    print("Аккаунты (maFile):")
    for i, name in enumerate(mafiles):
        acc = mafiles_dict.get(name, {}).get("account_name", name)
        print("  %s. %s" % (i + 1, acc))

    name = input("Введите имя или номер аккаунта: ").strip()
    mafile_name = find_account(name, mafiles, mafiles_dict)
    if mafile_name is False:
        print("Аккаунт не найден.")
        sys.exit(1)

    data = mafiles_dict[mafile_name]
    identity_secret = data.get("identity_secret")
    if not identity_secret:
        print("В выбранном maFile нет identity_secret. Подтверждения недоступны.")
        sys.exit(1)

    try:
        steam_id = get_steam_id_from_mafile(data)
    except ValueError as e:
        print(e)
        sys.exit(1)

    device_id = generate_device_id(steam_id)

    try:
        session = load_session_from_cookies(COOKIES_FILE)
    except (FileNotFoundError, ValueError) as e:
        print(e)
        sys.exit(1)

    print("Запрашиваю список подтверждений...")
    try:
        confs = get_confirmations(session, device_id, steam_id, identity_secret)
    except Exception as e:
        print("Ошибка:", e)
        sys.exit(1)

    if not confs:
        print("Нет ожидающих подтверждений.")
        return

    print("Найдено подтверждений: %s" % len(confs))
    for c in confs:
        print("  - %s | %s | id=%s" % (
            c.get("type_name", "?"),
            c.get("headline", ""),
            c.get("id"),
        ))

    ok = input("Подтвердить все? (да/yes/y): ").strip().lower()
    if ok not in ("да", "yes", "y"):
        print("Отменено.")
        return

    results = allow_all_confirmations(session, device_id, steam_id, identity_secret, confs)
    for cid, success in results:
        print("  id %s: %s" % (cid, "OK" if success else "ошибка"))
    if all(r[1] for r in results):
        print("Готово. Вступление в семейную группу (и остальные подтверждения) подтверждены.")
    else:
        print("Часть подтверждений не прошла. Попробуйте ещё раз или подтвердите вручную в приложении Steam.")


if __name__ == "__main__":
    main()

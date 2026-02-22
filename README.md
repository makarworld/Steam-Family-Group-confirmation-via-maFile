# Steam Family Group — подтверждение по maFile

Если вы вступили в **семейную группу Steam** (Steam Families) с аккаунта, у которого нет доступа к мобильному приложению Steam, но есть **maFile** (например, из Steam Desktop Authenticator), появляется окно:

> Запрос на подтверждение отправлен в мобильное приложение Steam.  
> Подтвердите вступление в эту семейную группу.

Этот репозиторий — готовое решение: подтвердить вступление (и любые другие Mobile Confirmations) через API, используя **maFile** и **cookie сессии** Steam Community.

## Что нужно

- **maFile** аккаунта с полями **identity_secret** и **steamid** (или **SteamId**, или **Session.SteamID**).
- **Cookie** авторизации Steam Community (получается один раз из браузера).

## Установка

```bash
git clone <url-репозитория>
cd steam-family-confirm
pip install -r requirements.txt
```

## Как получить cookie

1. Войдите на [steamcommunity.com](https://steamcommunity.com) в браузере под нужным аккаунтом.
2. Откройте инструменты разработчика (F12).
3. **Application** (или **Хранилище**) → **Cookies** → `https://steamcommunity.com`.
4. Найдите cookie **steamLoginSecure** и скопируйте его **Value** (длинная строка).
5. Создайте в папке проекта файл **cookies.json**:
   ```json
   {"steamLoginSecure": "вставьте_сюда_скопированное_значение"}
   ```
   Можно скопировать `cookies.json.example` и подставить своё значение.

**Важно:** не выкладывайте `cookies.json` в открытый доступ — в нём данные сессии. Файл уже добавлен в `.gitignore`.

## Использование

1. Положите ваш **maFile** в папку **mafiles** (один или несколько).
2. Убедитесь, что создан **cookies.json** с cookie `steamLoginSecure`.
3. Запустите:
   ```bash
   python confirm_family.py
   ```
4. Выберите аккаунт по имени или номеру из списка.
5. Скрипт покажет ожидающие подтверждения (вступление в семью, трейды, маркет и т.д.) и предложит подтвердить все. Подтвердите — вступление в семейную группу будет принято.

## Структура проекта

```
steam-family-confirm/
├── README.md
├── requirements.txt
├── cookies.json.example   # пример, скопируйте в cookies.json и вставьте свой cookie
├── steam_confirmation.py  # API Steam Mobile Confirmation
├── confirm_family.py      # скрипт подтверждения
└── mafiles/              # сюда класть .maFile аккаунтов
```

## Ограничения

- Cookie сессии со временем истекает. Если появится ошибка «Нет авторизации» — заново скопируйте `steamLoginSecure` из браузера в `cookies.json`.
- Поддерживаются только **нешифрованные** maFile (JSON с полями `identity_secret`, `steamid` и т.д.). Если maFile зашифрован — сначала расшифруйте его вашим способом и сохраните JSON в папку `mafiles`.

## Лицензия

MIT (или укажите свою).

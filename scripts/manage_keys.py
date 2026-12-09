"""API-Keys anlegen, auflisten und widerrufen.

    python -m scripts.manage_keys create --label demo
    python -m scripts.manage_keys list
    python -m scripts.manage_keys revoke <key_id>

Der Klartext-Key wird nur einmal beim Anlegen ausgegeben; gespeichert wird der SHA-256-Hash.
"""

import argparse
import sys

from sqlalchemy import select

from app.auth import generate_key, hash_key
from app.db import SessionLocal, init_db
from app.models import ApiKey, utcnow


def create(label: str) -> None:
    raw_key = generate_key()
    with SessionLocal() as session:
        api_key = ApiKey(key_hash=hash_key(raw_key), label=label)
        session.add(api_key)
        session.commit()
        print(f"id:  {api_key.id}\nkey: {raw_key}\n(Key jetzt sichern, er wird nicht erneut angezeigt.)")


def list_keys() -> None:
    with SessionLocal() as session:
        for key in session.scalars(select(ApiKey).order_by(ApiKey.created_at)):
            state = "revoked" if key.revoked_at else "active"
            print(f"{key.id}  {state:8} {key.label}")


def revoke(key_id: str) -> None:
    with SessionLocal() as session:
        api_key = session.get(ApiKey, key_id)
        if api_key is None:
            sys.exit(f"Key {key_id} nicht gefunden.")
        api_key.revoked_at = utcnow()
        session.commit()
        print(f"Key {key_id} widerrufen.")


def main() -> None:
    parser = argparse.ArgumentParser(description="API-Keys verwalten")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("create").add_argument("--label", required=True)
    sub.add_parser("list")
    sub.add_parser("revoke").add_argument("key_id")
    args = parser.parse_args()

    init_db()
    if args.command == "create":
        create(args.label)
    elif args.command == "list":
        list_keys()
    else:
        revoke(args.key_id)


if __name__ == "__main__":
    main()

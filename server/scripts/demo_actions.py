"""Fait agir un utilisateur de démo via la vraie API, pour tester les push en direct.

Aucun mot de passe : le script crée un jeton personnalisé avec le SDK Admin,
l'échange contre un jeton d'identité Firebase, puis appelle l'API comme le
ferait l'app. Les notifications et les push partent donc normalement.

    python scripts/demo_actions.py lea like <postId>
    python scripts/demo_actions.py lea comment <postId> "Trop beau !"
    python scripts/demo_actions.py lea follow <uid>
    python scripts/demo_actions.py lea message <uid> "Salut, on y va samedi ?"
"""
import os
import sys
from pathlib import Path

import httpx

SERVER_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SERVER_DIR))
os.chdir(SERVER_DIR)  # .env et service-account.json sont relatifs à server/

from firebase_admin import auth  # noqa: E402

import config  # noqa: E402,F401  (charge .env)
from firebase import db  # noqa: E402,F401  (initialise Firebase Admin)

# Clé web publique du projet (la même que dans l'app, elle n'est pas secrète)
WEB_API_KEY = "AIzaSyDK_IXyAjQLrfWSw37PcylYmVdp5Ta0g68"
API_URL = os.environ.get("DEMO_API_URL", "https://hainu.fr/spotshare/api")


def id_token_for(uid: str) -> str:
    custom = auth.create_custom_token(uid).decode()
    response = httpx.post(
        f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithCustomToken?key={WEB_API_KEY}",
        json={"token": custom, "returnSecureToken": True},
    )
    response.raise_for_status()
    return response.json()["idToken"]


def main() -> None:
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    actor, action, target, *rest = sys.argv[1:]
    api = httpx.Client(base_url=API_URL, headers={"Authorization": f"Bearer {id_token_for(actor)}"}, timeout=20)
    text = " ".join(rest)

    if action == "like":
        r = api.post(f"/posts/{target}/like")
    elif action == "comment":
        r = api.post(f"/posts/{target}/comments", json={"text": text or "Trop beau !"})
    elif action == "follow":
        r = api.post(f"/users/{target}/follow")
    elif action == "message":
        conversation = api.post("/conversations", json={"participantIds": [target]})
        conversation.raise_for_status()
        r = api.post(f"/conversations/{conversation.json()['id']}/messages", json={"text": text or "Salut !"})
    else:
        sys.exit(f"action inconnue : {action}")
    print(action, r.status_code, r.text[:200])


if __name__ == "__main__":
    main()

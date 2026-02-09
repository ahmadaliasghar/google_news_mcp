"""
Generate a test JWT signed with dev-private.pem for local MCP requests.
Run from project root: python scripts/generate_test_jwt.py

Prints the token to stdout. Use it as: Authorization: Bearer <token>
"""
import sys
from pathlib import Path
from datetime import datetime, timezone, timedelta

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.backends import default_backend

# Project root = parent of scripts/
PROJECT_ROOT = Path(__file__).resolve().parent.parent
PRIVATE_KEY_PATH = PROJECT_ROOT / "dev-private.pem"

# Must match .env used by the server
ISSUER = "https://test-issuer.local/"
AUDIENCE = "clickup-mcp"


def main() -> None:
    if not PRIVATE_KEY_PATH.exists():
        print("Run scripts/generate_test_keys.py first to create dev-private.pem", file=sys.stderr)
        sys.exit(1)

    private_pem = PRIVATE_KEY_PATH.read_bytes()
    private_key = serialization.load_pem_private_key(
        private_pem,
        password=None,
        backend=default_backend(),
    )

    now = datetime.now(timezone.utc)
    payload = {
        "iss": ISSUER,
        "aud": AUDIENCE,
        "exp": now + timedelta(hours=1),
        "iat": now,
    }

    token = jwt.encode(
        payload,
        private_key,
        algorithm="RS256",
    )
    if hasattr(token, "decode"):
        token = token.decode("utf-8")
    print(token)


if __name__ == "__main__":
    main()

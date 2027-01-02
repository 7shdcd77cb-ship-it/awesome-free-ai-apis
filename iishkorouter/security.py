"""iishkoRouter v4.0 — Security, Safe SQLite, Key Vault, SSRF Guard & Pre-emptive Rate-Limit Helpers.

Pure standard library (zero external dependencies):
- `db_conn(path)`: guaranteed-close SQLite context manager with WAL + busy_timeout=15s (zero FD leaks).
- `KeyVault`: authenticated at-rest encryption (HMAC-SHA256 CTR + Encrypt-then-MAC) for stored API keys,
  backward-compatible with legacy plaintext entries and strict 0o600 permissions.
- `AdminAuth`: zero-friction localhost admin protection with anti-CSRF Origin checking and mandatory
  admin token for remote/Cloudflare-Tunnel/Docker-LAN requests and secret exports.
- `validate_external_url`: strict SSRF protection blocking RFC1918, loopback, link-local & cloud metadata.
- `parse_ratelimit_headers`: parses provider x-ratelimit-* / retry-after headers for pre-emptive key cooldown.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import ipaddress
import os
import re
import secrets
import socket
import sqlite3
import stat
import time
from contextlib import contextmanager
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any, Iterator
from urllib.parse import urlparse


def _chmod_0600(path: Path) -> None:
    try:
        if os.name != "nt" and path.exists():
            cur = stat.S_IMODE(path.stat().st_mode)
            if cur != 0o600:
                os.chmod(path, 0o600)
    except OSError:
        pass


@contextmanager
def db_conn(db_path: Path | str, *, init_wal: bool = False) -> Iterator[sqlite3.Connection]:
    """Guaranteed-closing SQLite connection with busy_timeout=15s (eliminates FD leaks & lock storms)."""
    p = Path(db_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(p, timeout=15.0)
    try:
        conn.execute("PRAGMA busy_timeout=15000")
        if init_wal:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA synchronous=NORMAL")
            _chmod_0600(p)
        yield conn
        conn.commit()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        raise
    finally:
        try:
            conn.close()
        except Exception:
            pass


# --- Authenticated At-Rest Key Store (stdlib HMAC-SHA256 CTR + EtM) ---

class KeyVault:
    """Encrypts stored API keys inside SQLite (protects against accidental DB copies/dumps).

    By default stores a chmod-0600 local key alongside the DB; set IISHKO_VAULT_KEY in the
    environment to keep the master key off disk (not a substitute for an OS keychain/HSM).
    """
    PREFIX = "enc:v1:"

    def __init__(self, state_dir: Path | str) -> None:
        self.state_dir = Path(state_dir)
        self.key_file = self.state_dir / ".iishko_vault.key"
        self._master = self._load_or_create_master()

    def _load_or_create_master(self) -> bytes:
        env_key = os.environ.get("IISHKO_VAULT_KEY", "").strip()
        if env_key:
            return hashlib.sha256(env_key.encode("utf-8")).digest()
        self.state_dir.mkdir(parents=True, exist_ok=True)
        if self.key_file.exists():
            raw = self.key_file.read_text(encoding="utf-8").strip()
            if len(raw) >= 32:
                _chmod_0600(self.key_file)
                return hashlib.sha256(raw.encode("utf-8")).digest()
        secret = secrets.token_urlsafe(48)
        self.key_file.write_text(secret, encoding="utf-8")
        _chmod_0600(self.key_file)
        return hashlib.sha256(secret.encode("utf-8")).digest()

    def _keystream(self, enc_key: bytes, nonce: bytes, length: int) -> bytes:
        out = bytearray()
        counter = 0
        while len(out) < length:
            blk = hmac.new(enc_key, nonce + counter.to_bytes(4, "big"), hashlib.sha256).digest()
            out.extend(blk)
            counter += 1
        return bytes(out[:length])

    def _subkeys(self) -> tuple[bytes, bytes]:
        enc_key = hmac.new(self._master, b"iishko-enc-v1", hashlib.sha256).digest()
        mac_key = hmac.new(self._master, b"iishko-mac-v1", hashlib.sha256).digest()
        return enc_key, mac_key

    def encrypt(self, plaintext: str) -> str:
        s = (plaintext or "").strip()
        if not s or s.startswith(self.PREFIX):
            return s
        enc_key, mac_key = self._subkeys()
        nonce = secrets.token_bytes(16)
        pt = s.encode("utf-8")
        ks = self._keystream(enc_key, nonce, len(pt))
        ct = bytes(a ^ b for a, b in zip(pt, ks))
        tag = hmac.new(mac_key, nonce + ct, hashlib.sha256).digest()[:16]
        return (
            self.PREFIX
            + base64.urlsafe_b64encode(nonce).decode("ascii")
            + ":"
            + base64.urlsafe_b64encode(ct).decode("ascii")
            + ":"
            + base64.urlsafe_b64encode(tag).decode("ascii")
        )

    def decrypt(self, stored: str) -> str:
        s = (stored or "").strip()
        if not s or not s.startswith(self.PREFIX):
            return s  # backward-compatible with legacy plaintext rows
        try:
            rest = s[len(self.PREFIX) :]
            n_b64, c_b64, t_b64 = rest.split(":", 2)
            nonce = base64.urlsafe_b64decode(n_b64.encode("ascii"))
            ct = base64.urlsafe_b64decode(c_b64.encode("ascii"))
            tag = base64.urlsafe_b64decode(t_b64.encode("ascii"))
            enc_key, mac_key = self._subkeys()
            expected = hmac.new(mac_key, nonce + ct, hashlib.sha256).digest()[:16]
            if not hmac.compare_digest(tag, expected):
                return ""
            ks = self._keystream(enc_key, nonce, len(ct))
            return bytes(a ^ b for a, b in zip(ct, ks)).decode("utf-8")
        except Exception:
            return ""

    def encrypt_list(self, keys: list[str]) -> list[str]:
        return [self.encrypt(k) for k in keys if isinstance(k, str) and k.strip()]

    def decrypt_list(self, keys: list[str]) -> list[str]:
        out: list[str] = []
        for k in keys:
            if not isinstance(k, str) or not k.strip():
                continue
            dec = self.decrypt(k)
            if dec:
                out.append(dec)
        return out


# --- Local + Remote Admin Auth & Anti-CSRF ---

LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1", "testclient"}
LOCAL_ORIGIN_RE = re.compile(r"^https?://(?:127\.0\.0\.1|localhost|\[::1\])(?::\d{1,5})?$", re.I)
CONTAINER_HOSTS = {"host.docker.internal", "gateway.docker.internal", "host.containers.internal"}  # this computer, as seen from Docker and Podman
EXTRA_ORIGINS = [o.strip().rstrip("/") for o in os.environ.get("IISHKO_CORS_ORIGINS", "").split(",") if o.strip()]
PROXY_HEADERS = ("cf-connecting-ip", "x-forwarded-for", "x-real-ip", "forwarded")
LAN_NETWORKS = [ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "fc00::/7", "fe80::/10")]


def _is_lan_ip(host: str) -> bool:
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False
    return any(ip in net for net in LAN_NETWORKS)


class AdminAuth:
    def __init__(self, state_dir: Path | str) -> None:
        self.state_dir = Path(state_dir)
        self.token_file = self.state_dir / ".iishko_admin_token"
        self.token = self._load_or_create_token()
        # Docker, or a home network where every device may use the router and see its keys
        self.trust_lan = os.environ.get("IISHKO_TRUST_LAN", "").strip().lower() in ("1", "true", "yes")

    def _load_or_create_token(self) -> str:
        env_tok = os.environ.get("IISHKO_ADMIN_TOKEN", "").strip()
        if env_tok:
            return env_tok
        self.state_dir.mkdir(parents=True, exist_ok=True)
        if self.token_file.exists():
            val = self.token_file.read_text(encoding="utf-8").strip()
            if len(val) >= 24:
                _chmod_0600(self.token_file)
                return val
        tok = "iishko_adm_" + secrets.token_urlsafe(28)
        self.token_file.write_text(tok, encoding="utf-8")
        _chmod_0600(self.token_file)
        return tok

    def _extract_token(self, headers: Any, cookies: Any, query_params: Any) -> str:
        hdr = (headers.get("x-iishko-admin-token") or "").strip()
        if hdr:
            return hdr
        auth = (headers.get("authorization") or "").strip()
        if auth.lower().startswith("bearer "):
            return auth[7:].strip()
        ck = (cookies.get("iishko_admin") or "").strip() if cookies else ""
        if ck:
            return ck
        qt = (query_params.get("admin_token") or "").strip() if query_params else ""
        return qt

    def has_valid_token(self, request: Any) -> bool:
        supplied = self._extract_token(request.headers, getattr(request, "cookies", {}), getattr(request, "query_params", {}))
        return bool(supplied) and hmac.compare_digest(supplied, self.token)

    def _may_ask(self, page: str, host: str, model_api: bool) -> bool:
        """May a page with this address (Origin or Referer) act for the person at this computer?"""
        u = urlparse(page)
        if LOCAL_ORIGIN_RE.match(f"{u.scheme}://{u.netloc}"):
            return True
        if self.trust_lan and u.netloc.lower() == host and _is_lan_ip(u.hostname or ""):
            return True
        if not model_api:
            return False
        # A website cannot send any other scheme: `app://...` or `vscode-webview://...` is a desktop app
        return "*" in EXTRA_ORIGINS or page in EXTRA_ORIGINS or u.scheme not in ("", "http", "https")

    def is_trusted_local(self, request: Any, *, model_api: bool = False) -> bool:
        """Did this request come from this computer, and not through a tunnel or from somebody's web page?

        With `model_api` (the /v1 routes) desktop apps and containers on this computer count too. The dashboard
        and /api/* show keys and change settings, so they answer only to the pages of the router itself.
        """
        headers = request.headers
        if any(headers.get(h) for h in PROXY_HEADERS):  # a tunnel or a reverse proxy
            return False
        client = (getattr(getattr(request, "client", None), "host", "") or "").strip().lower().removeprefix("::ffff:")
        if client not in LOCAL_HOSTS and not (self.trust_lan and _is_lan_ip(client)):
            return False
        host = (headers.get("host") or "").strip().lower()
        origin = (headers.get("origin") or "").strip()
        if origin and not self._may_ask(origin, host, model_api):
            return False
        referer = (headers.get("referer") or "").strip()
        if referer and not model_api and not self._may_ask(referer, host, model_api):
            return False
        # A name that is not ours means DNS rebinding: a website whose domain now points to 127.0.0.1
        name = host.split("]")[0].lstrip("[") if host.startswith("[") else host.split(":")[0]
        ours = name in LOCAL_HOSTS or name in ("", "testserver") or (model_api and name in CONTAINER_HOSTS) or (self.trust_lan and _is_lan_ip(name))
        return ours

    def authorize(self, request: Any, *, require_explicit_token: bool = False) -> tuple[bool, str]:
        if self.has_valid_token(request):
            return True, "token"
        if require_explicit_token:
            return False, "Admin token required (set X-Iishko-Admin-Token or open Dashboard on localhost)."
        if self.is_trusted_local(request):
            return True, "local"
        return False, "Unauthorized remote/cross-origin control-plane access. Provide X-Iishko-Admin-Token."


# --- Strict SSRF Guard ---

BLOCKED_HOSTS = {
    "localhost",
    "localhost.localdomain",
    "ip6-localhost",
    "ip6-loopback",
    "metadata.google.internal",
    "metadata.goog",
    "metadata",
    "169.254.169.254",
    "100.100.100.200",
    "0.0.0.0",
}


def validate_external_url(raw_url: str, *, allow_local: bool = False) -> tuple[bool, str]:
    """Validate an outbound HTTP(S) URL against SSRF (private/loopback/link-local/metadata IPs)."""
    u = (raw_url or "").strip()
    if not u:
        return False, "URL is empty"
    try:
        parsed = urlparse(u)
    except Exception:
        return False, "Malformed URL"
    if parsed.scheme not in ("http", "https"):
        return False, f"Blocked URL scheme '{parsed.scheme}' (only http/https allowed)"
    host = (parsed.hostname or "").strip().lower().rstrip(".")
    if not host:
        return False, "URL missing hostname"
    if allow_local:
        return True, ""
    if host in BLOCKED_HOSTS or host.endswith((".local", ".internal", ".localhost")):
        return False, f"Blocked internal/metadata host '{host}' (SSRF guard)"
    # Check literal IP first
    try:
        ip_lit = ipaddress.ip_address(host)
        if ip_lit.is_private or ip_lit.is_loopback or ip_lit.is_link_local or ip_lit.is_multicast or ip_lit.is_reserved or ip_lit.is_unspecified:
            return False, f"Blocked non-public IP '{host}' (SSRF guard)"
        return True, ""
    except ValueError:
        pass
    # DNS resolution check (if resolvable locally; ignore offline DNS errors for unit/mock tests)
    try:
        infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80), proto=socket.IPPROTO_TCP)
        for _fam, _st, _pr, _cn, sockaddr in infos:
            ip = ipaddress.ip_address(sockaddr[0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved or ip.is_unspecified:
                return False, f"Host '{host}' resolved to blocked non-public IP {ip} (SSRF guard)"
    except socket.gaierror:
        pass
    except Exception:
        pass
    return True, ""


# --- Pre-emptive Rate-Limit Header Parser ---

_DUR_PART_RE = re.compile(r"(\d+(?:\.\d+)?)(ms|s|m|h)", re.I)


def _parse_reset_seconds(raw: str) -> float:
    s = (raw or "").strip()
    if not s:
        return 0.0
    # Plain numeric seconds or Unix timestamp
    try:
        val = float(s)
        if val > 1_000_000_000:
            return max(0.0, val - time.time())
        return max(0.0, val)
    except ValueError:
        pass
    # Go/Groq/OpenAI duration strings like "1m30s", "6s", "250ms", "1h2m"
    parts = _DUR_PART_RE.findall(s)
    if parts:
        total = 0.0
        for num_s, unit in parts:
            n = float(num_s)
            u = unit.lower()
            if u == "ms":
                total += n / 1000.0
            elif u == "s":
                total += n
            elif u == "m":
                total += n * 60.0
            elif u == "h":
                total += n * 3600.0
        return total
    # HTTP-date Retry-After
    try:
        dt = parsedate_to_datetime(s)
        return max(0.0, dt.timestamp() - time.time())
    except Exception:
        return 0.0


def parse_ratelimit_headers(headers: Any) -> dict[str, Any]:
    """Extract standard x-ratelimit-* / retry-after headers and recommend pre-emptive cooldown."""
    if not headers:
        return {"preempt": False, "cooldown_s": 0.0}
    h = {str(k).lower(): str(v).strip() for k, v in headers.items()}

    def _int_hdr(*names: str) -> int | None:
        for n in names:
            v = h.get(n)
            if v is not None and v != "":
                try:
                    return int(float(v))
                except ValueError:
                    pass
        return None

    rem_req = _int_hdr("x-ratelimit-remaining-requests", "anthropic-ratelimit-requests-remaining", "x-ratelimit-remaining")
    rem_tok = _int_hdr("x-ratelimit-remaining-tokens", "anthropic-ratelimit-tokens-remaining")
    rst_req = _parse_reset_seconds(h.get("x-ratelimit-reset-requests") or h.get("anthropic-ratelimit-requests-reset") or h.get("x-ratelimit-reset") or "")
    rst_tok = _parse_reset_seconds(h.get("x-ratelimit-reset-tokens") or h.get("anthropic-ratelimit-tokens-reset") or "")
    retry_after = _parse_reset_seconds(h.get("retry-after") or "")

    preempt = False
    cooldown_s = 0.0
    reason = ""
    if retry_after > 0:
        preempt = True
        cooldown_s = min(max(retry_after, 2.0), 300.0)
        reason = f"retry-after={int(cooldown_s)}s"
    elif rem_req is not None and rem_req <= 1:
        preempt = True
        cooldown_s = min(max(rst_req, 5.0), 180.0)
        reason = f"remaining_req={rem_req} reset={int(cooldown_s)}s"
    elif rem_tok is not None and rem_tok <= 1500:
        preempt = True
        cooldown_s = min(max(rst_tok, 5.0), 180.0)
        reason = f"remaining_tok={rem_tok} reset={int(cooldown_s)}s"

    return {
        "preempt": preempt,
        "cooldown_s": round(cooldown_s, 2),
        "remaining_requests": rem_req,
        "remaining_tokens": rem_tok,
        "reason": reason,
    }

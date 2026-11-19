"""Shared loopback-only JSON transport; no proxies, redirects or automatic retries."""
import json
import socket
import urllib.error
import urllib.parse
import urllib.request

from .schema import strict_json


class BackendError(Exception):
    def __init__(self, message, category="transport", raw_body=None, http_status=None):
        super().__init__(message)
        self.category, self.raw_body, self.http_status = category, raw_body, http_status


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class LocalJSONClient:
    def __init__(self, endpoint, timeout=120, allowed_paths=("", "/")):
        parts = urllib.parse.urlsplit(endpoint)
        if parts.scheme not in ("http", "https") or parts.hostname not in ("localhost", "127.0.0.1", "::1") or parts.username or parts.password or parts.query or parts.fragment or parts.path not in allowed_paths:
            raise ValueError("Backend endpoint must be a loopback HTTP(S) URL with the documented API path and no credentials/query.")
        self.endpoint, self.timeout = endpoint.rstrip("/"), timeout
        self.origin = urllib.parse.urlunsplit((parts.scheme, parts.netloc, "", "", ""))
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())

    def request(self, path, payload=None, *, origin=False):
        data = None if payload is None else json.dumps(payload, allow_nan=False).encode()
        req = urllib.request.Request((self.origin if origin else self.endpoint) + path, data=data, headers={"Content-Type": "application/json"})
        try:
            with self.opener.open(req, timeout=self.timeout) as response:
                raw = response.read().decode("utf-8")
        except urllib.error.HTTPError as error:
            try:
                body = error.read().decode("utf-8", errors="replace")
            finally:
                error.close()
            raise BackendError(str(error), "http", body, error.code) from error
        except (TimeoutError, socket.timeout) as error:
            raise BackendError(str(error), "timeout") from error
        except urllib.error.URLError as error:
            raise BackendError(str(error), "timeout" if isinstance(error.reason, (TimeoutError, socket.timeout)) else "transport") from error
        except (OSError, UnicodeError) as error:
            raise BackendError(str(error), "transport") from error
        try:
            parsed = strict_json(raw)
        except (ValueError, RecursionError) as error:
            raise BackendError(f"Invalid backend API JSON: {error}", "api_format", raw) from error
        if not isinstance(parsed, dict) or parsed.get("error"):
            raise BackendError("Backend API error: " + str(parsed), "api", raw)
        return parsed, raw

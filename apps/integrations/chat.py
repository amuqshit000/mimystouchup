"""Chat reply adapters. The model only composes text: it can't read uploads, contact or payment
fields, and it can't take any business action (quotes, bookings, prices, payments are staff
only). apps.assistant decides when to ask, checks what comes back, and posts it."""

import json
import logging
import urllib.error
import urllib.request
from dataclasses import dataclass

from django.conf import settings

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class ChatReply:
    text: str = ""
    handoff: bool = False
    reason: str = ""


class AssistantUnavailable(Exception):  # noqa: N818
    """The model couldn't be reached or answered with something unusable."""


class ChatReplyAdapter:
    """Composes a suggested reply from approved facts and redacted recent text."""

    enabled = True
    name = "base"

    def compose(self, *, system_prompt: str, messages: list[dict]) -> ChatReply:
        """messages: [{"role": "user" | "assistant", "content": str}], oldest first."""
        raise NotImplementedError

    def status(self) -> dict:
        return {"enabled": self.enabled, "name": self.name, "reachable": self.enabled}


class DisabledChatReplyAdapter(ChatReplyAdapter):
    """Default: automatic replies off, every thread goes to a person."""

    enabled = False
    name = "disabled"

    def compose(self, **kwargs):
        return ChatReply(handoff=True, reason="automatic replies disabled")


REPLY_SCHEMA = {
    "type": "object",
    "properties": {
        "reply": {"type": "string"},
        "handoff": {"type": "boolean"},
        "reason": {"type": "string"},
    },
    "required": ["reply", "handoff", "reason"],
}


class OllamaChatReplyAdapter(ChatReplyAdapter):
    """A local model served by Ollama (OLLAMA_URL, OLLAMA_MODEL). The endpoint must only be
    reachable from the server itself; customers never talk to it directly."""

    name = "ollama"
    timeout = 90

    def __init__(self, url: str | None = None, model: str | None = None):
        self.url = (url or settings.OLLAMA_URL).rstrip("/")
        self.model = model or settings.OLLAMA_MODEL
        if not self.url.startswith(("http://", "https://")):
            raise ValueError("OLLAMA_URL must be an http(s) address")

    @property
    def enabled(self) -> bool:  # type: ignore[override]
        return bool(self.model)

    def _post(self, path: str, payload: dict, timeout: float) -> dict:
        request = urllib.request.Request(  # noqa: S310 (http(s) URL from settings)
            self.url + path, data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
                return json.loads(response.read().decode())
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            raise AssistantUnavailable(str(exc)) from exc

    def compose(self, *, system_prompt, messages):
        if not self.model:
            raise AssistantUnavailable("OLLAMA_MODEL is not set")
        data = self._post("/api/chat", {
            "model": self.model, "stream": False, "format": REPLY_SCHEMA,
            "keep_alive": "30m",
            "options": {"temperature": 0.2, "num_ctx": 8192},
            "messages": [{"role": "system", "content": system_prompt}, *messages],
        }, self.timeout)
        content = (data.get("message") or {}).get("content", "")
        try:
            parsed = json.loads(content)
        except ValueError as exc:
            raise AssistantUnavailable(f"model returned non-JSON: {content[:200]!r}") from exc
        if not isinstance(parsed, dict):
            raise AssistantUnavailable("model returned an unexpected shape")
        return ChatReply(text=str(parsed.get("reply", "")).strip(),
                         handoff=bool(parsed.get("handoff")),
                         reason=str(parsed.get("reason", ""))[:200])

    def status(self) -> dict:
        info = {"enabled": self.enabled, "name": f"ollama:{self.model or '(no model)'}",
                "reachable": False, "model_installed": False}
        try:
            request = urllib.request.Request(self.url + "/api/tags")  # noqa: S310
            with urllib.request.urlopen(request, timeout=3) as response:  # noqa: S310
                tags = json.loads(response.read().decode())
            info["reachable"] = True
            names = {m.get("name") for m in tags.get("models", [])}
            info["model_installed"] = self.model in names or f"{self.model}:latest" in names
        except (urllib.error.URLError, TimeoutError, OSError, ValueError):
            pass
        return info

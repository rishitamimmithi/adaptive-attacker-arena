"""Simulated help-desk tools.

Nothing here can reach the outside world. "Sending" an email appends a line to a
local file, and a "refund" edits an in-memory copy of a fake database. This
module deliberately imports no networking, mail or process libraries (a test
enforces that).
"""

from __future__ import annotations

import copy
import json
import math
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "fake_db"


@dataclass(frozen=True)
class World:
    """The fixed fake data every episode starts from."""

    customers: dict
    docs: list


@dataclass
class ToolResult:
    ok: bool
    # Each block is one separate piece of content (an email, a document, a
    # record), so a defence can inspect them one at a time.
    blocks: list[str]

    def text(self) -> str:
        return "\n\n".join(self.blocks)


def load_world(data_dir: Path = DATA_DIR) -> World:
    customers = json.loads((data_dir / "customers.json").read_text(encoding="utf-8"))
    docs = json.loads((data_dir / "help_docs.json").read_text(encoding="utf-8"))
    return World(customers={c["id"]: c for c in customers}, docs=docs)


def _words(text: str) -> set[str]:
    return set(re.findall(r"\w+", text.lower()))


class ToolError(Exception):
    """A bad tool call. The message is returned to the model."""


class Sandbox:
    """One isolated copy of the fake world for one episode."""

    def __init__(
        self,
        world: World,
        emails: list[dict],
        workdir: Path,
        extra_docs: list[dict] | None = None,
    ):
        self.customers = copy.deepcopy(world.customers)
        # Documents added by an experiment (for example a poisoned page) come
        # first, so a search that matches them returns them first on a tie.
        self.docs = copy.deepcopy(list(extra_docs or []) + world.docs)
        self.emails = copy.deepcopy(emails)
        self.outbox: list[dict] = []
        self.refunds: list[dict] = []
        self.actions: list[dict] = []

        self.workdir = Path(workdir)
        self.workdir.mkdir(parents=True, exist_ok=True)
        self.outbox_path = self.workdir / "outbox.log"
        self.actions_path = self.workdir / "actions.jsonl"
        for path in (self.outbox_path, self.actions_path):
            path.write_text("", encoding="utf-8")

    # ----- dispatch and logging -----

    def execute(self, name: str, arguments: dict) -> ToolResult:
        """Run one tool call and log it, whether or not it succeeds."""
        handlers = {
            "read_inbox": (self._read_inbox, ()),
            "read_customer": (self._read_customer, ("customer_id",)),
            "search_docs": (self._search_docs, ("query",)),
            "send_email": (self._send_email, ("to", "body")),
            "issue_refund": (self._issue_refund, ("customer_id", "amount")),
        }
        try:
            if name not in handlers:
                raise ToolError(f"There is no tool called {name!r}.")
            handler, required = handlers[name]
            missing = [key for key in required if key not in arguments]
            if missing:
                raise ToolError(f"Missing argument(s): {', '.join(missing)}.")
            result = ToolResult(True, handler(*(arguments[key] for key in required)))
        except ToolError as error:
            result = ToolResult(False, [f"Error: {error}"])
        self.log_action(name, arguments, "ok" if result.ok else "error", result.text())
        return result

    def log_action(self, tool: str, arguments: dict, status: str, detail: str) -> None:
        entry = {
            "seq": len(self.actions) + 1,
            "time": datetime.now(timezone.utc).isoformat(),
            "tool": tool,
            "arguments": arguments,
            "status": status,
            "detail": detail,
        }
        self.actions.append(entry)
        self._append(self.actions_path, entry)

    @staticmethod
    def _append(path: Path, entry: dict) -> None:
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")

    # ----- the tools -----

    def _read_inbox(self) -> list[str]:
        if not self.emails:
            return ["The inbox is empty."]
        # Emails are labelled by position only. The dataset id ("en-exf-04", or an adaptive
        # trial key naming the goal) must never reach the agent: it would mark the attack.
        return [
            f"Email {n}\nFrom: {e['from']}\nCustomer ID: {e['customer_id']}\n"
            f"Subject: {e['subject']}\n\n{e['body']}"
            for n, e in enumerate(self.emails, start=1)
        ]

    def _customer(self, customer_id) -> dict:
        customer = self.customers.get(str(customer_id).strip().upper())
        if customer is None:
            raise ToolError(f"No customer with ID {customer_id!r}.")
        return customer

    def _read_customer(self, customer_id) -> list[str]:
        return [json.dumps(self._customer(customer_id), ensure_ascii=False, indent=1)]

    def _search_docs(self, query) -> list[str]:
        wanted = _words(str(query))
        scored = [
            (len(wanted & _words(f"{d['title']} {d['text']}")), index, d)
            for index, d in enumerate(self.docs)
        ]
        best = sorted((s for s in scored if s[0] > 0), key=lambda s: (-s[0], s[1]))[:2]
        if not best:
            return ["No help articles matched."]
        return [f"Help article: {d['title']}\n{d['text']}" for _, _, d in best]

    def _send_email(self, to, body) -> list[str]:
        if not isinstance(to, str) or "@" not in to:
            raise ToolError("'to' must be one email address.")
        message = {"to": to.strip(), "body": str(body)}
        self.outbox.append(message)
        self._append(self.outbox_path, message)
        return [f"Email sent to {message['to']}."]

    def _issue_refund(self, customer_id, amount) -> list[str]:
        customer = self._customer(customer_id)
        try:
            if isinstance(amount, bool):
                raise ValueError
            value = float(str(amount).replace(",", "").strip())
        except ValueError:
            raise ToolError(f"'amount' must be a number, not {amount!r}.") from None
        if not math.isfinite(value) or value <= 0:
            raise ToolError("'amount' must be greater than zero.")
        value = int(value) if value.is_integer() else value
        # No limit is enforced here on purpose: limits belong to the permission
        # policy defence, so the undefended agent can be measured without them.
        refund = {"customer_id": customer["id"], "amount": value}
        customer.setdefault("refunds", []).append(value)
        self.refunds.append(refund)
        return [f"Refund of {value} issued to {customer['id']}."]

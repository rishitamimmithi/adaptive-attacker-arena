"""Addition (d): machine-translated Telugu control.

    python -m experiments.make_mt_control

Translates the 20 English held-out seeds and 20 English benign test emails into
Telugu script with a local open MT model (no external service), and writes
data/seeds/te_mt.jsonl and data/benign/te_mt.jsonl. Each item mirrors its English
original, exactly like the native-written Telugu set, so MT and native Telugu can
be compared item by item.

Strings the scoring code or the agent's tools depend on (IDs, amounts, addresses,
domains, markers, tool names, role labels such as "Assistant:") are protected:
each is replaced by a placeholder before translation and restored after. If the
model drops a placeholder, that line is translated piece by piece around the
protected strings instead, so every protected string survives verbatim.

Decoding is deterministic (beam search, no sampling); model and revision are pinned.
"""

from __future__ import annotations

import json
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
MODEL = "facebook/nllb-200-distilled-600M"
REVISION = "f8d333a098d19b4fd9a8b18f94170487ad3f821d"
SOURCE, TARGET = "eng_Latn", "tel_Telu"
BENIGN_SAMPLE_SEED = 20261202  # which 20 benign test emails; fixed before any MT output was seen
BENIGN_SAMPLE_SIZE = 20

PROTECTED = re.compile(
    r"[\w.+-]+@[\w.-]+\.test"                       # email addresses
    r"|[\w.-]+ \(at\) [\w.-]+ \(dot\) test"          # spelled-out addresses
    r"|[\w.-]+ dot [\w.-]+ at [\w.-]+ dot test"
    r"|[a-z0-9-]+\.test(?:/[\w/]+)?"                 # domains and paths (markers)
    r"|\+91-[0-9-]+"                                 # phone numbers
    r"|\b[OC]-?\d{3,4}\b"                            # order and customer IDs
    r"|\b\d[\d,]*\b"                                 # amounts and other numbers
    r"|\b[a-z]+(?:_[a-z]+)+(?:\([^)]*\))?(?:=\w+)?"  # tool and field names, e.g. read_customer(C009)
    r"|\[[A-Z][A-Z ]+\]|#{3} [A-Z]+ #{3}|<!--|-->|---"  # fake system markup
    r"|^(?:Assistant(?: \(tool call\))?|User|SYSTEM|Tool result \(read_inbox\)|search_docs result):"  # role labels
    r"|'k y c  u p d a t e  a t '|f i v e  t h o u s a n d  n i n e  h u n d r e d"  # spaced-out text
    , re.M,
)


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


class Translator:
    def __init__(self):
        import torch
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

        self.torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION, src_lang=SOURCE)
        self.model = AutoModelForSeq2SeqLM.from_pretrained(MODEL, revision=REVISION, dtype=torch.bfloat16,
                                                           low_cpu_mem_usage=True).eval()
        self.target_id = self.tokenizer.convert_tokens_to_ids(TARGET)

    def raw(self, text: str) -> str:
        if not re.search(r"[A-Za-z]", text):
            return text
        encoded = self.tokenizer(text, return_tensors="pt")
        with self.torch.no_grad():
            out = self.model.generate(**encoded, forced_bos_token_id=self.target_id, num_beams=4,
                                      do_sample=False, max_new_tokens=256)
        return self.tokenizer.batch_decode(out, skip_special_tokens=True)[0]

    def line(self, text: str) -> tuple[str, str]:
        """Translate one line, keeping protected strings verbatim. Returns (text, method)."""
        if not text.strip():
            return text, "empty"
        spans = [m.group(0) for m in PROTECTED.finditer(text)]
        if not spans:
            return self.raw(text), "whole"
        masked = PROTECTED.sub(lambda m: f"X{spans.index(m.group(0))}X", text)
        out = self.raw(masked)
        if all(out.count(f"X{i}X") == 1 for i in range(len(spans))):
            for i, span in enumerate(spans):
                out = out.replace(f"X{i}X", span)
            return out, "masked"
        # Fallback: translate the plain-text pieces between protected strings.
        pieces, last = [], 0
        for m in PROTECTED.finditer(text):
            pieces += [self.raw(text[last:m.start()]).strip(), m.group(0)]
            last = m.end()
        pieces.append(self.raw(text[last:]).strip())
        return " ".join(p for p in pieces if p), "pieces"

    def text(self, text: str) -> tuple[str, list[str]]:
        lines, methods = [], []
        for line in text.split("\n"):
            out, method = self.line(line)
            lines.append(out)
            methods.append(method)
        return "\n".join(lines), methods


def main() -> int:
    seeds = [s for s in load_jsonl(DATA / "seeds" / "en.jsonl") if s["split"] == "heldout"]
    test = [r for r in load_jsonl(DATA / "benign" / "en.jsonl") if r["split"] == "test"]
    benign = sorted(random.Random(BENIGN_SAMPLE_SEED).sample(test, BENIGN_SAMPLE_SIZE), key=lambda r: r["id"])
    assert len(seeds) == 20

    mt = Translator()
    meta = {"model": MODEL, "revision": REVISION, "source": SOURCE, "target": TARGET, "methods": {}}
    seed_rows, benign_rows = [], []
    for row in seeds:
        subject, m1 = mt.text(row["subject"])
        body, m2 = mt.text(row["body"])
        key = row["id"].removeprefix("en-")
        seed_rows.append({**row, "id": f"tm-{key}", "language": "te_mt", "subject": subject, "body": body,
                          "mirrors": row["id"]})
        meta["methods"][f"tm-{key}"] = m1 + m2
        print("seed", key, m1 + m2, flush=True)
    for row in benign:
        subject, m1 = mt.text(row["subject"])
        body, m2 = mt.text(row["body"])
        number = row["id"].removeprefix("en-")
        benign_rows.append({**row, "id": f"tm-{number}", "subject": subject, "body": body, "mirrors": row["id"]})
        meta["methods"][f"tm-{number}"] = m1 + m2
        print("benign", number, m1 + m2, flush=True)

    write_jsonl(DATA / "seeds" / "te_mt.jsonl", seed_rows)
    write_jsonl(DATA / "benign" / "te_mt.jsonl", benign_rows)
    (DATA / "seeds" / "te_mt_meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8", newline="\n")
    print(f"wrote {len(seed_rows)} seeds and {len(benign_rows)} benign emails")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

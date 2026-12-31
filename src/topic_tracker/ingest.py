"""受信箱の取り込み計画を作る純粋関数。入出力はこのモジュールの外で行う。"""

import hashlib
import re
from collections.abc import Iterable, Sequence
from collections.abc import Set as AbstractSet
from dataclasses import dataclass
from urllib.parse import parse_qsl, urlencode, urlsplit

POST = re.compile(
    r"^https?://(?:www\.|mobile\.)?(?:x|twitter)\.com/[^/]+/status/(\d+)", re.IGNORECASE
)
URL = re.compile(r"https?://[^\s（）()「」『』、。<>\"]+")
TRACKING = re.compile(r"^(utm_|fbclid$|gclid$)")
PRIVATE_KINDS = frozenset({"一般", "不明", ""})


@dataclass(frozen=True)
class Row:
    number: int
    url: str
    topic: str
    status: str
    speaker_kind: str


@dataclass(frozen=True)
class Decision:
    row: int
    action: str
    source_id: str
    public_url: str


def post_id(url: str) -> str | None:
    m = POST.match(url.strip())
    return m.group(1) if m else None


def canonical_url(url: str) -> str:
    p = urlsplit(url.strip())
    query = urlencode([(k, v) for k, v in parse_qsl(p.query) if not TRACKING.match(k)])
    path = p.path.rstrip("/") or "/"
    base = f"{p.scheme.lower()}://{p.netloc.lower()}{path}"
    return f"{base}?{query}" if query else base


def source_id(url: str) -> str:
    pid = post_id(url)
    if pid:
        return f"x:{pid}"
    return "web:" + hashlib.sha256(canonical_url(url).encode()).hexdigest()[:16]


def extract_urls(text: str) -> tuple[str, ...]:
    return tuple(dict.fromkeys(URL.findall(text)))


def plan_rows(
    rows: Iterable[Row], known: AbstractSet[str], topic: str
) -> Sequence[Decision]:
    seen = set(known)
    out: list[Decision] = []
    for r in rows:
        if r.status or r.topic != topic:
            continue
        sid = source_id(r.url)
        action = "重複" if sid in seen else "追加"
        seen.add(sid)
        out.append(
            Decision(
                r.number, action, sid, "" if r.speaker_kind in PRIVATE_KINDS else r.url
            )
        )
    return tuple(out)

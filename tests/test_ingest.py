from hypothesis import given
from hypothesis import strategies as st

from topic_tracker.ingest import (
    Row,
    canonical_url,
    extract_urls,
    plan_rows,
    post_id,
    source_id,
)

SANKEI_A = "https://x.com/sankei_news/status/2136785820472533195"
SANKEI_B = "https://x.com/Sankei_news/status/2136785820472533195?s=20"


def row(n, url, topic="辺野古沖転覆事件", status="", kind="一般"):
    return Row(n, url, topic, status, kind)


# T1
def test_same_post_id_ignores_case_and_query():
    assert post_id(SANKEI_A) == post_id(SANKEI_B) == "2136785820472533195"
    assert source_id(SANKEI_A) == "x:2136785820472533195"


def test_non_post_url_has_no_post_id():
    assert post_id("https://note.com/a/n/n1") is None


@given(st.integers(1, 10**19), st.text("abcXYZ_09", min_size=1, max_size=15))
def test_post_id_does_not_depend_on_account(i, name):
    assert post_id(f"https://x.com/{name}/status/{i}") == str(i)


# T2
def test_registered_is_duplicate():
    p = plan_rows([row(83, SANKEI_A)], {"x:2136785820472533195"}, "辺野古沖転覆事件")
    assert [(d.row, d.action) for d in p] == [(83, "重複")]


# T3
def test_duplicate_inside_inbox_added_once():
    p = plan_rows([row(1, SANKEI_A), row(2, SANKEI_B)], set(), "辺野古沖転覆事件")
    assert [d.action for d in p] == ["追加", "重複"]


# T4
@given(st.lists(st.integers(1, 30), max_size=30))
def test_second_run_adds_nothing(ids):
    rows = [row(n, f"https://x.com/a/status/{i}") for n, i in enumerate(ids)]
    first = plan_rows(rows, set(), "辺野古沖転覆事件")
    known = {d.source_id for d in first if d.action == "追加"}
    again = plan_rows(rows, known, "辺野古沖転覆事件")
    assert all(d.action == "重複" for d in again)


# T5
def test_other_topic_and_processed_rows_are_untouched():
    p = plan_rows(
        [
            row(120, "https://x.com/a/status/1", "辺野古移設工事の安和ダンプ事故"),
            row(4, "https://x.com/a/status/2", status="採用"),
        ],
        set(),
        "辺野古沖転覆事件",
    )
    assert p == ()


# T6
def test_private_person_output_has_no_account_name():
    d = plan_rows(
        [row(59, "https://x.com/example_person/status/77")], set(), "辺野古沖転覆事件"
    )[0]
    assert "example_person" not in repr(d)
    assert d.public_url == ""


def test_media_keeps_url():
    d = plan_rows([row(83, SANKEI_A, kind="報道")], set(), "辺野古沖転覆事件")[0]
    assert d.public_url == SANKEI_A


# 収集メモの URL
def test_extract_urls_stops_at_japanese_punctuation():
    t = (
        "公開（https://note.com/a/n/n1 ）と報道(https://x.jp/b/) / "
        "https://ja.wikipedia.org/wiki/辺野古沖抗議船転覆事故 。"
    )
    assert extract_urls(t) == (
        "https://note.com/a/n/n1",
        "https://x.jp/b/",
        "https://ja.wikipedia.org/wiki/辺野古沖抗議船転覆事故",
    )


def test_canonical_url_drops_tracking():
    assert (
        canonical_url("https://A.jp/x/?utm_source=t&p=all#z") == "https://a.jp/x?p=all"
    )


# 登録済みの情報源IDと同じ値になる
REGISTERED = {
    "https://ryukyushimpo.jp/newspaper/entry-5124187.html": "564c9159cc768503",
    "https://jtsb.mlit.go.jp/kaiken/kaiken20260324.html": "2b2f403306d1ba6a",
    "https://www.j-cast.com/2026/12/18519937.html?p=all": "b9b9c70843241978",
    "https://www.pref.kyoto.jp/koho/kaiken/260522.html": "9d9b3ba7ca72e721",
    "https://jtsb.mlit.go.jp/jtsb/ship/investigation.php": "9812e463a9108bb5",
    "https://ryukyushimpo.jp/national/entry-5639837.html": "36e63f51455e9333",
}


def test_web_ids_match_registered_values():
    assert {u: source_id(u) for u in REGISTERED} == {
        u: f"web:{h}" for u, h in REGISTERED.items()
    }

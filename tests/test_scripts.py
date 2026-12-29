#!/usr/bin/env python3
"""A number right beside a letter, as Chinese, Japanese, Korean, Thai, Lao, Khmer and Burmese set it (v0.10.1).

v0.10.0 read 10⁶个 as one long power, up to the next stop: so it accused a quotation that ends before that, which v0.9.0
found. And ½并且 behind 3 it took for a number of its own.

No network: the page is a string. Stdlib only.
"""
import pathlib
import sys

root = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root))
import dissent as D  # noqa: E402

run = failed = 0


def case(name, ok, detail=""):
    global run, failed
    run += 1
    failed += not ok
    print(f"  PASS  {name}" if ok else f"  FAIL  {name}: {detail}")


FILLER = "<p>" + "Plain words of an ordinary page that a program can read. " * 60 + "</p>"


def verdict(quote, words):
    body = f"<html><head><title>T</title></head><body>{FILLER}<p>{words}</p></body></html>".encode()
    D.fetch_page = lambda url, timeout=30, retries=2: D.Fetched(200, body, "text/html", "utf-8", final_url=url)
    c = D.check_citation(D.Citation("third_party_analysis", "https://example.test/p", quote, "claim", 1))
    assert "dissent failed" not in (c.unreadable or ""), (c.unreadable, quote)
    return c.verdict


SCRIPTS = {"Chinese": ("细胞的数量约为", "个左右并且还在增长的时候"), "Japanese": ("それを見るとその値は", "であると本に書いてあるので"), "Korean": ("우리가 보기에 그 값은", "이라고책에쓰여있습니다그래서"), "Thai": ("เราเห็นว่ามันเป็น", "และเป็นเช่นนั้นในหนังสือ"),
           "Lao": ("ພວກເຮົາເຫັນວ່າມັນເປັນ", "ແລະເປັນແບບນັ້ນ"), "Khmer": ("យើងឃើញថាវាជា", "ហើយវាដូច្នោះ"), "Burmese": ("ဒါဟာ", "ဖြစ်တယ်လို့ပြော"), "rare characters": ("他说到的那个𠀀", "𠀀并且这样说了的时候")}
POWERS = (("10<sup>6</sup>", "10⁶", "10⁷"), ("10⁶", "10⁶", "10⁷"), ("2.2 × 10<sup>−6</sup>", "2.2 × 10⁻⁶", "2.2 × 10⁻⁷"), ("1.3×10<sup>7</sup>", "1.3×10⁷", "1.3×10⁸"), ("10<sup>106</sup>", "10¹⁰⁶", "10¹⁰⁷"))
for script, (before, after) in SCRIPTS.items():
    for page, copy, other in POWERS:
        words = f"{before}{page}{after}。"
        said = {n: verdict(before[-3:] + copy + after[:n], words) for n in range(1, len(after) + 1)}
        case(f"{copy} before a letter in {script}, wherever the quotation ends", set(said.values()) == {"VERBATIM"}, said)
        said = {n: verdict(before[-3:] + other + after[:n], words) for n in (1, 3, len(after))}
        case(f"and {other} on that page is accused in {script}", set(said.values()) == {"NOT_VERBATIM"}, said)
    words = f"{before}10<sup>6</sup>{after}。"
    said = {n: verdict(before[-3:] + "106" + after[:n], words) for n in (1, 3, len(after))}
    case(f"and so is 106 for 10⁶ in {script}", set(said.values()) == {"NOT_VERBATIM"}, said)
    words = f"{before}3½{after}。"
    said = [verdict(quote, words) for quote in ("1/2" + after[:4], before[-3:] + "3½" + after[:4])]
    case(f"half of 3½ is accused in {script}, and all of it is found", said == ["NOT_VERBATIM", "VERBATIM"], said)
case("a power with a letter for its exponent stays whole", [verdict(q, "it is 10<sup>n+1</sup> and 2<sup>n</sup>x there") for q in ("it is 10ⁿ⁺¹ and", "and 2ⁿx there")] == ["VERBATIM"] * 2)
print(f"\ntests_run: {run}\ntests_failed: {failed}")
sys.exit(1 if failed else 0)

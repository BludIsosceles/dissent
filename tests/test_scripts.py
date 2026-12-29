#!/usr/bin/env python3
"""A number right beside a letter, as Chinese, Japanese, Korean, Thai, Lao, Khmer and Burmese set it (v0.10.1).

v0.10.0 read 10⁶个 as one long power, up to the next stop: so it accused a quotation that ends before that, which v0.9.0
found. ½并且 behind 3 it took for a number of its own. And a letter before the number it took for a part of a name, 是10⁻³ like
TDP-43 or CD4: so it accused 10⁻³并且, SO₄²⁻ and 2ⁿ there, and passed 2n次 for 2ⁿ次.

No network: the page is a string. Stdlib only.
"""
import pathlib
import re
import sys
import unicodedata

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
FORMS = (("10<sup>−3</sup>", "10⁻³", "10−3", "10⁻⁴"), ("10<sup>-3</sup>", "10⁻³", "10-3", "10⁻⁴"), ("SO<sub>4</sub><sup>2−</sup>", "SO₄²⁻", None, "SO₄³⁻"), ("Ca<sup>2+</sup>", "Ca²⁺", None, "Ca³⁺"), ("2<sup>n</sup>", "2ⁿ", "2n", "2ᵏ"), ("CD4<sup>+</sup>", "CD4⁺", None, "CD8⁺"), ("5 km<sup>2</sup>", "5 km²", None, "5 km³"))
for script, (before, after) in SCRIPTS.items():
    for page, copy, flat, other in FORMS:
        words = f"{before}{page}{after}。"
        said = {q: verdict(q, words) for q in (before[-3:] + copy, copy + after[:4], before + copy + after, before[-3:] + copy + after[:1])}
        case(f"{copy} beside letters in {script}, wherever the quotation begins and ends", set(said.values()) == {"VERBATIM"}, said)
        said = {q: verdict(q, words) for form in (flat, other) if form for q in (before[-3:] + form, before[-3:] + form + after[:4], before + form + after)}
        case(f"and another figure or a flat one is not {copy} in {script}", "VERBATIM" not in said.values(), said)
case("a power with a letter for its exponent stays whole", [verdict(q, "it is 10<sup>n+1</sup> and 2<sup>n</sup>x there") for q in ("it is 10ⁿ⁺¹ and", "and 2ⁿx there")] == ["VERBATIM"] * 2)
ASK = lambda q, page: {"VERBATIM": "found", "UNVERIFIABLE": "in doubt", "NOT_VERBATIM": "accused"}[verdict(q, page)]
for word in "千克 万人 亿年 億年 百萬噸 十倍 三个 两次 兆円 零件 一般 五百 九州 萬国".split():      # to Unicode each begins with a numeral
    for page, copy, flat in (("10<sup>6</sup>", "10⁶", "106"), ("10⁶", "10⁶", "106"), ("10<sup>−3</sup>", "10⁻³", "10−3"), ("5 km<sup>2</sup>", "5 km²", "5 km³"), ("10<sup>6</sup><b></b>", "10⁶", "107"), ("H<sub>2</sub>O", "H₂O", "H₃O")):
        words = f"数量约为{page}{word}在这里。"
        said = [ASK(q, words) for q in (f"约为{copy}{word}", f"约为{copy}{word[0]}", f"{copy}{word}在这", f"约为{copy}")] + [ASK(f"约为{flat}{word}", words)]
        case(f"{copy} before {word}, which begins with a numeral, is found, and {flat} is not", said == ["found"] * 4 + ["accused"], said)
signs = [c for c in map(chr, range(0x110000)) if re.match(f"[{D._UNSPACED}]", c) and unicodedata.category(c)[0] in "NPSZ" and c != "\u3007"]
case("no sign and no figure is taken for a letter of these scripts: \u0e3f is money, and \u30fb a point", not signs, signs)
print(f"\ntests_run: {run}\ntests_failed: {failed}")
sys.exit(1 if failed else 0)

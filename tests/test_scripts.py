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
# A sign that belongs to the number beside it, at the edge of the quotation. A letter on its other side is a word, as in English behind a space
SIGNED = (("20°", "20", "20°C"), ("−20°", "−20", "−20°C"), ("$5", "$", "A$5"), ("¥500", "¥50", "R¥500"), ("€3.50", "€3", "A€3.50"), ("#5", "#", "A#5x"), ("×5", "×", "3×5"), ("5×", "×", "5×3"), ("C#", "#", "C#m"))
for script, (before, after) in SCRIPTS.items():
    for thing, part, longer in SIGNED:
        words = f"{before}{thing}{after}。"
        said = [verdict(q, words) for q in (thing, before[-3:] + thing, thing + after[:4], before[-3:] + thing + after[:4])]
        case(f"{thing} beside letters in {script}", said == ["VERBATIM"] * 4, said)
        if "#" not in thing:
            said = [verdict(q, f"{before}{longer}{after}。") for q in (thing, thing + after[:4] if longer.endswith(thing) else before[-3:] + thing)]
            case(f"but no {thing} on a page in {script} that says {longer}", "VERBATIM" not in said, said)
# A quotation mark stands right against the next letter there, and is no apostrophe: v0.10.0 left every quotation in doubt that ends at one
for script, (before, after) in SCRIPTS.items():
    for a, b in ("\u201c\u201d", "\u2018\u2019", '""', "\'\'", "\u00ab\u00bb", "\u201e\u201c", "``", "\u300c\u300d", "\u300a\u300b"):
        for thing, copy in ((after[:3], after[:3]), ("apple", "apple"), ("5", "5"), ("10<sup>6</sup>", "10\u2076"), ("\u00d7400", "\u00d7400"), ("20\u00b0", "20\u00b0"), ("m", "m"), ("n", "n")):
            words = f"{before}{a}{thing}{b}{after}\u3002"
            said = [ASK(q, words) for q in (copy, a + copy, copy + b, a + copy + b, before[-3:] + a + copy, copy + b + after[:4])]
            case(f"{a}{copy}{b} between letters in {script}, with its marks and without", said == ["found"] * 6, said)
    for a, b in "\u201c\u201d", "\u2018\u2019", '""', "\'\'", "``":
        said = [ASK(before, f"{before}{a}apple{b}{after}\u3002"), ASK(after, f"{before}{a}apple{b}{after}\u3002"), ASK("apple", f"{before}{a}apple{b}{after}\u3002")]
        case(f"the words before {a}apple{b} in {script}, those behind it, and itself", said == ["found"] * 3, said)
    for quote, thing in (("the company", "the company's"), ("Hawai", "Hawai'i"), ("5'", "5'10\""), ("\u00d7400", "3\u00d7400"), ("Brien", " O'Brien"), ("C", " C#m")):
        case(f"but {quote} is not all of {thing} in {script}", ASK(quote, f"{before}{thing}{after}\u3002") == "in doubt", ASK(quote, f"{before}{thing}{after}\u3002"))
    for thing, copy in (("20\u00b0", "20\u00b0"), ("5$", "5$"), ("5\u20ac", "5\u20ac"), ("$5", "$5"), ("\u00a5500", "\u00a5500"), ("+5", "+5"), ("5+", "5+"), ("CD4<sup>+</sup>", "CD4\u207a"), ("\u00b0C", "\u00b0C"), ("5%", "5%"), ("apple", "apple"), ("(apple)6", "(apple)6")):
        words = f"{before}{thing}{after}\u3002"; said = [ASK(q, words) for q in (before, before[-3:], after, after[:3], copy)]
        case(f"the words before {copy} in {script}, and those behind it", said == ["found"] * 5, said)
    words = f"{before}({before}){'6'}{after} 5.\u201capple\u201d\u3002{before}\u201capple\u201d"; said = [ASK(q, words) for q in ("6" + after, f"({before})", f"{before}\u201capple", before)]
    case(f"a figure behind a bracket that closes, and what stands before a mark and a Latin word, in {script}", said == ["found"] * 4, said)
    for quote, page in ((after[:3], f"{before}+{after}"), (before, f"{before}+{after}"), ("5", f"{before}5${after}"), ("5", f"{before}$5{after}"), ("20", f"{before}20\u00b0{after}"), ("5", f"{before}+5{after}"), (before, f"{before}/{after}"), (after[:3], f"{before}a/{after}"), (before + "a", f"{before}a$5"), ("b" + after[:2], f"a+b{after}")):
        case(f"{quote} on {page} is in doubt", ASK(quote, page) == "in doubt", ASK(quote, page))
    words = f"{before[:-1]}k\u00b7m{after}\u3002{before}\u00b7{after}\u00b7{before}\u3002{before}\u00b7n{after}\u30025\u00b73{after}" if before[-1:].isalnum() else ""
    said = words and [ASK(q, words) for q in (after + "\u00b7" + before, f"\u00b7{after}", f"{before}\u00b7{after}", after[-3:] + "\u00b7", before + "\u3002", "m" + after, before[:-1] + "k", "3" + after)]
    case(f"a dot between two such letters stands for a space in {script}, and beside another letter or a figure it does not", not words or said == ["found"] * 5 + ["in doubt"] * 2 + ["accused"], said)
    said = [ASK(q, f"{before}{w}{after}\u3002") for w, two in (("m\u00b7", (before + "m", after)), ("\u00b7m", (before, "m" + after))) for q in two]
    case(f"nor where a Latin letter stands on one side of it, in {script}", said == ["in doubt"] * 3 + ["in doubt" if before[-1].isalnum() else "found"], said)
    case(f"a letter before #5 in {script}", ASK(before, f"{before}#5{after}\u3002") == "found", ASK(before, f"{before}#5{after}\u3002"))
for sign in "\u3001\u3002\u3008\u300a\u300c\u300e\u3010\u3014\uff08\uff0c\uff1a\uff1b":
    case(f"\u00d7400 behind {sign}, and no \u00d7400 of 3\u00d7400 there", [ASK("\u00d7400", f"\u8bf4{sign}{n}\u00d7400\u500d\u7684") for n in ("", "3")] == ["found", "in doubt"], ASK("\u00d7400", f"\u8bf4{sign}\u00d7400\u500d\u7684"))
case("US$5 behind such a letter is five dollars", ASK("$5", "这本书价US$5的") == "found")
for c in "\u0e01\u0e2f\u0e46\u0e81\u0ede\u1000\u1050\u1061\u109a\u109d\u1780\u17b6\u17d7\u17dc\u17dd\u3005\u3006\u3041\u309d\u309f\u30a2\u30fc\u30fe\u3400\u4e00\ufa11\uac00\U00020000\u314b\u1100\u3105\u31a0\u31f7\ua9e0\ua9fa\uaa60\uaa7a\uaa80\uaadb\u1950\u1980\u1a20\u1aa7":      # one of each part of the list
    c = "\u1780" + c if unicodedata.combining(c) else c
    words = f"这个{c}10<sup>6</sup>{c}在2<sup>n</sup>{c}这里20°{c}说{c}×5的"
    said = [ASK(q, words) for q in (f"{c}10⁶", f"10⁶{c}", f"在2ⁿ{c}", f"20°{c}", "×5")] + [ASK("10⁶", words)]
    case(f"a number beside U+{ord(c[-1]):04X}", said == ["found"] * 6, said)
for name, want, quote, page in (("a word raised behind a number, before such a letter", "found", "5th大道", "第5<sup>th</sup>大道在"), ("a letter raised before two of another script", "accused", "2人x的", "这里2<sup>人</sup>x的在"), ("and before one of them, which is a part of it", "accused", "10ᴺ", "这里10<sup>N</sup>x的在"),
                                ("the end of a number with its thousands parted", "in doubt", "000个", "约为10 000个在"), ("the beginning of one", "in doubt", "约为10", "约为10 000个在"), ("the whole of it", "found", "10 000个", "约为10 000个在"),
                                ("a minus between a power and such a letter is a tie", "in doubt", "10⁶", "这里10<sup>6</sup>-个在"), ("and between a number and one", "in doubt", "是5", "这里是5-个在"), ("a power told flat", "accused", "是2N", "这里是2<sup>N</sup>在"),
                                ("times, and a power told flat", "accused", "nx2n个", "值是nx2<sup>n</sup>个"), ("no name before a raised letter of these", "accused", "CD4人", "这里CD4<sup>人</sup>在"), ("a circle that begins a line is no zero before a number", "found", "10⁶在", "〇10<sup>6</sup>在这"), ("and none in x beside one", "accused", "x2-3的", "是x2<sup>-3</sup>的"), ("nor behind two", "accused", "x2-3的", "值是x2<sup>-3</sup>的")):
    case(f"{name}: {quote} on {page}", ASK(quote, page) == want, ASK(quote, page))
signs = [c for c in map(chr, range(0x110000)) if re.match(f"[{D._UNSPACED}]", c) and unicodedata.category(c)[0] in "NPSZ" and c != "\u3007"]
case("no sign and no figure is taken for a letter of these scripts: \u0e3f is money, and \u30fb a point", not signs, signs)
print(f"\ntests_run: {run}\ntests_failed: {failed}")
sys.exit(1 if failed else 0)

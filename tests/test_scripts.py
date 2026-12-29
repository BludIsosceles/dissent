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
    for quote in (before, after[:3]):
        case(f"{quote} beside a plus between two such words in {script}, as in English with spaces", ASK(quote, f"{before}+{after}") == "found", ASK(quote, f"{before}+{after}"))
    for quote, page in (("5", f"{before}5${after}"), ("5", f"{before}$5{after}"), ("20", f"{before}20\u00b0{after}"), ("5", f"{before}+5{after}"), (before, f"{before}/{after}"), (after[:3], f"{before}a/{after}"), (before + "a", f"{before}a$5"), ("b" + after[:2], f"a+b{after}")):
        case(f"{quote} on {page} is in doubt", ASK(quote, page) == "in doubt", ASK(quote, page))
    words = f"{before[:-1]}k\u00b7m{after}\u3002{before}\u00b7{after}\u00b7{before}\u3002{before}\u00b7n{after}\u30025\u00b73{after}" if before[-1:].isalnum() else ""
    said = words and [ASK(q, words) for q in (after + "\u00b7" + before, f"\u00b7{after}", f"{before}\u00b7{after}", after[-3:] + "\u00b7", before + "\u3002", "m" + after, before[:-1] + "k", "3" + after)]
    case(f"a dot between two such letters stands for a space in {script}, and between two others it does not", not words or said == ["found"] * 5 + ["in doubt"] * 2 + ["accused"], said)
    said = [ASK(q, f"{before}{w}{after}\u3002") for w, two in (("m\u00b7", (before + "m", after)), ("\u00b7m", (before, "m" + after))) for q in two]
    case(f"and so it does where a Latin letter stands on one side of it, in {script}", said == ["found"] * 4, said)
    case(f"a letter before #5 in {script}", ASK(before, f"{before}#5{after}\u3002") == "found", ASK(before, f"{before}#5{after}\u3002"))
for sign in "\u3001\u3002\u3008\u300a\u300c\u300e\u3010\u3014\uff08\uff0c\uff1a\uff1b":
    case(f"\u00d7400 behind {sign}, and no \u00d7400 of 3\u00d7400 there", [ASK("\u00d7400", f"\u8bf4{sign}{n}\u00d7400\u500d\u7684") for n in ("", "3")] == ["found", "in doubt"], ASK("\u00d7400", f"\u8bf4{sign}\u00d7400\u500d\u7684"))
case("US$5 behind such a letter is five dollars", ASK("$5", "这本书价US$5的") == "found")
for c in "\u0e01\u0e2f\u0e46\u0e81\u0ede\u1000\u1050\u1061\u109a\u109d\u1780\u17b6\u17d7\u17dc\u17dd\u3005\u3006\u3041\u309d\u309f\u30a2\u30fc\u30fe\u3400\u4e00\ufa11\uac00\U00020000\u314b\u1100\u3105\u31a0\u31f7\ua9e0\ua9fa\u1b05\u1bc0\u3031\u303b\ua000\ua984\uaa00\uaa40\uaa60\uaa7a\uaa80\uaadb\u1950\u1980\u1a20\u1aa7":      # one of each part of the list
    c = "\u1780" + c if unicodedata.combining(c) else c
    words = f"这个{c}10<sup>6</sup>{c}在2<sup>n</sup>{c}这里20°{c}说{c}×5的"
    said = [ASK(q, words) for q in (f"{c}10⁶", f"10⁶{c}", f"在2ⁿ{c}", f"20°{c}", "×5")] + [ASK("10⁶", words)]
    case(f"a number beside U+{ord(c[-1]):04X}", said == ["found"] * 6, said)
for name, want, quote, page in (("a word raised behind a number, before such a letter", "found", "5th大道", "第5<sup>th</sup>大道在"), ("a letter raised before two of another script", "accused", "2人x的", "这里2<sup>人</sup>x的在"), ("and before one of them, which is a part of it", "accused", "10ᴺ", "这里10<sup>N</sup>x的在"),
                                ("the end of a number with its thousands parted", "in doubt", "000个", "约为10 000个在"), ("the beginning of one", "in doubt", "约为10", "约为10 000个在"), ("the whole of it", "found", "10 000个", "约为10 000个在"),
                                ("a minus between a power and such a letter is a tie", "in doubt", "10⁶", "这里10<sup>6</sup>-个在"), ("and between a number and one", "in doubt", "是5", "这里是5-个在"), ("a power told flat", "accused", "是2N", "这里是2<sup>N</sup>在"),
                                ("times, and a power told flat", "accused", "nx2n个", "值是nx2<sup>n</sup>个"), ("no name before a raised letter of these", "accused", "CD4人", "这里CD4<sup>人</sup>在"), ("a circle that begins a line is no zero before a number", "found", "10⁶在", "〇10<sup>6</sup>在这"), ("and none in x beside one", "accused", "x2-3的", "是x2<sup>-3</sup>的"), ("nor behind two", "accused", "x2-3的", "值是x2<sup>-3</sup>的")):
    case(f"{name}: {quote} on {page}", ASK(quote, page) == want, ASK(quote, page))
# What the readers of the commit before this one found: a letter of these scripts was still taken for a part of what stands beside it
for script, (before, after) in SCRIPTS.items():
    for a, b in "\u201c\u201d", "\u2018\u2019", '""', "\'\'":
        for thing in ("T", "t", "S", "re", "m"):                                 # as in can't, it's and we're
            words = f"{before}{a}{thing}{b}{after}\u3002"; said = [ASK(q, words) for q in (before, before[-3:], f"{a}{thing}{b}{after[:4]}", after[:3], thing)]
            case(f"the words beside {a}{thing}{b} in {script}", said == ["found"] * 5, said)
        case(f"the words in {a}\u2026{b} before a t in {script}", ASK(after[:3], f"{a}{after[:3]}{b}t") == "found", ASK(after[:3], f"{a}{after[:3]}{b}t"))
    for copy, page in (("10\u00bd", "10<sup>1/2</sup>"), ("x2+1", "x<sup>2+1</sup>"), ("102", "10<sup>2</sup>"), ("2n+1", "2<sup>n+1</sup>"), ("x", "x<sup>2</sup>"), ("x", "x\u00b2"), ("C#", "C#m")):
        said = [ASK(q, f"{before}{page}{after}\u3002") for q in (copy, before[-3:] + copy, before + copy)]
        case(f"{copy} is not all that {page} says in {script}", "found" not in said, said)
    for copy, page in (("2\u20133", "2--3"), ("5\u33a1", "5\u33a1"), ("5\u33a1", "\uff15\u33a1"), ("\u22125", "\u22125"), ("\u22125\u00b0C", "\u22125\u00b0C"), ("\u221a2", "\u221a2"), ("<5", "&lt;5"), ("5*", "5*")):
        words = f"{before}{page}{after}\u3002"; said = [ASK(q, words) for q in (before, before[-3:] + copy, copy + after[:3], after[:3])]
        case(f"{copy} and the words beside it in {script}, on {page}", said == ["found"] * 4, said)
# A space there says nothing: some type it, and others do not
for script, (before, after) in SCRIPTS.items():
    for thing, copy, other in (("10<sup>6</sup>", "10\u2076", "10\u2077"), ("5%", "5%", "6%"), ("CD4<sup>+</sup>", "CD4\u207a", "CD8\u207a"), ("DNA", "DNA", "RNA"), ("\u201cT\u201d", "\u201cT\u201d", "\u201cB\u201d"), ("x<sup>2</sup>", "x\u00b2", "x\u00b3"),
                               ("20\u00b0", "20\u00b0", "30\u00b0"), ("\u22125\u00b0C", "\u22125\u00b0C", "\u22126\u00b0C"), ("$5", "$5", "$6"), ("10 000", "10 000", "10 001"), ("CO<sub>2</sub>", "CO\u2082", "CO\u2083")):
        said = {(a, b): ASK(before + b + copy + b + after, before + a + thing + a + after + "\u3002") for a in ("", " ", "\u00a0", "\u2009", "\u3000", "\n", "<wbr>", "<b></b>") for b in ("", " ", "\u00a0")}
        case(f"{copy} with a space before and behind it and without, on the page and in the copy, in {script}", set(said.values()) == {"found"}, said)
        said = {(a, b): ASK(before + b + other + b + after, before + a + thing + a + after + "\u3002") for a in ("", " ") for b in ("", " ")}
        case(f"and {other} is not {copy} there", set(said.values()) == {"accused"}, said)
# A mark of a note between two such letters: the sentence goes on as if it were not there, as an encyclopedia has it on every page
for script, (before, after) in SCRIPTS.items():
    for mark in ("<sup>[1]</sup>", '<sup class="reference"><a href="#n1">[1]</a></sup>', "<sup>[1]</sup><sup>[2]</sup>", "<sup>*</sup>", '<a href="#fn12">12</a>', '<a href="#fn12">[12]</a>', "[4],[5]"):
        said = [ASK(before + after, before + mark + after + "\u3002"), ASK(before + "2019" + after, before + "2019" + mark + after + "\u3002") if "<a" in mark or "[" in mark else "found"]
        case(f"the sentence goes on over {mark} in {script}", said == ["found"] * 2, said)
        said = ASK(before + after[1:], before + mark + after + "\u3002"); case(f"and one without its first letter behind {mark} is another one", said == "accused", said)
for name, quote, page in (("a raised figure behind a space", "\u6cd52^6\u5f00", "\u6cd52 \u2076\u5f00\u95f4"), ("a raised one behind a space, in a tag", "\u6cd510\u2076\u5f00", "\u6cd510 <sup>6</sup>\u5f00\u95f4"), ("a Thai unit", "5 \u0e01\u0e34\u0e42\u0e25\u0e40\u0e21\u0e15\u0e23\u00b2", "\u0e40\u0e23\u0e325 \u0e01\u0e34\u0e42\u0e25\u0e40\u0e21\u0e15\u0e23<sup>2</sup>\u0e41\u0e25\u0e30"), ("a raised minus and a space", "\u6cd52\u207b\u2076\u5f00", "\u6cd52\u207b 6\u5f00\u95f4"),
                          ("a space in the tag", "\u6cd510\u2076\u5f00", "\u6cd510<sup> 6</sup>\u5f00\u95f4"), ("two marks with a space between them", "\u4eac\u5e02\u662f\u4e2d\u56fd", "\u4eac\u5e02<sup>[1]</sup> <sup>[2]</sup>\u662f\u4e2d\u56fd")):
    case(f"{name}: {quote} on {page}", ASK(quote, page) == "found", ASK(quote, page))
for mark in ("<sup>1</sup>", "<sup>(1)</sup>", "<sup>2</sup>", "\u00b2"):      # 5\u7c73<sup>2</sup> is no 5\u7c73: a bare figure raised there may be a unit's
    case(f"a bare {mark} behind such a letter is asked about", ASK("\u67095\u7c73\u7684", f"\u8fd9\u67095\u7c73{mark}\u7684\u5730") == "in doubt", ASK("\u67095\u7c73\u7684", f"\u8fd9\u67095\u7c73{mark}\u7684\u5730"))
for script, (before, after) in SCRIPTS.items():                                 # and what is raised or lowered on such a letter stands on it, however it is set
    for mark, form in (("\u00b2", "<sup>2</sup>"), ("\u00b3", "<sup>3</sup>"), ("\u207f", "<sup>n</sup>"), ("\u2082", "<sub>2</sub>"), ("\u2099", "<sub>n</sub>"), ("\u02e3", "<sup>x</sup>"), ("\u207b\u00b9", "<sup>\u22121</sup>")):
        unit = after[:1]; words = [f"{before} 5 {unit}{x}{after}\u3002" for x in (mark, form)]
        said = [ASK(f"{before[-3:]}5 {unit}{after[:3]}", w) for w in words]; case(f"5 {unit} is not 5 {unit}{mark} in {script}, typed or set in a tag", "found" not in said, said)
        said = [ASK(f"{before[-3:]}5 {unit}{mark}{after[:3]}", w) for w in words]; case(f"and 5 {unit}{mark} is", said == ["found"] * 2, said)
# Who quotes in Markdown sets its signs right against such a letter, and Markdown shows the word there in bold; between Latin letters it is asked about no more than before
for script, (before, after) in SCRIPTS.items():
    for mark in ("*", "**", "***"):
        for word, page in ((before[-2:], before[-2:]), ("Python", "Python"), ("5", "5"), ("10^6", "10<sup>6</sup>"), ("$10^6$", "10<sup>6</sup>")):
            said = [ASK(x, f"{before}\u3002{after}{page}{after}\u3002") for x in (f"{mark}{word}{mark}{after}", f"{after}{mark}{word}{mark}", f"{after}{mark}{word}{mark}{after}")]
            case(f"{mark}{word}{mark} beside {script}", said == ["found"] * 3, said)
        said = [ASK(f"{after}{mark}5{mark}{after}", f"{before}{after}{x}{after}\u3002") for x in ("15", "50", "5.5")]; case(f"{mark}5{mark} is another number than 15, 50 or 5.5 in {script}", "found" not in said, said)
case("signs of a product are no Markdown", [ASK("\u957f*\u5bbd*\u9ad8", x) for x in ("\u957f*\u5bbd*\u9ad8\u7684\u79ef", "\u957f\u00d7\u5bbd\u00d7\u9ad8\u7684\u79ef")] == ["found", "accused"] and ASK("\u57282*3*4\u4e2d", "\u5728234\u4e2d\u7684") == "accused", "")
for script, (before, after) in SCRIPTS.items():                                 # a charge and the letter behind it, typed, in TeX and in a tag
    pages = [f"{before}SO{x}{after}\u3002" for x in ("<sub>4</sub><sup>2\u2212</sup>", "<sub>4</sub><sup>2</sup>\u2212", "<sub>4</sub><sup>2</sup><sup>\u2212</sup>", "\u2084\u00b2\u207b")]
    for x in ("SO4^2-", "SO\u2084\u00b2-", "SO\u2084\u00b2\u207b", "$SO_4^{2-}$", r"$\mathrm{SO_4^{2-}}$"):
        said = [ASK(before + x + after, page) for page in pages]; case(f"{x} between letters in {script}", said == ["found"] * 4, said)
# What is raised in the quotation and lowered on the page is asked about there as in English, and the word it stands on is a word of its own
for script, (before, after) in SCRIPTS.items():
    for up, low in (("x^2", "x<sub>2</sub>"), ("$x_2$", "x\u00b2"), ("x^\u221e", "x<sub>\u221e</sub>"), ("x^*", "x<sub>*</sub>"), ("x^\u2020", "x<sub>\u2020</sub>"), ("x^+", "x<sub>+</sub>"), ("x^n", "x<sub>n</sub>")):
        said = [ASK(before + up + after, f"{before}{low}{after}\u3002"), ASK(f"\u670937^oC{after}{up}{before}", f"\u670937 \u00b0C{after}{low}{before}\u3002")]
        case(f"{up} on {low} in {script}", said == ["in doubt"] * 2, said)
    said = [ASK(f"{before}{x}{after}", f"{before}{y}{after}\u3002") for x, y in (("-(x + 1)", "\u2212(x + 1)"), ("-\u221a2", "\u2212\u221a2"), ("-|x|", "\u2212|x|"), ("-5", "\u22125"), ("-0.5%", "\u22120.5%"), ("B\u266d", "B\u266d"), ("0^-", "0<sup>-</sup>"), ("Cl^-", "Cl<sup>\u2212</sup>"))]
    said += [ASK(before + "B\u266d", f"{before}B\u266d{after}\u3002")]; case(f"a minus sign, a flat and a charge in {script}", said == ["found"] * 9, said)
    said = [ASK(f"{before}{x}{after}", f"{before}{y}{after}\u3002") for x, y in (("2^2^2n", "2<sup>2<sup>2<sup>n</sup></sup></sup>"), ("10^2n", "10<sup>2<sup>n</sup></sup>"), ("(x + 1)", "\u2212(x + 2)"), ("B\u266d", "B"), ("B\u266d", "B\u266f"))]
    case(f"other formulas and another tone in {script}", said == ["accused"] * 5, said)
for script, (before, after) in SCRIPTS.items():                                 # nor does a space say there whether a raised figure before an element is its mass number or a note's mark
    for name, number in (("He", "4"), ("C", "14"), ("Po", "210")):
        long = after + before + after; page = f"{long}<sup>{number}</sup>{name}{before}\u3002"
        said = [ASK(long + name + before, page), ASK(f"{long}<sup>{number}</sup>{name}{before}", page), ASK(f"{long}^{number}{name}{before}", page), ASK(f"{long}{name}{before}", page.replace(f">{number}<", f">[{number}]<"))]
        case(f"{number} before {name} in {script}", said == ["in doubt", "found", "found", "found"], said)
    said = [ASK(f"{before}{x}", f"{before}{y}{after}\u3002") for x, y in (("p53+", "p53+/-"), ("p53\u207a", "p53+/-"), ("p53-", "p53-/-"), ("p53\u207b", "p53<sup>\u2212/\u2212</sup>"), ("p53+", "p53<sup>+/\u2212</sup>"))]
    case(f"half a genotype is not found in {script}", "found" not in said, said)
    said = [ASK(f"{before}{x}{after}", f"{before}{y}{after}\u3002") for x, y in (("p53+/-", "p53+/-"), ("p53-/-", "p53<sup>\u2212/\u2212</sup>"), ("p53^{+/-}", "p53<sup>+/\u2212</sup>"), ("$W^{\\pm}$", "W<sup>\u00b1</sup>"), ("5^{\u2020}", "5<sup>\u2020</sup>"), ("x^\u2299", "x<sup>\u2299</sup>"))]
    case(f"a whole one is, and a sign by itself, in {script}", said == ["found"] * 6, said)
    said = [ASK(f"{before}{x}{after}", f"{before}{y}{after}\u3002") for x, y in (("2^(n)", "2<sup>n</sup>"), ("2^(n+1),", "2<sup>(n+1)</sup>,<sup>7</sup>"), ("10.", "10.\u2074"), ("2019,", '2019,<sup><a href="#B2">2</a></sup>'), ("(x + 1)", "(x + 1)"), ("[4]", "[4]"), ("", "[4]"), ("", "[4],[5]"))]
    case(f"behind a bracket, a stop and a note in {script}", said == ["found"] * 8, said)
    said = [ASK(f"{before}{x}{after[:-1]}", f"{before}{y}{after}\u3002") for x, y in ((f"{after}[2]", f"[1]{after}[2]"), (f"{after}2", f"<sup>1</sup>{after}<sup>2</sup>"), (f"{after}[3]", f"[1]{after}[2]"), (f"{after}2^m", f"<sup>2</sup>{after}2<sup>k</sup>"))]
    case(f"one of two notes, and it stops within the words behind it, in {script}", said[0] == "found" and said[1] in ("found", "in doubt") and said[2:] == ["accused", "accused"], said)      # a bare 2 behind a word is in doubt in English too
    said = ASK(f"{before}&lt;b&gt;{after}", f"{before}&amp;lt;b&amp;gt;{after}\u3002")
    case(f"a tag that the page shows by its name in {script}", said == "found", said)
    said = [ASK(f"{before}{x}(x + 1){after}", f"{before}{y}(x + 1){after}\u3002") for x in "-\u2010\u2011\u2012\u2013\u2212" for y in "-\u2010\u2011\u2012\u2013\u2212"]
    case(f"a minus before a bracket, however it is typed, in {script}", said == ["found"] * 36, said)
# A line ends in a page's source, or a space stands there, between two Chinese characters or kana, or beside their stops: it says nothing. In Korean and Thai it does
for c in "\u3005\u3006\u3031\u303b\u3041\u3096\u309d\u30a2\u30fc\u3105\u31a0\u31f7\u3400\u4e00\ufa11\U00020000":
    for a, b in ((c, c), ("\u4eba", c), (c, "\u4eba"), (c, "\uff0c\u4eba"), ("\u4eba\u3002", c), ("\u4eba\uff0c", c), (c, "\uff08\u4eba\uff09"), ("\u300c", c), (c, "\u300d"), ("\u3010", c), (c, "\u3011"), (c, "\u3001\u4eba"), ("\u4eba\uff1a", c), (c, "\uff1b\u4eba")):
        said = {gap: [ASK(f"\u8fd9{a}{b}\u5728", f"\u6211\u8bf4\u8fd9{a}{gap}{b}\u5728\u8fd9\u91cc"), ASK(f"\u8fd9{a} {b}\u5728", f"\u6211\u8bf4\u8fd9{a}{gap}{b}\u5728\u8fd9\u91cc")] for gap in ("", " ", "\n", "\n    ", "\u3000")}
        case(f"a gap between {a} and {b} says nothing", all(x == ["found"] * 2 for x in said.values()), said)
for quote, page in (("\uc6b0\ub9ac\uac00\ubcf4\uae30\uc5d0", "\uc6b0\ub9ac\uac00 \ubcf4\uae30\uc5d0 \uadf8"), ("\u0e40\u0e23\u0e32\u0e40\u0e2b\u0e47\u0e19", "\u0e40\u0e23\u0e32 \u0e40\u0e2b\u0e47\u0e19\u0e27\u0e48\u0e32"), ("53\u4e2a", "\u67095 3\u4e2a"), ("\u670953\u4e2a", "\u67095 3\u4e2a")):
    case(f"but the space in {page} counts", ASK(quote, page) == "accused", ASK(quote, page))
# Every sign that such a letter may stand beside: a space there says nothing, whoever types it
WRITTEN = {"<": "&lt;", ">": "&gt;"}
for script, (before, after) in SCRIPTS.items():
    for sign in "$\u20ac\u00ab\u2039\u00d7\u2715\u2a2f\u2212+#@*\u00b0\u221a\u00b1\u221e\u00a7<>~\u2248\u2264\u2265|{":
        said = [ASK(q, page) for x in ("", "5") for page in (f"{before}{WRITTEN.get(sign, sign)}{x}{after}\u3002",) for q in (f"{before} {sign}{x}{after[:3]}", f"{before}{sign}{x}{after[:3]}")]
        case(f"{sign} behind a letter in {script}, with a space before it and without", said == ["found"] * 4, said)
    for sign in "$\u20ac\u00bb\u203a\u00d7\u2715\u2a2f\u2212+#*\u00b0%\u2030\u221e\u266d\u266e\u266f|\u00a7\u00b1\u00b6\u2020\u2021\u2213\u2296\u2299\u22a4\u22a5\u22c6\u2609":
        said = [ASK(q, f"{before}{sign}{after}\u3002") for q in (f"{before}{sign} {after[:3]}", f"{before}{sign}{after[:3]}")]
        case(f"{sign} before a letter in {script}, with a space behind it and without", said == ["found"] * 2, said)
    for sign in ("\u00b2-", "\u00b3-", "\u00b9-", "\u2070-", "\u2075-", "2^-", "x}", "\u208b"):
        said = [ASK(q, f"{before}x{sign}{after}\u3002") for q in (after[:3], after)]; case(f"the words behind x{sign} in {script}", said == ["found"] * 2, said)
    case(f"but those behind 10\u2076- are asked about in {script}", ASK(after[:3], f"{before}10\u2076-{after}\u3002") == "in doubt", ASK(after[:3], f"{before}10\u2076-{after}\u3002"))
    for sign in ("%", "[", "{", "~", "|", "\u2016", "\u2202", "\u2207", "\u221a", "\u221b", "\u221e", "\u222b", "\u2248", "\u27e8"):
        said = [ASK(q, f"{before}-{sign}5{after}\u3002") for q in (f"-{sign}5", f"{before} -{sign}5{after[:3]}")]; case(f"a minus before {sign} in {script}", said == ["found"] * 2, said)
    for stop in ",.:;!?)":
        said = [ASK(q, f"{before}{stop}{after}\u3002") for q in (f"{before}{stop} {after[:3]}", f"{before}{stop}{after[:3]}")]
        case(f"{stop} before a letter in {script}, with a space behind it and without", said == [said[0], "found"] and (said[0] == "found" or stop == ";"), said)      # behind a semicolon a space counts in Korean and Thai: it ends &lt; too
    said = [ASK(f"{before}{after}[2]{after[:2]}", f"{before}[1]{after}[2]{after}\u3002"), ASK(f"{before}{after}2{after[:2]}", f"{before}<sup>1</sup>{after}<sup>2</sup>{after}\u3002")]
    case(f"the second of two notes, and two letters behind it, in {script}", said[0] == "found" and said[1] != "accused", said)
case("but in Latin letters it may not stop there", ASK("the US and UK[2] sa", "so the US<sup>[1]</sup> and UK<sup>[2]</sup> said that") != "found")
for c in "\u314b\u3131\ua9cf":
    said = [ASK(c + c, f"\uadf8 {c}<sup>[1]</sup>{c} \uac12"), ASK("10^6", f"\uadf8 {c}10<sup>6</sup>{c} \uac12"), ASK(f"{c}5", f"\uadf8 {c} 5 {c} \uac12")]; case(f"U+{ord(c):04X} is one of these letters, before a tag is read too", said == ["found"] * 3, said)
for page, copy in (("\u7ea6\u4e3a.5\u4e2a\u5de6", "\u7ea6\u4e3a .5\u4e2a\u5de6"), ("\u8bf4(x)\u4e2a\u5de6", "\u8bf4(x) \u4e2a\u5de6"), ("\u8bf4\u3014 \u4eba \u3015\u4e2a", "\u8bf4\u3014\u4eba\u3015\u4e2a"), ("\u8bf4\u3016\u4eba\u3017\u4e2a", "\u8bf4\u3016 \u4eba\u3017 \u4e2a")):
    said = [ASK(copy, page + "\u53f3\u7684"), ASK(page, copy + "\u53f3\u7684")]; case(f"{copy} is {page}", said == ["found"] * 2, said)
for quote, page in (("\uac12\uc740 5**0**\uc774", "\uac12\uc740 50\uc774\ub2e4"), ("\u7ea6\u4e3a**b**a\u4e2a", "\u7ea6\u4e3aba\u4e2a\u5de6"), ("the n*m*k is", "so the nmk is here"), ("a**b** is", "so ab is here")):
    case(f"no bold inside a word or a number: {quote} on {page}", ASK(quote, page) == "accused", ASK(quote, page))
# What English says of a text with spaces, each of these says of the same text without them
for script, (before, after) in SCRIPTS.items():
    b, z = before, after[:3]
    for typed, shown in (("x > 0", "x &gt; 0"), ("-5", "-5"), ("5\\%", "5%"), ("\\ge 5", "\u2265 5"), ("f(x) = ax + b", "f(x) = ax + b"), ("\\alpha", "\u03b1"), ("10^{-6}", "10<sup>-6</sup>"), ("x_1", "x<sub>1</sub>"), ("|x|", "|x|"), ("\\{a\\}", "{a}"), ("p < 0.05", "p &lt; 0.05")):
        said = [ASK(f"{b}{g}${typed}${g}{z}", f"{b}{h}{shown}{h}{after}\u3002") for g in ("", " ") for h in ("", " ")]
        case(f"${typed}$ in {script}, with spaces and without", said == ["found"] * 4, said)
    said = [ASK(f"{b}{g}-(x + 1){z}", f"{b}{h}- (x + 1){after}\u3002") for g in ("", " ") for h in ("", " ")]
    case(f"a dash and another space before a bracket is asked about in {script}", "accused" not in said, said)
    for what, quote, page, want in (
            ("10 alone, of a linked 10\u2076", f"10{z}", f'{b}<a href="#Mass">10<sup>6</sup></a>{after}', "accused"),
            ("$Y_2$ on Y2, a raised one elsewhere", f"$Y_2$ {z}", f"{b}Y2 {after}, {b}x<b>Y</b><sup>2</sup> {after}", "found"),
            ("$Y_2$ on Y2, a raised one elsewhere, no space", f"$Y_2${z}", f"{b}Y2{after},{b}x<b>Y</b><sup>2</sup>{after}", "found"),
            ("$x_2$ on max\u2082, a raised one elsewhere", f"$x_2${z}", f"{b}max\u2082{after},{b}x\u00b2{after}", "in doubt"),
            ("$x_2$ on x\u2082b, a raised one elsewhere", f"{b}$x_2$", f"{after}{b}x\u2082b,{after}{b}x\u00b2{after}", "in doubt"),
            ("$R^2$ of a lowered one, a sign before it", f"{b}37^oC{z}$x_2${z}", f"{b}37<sup>o</sup>C{z}x\u00b2{after}", "in doubt"),
            ("x^- on x -", f"x^-{z}", f"{b}x - {after}\u3002{b}x{after}\u3002", "found"),
            ("10(-6) of a raised one", f"{b}10(-6){z}", f"{b}10<sup>-6</sup>{after}", "in doubt"),
            ("2(1/2) of a raised one", f"{b}2(1/2){z}", f"{b}2<sup>(1/2)</sup>{after}", "in doubt")):
        case(f"{what}, in {script}", ASK(quote, page + "\u3002") == want, ASK(quote, page + "\u3002"))
# Behind a stop, and beside a bracket or a stop of theirs, a space says nothing whatever follows; a page's source breaks its lines there
for script, (before, after) in SCRIPTS.items():
    b, z = before, after[:3]
    for full, half in (("\uff0c", ","), ("\uff1a", ":"), ("\uff1b", ";"), ("\uff01", "!"), ("\uff1f", "?")):
        for thing in ("2014", "T\u7ec6\u80de", "\u201cT cell\u201d", "\u201c5\u201d", "(x)", "$5"):
            said = [ASK(f"{b}{t}{thing}{z}", f"{b}{p}{thing}{after}\u3002") for t in (full, half, half + " ") for p in (full, half, full + "\n   ", half + " ")]
            case(f"{thing} behind {half} in {script}, however it is typed", said == ["found"] * 12, said)
    for stop in "\u3001\u3002\u300b\u300d\u300f\u3011\u3009\u3015":
        said = [ASK(f"{b}{t}{thing}{z}", f"{b}{p}{thing}{after}\u3002") for thing in ("2014", "T\u7ec6\u80de", "\u201cT cell\u201d", "(x)") for t in (stop, stop + " ") for p in (stop, stop + "\n   ")]
        case(f"a figure, a name, a quotation or a bracket behind {stop} in {script}", said == ["found"] * 16, said)
    for bracket in "\u300c\u300e\u300a\u3008\u3010\u3014":
        said = [ASK(f"{b}NHK{t}{bracket}{z}", f"{b}NHK{p}{bracket}{after}\u3002") for t in ("", " ") for p in ("", " ", "\n   ")]; case(f"NHK before {bracket} in {script}", said == ["found"] * 6, said)
    said = [ASK(f"{b}{x}{z}", f"{b}{y}{after}\u3002") for x, y in (("\uff0c2014", "\uff0c2015"), (", 2014", "\uff0c20145"), ("\uff1a\u201cT\u201d", "\uff1a\u201cS\u201d"), (",2014", ".2014"), ("\u3002201", "\u30022014"))]
    case(f"but no other figure, name or stop in {script}", said == ["accused"] * 5, said)
    for one in "\u207b":
        said = [ASK(f"{b[-3:]} {one}{after[:1]}", f"{b}{one}{after}\u3002"), ASK(f"{b[-3:]}{one}{after[:1]}", f"{b}{one}{after}\u3002")]; case(f"{one} between two letters in {script}", said == ["found"] * 2, said)
    said = [ASK(f"{x}{z}", f"{b}{k}{x}{after}\u3002") for k, x in (("<sup>4</sup>", "x"), ("<sup>m</sup>", "C"), ("<sup>n</sup>", "He"))]; case(f"only a figure before a symbol may be a mass number in {script}", said == [said[0]] * 3 and said[0] != "accused" and (said[0] == "found" or script == "Korean"), said)      # \uac12\uc740 may be a unit
# What stands beside a number, a formula or a quotation: answered as the same text is in English
CORES = ["1000", "10<sup>6</sup>", ".5", "1.5", "Hg", "SO\u2084\u00b2\u207b", "Hg<sub>2</sub><sup>2+</sup>", "Hg\u2082\u00b2\u207a", "x<sub>2</sub><sup>2</sup>", "2<sup>n</sup>", "-5", "$5", "\u201cT\u201d", "(5)"]
BESIDE = ["", "\u2460", "\u2776", "\u2081", "\u2099", "\u1d43", "\u00b9", "\u207b", "<sup>1</sup>", "<sub>1</sub>", "<sup>[1]</sup>"]
typed = lambda c: {re.sub("<.*?>", "", c), re.sub("<sup>(.*?)</sup>", r"^\1", re.sub("<sub>(.*?)</sub>", r"_\1", c)), re.sub("<sup>(.*?)</sup>", lambda m: m[1].translate(str.maketrans("62+n", "\u2076\u00b2\u207a\u207f")), re.sub("<sub>2</sub>", "\u2082", c))}
twins = [(q, p, ASK(f"some {q} of", f"many said some {p} of these.")) for c in CORES for m in BESIDE for q, p in [(q, p) for f in sorted(typed(c)) for p in (m + c, c + m) for q in ([f] if "<" in m else [f, m + f if p[:1] != c[:1] or p == m + c else f + m])]]
for n, (script, (before, after)) in enumerate(SCRIPTS.items()):                # each script a share of them, and all the ones that a rule of its own is for
    said = [(q, p, english, here) for i, (q, p, english) in enumerate(twins) if (i % len(SCRIPTS) == n or q in ("(5)", ".5") or q == p == "Hg\u2082\u00b2\u207a") and (here := ASK(before[-3:] + q + after[:3], f"{before}{p}{after}\u3002")) != english and "found" in (here, english)]
    worse = [x for x in said if "accused" in x[2:]]
    case(f"beside a sign as in English, in {script}", not worse and len(said) <= 20, (len(twins), len(said), worse[:6], said[:4]))
said = [ASK(q, p) for q, p in ((",2014 of", "he said, 2014 of them"), (")5 of", "he (said) 5 of them"), (";the cells", "in it; the cells of"), (":\u201cgood\u201d of", "he said: \u201cgood\u201d of it"))]
case("and in English a stop and its space are two things", said == ["accused"] * 4, said)
for script, (before, after) in SCRIPTS.items():                                # one place says it as it stands, another sets the bracket against a name
    said = [ASK(f")2014{after[:3]}", f"{before}{a})2014{after}, {before}{b})2014{after}\u3002") for a, b in (("GDP", ""), ("", "GDP"))]; case(f"what is found goes before what is in doubt in {script}", said == ["found"] * 2, said)
# A run of such letters and then a stop and a note's mark: no pattern may try each letter two ways, for then each letter more doubles the time
import time
for script, (before, after) in SCRIPTS.items():
    page, start = f"{(before * 9)[:21]}\uff0c<sup>1</sup>{after}\u3002" * 60, time.process_time(); said = ASK(f"{before}9{after}", page); took = time.process_time() - start
    case(f"a page of 60 notes is read in no time in {script}", took < 2 and said == "accused", (said, round(took, 1)))
# A sign that is not the page's, or is left out; and the spaces that French sets inside its quotation marks
for script, (before, after) in SCRIPTS.items():
    z = after[:3]
    said = [ASK(f"{before}5{z}", f"{before}5{c}{after}\u3002") for c in "^\uff3e"] + [ASK(f"5{c}", f"{before}5{c}{after}\u3002") for c in "^\uff3e"]
    case(f"5^ and 5\uff3e in {script}", "found" not in said[:2] and said[2:] == ["found"] * 2, said)
    said = [ASK(q, f"{before}{o}{g}5{g}{c}{after}\u3002") for o, c in ("\u00ab\u00bb", "\u2039\u203a") for g in ("", " ") for q in (f"{o}{g}5", f"5{g}{c}", f"{o}{g}5{g}{c}{z}", f"{before}{o}{g}5{g}{c}", f"{before} {o}{g}5{g}{c} {z}")]
    case(f"\u00ab 5 \u00bb and \u2039 5 \u203a in {script}", said == ["found"] * 20, said)
# One that begins with the stop does not say what stood before it
for script, (before, after) in SCRIPTS.items():
    z = after[:3]
    for stop, page in ((",", "\uff0c"), ("\uff0c", "\uff0c"), ("\uff1a", "\uff1a"), (":", "\uff1a"), (")", ")"), ("\uff09", "\uff09"), ("]", "]"), ("\uff1b", "\uff1b"), ("!", "\uff01"), ("\uff01", "\uff01"), (";", ";"), ("?", "?"), ("\uff1f", "\uff1f"), ("\uff3d", "\uff3d")):
        said = [ASK(f"{stop}{t}2014{z}{end}", f"{b}{page}2014{after}\u3002") for b in (before, before + "GDP") for t in ("", " ") for end in ("", "\u3001")]
        case(f"a quotation that begins with {stop} in {script}", said[:4] == ["found", "in doubt"] * 2 and (stop in ")\uff09]\uff3d" or said[4:6] == ["found", "in doubt"]), said)      # GDP, 2014 and GDP,2014 are two, as in English
    said = [ASK(f"{a}2014{z}", f"{before}{b}2014{after}\u3002") for a, b in (("\uff0c", "\u3002"), ("\uff1a", "\uff0c"), (")", "]"), ("\uff0c", "."))]; case(f"but the stop is the page's in {script}", said == ["accused"] * 4, said)
for page, copy in (("\u8bf4[\u4eba]\u4e2a", "\u8bf4 [\u4eba] \u4e2a"), ("\u8bf4]5\u4e2a", "\u8bf4] 5\u4e2a"), ("\u8bf4]x\u4e2a", "\u8bf4] x\u4e2a"), ("\u8bf4;\u4eba\u4e2a", "\u8bf4; \u4eba\u4e2a")) + tuple((f"\u8bf4{c}\u3001\u4eba\u4e2a", f"\u8bf4{c} \u3001\u4eba\u4e2a") for c in ",.:!?)"):
    said = [ASK(copy, page + "\u53f3\u7684"), ASK(page, copy + "\u53f3\u7684")]; case(f"{copy} is {page}, too", said == ["found"] * 2, said)
for quote, page, want in (("the man said,2014", "the man said, 2014 of it", "accused"), ("the man said:\u201cT\u201d", "the man said: \u201cT\u201d of it", "accused"), ("the gasCO He", "the gasCO<sup>210</sup>He of it", "found")):
    case(f"as before in English: {quote} on {page}", ASK(quote, page) == want, ASK(quote, page))
# The space is told by what stands on its two sides, so that a piece of a text stays a piece of it; and a text without such letters is left as it is
import random  # noqa: E402
R, odd = random.Random(7), []
MADE = [*"\u7684\u4eba\u304b\uac00\u0e01\u0e32\u1780", *"ab2T5x\u00e9\u0436", *" \u00a0,.;:!?()[]", *"\u201c\u201d\u2018\u2019\"'\u300c\u300d\u3001\u3002", *"-\u2212+\u00d7\u00b7\u00b0%$\u20ac#*@/&=<>~_^\u207a\u207b\u00b2\u2032"]
for _ in range(20000):
    text = "".join(R.choice(MADE) for _ in range(R.randint(2, 9))); i = R.randrange(len(text)); j = R.randint(i + 1, len(text))
    if re.match(r"[,;:!?)\]]", text[i:]) or re.match(r"(?:\d-|-)[\u0e01-\u9fff\uac00]", text[i:]):      # that one begins with a stop or inside a bracket, and is asked both ways, or inside a power
        continue
    if D._spaced_out(text[i:j]).strip() not in D._spaced_out(text):
        odd.append((text, text[i:j]))
case("a piece of a text is a piece of it with its spaces", not odd, odd[:5])
plain = "".join(chr(c) for c in range(0x20, 0x3000) if not re.match(f"[{D._UNSPACED}]", chr(c)))
case("a text without such letters is the same text", D._spaced_out(plain) is plain)
signs = [c for c in map(chr, range(0x110000)) if re.match(f"[{D._UNSPACED}]", c) and unicodedata.category(c)[0] in "NPSZ" and c != "\u3007"]
case("no sign and no figure is taken for a letter of these scripts: \u0e3f is money, and \u30fb a point", not signs, signs)
print(f"\ntests_run: {run}\ntests_failed: {failed}")
sys.exit(1 if failed else 0)

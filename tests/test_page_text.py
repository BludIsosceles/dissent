#!/usr/bin/env python3
"""What a page says against what a quotation says: figures, whole words, note marks,
characters (v0.10).

Up to v0.9 dissent

  * passed a changed number: 10<sup>6</sup> was read as 106, so a quotation saying
    "106" was VERBATIM on a page that says a million;
  * passed a word or a number cut short: "effective in most patients" was VERBATIM on a
    page that says "ineffective in most patients", and "a dose of 10" on one that says 102;
  * accused honest quotations: one that leaves out a footnote mark in the middle of a
    sentence, one with a non-breaking hyphen, one from a page with a soft hyphen or a
    ">" inside an attribute;
  * could be stalled: its time grew with the square of the page, minutes for half a megabyte.

Every row here is one of those, or a guard that keeps the repair from passing what it
should not. No network: the page is a string. Stdlib only.
"""
import contextlib
import io
import pathlib
import re
import subprocess
import sys
import unicodedata

root = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 \
    else pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root))
import dissent as D  # noqa: E402

run = failed = 0


def case(name, ok, detail=""):
    global run, failed
    run += 1
    if ok:
        print(f"  PASS  {name}")
    else:
        failed += 1
        print(f"  FAIL  {name}: {detail}")


FILLER = "<p>" + "Plain words of an ordinary page that a program can read. " * 60 + "</p>"


def served(body: bytes, ctype="text/html", charset="utf-8"):
    D.fetch_page = lambda url, timeout=30, retries=2: D.Fetched(200, body, ctype, charset, final_url=url)


def check(quote, html_, head=""):
    served(f"<html><head><title>T</title>{head}</head><body>{FILLER}<p>{html_}</p></body></html>".encode())
    return D.check_citation(D.Citation("third_party_analysis", "https://example.test/p", quote, "claim", 1))


def rows(title, want, *pairs, note=None):
    """Each (quotation, page) must get this verdict, and this note about how it was found."""
    for quote, page in pairs:
        c = check(quote, page)
        said = c.text_note or c.unreadable or ""
        case(f"{title}: {quote!r} on {page!r}", c.verdict == want and (note in said if note else not said),
             (c.verdict, said, c.near_miss))


NUMBER = "a number is not the same there"
NOTES = "found once the page's note marks are left out"
MARKS = "the page does not say that it is one"
DOUBT = "it may be a note mark, or part of the number or the name"
INSIDE = "only inside a longer word or number"
JOINED = "where one word ends and the next begins, the page does not say"
UNREAD = "this program cannot read it"
RAISED = "the page raises a fraction, a letter or two figures after a number, and does not say whether that is a part of the number"
SUM = "or what is raised is not told the same way (2^(n+1) and 2^n + 1)"
TIED = "a hyphen, a dash, a slash, a comma, an apostrophe or a sign (5%, $5, -5) stands right beside them"
LEVEL = "what the quotation raises there is lowered on it, or the other way round"

# Used in more than one of the sections below, each of which can be run by itself.
Z, Y = "z " * 40, " y" * 40
RINGS = (("①", "1"), ("⑳", "20"), ("⒈", "1."), ("⒛", "20."), ("⓪", "0"), ("㉑", "21"), ("㉟", "35"), ("㊱", "36"), ("㊿", "50"))


# ---------------------------------------------------------------- a changed number is not the page's
rows("power set flat", "NOT_VERBATIM",
     ("about 106 cells in all", "about 10<sup>6</sup> cells in all"),
     ("about 106 cells in all", "about 10⁶ cells in all"),
     ("about 106 cells in all", "about 10<sup> 6</sup> cells in all"),
     ("about 1.5 x 106 cells", "about 1.5 × 10<sup>6</sup> cells"),
     ("about 210 bytes in all", "about 2<sup>10</sup> bytes in all"),
     ("about 10-6 of a metre", "about 10<sup>−6</sup> of a metre"),
     ("takes 2n steps at most", "takes 2<sup>n</sup> steps at most"),
     ("written 1012 in binary", "written 101<sub>2</sub> in binary"),
     ("in 20193 the firm grew", 'in 2019<sup><a href="#fn3">3</a></sup> the firm grew'), note=NUMBER)
rows("power left out", "NOT_VERBATIM",
     ("about 10 cells in all", "about 10<sup>6</sup> cells in all"),
     ("about 1.5 x 10 cells", "about 1.5x10<sup>6</sup> cells"), ("about 1.5 x10 cells", "about 1.5 x10<sup>6</sup> cells"),
     ("about 10 of a metre", "about 10<sup>−6</sup> of a metre"),
     ("6 of a metre", "about 10<sup>−6</sup> of a metre"),
     ("about 10 cells, the company said", "about 10<sup>6</sup> cells, the company<sup>2</sup> said"), note=NUMBER)
rows("mixed number run together", "NOT_VERBATIM", ("ran 31/2 hours in all", "ran 3½ hours in all"))
rows("unit, charge, ordinal or word left out", "NOT_VERBATIM",
     ("an area of 1,200 km burned", "an area of 1,200 km<sup>2</sup> burned"),
     ("an area of 1,200 km burned", "an area of 1,200 km² burned"),
     ("fell at 9.8 m/s that day", "fell at 9.8 m/s<sup>2</sup> that day"),
     ("at 25 kg ha of nitrate", "at 25 kg ha<sup>−1</sup> of nitrate"),
     ("it emits CO at night", "it emits CO<sub>2</sub> at night"),
     ("the β decay of it", "the β<sup>+</sup> decay of it"),
     ("in the 20 century it fell", "in the 20<sup>th</sup> century it fell"),
     ("We do charge a fee here", "We do <sup>not</sup> charge a fee here"),
     ("bonded at sp carbon sites", 'bonded at <a href="/wiki/Orbital#sp3">sp<sup>3+</sup> carbon</a> sites'))
rows("a class or a link that says nothing about notes leaves a power a power", "NOT_VERBATIM",
     ("about 10 cells in all", 'about 10<sup class="keynote">6</sup> cells in all'),
     ("about 10 cells in all", 'about 10<sup><a href="/wiki/Million">6</a></sup> cells in all'), note=NUMBER)
# The page's own words are shown: sixty characters on either side, power and all.
c = check("about 106 cells in all", f"{Z}about 10<sup>6</sup> cells in all{Y}")
case("the accusation shows the page's own words", c.near_miss == "z " * 30 + "about 10^6 cells in all" + " y" * 30, c.near_miss)
c = check("about 10 cells in all", f"{Z}10^3 people used about 10<sup>6</sup> cells in all, and 10^9 more{Y}")
case("and those words are the right place, not shifted by powers before it",
     c.near_miss == "z " * 21 + "10^3 people used about 10^6 cells in all, and 10^9 more" + " y" * 22, c.near_miss)
c = check("about 10 cells in all", f"{Z}about 10<sup>6</sup> cells in all{Y}")
case("nor by the one that was left out", c.near_miss == "z " * 30 + "about 10^6 cells in all" + " y" * 30, c.near_miss)

# ---------------------------------------------------------------- whole words, whole numbers
rows("begins inside a word or a number", "NOT_VERBATIM",
     ("effective in most patients", "it was ineffective in most patients"),
     ("able to walk after it", "they were unable to walk after it"),
     ("02 units were given", "a dose of 102 units were given"),
     ("5 percent a year", "it grew 3.5 percent a year"),
     ("000 people came", "a crowd of 10,000 people came"),
     ("30 that day", "at 10:30 that day"),
     ("1/2 hours in all", "ran 3 1/2 hours in all"),
     ("6 cells in all", "about 10^6 cells in all"),
     ("5 Prozent im Jahr", "sie stieg um 3,5 Prozent im Jahr"),
     ("5 percent of GDP", "a rise of .5 percent of GDP"), ("5 percent of GDP", "a rise (.5 percent of GDP)"),
     ("эффективен для всех", "он неэффективен для всех"), note=INSIDE)
rows("stops inside a word or a number", "NOT_VERBATIM",
     ("tried on a group of six", "tried on a group of sixty people"),
     ("a dose of 10", "a dose of 102 units"),
     ("a rate of 3", "a rate of 3.5 percent"),
     ("a rate of 3.", "a rate of 3.5 percent"),
     ("a rate of 3", "a rate of 3·5 percent"),
     ("a crowd of 10", "a crowd of 10,000 people"),
     ("a crowd of 10", "a crowd of 10,000,000 people"),
     ("it rose by 3", "it rose by 3,5 Prozent im Jahr"), ("it rose by 13", "it rose by 13,75 % im Jahr"), ("a sum of 1.234", "a sum of 1.234,5 Euro"),
     ("a fee of CHF 10", "a fee of CHF 10’000 a year"),
     ("they met at 10", "they met at 10:30 that day"),
     ("he ate 1", "he ate 1/2 of it"),
     ("he ran 3", "he ran 3 1/2 hours"),
     ("he ran 3 1", "he ran 3 1/2 hours"),
     *[("a dose of 1", f"a dose of {x} in all") for x in ("1½/day", "1 1/2/day", "1¹⁄₂/kg", "1<sup>1</sup>/<sub>2</sub>/day")], ("½/day in all", "a dose of 1½/day in all"), ("1/2/day in all", "a dose of 1 1/2/day in all"),
     ("a run of 10", "a run of 10km in all"),
     ("we saw that he can", "we saw that he can't do it"),
     ("we saw that it is", "we saw that it isn't so"),
     ("tiếng việ", "tiếng việt là"), note=INSIDE)
rows("whole words", "VERBATIM",
     ("effective in most patients", "ineffective in most patients, but effective in most patients over sixty"),
     ("effective in most patients", "the drug—effective in most patients—was sold"),
     ("we saw that he can", "we saw that he can 'try' it"),
     ("the drug is effective", "the drug is effective, it's said"),
     ("they met in 2019", "they met in 2019 24/7 and after"),
     ("they met in 2019", "they met in 2019, 24 of them"),
     ("they met in 2019", "they met in 2019 300 times"),
     ("a crowd of 10 000", "a crowd of 10 000 people"),
     ("he is 5", "he is 5' 10\" tall"),
     ("they met on day 5", "they met on day 5 1/2/2019 in all"),
     ("they were 10", "they were 10 2019 graduates"),
     ("10 10", "110 10 10 of them"),
     ("‘T’ is a letter", "he said ‘T’ is a letter"),
     ("they sold 10", "they sold 10, 200 more than before"),
     ("they sold 10", "they sold 10, 2000 of them"), ("they met in 2018", "they met in 2018, 2019 and 2020"), ("the firm", "the firm,5 who said so"),
     *[("more than two million", f"said the UN{x}more than two million") for x in ("—", " — ", " – ", " - ", " -- ", " ― ")],
     ("said the UN - more than two million", "said the UN—more than two million"),
     ("The firm said so", "less CO<sub>2</sub> was sold<b>The firm</b> said so"),
     *[("a non-profit group", f"a non{x}profit group") for x in ("-", "‑", "‐", "–", " - ", "- ", "-<br>")], ("a non‑profit group", "a NON-PROFIT group"),
     ("and post-test scores", "the pre- and post-test scores"), ("a rise of 10-20 percent", "a rise of 10 – 20 percent"), ("a rise of 10–20 percent", "a rise of 10-20 percent"),
     ("-5 degrees in all", "it was −5 degrees in all"), ("−5 degrees in all", "it was -5 degrees in all"),
     *[("5 people fell", f"at the end{x}5 people fell") for x in ("—", " — ", " —", " - ", " --", "--")], ("which fell at once", "the plan -which fell at once- was his"), ("$5 million in all", "sold it–$5 million in all"), ("5 is a term", "f(x)−5 is a term"), ("5 is a term", "a[x]−5 is a term"),
     ("they met at last.", "they met at last.5 The next day"), ("5 percent of it", "and so on...5 percent of it"),
     ("it rose to 3", "it rose to 3. 5 others fell"),
     ("药物安全", "该药物安全性良好"),
     ("10% of them", "about 10% of them"))
# The README's list of what dissent does not see. A row here that changes is a change to that list.
rows("known limit", "VERBATIM",
     ("Donald said so", "Mac<b>Donald</b> said so"), ("effective in most patients", "it was not effective in most patients"),
     ("كتاب جديد", "هذا الكتاب جديد"))
rows("known limit", "VERBATIM", ("the height of it", "the height² of it"), note=MARKS)
rows("known limit", "NOT_VERBATIM", ("in 35 countries that year", 'in 35 countries<span class="raised">1</span> that year'))
c = check("effective in most patients", f"{Z}it was ineffective in most patients{Y}")
case("the accusation shows the longer word", c.near_miss == "z " * 25 + "it was ineffective in most patients" + " y" * 30, c.near_miss)
case("and it is an accusation", c.verdict == "NOT_VERBATIM" and c.verbatim is False and c.unreadable is None, c)
rows("cut at a hyphen, at the dash of a range or at a minus sign", "UNVERIFIABLE",
     *[("effective in most patients", f"it was {x}effective in most patients") for x in ("cost-", "cost‑", "cost‐", "cost‒", "cost–", "cost−", "NON-")],
     ("he was always anti", "he was always anti-war"), ("president of the firm", "the vice-president of the firm"), ("in the COVID", "in the COVID-19 years"),
     *[("a rise of 10", f"a rise of 10{x}20 percent") for x in ("-", "–", "‑", "−", "‒", "—", "―", "--", " – ", " - ", " −", " — ", " -- ", " ‐ ", " ‒ ", " − ")], ("20 percent in all", "10–20 percent in all"), ("20 percent in all", "10 – 20 percent in all"),
     ("it costs $10", "it costs $10–$20 a month"), ("$20 a month", "it costs $10 - $20 a month"), ("a fee of 10", "a fee of 10–£20"), ("a fee of 10", "a fee of 10–€20"), ("a fee of 10", "a fee of 10–¥20"),
     ("a rise of 10%", "a rise of 10%–15% a year"), ("a rise of 10%", "a rise of 10% – 15% a year"), ("at 10°", "at 10° – 15° north"), ("a rise of 10", "a rise of 10 – .5 percent"),
     *[("5 degrees in all", f"it was {x}5 degrees in all") for x in ("−", "-", "‐", "–", "‑", "‒", "(−")], ("5 degrees in all", "−5 degrees in all"),
     (".5 in all", "r = −.5 in all"), *[(f"{x}5 million in all", f"a sum of −{x}5 million in all") for x in "$£€¥"],
     ("effective in most patients", 'it was cost-effective<sup class="note">2</sup> in most patients'),
     *[("President Biden said so", f"the Vice{x} said so") for x in ('-<a href="/x">President Biden</a>', '‑<a href="/x">President Biden</a>', '‐<a href="/x">President Biden</a>', '‒<a href="/x">President Biden</a>',
                                                                    '–<a href="/x">President Biden</a>', '−<a href="/x">President Biden</a>', "-<wbr>President Biden", "<b></b>-President Biden",
                                                                    *(f'{y}<a href="/x">President Biden</a>' for y in "/&_·⋅°"))],
     *[("fell to 1400 W m", f"fell to 1400 W m{x} in all") for x in ("<sup>−2</sup>", "<sup>-2</sup>", "<sup>–2</sup>", "⁻²", "^-2")], ("2 in all of it", "1400 W m<sup>−2</sup> in all of it"),
     ("effective in most patients", "it was cost-<em>effective</em> in most patients"), ("effective in most patients", "it was <em>cost</em>-effective in most patients"),
     ("5 degrees in all", "it was <b>−</b>5 degrees in all"), ("20 percent in all", "10–<b>20</b> percent in all"), ("a rise of 10", "a rise of 10–<b>20</b> percent"), ("a rise of 10", "a rise of <b>10</b>–20 percent"), note=TIED)
rows("another country's dollars, pounds or yen", "UNVERIFIABLE", *[(f"{s}5 million in all", f"it cost {c}{s}5 million in all of it") for c, s in (("A", "$"), ("AU", "$"), ("AUS", "$"), ("C", "$"), ("HK", "$"), ("NT", "$"), ("R", "$"), ("Bds", "$"), ("E", "£"), ("CN", "¥"), ("x", "€"))], ("$5", "it cost A$5 in all"), note=TIED)
rows("and those of the United States, or a sign of its own", "VERBATIM", *[("$5 million in all", f"it cost {c}$5 million in all of it") for c in ("US", "us", "US ", "a sum of ", "(", "“", "U.S.", "", "cost: ")], *[(f"{c}5 million in all", f"it cost {c}5 million in all of it") for c in ("A$", "US$", "R$", "E£")])
rows("cut between its letters", "NOT_VERBATIM", ("A$5 million", "it cost CA$5 million in all"), ("S$5 million", "it cost US$5 million in all"), note=INSIDE)
rows("and one that is left out in the middle", "NOT_VERBATIM", *[("it cost $5 million in all", f"it cost {c}$5 million in all of it") for c in ("A", "US", "R")])
rows("cut at a comma that no space parts from the figures on its two sides", "UNVERIFIABLE",
     ("they sold 10", "they sold 10,2000 of them"), ("2000 of them", "they sold 10,2000 of them"), ("they met in 2018", "they met in 2018,2019 and 2020"),
     ("a rate of 3", "a rate of 3,1415 in all"), ("1415 in all", "a rate of 3,1415 in all"), ("about 10^2", "about 10^2,5 times"), note=TIED)
rows("a dash and then a sign: the sign is seen", "UNVERIFIABLE",
     *[("5 degrees in all", f"it fell{x}5 degrees in all") for x in ("—-", "—−", "–−", "-−", " — -", " — −", " - -", " -- -")],
     ("from -10", "from -10–−5 degrees"), ("from -10–5 °C in all", "from −10–−5 °C in all"), ("from there -10–5 °C in all", "from there<sup>2</sup> −10–−5 °C in all"), ("hero -10–5 °C", "a superhero 105 C of it, and one hero<sup>2</sup> −10–−5 °C in all"), ("from it -10-5 °C", "from it<sup>[2]</sup> −10–−5 °C in all"),
     *[(f"(95% CI -1.2{a}0.3) in all", f"(95% CI −1.2{b}0.3) in all of it") for a in ("-", "–", " - ", " -- ", "—") for b in ("--", "–−", "- -", " – −", "−−", "---", "‐‐", "––", " --", "- –")],      # a minus sign lost
     *[(f"(95% CI -1.2{a}0.3) in all", f"(95% CI −1.2{b}0.3) in all of it") for a in ("--", "–−", "- -", " – −", "−−", "---") for b in ("-", "–", " - ", " -- ", "—", " – ")],      # and one that is not there
     *[(f"from {a} in all", f"from {b} in all of it") for a, b in (("10-5", "10--5"), ("10--5", "10–5"), ("10–5", "10--5"), ("5-5", "5--5"), ("5%-3%", "5%--3%"), ("$5--$3", "$5–$3"), ("1,000-900", "1,000--900"), ("2.5-2.25", "2.5--2.25"), ("−2-3", "−2--3"), ("-2-3", "-2--3"), ("(-2-3)", "(-2--3)"), ("1/2-3", "1/2--3"), ("0:2-3", "0:2--3"), ("p1,2-3", "p1,2--3"), ("3^2-3", "3^2--3"), ("1.2.2-3", "1.2.2--3"))],
     ("from -2--3 and 4-5 in all", "from −2–−3 and 4–−5 in all of it"), ("-5 degrees in all", "from 10–−5 degrees in all of it"), ("−5 degrees in all", "from 10--5 degrees in all of it"), note=TIED)
rows("a dash at a paragraph's end ties nothing to the next", "VERBATIM", *[("5 of them in all", f"it was 10{dash}</p><p>5 of them in all") for dash in ("–", " –", "-", "—", "–−", "--")])
rows("two dashes, and a raised letter after them", "UNVERIFIABLE", ("−10–−5 at 10h", "−10–−5 at 10<sup>h</sup> sharp"), note=RAISED)
rows("a range that ends below zero is itself, however its dash is set", "VERBATIM",
     *[(f"from {a} °C in all", f"from {b} °C in all") for a in ("-10–-5", "−10–−5", "-10 – -5", "-10 - -5", "−10—−5", "-10--5", "−10--5", "-10 --5", "−10−−5", "-10---5", "-10––5") for b in ("−10–−5", "−10 – −5", "−10-−5", "-10--5", "−10−−5", "-10 --5")],
     ("from 10--5 °C in all", "from 10–−5 °C in all"), ("from $-10$--$-5$ in all", "from −10–−5 in all of it"))
rows("two hyphens are LaTeX's dash in a range that goes up", "VERBATIM",
     *[(f"some {a} of it", f"some {b} of it") for n, m in (("2", "3"), ("10", "15"), ("0", "5"), ("1,000", "2,000"), ("900", "1,000"), ("2.25", "2.5"), ("10%", "15%"), ("$5", "$10"), ("5°", "7°"), ("99", "101")) for a, b in ((f"{n}--{m}", f"{n}–{m}"), (f"{n}–{m}", f"{n}--{m}"), (f"{n}-{m}", f"{n}--{m}"), (f"{n}--{m}", f"{n} – {m}"))],
     ("some $10$--$15$ of it", "some 10–15 of it"), ("some (2--3) of it", "some (2–3) of it"))
rows("and with a space after them wherever they stand", "VERBATIM", *[(f"from {n} -- {m} in all", f"from {n} – {m} in all of it") for n, m in (("10", "5"), ("−10", "5"), ("2", "3"))], ("from 10 - 5 in all", "from 10 -- 5 in all of it"))
rows("and another range is another", "NOT_VERBATIM", ("from 10 to -5 °C", "from 10–−5 °C in all"), ("from 10 - 6 degrees", "from 10 - -5 degrees"))
rows("cut at a sign or a slash that no space parts from it", "UNVERIFIABLE",
     *[("5 million in all", f"a sum of {x}5 million in all") for x in "$¢£¤¥€₹₠⃏°+=<>~±∓≈≠≤≥"], *[("a rise of 5", f"a rise of 5{x} in all") for x in ("%", " %", "‰", "°", " °", "+", "$", "¢", "€", "₹")],
     *[("a dose of 5 mg", f"a dose of 5 mg{x}kg a day") for x in "/·⋅&_"], *[("kg a day", f"a dose of 5 mg{x}kg a day") for x in "/·⋅&_"], ("written in C", "written in C++ by one man"), ("5 euros", "some 3€–5 euros"), ("5 euros", "some 3€ – 5 euros"), ("costs 3", "it costs 3 – ₹5 a day"), note=TIED)
rows("a sign that a space parts from it, or that only opens, closes or ends something", "VERBATIM", ("5 million in all", "a sum of $ 5 million in all"), ("a rise of 5", "a rise of 5 $ in all"), ("a rise of 5", "a rise of 5 + 3 in all"),
     *[("the company said", f"{x}the company said{y} so") for x, y in ("()", "[]", ("“", "”"), ("«", "»"), ("¿", "?"), ("…", "…"), ("—", "—"), ("*", "*"), ("#", "."), ("@", ":"), ("//", "//"), ("/", "/"), ("/ ", " /"), ("a/ ", "/"), (" & ", " & "), ("|", "|"), ("·", "·"))],
     ("5 mg/kg a day", "a dose of 5 mg/kg a day"), ("a rise of 5%", "a rise of 5 % in all"), ("$5 million in all", "a sum of $5 million in all"), ("written in C++", "written in C++ by one man"))
case("a tie is a character of its own, and normalize does not show it",
     (D._tied("cost-effective — 10–20, −5"), D.normalize("cost-effective — 10–20, −5")) == ("cost\u2010effective-10\u201020,\u20115", "cost-effective-10-20,-5"))
for kind, q, page in [("no such words", "effective words that are nowhere", "it was cost-effective in all"), ("a number changed", "in 106 cost-effective ways", "in 10^6 cost-effective ways"), ("a longer word", "effective in", "a cost-ineffective in it")]:
    c = check(q, page)
    case(f"nor do the page's words in an accusation: {kind}", c.verdict == "NOT_VERBATIM" and page in c.near_miss, c.near_miss)
rows("a number right after a word's stop, and no space: it may begin there", "UNVERIFIABLE", *[(q, f"we say {x}.{q} as they were") for x in ("they left", "x_", "the man's", "no\"", "left (all)", "left[3]", "he left 5%", "он ушёл", "彼は", "p", "No") for q in ("13 people stayed", "5 of them", "2,000 of them", "2019 was good")], note=TIED)
rows("but what stands before it is whole", "VERBATIM", *[(q, "we say they left.13 people stayed") for q in ("they left", "they left.", "they left.13 people", "they left.13")])
rows("and a point with nothing before it is the number's own", "NOT_VERBATIM", *[("05 level of it", f"we say at {x}.05 level of it") for x in ("p<", "p=", "p = ", "a ", "(", "$", "/", "-", "3", "x_2", "a – ")], note=INSIDE)
case("a number that begins with its point is whole at the start of a text", D._whole(".5 percent", ".5 percent") == 0)
rows("a figure set flat against a long word may be a note mark", "UNVERIFIABLE",
     ("sold in 35 countries", "sold in 35 countries1, all of them"), ("sold in 35 countries", "sold in 35 countries123"),
     ("sold in 35 countries", "unsold in 35 countries1a, but sold in 35 countries1"),
     *[("sold in 35 countries", f"sold in 35 countries{x} of them") for x in ("1,2", "3–5", "1,12,123")], ("Based on a survey", "1,2Based on a survey of 500 people"),
     ("Based on a survey", "1Based on a survey of 500 people"), ("Based on a survey", "123Based on a survey of 500 people"), ("Based on a survey", "1,12,123Based on a survey of 500 people"),
     ("The firm sold it", "x 1The firm sold it"), ("Based on a survey", "1Based on a survey2 of 500 people"),
     ("the firm sold it in 35 countries", 'the firm<sup class="note">2</sup> sold it in 35 countries1, all'),
     ("levels of CXCL", "levels of CXCL10 rose"), note=DOUBT)
rows("but not against a short one, nor four figures, nor beside a word or a number that is cut", "NOT_VERBATIM",
     ("sold in the US", "sold in the US1, all of it"), ("sold in 35 countries", "sold in 35 countries1234"), ("sold in 35 countries", "sold in 35 countries1a"),
     ("5 countries", "sold in 35 countries1, all of them"), ("D printing took off", "3D printing took off"), ("th century art", "20th century art"),
     ("based on a survey", "1234based on a survey"), ("based on a survey", "x1based on a survey"), ("based on a survey", "3.5based on a survey"),
     ("based on a survey", "1based on a surveying trip"),
     ("the firm sold it in 35 count", 'the firm<sup class="note">2</sup> sold it in 35 countries'), note=INSIDE)
rows("figures in groups of three may be one number or two", "UNVERIFIABLE",
     ("a crowd of 10", "a crowd of 10 000 people"), ("a crowd of 10", "a crowd of 10&#8239;000&#8239;000 people"), ("000 people came", "10 000 people came"),
     ("a crowd of 10 000", "a crowd of 10 000 000 people"), note=JOINED)

# Where only a tag stands between two words, and no space, the page does not say that they are two.
rows("a tag before a capital parts two words", "VERBATIM",
     ("The drug was tested", "<span>Abstract</span><span>The drug was tested</span>"),
     ("Abstract The drug was tested", "<span>Abstract</span><span>The drug was tested</span>"),
     ("The drug was tested", "<b>ABSTRACT</b><b>The drug was tested</b>"),
     ("THE DRUG WAS TESTED", "<b>abstract</b><b>THE DRUG WAS TESTED</b>"),
     ("The drug was tested", "<b>in 2019</b><b>The drug was tested</b>"))
rows("a tag before the last capital of a word: nobody can say", "UNVERIFIABLE", ("said NAT", "said NAT<b>O</b> so"), ("vitamin", "<b>VITAMIN</b><b>A</b>"), note=JOINED)
rows("a tag inside a word, or before a small letter or a figure: nobody can say", "UNVERIFIABLE",
     ("able to walk after it", "they were <em>un</em>able to walk after it"),
     ("ABLE TO WALK", "THEY WERE <em>UN</em>ABLE TO WALK"),
     ("they met in 2019", 'they met in 2019<a href="/n">5</a> and after'),
     ("he took vitamin B", "he took vitamin B<b>12</b> daily"), ("O levels fell again", "the H<sub>2</sub>O levels fell again"),
     ("OH was added to it", "C<sub>2</sub>H<sub>5</sub>OH was added to it"),
     ("it costs 19", "it costs 19.<span>95</span> now"),
     ("price from 5 a night", "<span>price</span><span>from 5</span> a night"),
     ("about 10^6", "about 10<sup>6</sup>cells in all"),
     ("CENTURY FELL", "THE 20<sup>TH</sup>CENTURY FELL"),
     ("Online ServicesPay by CodePay by Link", "<ul><li>Online Services</li><li>Pay by Code</li><li>Pay by Link</li></ul>"),
     ("he said it at the end of a long day", "he saidit at the end<sup>2</sup> of a longday"), ("it was -5 degrees in all of it", "it was – 5 degreesin all of it"), note=JOINED)
rows("and a tag somewhere else excuses nothing", "NOT_VERBATIM",
     ("effective in most patients", "it was ineffective in most patients</p><p><span>made in</span><b>Europe</b>"),
     ("effective words here", "a cost of <b>&#1;</b> effective words ineffective words here"), note=INSIDE)
rows("nor may a space move into a number or out of one", "NOT_VERBATIM",
     ("they ran 31/2 hours in all of that heat", "they ran 3½ hours in all of that heat"),
     ("in 201924 people came to the town", "in 2019 24 people came to the town"),
     ("a town of 10 000 people by the sea", "a town of 10000 people by the sea"),
     ("they went on and on, and he ran 3", "they went on andon, and he ran 3 1/2 hours"))

# ℵ is a sign of mathematics that folds to a Hebrew letter; Hebrew writes its small words and a number in one, ב2019
ALEPH = [f"of all natural numbers, denoted {page} and called aleph" for page in ("ℵ<sub>0</sub>", "ℵ₀", "ℵ0", "<math><msub><mi>ℵ</mi><mn>0</mn></msub></math>", "<i>ℵ</i><sub>0</sub>")]
rows("ℵ without its index", "NOT_VERBATIM", *[(q, page) for page in ALEPH for q in ("numbers, denoted ℵ", "0 and called aleph")], note=INSIDE)
rows("with it", "VERBATIM", *[(q, page) for page in ALEPH for q in ("denoted ℵ0 and", "denoted ℵ₀ and", "natural numbers, denoted")])
rows("a Hebrew word and a number in one", "VERBATIM", *[(q, "זה היה ב2019 של") for q in ("היה ב", "2019 של", "ב2019")])


# ---------------------------------------------------------------- the same figure, written another way
rows("same figure", "VERBATIM",
     ("about 10^6 cells in all", "about 10<sup>6</sup> cells in all"),
     ("about 10⁶ cells in all", "about 10<sup>6</sup> cells in all"),
     ("about 10^{6} cells in all", "about 10⁶ cells in all"),
     ("about 10<sup>6</sup> cells in all", "about 10⁶ cells in all"),
     ("about 10^6 cells in all", "about 10<sup> 6 </sup>cells in all"),
     ("about 1.5 x 10^6 cells", "about 1.5x10<sup>6</sup> cells"),
     ("about 1.5*10^6 cells", "about 1.5 × 10⁶ cells"),
     ("equals 4πx10^-7 exactly", "equals 4π×10<sup>−7</sup> exactly"),
     ("over 10^-3 of it", "over 10⁻³ of it"),
     ("written 101_2 in binary", "written 101<sub>2</sub> in binary"),
     ("about 1.5x10^6+ cells", "about 1.5×10<sup>6+</sup> cells"),
     ("over 10^{n1+2} of it", "over 10<sup>n<sub>1</sub>+2</sup> of it"),
     ("an area of 1,200 km2 burned", "an area of 1,200 km<sup>2</sup> burned"),
     ("an area of 1,200 km^2 burned", "an area of 1,200 km² burned"),
     ("the ion SO4^2- was found", "the ion SO<sub>4</sub><sup>2−</sup> was found"),
     ("the ion SO42- was found", "the ion SO<sub>4</sub><sup>2−</sup> was found"),
     ("it emits CO₂ at night", "it emits CO<sub>2</sub> at night"),
     ("in the 20th century it fell", "in the 20<sup>th</sup> century it fell"),
     ("au XIXe siècle il tomba", "au XIX<sup>e</sup> siècle il tomba"),
     ("ran 3 1/2 hours in all", "ran 3½ hours in all"),
     ("ran 3½ hours in all", "ran 3 1/2 hours in all"),
     ("ran 3 1/2 hours in all", "ran 3¹⁄₂ hours in all"),
     ("ran 3 1/2 hours in all", "ran 3<sup>1</sup>/<sub>2</sub> hours in all"),
     ("ran 3 1/2 hours in all", "ran 3<sup>1</sup>&frasl;<sub>2</sub> hours in all"),
     ("ran 3 1/2 hours in all", 'ran 3<span class="sr-only">+</span><span>1</span>&frasl;<span>2</span> hours in all'),
     ("the company2 said on Monday", "the company<sup>2</sup> said on Monday"),
     ("the company[2] said on Monday", "the company<sup>[2]</sup> said on Monday"))
case("106 on a page that says 106 is still fine", check("about 106 cells in all", "about 106 cells in all").verdict == "VERBATIM")
rows("a power the page does not have", "NOT_VERBATIM", ("about 10^6 cells in all", "about 106 cells in all"), note=NUMBER)

# ---------------------------------------------------------------- note marks left out
rows("mark the page calls a note", "VERBATIM",
     ("the US said so again", 'the US<sup id="cite_ref-4" class="reference"><a href="#cite_note-4">[4]</a></sup> said so again'),
     ("the US said so again", 'the US<sup id="fnref2">2</sup> said so again'),
     ("the US said so again", 'the US<sup role="doc-noteref">2</sup> said so again'),
     ("the US said so again", 'the US<sup class="note">2</sup> said so again'),
     ("the US said so again", 'the US<sup><a href="#n2">2</a></sup> said so again'),
     ("the US said so again", 'the US<a href="page.html#n2"><sup>2</sup></a> said so again'),
     ("the US said so again", 'the US<a href="#n2"> <sup>2</sup> </a>said so again'),
     ("in 2019 the firm grew", 'in 2019<sup><a href="#fn3">3</a></sup> the firm grew'),
     ("the US said so again", 'the US<sup class="reference">2 </sup>said so again'),
     ("the US said so again", 'the US<sup class="reference"> 2</sup>said so again'),
     ("the US said so again", 'the US<sup class=reference>2</sup> said so again'),
     ("the US said so again", 'the US<sup class="note" class="big">2</sup> said so again'), ("the US said so again", 'the US<SUP CLASS="note">2</SUP> said so again'),
     ("the US (which fell) said", 'the US<sup class="note"> 2</sup>(which fell) said'),
     ("the US said so again", 'the US<sup class="note">2</p><p>x</p>the US<sup class="note">3</sup> said so again'),
     *[("the US said so again", f'the US<sup id="{v}">2</sup> said so again') for v in (
         "footnoteRef", "footnote7", "endnote-2", "text-noteref", "fnref:2", "_ftnref2", "_ednref2", "citation", "cite", "a_note", "ref12", "fn-2", "xref")],
     note=NOTES)
rows("a class that says nothing about notes", "UNVERIFIABLE",
     *[("the US said so again", f'the US<sup class="{v}">2</sup> said so again') for v in ("notebook", "refresh", "big", "footer", "keynotes")], note=DOUBT)
rows("mark the page does not call one", "VERBATIM",
     ("the company said on Monday", "the company<sup>2</sup> said on Monday"),
     ("the company said on Monday", "the company² said on Monday"),
     ("the company said on Monday", "the company<sup>2 </sup>said on Monday"),
     ("the company said on Monday", "the company<sup> 2</sup>said on Monday"), ("the company (which fell) said", "the company<sup> 2</sup>(which fell) said"),
     ("the company/ said on Monday", "the company<sup>2</sup>/<sup>3</sup> said on Monday"), ("the mass,x in all of it", "the mass<sup>2</sup>,<sub>x</sub> in all of it"), ("the company said on Monday", "the company<sup>2</sup>,<sup>*</sup> said on Monday"),
     ("the company's report said so", "the company's<sup>2</sup> report said so"),
     ("said Acme on Monday", "said Acme™ on Monday"), ("said Acme on Monday", "said Acme<sup>TM</sup> on Monday"), ("said Acme on Monday", "said Acme℠ on Monday"),
     ("the company said on Monday", "the company<sup>[<sub>2</sub>]</sup> said on Monday"),
     ("he wept, and we said no more", "he wept,<sup> 6</sup>and we said no more"),
     ("food security. Then it fell", "food security [1, 2]. Then it fell"),
     ("food security. Then it fell", "food security[3–5]. Then it fell"),
     ("he wept. He said no more", "he wept. <sup>6</sup>He said no more"),
     ("he wept, and we said no more", "he wept, <sup>6</sup>and we said no more"), note=MARKS)
c = check("the company said on Monday", 'the company<sup>2</sup> said on Monday')
case("a pass that needed a mark left out is a pass, and is not flagged", c.verbatim is True and c.near_miss is None
     and c.unreadable is None, c)
rows("®, which a quotation keeps or drops", "VERBATIM",
     ("said Acme on Monday", "said Acme<sup>®</sup> on Monday"), ("said Acme on Monday", "said Acme® on Monday"),
     ("said Acme® on Monday", "said Acme<sup>&reg;</sup> on Monday"), ("said Acme® on Monday", "said Acme on Monday"))
# "nations.3, 4 The": the comma between two marks belongs to them, raised (PubMed Central) or not.
A3, A4 = '<sup><a href="#r3">3</a></sup>', '<sup><a href="#r4">4</a></sup>'
rows("the comma or dash between two notes", "VERBATIM",
     ("the company said on Monday", f"the company{A3}<sup>,</sup>{A4} said on Monday"), ("the company said on Monday", f"the company{A3}, {A4} said on Monday"),
     ("the company said on Monday", f"the company{A3}–{A4} said on Monday"), ("the company said on Monday", f"the company{A3}<sup>, </sup>{A4} said on Monday"),
     ("the company said on Monday", f"the company{A3} <sup>,</sup> {A4} said on Monday"), ("the company said on Monday", f"the company{A3}<sup>,</sup> said on Monday"),
     ("the company. It said", f"the company.{A3}<sup>,</sup>{A4} It said"), note=NOTES)
rows("or between two marks", "VERBATIM",
     ("the company said on Monday", "the company<sup>3</sup>, <sup>4</sup> said on Monday"), ("the company said on Monday", "the company<sup>3</sup><sup>,</sup><sup>4</sup> said on Monday"), note=MARKS)
rows("but one after a mark is the sentence's own", "VERBATIM",
     ("the company, it said, fell", "the company<sup>3</sup>, it said, fell"), ("the company, 4 of them, fell", "the company<sup>3</sup>, 4 of them, fell"), note=MARKS)
rows("and leaving it out is noticed", "NOT_VERBATIM", ("the company it said, fell", "the company<sup>3</sup>, it said, fell"))
rows("what stood on the two sides of a mark is not run together, nor pushed apart", "VERBATIM",
     ("the company said on Monday", 'the company<sup class="note">2</sup>said on Monday'),
     ("he said ‘the company’ fell", 'he said ‘the company<sup class="note">2</sup>’ fell'),
     ("‘the company’ fell again", '‘<sup class="note">2</sup>the company’ fell again'), note=NOTES)

rows("not a mark", "NOT_VERBATIM", ("in the interval we saw none", "in the interval [0, 1] we saw none"),
     ("the company said on Monday", "the company [sic] said on Monday"))
for tag in ("p", "div", "li", "td", "h2", "blockquote", "section"):
    c = check("the company said on Monday", f'x <sup class="note">2</{tag}><{tag}>the company<sup class="note">3</sup> said on Monday')
    case(f"<{tag}> ends a raised piece that was never closed", c.verdict == "VERBATIM", c.near_miss)

# Who copies a sentence from a browser takes its note marks along, and not the last, if they stop at the last word
def linked(*n): return "<sup>" + ",".join(f'<a href="#ref-{k}">{k}</a>' for k in n) + "</sup>"
TWO = f"found that A binds PKR{linked(19, 29)} while B binds RNA{linked(30)}. Then"
rows("some of its note marks kept and others left out", "VERBATIM", ("A binds PKR19,29 while B binds RNA", TWO), ("A binds PKR while B binds RNA30", TWO), ("A binds PKR19,29 while B binds RNA.", TWO), ("PKR19,29 while B binds RNA", TWO),
     ("the men5 of 5 towns in it", f"the men{linked(5)} of 5 towns in it{linked(6)}"), ("binds PKR19 while B binds RNA", 'binds PKR<sup><a href="#ref-19">19</a> </sup> while B binds RNA<sup><a href="#ref-20">20</a></sup>'), ("in women[12] and in men", f'in women<a href="#ref-12">[12]</a> and in men<sup><a href="#ref-13">13</a></sup>'),
     ("one1 two2 three four4 five", f"one{linked(1)} two{linked(2)} three{linked(3)} four{linked(4)} five{linked(5)}"), note=NOTES)
GREW = "It grew in the first year.<sup>3</sup> Then it fell again.<sup>4</sup> Now it is as it was"
rows("and where the page does not say that they are notes", "VERBATIM", ("It grew in the first year. Then it fell again.4 Now it is", GREW), ("It grew in the first year.3 Then it fell again. Now it is", GREW), note=MARKS)
rows("a bare figure after a word may be more than a mark", "UNVERIFIABLE", ("the men5 of 5 towns in it", "the men<sup>5</sup> of 5 towns in it<sup>6</sup>"), note=DOUBT)
rows("all of them kept", "VERBATIM", ("A binds PKR19,29 while B binds RNA30", TWO), note=None)
rows("a mark that is not the page's", "NOT_VERBATIM", *[(f"A binds PKR{n} while B binds RNA", TWO) for n in ("18", "1", "9", "19", "29", "19,2", "19,30", "19,29,30")], ("A binds PKR while B19,29 binds RNA", TWO))
rows("nor is a part of one", "NOT_VERBATIM", ("A binds PKR19,29 while B binds RNA3", TWO), ("9 while B binds RNA", TWO), note=INSIDE)
rows("a mark kept in a number is another number", "NOT_VERBATIM", ("in 20193 there were 5", f"in 2019{linked(3)} there were 5{linked(4)} of it"), ("in 2019 there were 54", f"in 2019{linked(3)} there were 5{linked(4)} of it"))
rows("nor is a power left flat for the sake of a mark", "NOT_VERBATIM", ("about 106 cells were in it", f"about 10<sup>6</sup> cells were in it{linked(7)}"), ("for PKR7 about 106 cells", f"for PKR{linked(7)} about 10<sup>6</sup> cells"), note=NUMBER)
# ---------------------------------------------------------------- several marks side by side, and a mark after the sentence's sign
def note(n, shown="{}"): return f'<sup><a href="#n{n}">{shown.format(n)}</a></sup>'
BOTH = f"the rise of socialism{note(4, '[{}]')}{note(5, '[{}]')} and of it{note(6, '[{}]')} in Europe"
rows("some of two marks side by side", "VERBATIM", *[(f"of socialism{m} and of it in", BOTH) for m in ("", "[4]", "[5]", "[4][5]")], note=NOTES)
BARE = f"the rise of socialism{note(4)}{note(5)} and of it{note(6)} in Europe"
rows("and where they are bare figures", "VERBATIM", *[(f"of socialism{m} and of it", BARE) for m in ("", "4", "45")], note=NOTES)
rows("a mark that is not the page's, beside another", "NOT_VERBATIM", *[(f"of socialism{m} and of it", BARE) for m in ("46", "54", "456", "4 5")])
COMMA = ('<sup class="reference">,</sup>', "<sup>,</sup>", "<sup>, </sup>")
rows("the raised comma between two marks goes with them, and not with a comma of the text", "VERBATIM",
     *[(q, f"contre le socialisme{note(4, '[{}]')}{comma}{note(5, '[{}]')}{after} remet en cause l'individualisme{note(6, '[{}]')} et") for comma in COMMA for q, after in (
         ("contre le socialisme, et remet en cause", ", et"), ("contre le socialisme[4], et remet en cause", ", et"), ("contre le socialisme et remet en cause", " et"), ("contre le socialisme. Et remet en cause", ". Et"),
         (f"contre le socialisme[4],{' ' * (', ' in comma)}[5], et remet en cause l'individualisme et", ", et"), (f"contre le socialisme[4],{' ' * (', ' in comma)}[5] et remet en cause l'individualisme et", " et"))], note=NOTES)
rows("nor is it one where the text has none", "NOT_VERBATIM", *[("contre le socialisme, et remet en cause", f"contre le socialisme{note(4, '[{}]')}{comma}{note(5, '[{}]')} et remet en cause{note(6, '[{}]')} de") for comma in COMMA])
rows("bare figures with a comma of their own", "VERBATIM", *[(f"of socialism{m} and of it", f"the rise of socialism{note(4)}{comma}{note(5)} and of it{note(6)} in") for comma in COMMA for m in ("", "4", f"4,{' ' * (', ' in comma)}5")], note=NOTES)
rows("a star that stays, and one that goes", "VERBATIM", ("of men* and women of it", f"rise of men<sup>*</sup> and women<sup>†</sup> of it"), ("of men* of it and", "rise of men<sup>*</sup> of it<sup>†</sup> and"), note=MARKS)
rows("a quotation that seems to begin at the mark it leaves out", "VERBATIM", *[(q, f"of {q}{note(n)}{after} it was") for q, n in (("2 men", 2), ("2 men", 12), ("2, 3 men", 2), ("12% of men", 12), ("2^k men", 2), ("2/3 of men", 2), ("2-fold men", 2)) for after in (", and", ". And", " and", " (and", "; and")], note=NOTES)
rows("or that ends at one it has elsewhere", "VERBATIM", (f"in 2 US men", f"in 2 US{note(2)} men"), ("2 US men, 2012", f"the 2 US{note(2)} men, 2012{note(2)} in all"), note=NOTES)
rows("and where the page does not call it a note", "UNVERIFIABLE", *[(q, f"of {q}<sup>{n}</sup>{after} it was") for q, n in (("2 men", 2), ("2, 3 men", 2), ("12% of men", 12), ("2^k men", 12)) for after in (", and", ". And", " and")], note=DOUBT)
rows("a letter", "VERBATIM", ("a, b men", "of a, b men<sup>a</sup>, and"), ("a (b) men", "of a (b) men<sup>a</sup>. and"), note=MARKS)
rows("a mark that the quotation seems to keep, before another", "UNVERIFIABLE", ("2 in US said so", "2 in US<sup>2</sup><sup>*</sup> said so"), note=DOUBT)

# "It rose to 3.<sup>2</sup> Then it fell" is told flat as 3.2, and the page says 3
AFTER = [f"{{}}{sign}{mark}" for sign in ".,:·" for mark in (note(4), '<sup class="reference">4</sup>', "<sup>4</sup>", "⁴")]
for number in ("3", "2019", "1,000", "3.5", "$5", "10"):
    for made in AFTER:
        page, sign = f"so it rose to {made.format(number)} Then it fell", made[2]
        rows("a note's figure after a number and its sign is no part of it", "NOT_VERBATIM", (f"rose to {number}{sign}4 Then", page), (f"rose to {number}{sign}4", page), note=NUMBER)
        rows("the number without it", "VERBATIM", (f"rose to {number}{sign} Then it", page), (f"rose to {number}{sign}", page), (f"rose to {number}", page), note=NOTES if "href" in made or "class" in made else MARKS)
        rows("as it is set", "VERBATIM", *[(f"rose to {number}{sign}{typed} Then it", page) for typed in ("⁴", "^4", "$^{4}$", "<sup>4</sup>")])
# and a page may set a space before that sign, as French ones do, or end a power or a fraction with one: en 1850 :<sup>3</sup>
for told, shown in (("3", "3"), ("1850", "1850"), ("10^6", "10<sup>6</sup>"), ("10^6", "10<sup>6 </sup>"), ("10^6", "10⁶"), ("2^10^6", "2<sup><i>10 </i><sup>6</sup> </sup>"), ("2^(n+1)", "2<sup>n+1</sup>"), ("1/2", "½"), ("1/2", "¹⁄₂"), ("1/2", "<sup>1</sup>⁄<sub>2</sub>"),
                    ("1/2", "<sup>1</sup>/<sub>2 </sub>"), ("1/8", "⅟₈"), ("1/8", "⅟<sub>8</sub>"), ("1/80", "⅟₈₀"), ("3 1/2", "3¹⁄₂"), ("3/4", "3/4")):
    for gap in ("", " ", "&nbsp;", *("\u2009", "\n   ", "<b> </b>") * (told == "3")):
        for sign, mark in ((",", note(4)), (":", "<sup>4</sup>"), (".", "⁴")):
            page = f"so it rose to {shown}{gap}{sign}{mark} Then it fell"
            rows("a space before the sign makes them no one number", "NOT_VERBATIM", (f"rose to {told}{sign}4 Then", page), (f"rose to {told}{sign}4", page), note=NUMBER)
            rows("the number without the note", "VERBATIM", (f"rose to {told}{sign} Then it", page), (f"rose to {told} {sign} Then it", page), note=NOTES if "href" in mark else MARKS)
            rows("as it is set", "VERBATIM", (f"rose to {told}{sign}⁴ Then it", page), (f"rose to {told} {sign}^4 Then it", page))
for sign, told in ((".", None), (",", NUMBER), (":", NUMBER)): rows("nor a fraction typed as the page's text runs", "NOT_VERBATIM", *[(f"rose to {typed}{sign}4 Then", f"so it rose to {typed}{gap}{sign}{note(4)} Then it fell") for typed in ("¹/₂", "¹⁄₂", "1/₂", "⅟₈") for gap in ("", " ")], note=told)
rows("where no sign stands between them, a space is a space", "VERBATIM", ("rose to 3 4 Then", "so it rose to 3 <sup>4</sup> Then it"), ("rose to 3 ;4 Then", "so it rose to 3 ;<sup>4</sup> Then it"), ("rose to 3 : 4 Then", "so it rose to 3 : 4 Then it"), ("rose to 3 :4 Then", "so it rose to 3 :4 Then it"))
rows("a word's or an index's own figure is copied with it", "VERBATIM", ("rich in men,4 Then", f"so rich in men ,{note(4)} Then it"), ("rich in CO2,4 Then", "so rich in CO₂ ,<sup>4</sup> Then it"), ("rich in CO2,4 Then", f"so rich in CO<sub>2</sub> ,{note(4)} Then it"), ("of 7/T10.4 Then", "it is of 7/T₁₀.<sup>4</sup> Then it"))
rows("nor are several", "NOT_VERBATIM", *[(f"rose to 3.{told} Then", f"so it rose to 3.{high} Then it") for told, high in (
    ("45", note(45)), ("4,5", '<sup><a href="#n4">4</a>,<a href="#n5">5</a></sup>'), ("45", note(4) + note(5)), ("4,5", note(4) + "<sup>,</sup>" + note(5)), ("4–6", "<sup>4–6</sup>"), ("45", "⁴⁵"), ("123", "<sup>123</sup>"), ("123", "¹²³"))], note=NUMBER)
rows("nor where its sign is raised as well", "NOT_VERBATIM", *[(f"rose to 5{sign}4 and", f"it rose to 5{high.format(sign)} and then") for sign in ".,:·" for high in (
    "<sup>{}4</sup>", '<sup class="note">{}4</sup>', "<sup>{}</sup><sup>4</sup>", "<sup>{}</sup>" + note(4))], note=NUMBER)
SIGNS = (",", ".", ":", ";", "·", "-", "–", "−", "/", "&amp;", ", ", " ")
rows("a raised sign between two notes goes with them", "VERBATIM", *[(f"in {base} there were", f"in {base}{note(3)}<sup>{sign}</sup>{note(6)} there were{note(7)} of") for base in ("men", "2019", "HeLa", "CD4", "5%") for sign in SIGNS], note=NOTES)
rows("and where the first may be a power", "UNVERIFIABLE", *[(f"in {base} there were", f"in {base}{note(3)}<sup>{sign}</sup>{note(6)} there were{note(7)} of") for base in ("5 km", "10") for sign in SIGNS], note=DOUBT)
rows("and none of them stays without the other", "NOT_VERBATIM", *[(f"in 2019{sign}6 there were", f"in 2019{note(3)}<sup>{sign}</sup>{note(6)} there were{note(7)} of") for sign in ".,:-–−/"])
# And after a power whose brackets the page or the writer has: 2^(n+1).<sup>7</sup> is no 2^(n+1.7), nor 2^(n+1)<sup>7</sup> 2^(n+17).
POWERS = [(f"{base}^({power}{{}}", f"{base}<sup>{open}{power}{shut}</sup>" if open != "^" else f"{base}^({power})") for base, power in (("2", "n+1"), ("x", "2/3"), ("e", "-kt+1"), ("10", "k-2"), ("2", "2^n+1")) for open, shut in (("", ""), ("(", ")"), ("^", ""))]
for typed, page in POWERS:
    for mark in (note(7), "<sup>7</sup>", "⁷"):
        rows("a note's figure after a power in brackets is no part of it", "NOT_VERBATIM", (f"is {typed.format('.7)')} Then", f"so it is {page}.{mark} Then of it"), (f"is {typed.format('7)')} Then", f"so it is {page}{mark} Then of it"),
             *[(f"is {typed.format(')')}{sign}7 Then", f"so it is {page}{gap}{sign}{mark} Then of it") for gap, sign in (("", "."), (" ", ","), ("&nbsp;", ":"))], note=NUMBER)
        rows("as it is set", "VERBATIM", *[(f"is {typed.format(')')}{sign}{seven} Then", f"so it is {page}{sign}{mark} Then of it") for sign in ("", ".", ",") for seven in ("⁷", "^7")])
        rows("and without it", "VERBATIM", *[(f"is {typed.format(')')}{sign} Then", f"so it is {page}{sign}{mark} Then of it") for sign in (".", ",")], note=NOTES if "href" in mark else MARKS)
for typed, page in (("2^(2^(n+1))", "2^(2^(n+1))"), ("2^{n+1}", "2^{n+1}"), ("2^(n+1)", "2^{n+1}"), ("2^{n+1}", "2<sup>n+1</sup>"), ("x^{2/3}", "x^{2/3}")):
    rows("in braces, or one in another", "VERBATIM", *[(f"is {typed}{sign}{seven} Then", f"so it is {page}{sign}{mark} Then of it") for sign in ("", ".") for seven in ("⁷", "^7") for mark in (note(7), "⁷")])
rows("one bracket in another", "NOT_VERBATIM", ("is 2^(n+1.7) Then", f"so it is 2^{{(n+1)}}.{note(7)} Then"), ("is 2^(2^(n+1.7)) Then", f"so it is 2^(2^(n+1)).{note(7)} Then"), ("is 2^(n+17) Then", f"so it is 2^{{(n+1)}}{note(7)} Then"), note=NUMBER)
rows("a charge after a power in brackets is a charge", "UNVERIFIABLE", ("of (SO4)2", "it is x^(2) of (SO<sub>4</sub>)<sup>2−</sup> and"), ("(SO4)2", "it is x^(2)(SO<sub>4</sub>)<sup>2−</sup> and"), ("(SO4)2", "it is x^(2)(SO4)<sup>2−</sup> and"), ("(SO4)2", "it is x^{2}(SO4)<sup>2−</sup> and"), ("of (SO4)2", "it is x^(2) of (SO4)<sup>2−</sup> and"), ("of (SO4)2", "it is x^{2} of (SO4)<sup>2−</sup> and"), note=TIED)
rows("a 7 on the line is not raised", "NOT_VERBATIM", *[(f"is 2^({power})⁷ of", f"it is 2<sup>{power}</sup>7 of it") for power in ("n+1", "n+2", "n+10")], note=NUMBER)
rows("nor is a number on the line", "NOT_VERBATIM", ("is 2^(n+17) of", "it is 2<sup>(n+1)</sup>7 of it"), ("is 2^(n+17) of", "it is 2<sup>n+1</sup>7 of it"), ("is 2^(n+17) of", "it is 2^(n+1)7 of it"), ("is x23 of", "it is x<sup>2</sup>3 of it"), ("is 2^(n+1.7) of", "it is 2<sup>n+1</sup>.7 of it"), note=NUMBER)
rows("a product of two powers, as TeX has it", "VERBATIM", ("is $2^{3}4^{5}$ of", "it is 2<sup>3</sup>4<sup>5</sup> of it"), ("is $n^{2}2^{n}$ of", "it is n<sup>2</sup>2<sup>n</sup> of it"), ("is $2^{n}3^{k}$ of", "it is 2<sup>n</sup>3<sup>k</sup> of it"), ("is 2^(n+1)7 of", "it is 2<sup>n+1</sup>7 of it"), ("is x^{2}3 of", "it is x<sup>2</sup>3 of it"), ("is 10^{6}.5 of", "it is 10<sup>6</sup>.5 of it"), ("is (x^{2},3) of", "it is (x<sup>2</sup>,3) of it"))
rows("a bracket that is no power's", "VERBATIM", *[(f"of (n+1){sign}{seven} Then", f"it is of (n+1){sign}{mark} Then") for sign in ("", ".") for seven in ("⁷", "7", "^7") for mark in (note(7), "⁷")])
rows("a raised figure with its point is one number with its ten", "NOT_VERBATIM", ("so it is 10", "so it is 10<sup>.5</sup> of it"), ("so it is 10", "so it is 10<sup>-.5</sup> of it"), ("it is 2", "so it is 2<sup>.25n</sup> of it"), note=NUMBER)
rows("and is not cut", "NOT_VERBATIM", (".5 of it", "so it is 10<sup>.5</sup> of it"), ("5 of it", "so it is 10<sup>,5</sup> of it"), (",5 of it", "so it is 10<sup>,5</sup> of it"), note=INSIDE)
rows("each raised figure, and one in a ring", "VERBATIM", *[(f"rose to 3.{typed} Then", f"so it rose to 3.{page} Then it") for n, high in enumerate("⁰¹²³⁴⁵⁶⁷⁸⁹") for typed in (high, f"^{n}") for page in (high, f"<sup>{n}</sup>", note(n))], ("rose to 3.② Then", "so it rose to 3.② Then it"), ("rose to 3.② Then", "so it rose to 3.<sup>2</sup> Then it"))
rows("nor is that part of the number", "NOT_VERBATIM", *[(f"rose to 3.{n} Then", f"so it rose to 3.{page} Then it") for n, page in ((2, "②"), (2, "²"), (1, "¹"), (3, "³"), (0, "⁰"), (9, "⁹"))], note=NUMBER)
rows("a lowered figure after a point is on the line", "VERBATIM", ("rose to 10.6 Then", "so it rose to 10.<sub>6</sub> Then it"), ("costs $5.99 on", "it costs $5.<sub>99</sub> on"), ("costs $5.99 on", "it costs $5<sub>.99</sub> on"))
rows("a sign on the line between two notes is the text's", "VERBATIM", ("of socialism. He said", f"rise of socialism{note(3)}. {note(6)}He said so"), ("of socialism (and of", f"rise of socialism{note(3)} ({note(6)}and of it)"), note=NOTES)
rows("a raised sign after one note alone is no note, nor a raised word between two", "NOT_VERBATIM", ("CD4 cells were", f"of CD4{note(3)}<sup>+</sup> cells were"), ("CD4 cells were", f"of CD4<sup>+</sup>{note(3)} cells were"), ("in x there", f"so in x{note(3)}<sup>n</sup>{note(9)} there were"))
rows("and what is no sign between two notes is no note", "UNVERIFIABLE", ("in 10 there", f"so in 10{note(3)}<sup>6</sup>{note(9)} there were"), note=DOUBT)
# a sentence copied with some of its marks: in brackets, with a letter in capitals, after a number's comma; and Wikipedia's own remarks
REF, REMARK, NEEDED = (lambda n: f'<sup class="reference"><a href="#c{n}">[{n}]</a></sup>'), '<sup class="noprint Inline-Template">[<i><a href="/w/P">page needed</a></i>]</sup>', "<sup>[clarification needed]</sup>"
rows("some of its marks in brackets", "VERBATIM", *[(q, f"we saw {page} of it") for q, page in (("saw men[NB 1] and women were", f"men{REF('NB 1')} and women{REF('NB 2')} were"), ("saw TlAtI2,[74][75] and PbAtI are", f"TlAtI<sub>2</sub>,{REF(74)}{REF(75)} and PbAtI{REF(77)} are"), ("in 1665,[8] and in 1681, English", f"in 1665,{REF(8)} and in 1681,{REF(9)} English"),
    ("two families,[94] mostly from", f"two families,{REF(94)}{REMARK} mostly from"), ("two families, mostly from", f"two families,{REF(94)}{REMARK} mostly from"), ("two families[page needed] mostly", f"two families{REMARK}{REF(94)} mostly"),
    ("statistical physics,[70]: 57 leads to", f'statistical physics,{REF(70)}{REF(71)}<sup class="reference nowrap">: 57</sup> leads to'), ("saw men1* and women", f"men{REF(1)}{REF('a')}{REF('*')} and women".replace("[", "").replace("]", "")), ("saw men1–3 and women were", f"men{REF('1–3')} and women{REF(4)} were".replace("[", "").replace("]", "")), ("saw men1-3 and women were", f"men{REF('1–3')} and women{REF(4)} were".replace("[", "").replace("]", "")))], note=NOTES)
for q in ("saw men and women[2]", "saw men and women[3]", "saw men and women"): got = D.find_written(q, f"we saw men{REF(1)} and women{REF(2)}{REF(3)}")[0]; case(f"a page that ends in marks: {q!r}", got == "notes", got)
rows("a star or a dagger alone of several", "VERBATIM", *[(f"saw women{own} of it all", f"we saw women<sup>{'</sup><sup>'.join(marks)}</sup> of it all") for own, marks in (("1*", "1a*"), ("a*", "1a*"), ("‡", "1a‡"), ("*", "1a*"), ("1a", "1a*"))], note=MARKS)
rows("and beside a short word, which may have a figure of its own", "UNVERIFIABLE", ("saw men* of it all", "we saw men<sup>4</sup><sup>*</sup> of it all"), ("saw men1* of it all", "we saw men<sup>1</sup><sup>a</sup><sup>*</sup> of it all"), note=DOUBT)
rows("what is raised or lowered after a mark that is left out", "VERBATIM", *[(q, f"we saw {page} of it") for q, page in (("saw H2O here", f"H{REF(3)}<sub>2</sub>O here"), ("saw 5 km2 here", f"5 km{REF(3)}<sup>2</sup> here"), ("saw CO2 here", f"CO{REF(3)}<sub>2</sub> here"))], note=NOTES)
rows("a remark with a space of its own before its bracket", "VERBATIM", *[(q, f"made by Uhde.{REF(1)}{REMARK.replace('needed</i>', 'needed</i>&nbsp;').replace('needed</a></i>', 'needed</a></i>&nbsp;')} Luigi Casale") for q in ("by Uhde.[page needed ] Luigi", "by Uhde.[page needed] Luigi", "by Uhde. Luigi", "by Uhde.[1] Luigi")], note=NOTES)
rows("and what only looks like one left out", "VERBATIM", *[(q, f"we saw {page} of it") for q, page in (("saw teeth[8] and body fat, and", f"teeth{REF(8)} and body fat{NEEDED}, and"), ("saw teeth and body fat, and", f"teeth{REF(8)} and body fat{NEEDED}, and"), ("saw teeth [8] and body fat, and", f"teeth [8] and body fat{NEEDED}, and"), ("saw teeth and body fat, and", f"teeth [8] and body fat{NEEDED}, and"))], note=MARKS)
rows("another is none of the page's", "NOT_VERBATIM", *[(q, f"we saw teeth{mark} and body fat{NEEDED}, and more") for mark in (REF(8), " [8]") for q in ("saw teeth[9] and body fat, and", "saw teeth[88] and body fat, and", "saw teeth and body fat[8], and")])
rows("a word before the sign", "VERBATIM", ("so it rose.4 Then it", f"so it rose.{note(4)} Then it fell"), ("so it rose,4 and", "so it rose,⁴ and then"), ("5 ft.2 of it", "about 5 ft.<sup>2</sup> of it"))
rows("cut at the mark", "NOT_VERBATIM", ("4 Then it fell", f"it rose to 3.{note(4)} Then it fell"), ("4 people fell", f"it rose to 3.{note(4)} people fell"), note=INSIDE)
on = lambda pairs: [(q, f"for it costs {page} on Monday it") for q, page in pairs]
rows("cents and minutes raised with their point, or before the currency's sign", "VERBATIM", *on((("costs $5.99 on", "$5<sup>.99</sup>"), ("costs $1,005.99 on", "$1,005<sup>.99</sup>"), ("costs $5.995 on", "$5<sup>.995</sup>"), ("costs $5.9 on", "$5<sup>.9</sup>"), ("costs € 5,99 on", "€ 5<sup>,99</sup>"), ("at 10:30 on", "at 10<sup>:30</sup>"), ("at 9:30 on", "at 9<sup>:30</sup>"),
    ("costs 5,99 € on", "5,<sup>99</sup> €"), ("costs 5,99€ on", "5,<sup>99</sup>€"), ("costs 5,99 € on", "5<sup>,99</sup> €"), ("costs 5,99 € on", "5,⁹⁹ €"))))
rows("their point on the line: they may be a note", "UNVERIFIABLE", *on((q, page.format(high)) for q, page in (("costs $5.99 on", "$5.{}"), ("costs $15.99 on", "$15.{}"), ("costs $1,005.99 on", "$1,005.{}"), ("costs € 5,99 on", "€ 5,{}"), ("at 10:99 on", "at 10:{}"), ("at 9:99 on", "at 9:{}")) for high in ("<sup>99</sup>", "⁹⁹")), note=RAISED)
rows("as they are set, and without them", "VERBATIM", *on((q, page.format(high)) for q, page in (("costs $5.⁹⁹ on", "$5.{}"), ("costs $5.^99 on", "$5.{}"), ("at 10:⁹⁹ on", "at 10:{}")) for high in ("<sup>99</sup>", "⁹⁹")))
rows("but no mark after a price, and no figure of three", "NOT_VERBATIM", *[(q, f"for it costs {page} on Monday it") for q, page in (
    ("costs $5.12 on", "$5." + note(12)), ("costs $5.4 on", "$5.<sup>4</sup>"), ("costs $5.123 on", "$5.<sup>123</sup>"), ("costs $5.123 on", "$5.¹²³"), ("costs $599 on", "$5<sup>99</sup>"), ("costs $3.59 on", "$3.5<sup>9</sup>"), ("costs 599 € on", "5<sup>99</sup> €"),
    ("costs 5.99 on", "5.<sup>99</sup>"), ("in 2019,12 €5", "in 2019,<sup>12</sup> €5"), ("in 2019,12 € 5", "in 2019,<sup>12</sup> € 5"), ("costs 5,9 € on", "5,<sup>9</sup> €"), ("at 10:3 on", "at 10:<sup>3</sup>"), ("at 10:30 on", "at 10:" + note(30)), ("in 2019:12 on", "in 2019:<sup>12</sup>"), ("in 2019:12 on", "in 2019<sup>:12</sup>"), ("at 3.10:30 on", "at 3.10:<sup>30</sup>"), ("at 3.10:30 on", "at 3.10<sup>:30</sup>"), ("costs 5.99 on", "5<sup>.99</sup>"), ("at 10:3 on", "at 10<sup>:3</sup>"), ("at 10:305 on", "at 10<sup>:305</sup>"))], note=NUMBER)
rows("nor is a note that the page calls one, with its point", "NOT_VERBATIM", *on((q, f"{base}{mark.format(more)}") for q, base, more in (("costs $5.12 on", "$5", ".12"), ("costs $5,4 on", "$5", ",4"), ("costs 10:30 on", "10", ":30")) for mark in ('<sup><a href="#n4">{}</a></sup>', '<sup class="reference">{}</sup>')), note=NUMBER)
# 2.3.<sup>13</sup>C NMR: what is raised right before an element is its own, whatever stands before it
UPS = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹"); isotopes = lambda pairs: [(q, "we say " + page.format(*[up]) + " here") for q, page, n in pairs for up in (f"<sup>{n}</sup>", n.translate(UPS))]
rows("an isotope right after a number's point, comma or colon", "VERBATIM", *isotopes((q, page, n) for page, n, qs in (("2.3.{}C NMR spectra were taken", "13", ("13C NMR spectra", "¹³C NMR spectra", "2.3. 13C NMR spectra", "2.3.¹³C NMR spectra", "say 2.3. ¹³C NMR")), ("in 2019,{}C dates were", "14", ("14C dates", "2019, 14C dates")),
    ("of 0.7,{}Sr was", "87", ("87Sr was",)), ("of 1.5:{}Cs was", "137", ("137Cs was",)), ("of 0.7 ,{}Sr was", "87", ("87Sr was", "0.7, 87Sr was", "0.7 , 87Sr was")), ("de 1,5 :{}Cs était", "137", ("137Cs était", "1,5 : ¹³⁷Cs était", "1,5 :¹³⁷Cs était")), ("of 5·{}NH<sub>3</sub> was", "15", ("15NH3 was", "¹⁵NH₃ was"))) for q in qs))
rows("whatever is raised before it", "VERBATIM", *[(q, f"we saw 10<sup>6</sup> of them and 2.3.{up}C NMR here") for q in ("13C NMR here", "¹³C NMR here") for up in ("<sup>13</sup>", "¹³")])
rows("after a word's stop it is typed as on the page", "VERBATIM", *[(f"{at}{q}{e}", f"we say {at}{p}{e} here") for at in ("they said.", "at the end:", "(2)", "[2]", "it is") for e, n in (("C dates agree", "13"), ("H exchange", "2"))
     for up, low, high in ((n, f"<sup>{n}</sup>", n.translate(UPS)),) for q in (up, low, high, f"^{up}") for p in (low, high)])
rows("nor is it run on there", "UNVERIFIABLE", *isotopes((q, page, n) for page, n in (("as a white solid.{}H NMR (400 MHz) data", "1"), ("(82% yield).{}H NMR (400 MHz) data", "1")) for q in ("1H NMR (400 MHz)", "¹H NMR (400 MHz)")), note=TIED)
rows("a lowered figure before the point is one too", "VERBATIM", *[(q, f"we say in CDCl{low}.{high}C NMR (100 MHz) here") for low in ("<sub>3</sub>", "₃") for high in ("<sup>13</sup>", "¹³") for q in ("13C NMR (100", "¹³C NMR (100", "CDCl₃.¹³C NMR", "CDCl<sub>3</sub>.<sup>13</sup>C NMR")])
rows("told flat after an index", "VERBATIM", *[(q, f"we say in {page}.<sup>13</sup>C NMR of it") for q, page in (("in CDCl3.13C NMR", "CDCl<sub>3</sub>"), ("in CDCl3.13C NMR", "CDCl₃"))])
rows("run into the number as on the page", "UNVERIFIABLE", *isotopes((("say 2.3.13C NMR spectra were taken", "2.3.{}C NMR spectra were taken", "13"), ("de 2,3 :137Cs mesuré en 2019", "de 2,3 :{}Cs mesuré en 2019", "137"))), note=JOINED)
rows("without its figure", "UNVERIFIABLE", *isotopes((("C NMR spectra", "2.3.{}C NMR spectra", "13"),)), note=DOUBT)
rows("no isotope: a word, a name's first letter", "NOT_VERBATIM", *isotopes((("rose to 3.13In all", "it rose to 3.{}In all of it", "13"), ("rose to 3.13C. elegans", "it rose to 3.{}C. elegans worms", "13"), ("rose to 3.13Then", "it rose to 3.{}Then it fell", "13"))), ("rose to 3.4,5US officials say", "it rose to 3.<sup>4,5</sup>US officials say so"), note=NUMBER)
rows("typed in raised characters, a note is one still", "VERBATIM", *isotopes((("rose to 3.¹³Cats ate", "it rose to 3.{}Cats ate of it", "13"), ("rose to 3.¹³C. elegans", "it rose to 3.{}C. elegans worms", "13"), ("costs $5.⁹⁹CAD", "it costs $5.{}CAD", "99"))))
rows("nor what stands after a price or an hour", "UNVERIFIABLE", *isotopes((("costs $5.99CAD here", "it costs $5.{}CAD", "99"), ("open at 9:30PM here", "it is open at 9:{}PM", "30"))), note=RAISED)
rows("nor where a space stands before its point or colon", "UNVERIFIABLE", *isotopes((("coûte $5,99 ici", "il coûte $5 ,{} ici", "99"), ("ouvre à 10:30 ici", "il ouvre à 10 :{} ici", "30"), ("ouvre à 10 :30 ici", "il ouvre à 10&nbsp;:{} ici", "30"))), note=RAISED)
rows("a list of isotopes with a space before its comma", "VERBATIM", *[(f"a ratio of {typed}Nb decays", f"it is a ratio of {high}Nb decays there") for high in ("<sup>92</sup> ,<sup>94</sup>", "<sup>92 </sup>,<sup>94</sup>", f"{note(92)} ,{note(94)}") for typed in ("92,94", "⁹²,⁹⁴", "92 ,94")])
rows("a footnote's own number with its point", "NOT_VERBATIM", *[(f"1{sign}25 patients were", f"</p><p>{mark}25 patients were in it") for sign in ".:," for mark in (f"<sup>1{sign}</sup>", f'<sup><a href="#a">1{sign}</a></sup>')], )
rows("nor where the point is on the line", "NOT_VERBATIM", ("1.25 patients were", "</p><p><sup>1</sup>.25 patients were in it"), note=NUMBER)
rows("and what it is a note of", "VERBATIM", *[(q, "</p><p><sup>1.</sup>25 patients were in it") for q in ("25 patients were", "1. 25 patients were", "1. 25 patients were in it")])
raised, noted, linked, typeset = "<sup>{}</sup>".format, '<sup class="reference">{}</sup>'.format, lambda n: f'<sup><a href="#n{n}">{n}</a></sup>', lambda n: n.translate(UPS); shown = lambda page: re.sub("<[^>]*>", "", page)
INDEXED = [("of CO2", "of CO<sub>2</sub>"), ("of CO2", "of CO₂"), ("5 km2", "5 km<sup>2</sup>"), ("5 km2", "5 km²"), ("5 m2", "5 m<sup>2</sup>"), ("per m2", "per m<sup>2</sup>"), ("cells/mm3", "cells/mm<sup>3</sup>"), ("5 s−1", "5 s<sup>−1</sup>"), ("(SiO)2", "(SiO)<sub>2</sub>"), ("[M]2", "[M]<sub>2</sub>"), ("of x2", "of x<sub>2</sub>"), ("of C12", "of C₁₂"), ("Ca2+", "Ca<sup>2+</sup>")]
MARKS_THERE = [("1", way("1")) for way in (raised, noted, linked, typeset)] + [("12", way("12")) for way in (raised, linked)] + [("1,2", high) for high in ("<sup>1,2</sup>", "<sup>1</sup>,<sup>2</sup>", f"{linked(1)},{linked(2)}", '<sup><a href="#n1">1</a>,<a href="#n2">2</a></sup>', "¹,²")]
rows("a mark after the point of an index or of a unit's power, told flat or raised", "VERBATIM", *[(f"{q}{sign}{typed} The rest", f"we speak of it, {page}{sign}{high} The rest of it") for q, page in INDEXED for sign in ".," for n, high in MARKS_THERE for typed in (n, typeset(n))])
rows("no index and no list, though one stood before: a number on the line in a piece of its own", "NOT_VERBATIM", *[("rose to 3.2 Then", f"of CO<sub>2</sub> it rose to 3{empty}.<sup>2</sup> Then it fell") for empty in ("<sup></sup>", "<i></i>", "<sub></sub>")], note=NUMBER)
rows("nor another mark there", "NOT_VERBATIM", *[(f"{q}.{typed} The rest", f"we speak of it, {page}.{high} The rest of it") for q, page in INDEXED for n, high in MARKS_THERE for typed in (n + "4", n[:-1] + "7", typeset(n[:-1] + "7"))])
PLAIN = ("people", "people.", "people,", "people:", "“people.”", "people (all)", "people (all).", "in the US", "for men", "in H<sub>2</sub>O", "in H<sub>2</sub>O.", "about 5%", "about 5%.", "a ratio of ")
LISTS = [(sign.join(marks), high) for sign, marks in ((",", ("1", "2")), (",", ("12", "13", "14")), (", ", ("1", "2"))) for high in (raised(sign.join(marks)), "<sup>" + sign.join(f'<a href="#n{m}">{m}</a>' for m in marks) + "</sup>", *(sign.join(map(way, marks)) for way in (raised, linked, typeset)))]
rows("a list of marks after no number, told flat or raised", "VERBATIM", *[(f"{shown(b)}{typed} died there", f"all {b}{high} died there of it") for b in PLAIN for flat, high in LISTS for typed in (flat, typeset(flat))])
rows("and before an element, isotopes", "VERBATIM", *[(f"{shown(b)}{typed}Nb decays there", f"all {b}{high}Nb decays there") for b in ("a ratio of ", "in the US", "people.", "in H<sub>2</sub>O") for high in ("<sup>92,94</sup>", "<sup>92</sup>,<sup>94</sup>", f"{linked(92)},{linked(94)}", "⁹²,⁹⁴") for typed in ("92,94", "⁹²,⁹⁴")])
rows("after a number, typed with ^", "VERBATIM", *[(f"rose to {b}^{x},^{y} died", f"all rose to {b}{linked(x)},{linked(y)} died of it") for b in ("5", "5.", "5,", "2019") for x, y in ((1, 2), (12, 13))])
rows("after a number, raised as the page has it", "VERBATIM", *[(f"{shown(b)}{typeset(flat)} died there", f"all {b}{high} died there of it") for b in ("rose to 5", "rose to 5.", "in 2019", "of CD4", "by R<sup>2</sup>.", "by R²,") for flat, high in LISTS])
rows("and flat it makes another number", "NOT_VERBATIM", *[(f"{b}{flat} died there", f"all {b}{high} died there of it") for b in ("rose to 5", "rose to 5.", "rose to 5,", "in 2019", "of CD4") for flat, high in LISTS], note=NUMBER)
rows("a power's decimal typed in raised characters, with its point on the line for want of a raised one", "VERBATIM", *[(f"it is {b}{typed} of it", f"and it is {b}<sup>{high}</sup> of it all") for b in ("10", "2", "x", "5 km", "e") for typed, high in (("⁶.⁴", "6.4"), ("⁻⁰.⁵", "−0.5"), ("⁻⁰.⁵", "-0.5"), ("⁰,⁵", "0,5"), ("¹·²⁵", "1·25"))])
rows("and no other power", "NOT_VERBATIM", *[(f"it is {b}{typed} of it", f"and it is {b}<sup>{high}</sup> of it all") for b in ("10", "2", "e") for typed, high in (("⁶.⁵", "6.4"), ("⁰.⁵", "−0.5"), ("⁻⁰.⁵", "0.5"), ("⁶.⁴", "64"), ("⁶.⁴", "6"))])
rows("nor one that ends before the point", "NOT_VERBATIM", *[(f"it is {b}⁶.⁴ of it", f"and it is {b}<sup>6</sup>.4<sup>5</sup> of it all") for b in ("10", "2")], note=NUMBER)
rows("a range typed in raised characters", "VERBATIM", *[(f"{b}{typed} died there", f"all {b}{high} died there of it") for b in ("people", "people.", "rose to 5", "in 2019") for typed, high in (("¹–³", "<sup>1–3</sup>"), ("¹⁻³", "<sup>1–3</sup>"), ("¹,³–⁵", "<sup>1,3–5</sup>"), *((f"¹{sign}³", f"<sup>1{sign}3</sup>") for sign in "-−:;·."), ("¹,³–⁵", '<sup><a href="#n1">1</a>,<a href="#n3">3</a>–<a href="#n5">5</a></sup>'))])
rows("but no other list", "NOT_VERBATIM", *[(f"{b}{typed} died there", f"all {b}{high} died there of it") for b in ("people", "people.", "rose to 5", "rose to 5.", "of CD4") for typed, high in (("¹,³", "<sup>1,2</sup>"), ("¹,²", "<sup>1,2,3</sup>"), ("¹,²", "<sup>1</sup>,<sup>3</sup>"), ("¹–³", "<sup>1–4</sup>"))])
rows("each sign of a list in a tag of its own", "VERBATIM", *[(f"{b}1,3{dash}5 died", f"all {b}<sup>1</sup><sup>,</sup><sup>3</sup><sup>{dash}</sup><sup>5</sup> died of it") for b in ("people", "people.", "people (all)") for dash in "–-−"])
rows("after a single letter, where the page says that they are notes", "VERBATIM", *[(f"of type A1{sign}2 in", f"it is of type A{noted(1)}{sign}{noted(2)} in it") for sign in ",."])
rows("one of several, whose letter is a capital", "VERBATIM", *[(f"all men{own} died there", f"all men{noted('[A]')}{noted('[B2]')} died there") for own in ("[A]", "[B2]", "[a]")], note=NOTES)
rows("one of several in the text", "VERBATIM", *[(f"{b}{own} died there", f"all {b}[1][2, 4] died there") for b in ("men", "rose to 5", "in 2019.") for own in ("[1]", "[2, 4]")], note=MARKS)
rows("and none that is not there", "NOT_VERBATIM", *[(f"{b}{own} died there", f"all {b}[1][2, 4] died there") for b in ("men", "rose to 5", "in 2019.") for own in ("[2]", "[4]", "[12]", "[1, 2, 4]", "[2-4]", "1", "2, 4")])
rows("a letter after a stop is no figure", "VERBATIM", ("rose to 5.a Then", f"it rose to 5.{noted(1)},{noted('a')} Then it fell"), note=NOTES)
# what stands on the two sides of a mark that is left out is not one word, nor one number
AROUND = [(NOTES, mark) for mark in (noted("[1]"), noted("[1]") + noted("[2]"), linked(1))] + [(MARKS, mark) for mark in ("[1]", " [1]", "[1][2]", "[1, 2]", raised("[1]"), '[<a href="#n1">1</a>]')]
around = lambda *pairs, mark: [(f"it is {q} of us", f"so it is {page.format(mark)} of us then") for q, page in pairs]
for told, mark in AROUND:
    rows("a mark left out: no one number", "NOT_VERBATIM", *around(("20195 men", "2019{}5 men"), ("2019.5 men", "2019.{}5 men"), ("2019 .5 men", "2019 .{}5 men"), ("2019,5 men", "2019&nbsp;,{}5 men"), ("5,5 men", "5,{}5 men"), ("5:30 men", "5:{}30 men"), ("5·5 men", "5·{}5 men"), ("10^6.5 men", "10<sup>6</sup>.{}5 men"), ("3.55 men", "3.5{}5 men"), mark=mark))
    rows("nor one word", "NOT_VERBATIM", *around(("menand women", "men{}and women"), ("CD4T cells", "CD4{}T cells"), ("2019In all", "2019{}In all"), ("men5 women", "men{}5 women"), mark=mark))
    rows("they are two", "VERBATIM", *around(("2019 5 men", "2019{}5 men"), ("2019. 5 men", "2019.{}5 men"), ("2019 , 5 men", "2019 ,{}5 men"), ("5, 5 men", "5,{}5 men"), ("men and women", "men{}and women"), ("2019 In all", "2019{}In all"), mark=mark), note=told)
    rows("but not where a sign or a letter after a stop shows that", "VERBATIM", *around(("2010–2015 men", "2010{}–2015 men"), ("5% men", "5{}% men"), ("2019.And then", "2019.{}And then"), ("5%5 men", "5%{}5 men"), ("men.5 women", "men.{}5 women"), ("men ,5 women", "men ,{}5 women"), ("(all)5 men", "(all){}5 men"), ("“all”5 men", "“all”{}5 men"), ("(all)and then", "(all){}and then"), mark=mark), note=told)
    rows("nor where a lowered or a raised figure stands there", "VERBATIM", *around(("CO2 men", "CO{}<sub>2</sub> men"), ("5 km2 men", "5 km{}² men"), mark=mark), note=told)
for ways, told in (((noted, linked), None), ((raised, typeset), NUMBER)): rows("a plain mark before a raised figure: no one number", "NOT_VERBATIM", *[(f"rose to {b}2 Then", f"it rose to {b}[1]{way('2')} Then it") for b in ("5", "5.", "2019", "3.5") for way in ways], note=told)
for mark, told in (("[1]", NUMBER), (linked(1) + "–", None)): rows("nor a letter that makes a power", "NOT_VERBATIM", *[(f"rose to {b}{n} Then", f"it rose to {b}{mark}<sup>{n}</sup> Then it") for b in ("10", "2") for n in "nx"], note=told)
rows("nor any power", "NOT_VERBATIM", *[(f"rose to {b}{n} Then", f"it rose to {b}{mark}<sup>{n}</sup> Then it") for b in ("10", "2") for n in ("−6", "-6", "−n", "n+1") for mark in ("[1]", noted("[1]"))], note=NUMBER)
for mark, told in (("[1]", MARKS), (noted("[1]"), NOTES)): rows("which is there as it is set", "VERBATIM", *[(f"rose to {b}^{typed} Then", f"it rose to {b}{mark}<sup>{n}</sup> Then it") for b in ("10", "2") for typed, n in (("-6", "−6"), ("{−n}", "−n"), ("{n+1}", "n+1"), ("n", "n"))], note=told)
for mark, told in (("[1]", MARKS), (linked(1) + "–", NOTES), (noted(1) + "–", NOTES)): rows("but a letter that is a mark", "VERBATIM", *[("rose to 5a Then", f"it rose to 5{mark}{way('a')} Then it") for way in (noted, linked)], note=told)
rows("raised it is there", "VERBATIM", *[(f"rose to {b}{typed} Then", f"it rose to {b}[1]{way('2')} Then it") for b in ("5", "2019") for typed in ("²", "^2") for way in (noted, linked)], note=MARKS)
for b in ("5", "5.", "5,", "5 ,", "2019", "$5", "10<sup>6</sup>"):                          # of two marks the second alone, right against the number
    for way, between in [(way, between) for way in (raised, linked) for between in (",", "–", " ", "<sup>,</sup>")]:
        for *marks, n in ("12", "123", "13", "*2", ("[1]", "2"), "a2"):
            for then in (" Then it", ""):
                quote, page = f"rose to {b.replace('<sup>', '^').replace('</sup>', '')}{n}{then}", f"it rose to {b}{between.join(map(way, (*marks, n)))} Then it fell"; c = check(quote, page)
                case(f"a mark kept without the one before it runs into no number: {quote!r} on {page!r}", c.verdict != "VERBATIM", c.verdict)
for page in [f"it rose to 5{first}.{way('2')} Then it fell" for first in (linked("a"), linked("1"), noted("[1]"), raised("[1]")) for way in (raised, noted, linked)]: c = check("rose to 5.2 Then", page); case(f"nor over a stop between the two: {page!r}", c.verdict == "NOT_VERBATIM", c.verdict)
rows("typed as the page's text runs, its lowered figure in a character", "VERBATIM", *[(f"of CO₂{sign}{flat} The rest", f"we speak of CO₂{sign}{high} The rest of it") for sign in ".," for flat, high in MARKS_THERE])
rows("and one that is typed raised is there", "VERBATIM", *[(f"rose to {b}{typed} Then it", f"it rose to {b}{way('1')},{way('2')} Then it fell") for b in ("5", "5.", "2019") for typed in ("²", "^2", "<sup>2</sup>") for way in (noted, linked)], note=NOTES)
rows("a letter's power and a mark after its point: told flat it may be one power", "UNVERIFIABLE", *[(f"by {q}{sign}3 The rest", f"it was told by {page}{sign}{way('3')} The rest of it") for q, page in (("R2", "R<sup>2</sup>"), ("x2 = R2", "x<sub>2</sub> = R<sup>2</sup>"), ("x2", "x²"), ("R^2", "R<sup>2</sup>"), ("(1 + r)2", "(1 + r)<sup>2</sup>"), ("x−1", "x<sup>−1</sup>"), ("5+6", "5+<sub>6</sub>")) for sign in ".," for way in (raised, noted, linked)], note=RAISED)
rows("a power of a number, a number and a name are none", "NOT_VERBATIM", *[(f"by {q}.3 The rest", f"it was told by {page}.{way('3')} The rest of it") for q, page in (("10^6", "10<sup>6</sup>"), ("10^6", "10⁶"), ("5", "5"), ("CD4", "CD4"), ("5_2", "5<sub>2</sub>")) for way in (raised, noted, linked)], note=NUMBER)


# ---------------------------------------------------------------- a letter with a mark on it is a letter
rows("a word cut at a letter that carries a mark, or the mark cut from it", "NOT_VERBATIM",
     ("able to walk again", "he was un\u0338able to walk again"), ("the mean x", "the mean x\u0304 of it"),
     ("a price of 5", "a price of 5\u0336 6 dollars"), ("able to walk again", "he was un\u0338\u0304able to walk again"), note=INSIDE)
rows("a mark of its own, on no letter, cuts nothing", "VERBATIM",
     ("yes to that", "he said \u02d8yes to that"), ("the mean x\u0304 was", "the mean x\u0304 was 3"), ("he said yes", "he said yes \u02d8 to that"))
pile = "a" + "\u0315" * 5000 + "\u0300" * 5000
case("thirty marks of a pile on one letter are kept, whatever Python makes of them", len(D.normalize(pile)) == 31 and len(D._fold(pile)) == 1
     and D.normalize("\u2605" * 40) == "\u2605" * 40, len(D.normalize(pile)))
case("a piece that is only a space, and is taken away, does no harm",
     D.find_quote("so many of it", "<p>(<sup>10</sup> <sup>6</sup><sup class=reference>7</sup>so many of it</p>")[0] == "as set" or D.find_quote("so many of it", "<p>(<sup>10</sup> <sup>6</sup><sup class=reference>7</sup>so many of it</p>")[0] == "notes")
case("a pile in a raised piece too", len(D.strip_markup("a<sup>" + pile + "</sup>").strip()) == 32 and check("said so again", f"a<sup>{pile}</sup> said so again").verbatim)

# ---------------------------------------------------------------- when nobody can say, abstain
rows("raised figure that may be part of the number", "UNVERIFIABLE",
     ("in 2019 the firm grew", "in 2019<sup>3</sup> the firm grew"),
     ("a χ of 8.54 was found", "a χ<sup>2</sup> of 8.54 was found"),
     ("the US said so again", "the US<sup>2</sup> said so again"),
     ("at 5 pm they met again", "at 5 pm<sup>2</sup> they met again"),
     ("what he believed in at last", "what he believed in<sup>2</sup> at last"),
     ("in the 1990s it fell again", "in the 1990s<sup>2</sup> it fell again"),
     ("a price of $10 was paid", "a price of $10<sup>6</sup> was paid"),
     ("a milligram of Po emits more", "a milligram of <sup>210</sup>Po emits more"),
     ("dated by C in the wood", 'dated by <a href="/wiki/Dating#c14"><sup>14</sup>C</a> in the wood'),
     ("masses in GeV/c for each", 'masses in <a href="/wiki/Electronvolt#Mass">GeV/<i>c</i><sup>2</sup></a> for each'), note=DOUBT)

rows("a link alone, on what looks like a power: it may lead to a note, or to what the power is", "UNVERIFIABLE",
     ("about 10 cells in all", 'about 10<a href="#power"><sup>6</sup></a> cells in all'),
     ("about 10 cells in all", 'about 10<sup><a href="#n6">6</a></sup> cells in all'),
     ("an area of 5 km in all", 'an area of 5 km<sup><a href="#n2">2</a></sup> in all'), note=DOUBT)
rows("but a class that says note is believed", "VERBATIM",
     ("about 10 cells in all", 'about 10<sup class="reference"><a href="#n6">6</a></sup> cells in all'),
     ("an area of 5 km in all", 'an area of 5 km<sup id="fnref2"><a href="#n2">2</a></sup> in all'), note=NOTES)
rows("[1] straight after a lone letter is an index or a note", "UNVERIFIABLE",
     ("the value of x is 10", "the value of x[1] is 10"), ("so vitamin C is good", "so vitamin C[1, 2] is good"), note=DOUBT)
LINK4 = '<sup><a href="#n4">4</a></sup>'
rows("a doubtful one beside a mark that is kept", "UNVERIFIABLE", ("people[1] a width of 5 in", f"for people<sup>[1]</sup> a width of 5 in{LINK4} too"), ("people[1] a width of 5 mm was", f"for people[1] a width of 5 mm{LINK4} was too"),
     *[(f"people[1] of vitamin C a day", f"for people{m} of vitamin C[2] a day too") for m in ("<sup>[1]</sup>", "[1]")], ("vitamin C[2] and vitamin D a day", "for vitamin C[2] and vitamin D[3] a day too"), ("vitamin C and vitamin D[3] a day", "for vitamin C[2] and vitamin D[3] a day too"),
     ("vitamin C and vitamin D a day", "for vitamin C[2] and vitamin D[3] a day too"), ("people of vitamin C[2] a mean of 5 mm was", f"for people[1] of vitamin C[2] a mean of 5 mm{LINK4} was too"), note=DOUBT)
rows("and one kept with another number", "NOT_VERBATIM", ("vitamin C[4] and vitamin D a day", "for vitamin C[2] and vitamin D[3] a day too"), ("people[3] of vitamin C a day", "for people[1] of vitamin C[2] a day too"))
rows("x[1] is there as the page has it", "VERBATIM", ("vitamin C[2] and vitamin D[3] a day", "for vitamin C[2] and vitamin D[3] a day too"))
rows("but not after a space, nor after a word", "VERBATIM",
     ("so vitamin C is good", "so vitamin C [1, 2] is good"), ("the US said so again", "the US[3] said so again"),
     ("in 2019 the firm grew", "in 2019[3] the firm grew"), note=MARKS)

rows("a power that stands after a space is a power", "VERBATIM",
     *[("about 10^6 cells in all", f"about 10{x} cells in all") for x in (" <sup>6</sup>", "\n<sup>6</sup>", " ⁶", " ^6", " ^ 6", "^ 6", " <sup> 6</sup>")], ("about 10 ^ 6 cells in all", "about 10⁶ cells in all"), ("so 2^10 of them", "so 2 ^ 10 of them"),
     ("about 10⁻⁶ of it", "about 10 <sup>−6</sup> of it"), ("ran 3 1/2 hours in all", "ran 3 <sup>1</sup>/<sub>2</sub> hours in all"))
rows("and leaving it out is noticed", "NOT_VERBATIM", *[(q, f"about 10{x} cells in all") for q in ("about 10 cells in all", "about 10", "about 106 cells in all") for x in (" <sup>6</sup>", " ⁶", " ^6")], note=NUMBER)
rows("the caret that opens a line of notes is no power", "VERBATIM",
     *[(q, f"<ol><li>^ Jones, pp. 1–{n}</li><li>^ {x} was held</li></ol>") for n in (23, 10, 2) for q, x in (("2019 Census was held", "2019 Census"), ("Smith (2001) was held", "Smith (2001)"))],
     ("10 Downing Street was held", "<ol><li>^ Jones, pp. 1–23</li><li>^ 10 Downing Street was held</li></ol>"))
rows("a power with a point or a fraction in it is whole with it", "NOT_VERBATIM",
     ("about 10^2", "about 10<sup>2.5</sup> times more"), ("about 10^1", "about 10^1/2 times more"), ("about 10^1", "about 10<sup>12</sup> cells"),
     ("about 10^7 cells", "about 10<sup>6</sup> cells"), ("about 10^6 cells", "about 10 cells"), ("from 10^6 to 10^7", "from 10⁶ to 10⁸"), note=NUMBER)
rows("nor is what follows its point", "NOT_VERBATIM", ("5 times more", "about 10<sup>2.5</sup> times more"), note=INSIDE)
rows("the same", "VERBATIM", ("about 10^2.5 times more", "about 10<sup>2.5</sup> times more"), ("about 10^2", "it is about 10<sup>2</sup>. 5 times more"))
SPLIT = ["10<sup>−</sup><sup>6</sup>", "10<sup>-</sup><sup>6</sup>", "10<sup><i>–</i></sup><span><sup>6</sup></span>"]
rows("a power set in two raised pieces", "VERBATIM", *[(q, f"about {x} of it") for q in ("about 10^-6 of it", "about 10⁻⁶ of it") for x in SPLIT],
     ("for ages 5+ and up", "for ages 5<sup>+</sup> and up"), ("10 W m-2 in all", "10 W m<sup>−</sup><sup>2</sup> in all"))
rows("a charge and then a note", "VERBATIM", ("some Na+ was", "some Na<sup>+</sup><sup>7</sup> was"), note=MARKS)
rows("and flattened", "NOT_VERBATIM", *[(q, f"about {x} of it") for q in ("about 10-6 of it", "about 10 of it") for x in SPLIT[:2]], note=NUMBER)
rows("a raised figure after a range or a half may be a note", "UNVERIFIABLE",
     *[("for 5-10 of them", f"for {x}<sup>7</sup> of them") for x in ("5–10", "5-10", "5 – 10", "5 - 10", "5—10", "5–10")],
     ("for 1/2 of them", "for 1/2<sup>7</sup> of them"), ("for 3½ of them", "for 3 1/2<sup>7</sup> of them"), ("set at 1:2 in all", "set at 1:2<sup>7</sup> in all"),
     ("a 10^2 rise in all", "a 10^2<sup>7</sup> rise in all"), note=DOUBT)
rows("but not after a range of powers, or one part in a million", "NOT_VERBATIM",
     *[("from 10^6-10 of them", f"from {x} of them") for x in ("10<sup>6</sup>–10<sup>8</sup>", "10⁶–10⁸", "10⁶ – 10⁸", "10^6-10<sup>8</sup>")],
     *[("from 10^-6-10 of them", f"from {x} of them") for x in ("10<sup>−6</sup>–10<sup>8</sup>", "10⁻⁶–10⁸")],
     ("for 10^6/10 of them", "for 10<sup>6</sup>/10<sup>7</sup> of them"), ("for 1/10 of them", "for 1/10<sup>6</sup> of them"), ("set at 1:10 in all", "set at 1:10<sup>6</sup> in all"), note=NUMBER)
rows("a range is not its end with a minus sign", "UNVERIFIABLE",
     *[(q, f"for {x} of them") for q in ("-10 of them", "–10 of them", "- 10 of them", "−10 of them") for x in ("5-10", "5–10", "5 – 10", "5%–10", "$5–10", "5°–10")],
     ("-$10 of them", "for $5–$10 of them"), ("-.5 of them", "for .1–.5 of them"), note=TIED)
rows("a minus sign is one", "VERBATIM", *[("-10 of them", f"for{x}−10 of them") for x in (" ", " (", " — ", ": ", ", ")], ("-year-olds of them", "for 5-year-olds of them"), ("-19 of them", "for COVID-19 of them"))
rows("a formula without its power, or a bracket without the figure set against it", "UNVERIFIABLE",
     *[("it grows as (1 + x)", f"it grows as (1 + x){x} in all") for x in ("<sup>4</sup>", "<sup>2</sup>", "⁴", "4")], ("said the nations (UN)", "said the nations (UN)1 so"), note=DOUBT)
C14 = ["from 31 <sup>14</sup>C dates", "from 31 ¹⁴C dates", "from 10 <sup>14</sup>C dates", "from 10 ¹⁴C dates", "from 2\n<sup>14</sup>C dates"]
rows("two numbers that stand side by side are two", "VERBATIM",
     *[(re.sub("<[^>]*>", "", x).replace("¹⁴", "14").replace("\n", " "), x + " in all") for x in C14], *[(re.split("[<¹]", x)[0].strip(), x + " in all") for x in C14],
     ("a row of 5 .5 in all", "a row of 5</td><td>.5 in all"), ("a row of 5", "a row of 5</td><td>.5 in all"), (".5 in all", "a row of 5</td><td>.5 in all"), ("he said so. 5 in all", "he said so . 5 in all"),
     *[(q, "for CO<sub>2</sub> 100 ppm of it") for q in ("for CO2 100 ppm of it", "for CO2", "100 ppm of it")], ("for 31/2 of it", "for 31/2 of it"), ("31/2 of it", "for 20 31/2 of it"),
     *[(q, f"for {x} 35.2 mg of it") for q in ("for SO42- 35.2 mg", "for SO4^2- 35.2 mg", "for SO42-") for x in ("SO<sub>4</sub><sup>2−</sup>", "SO₄²⁻")], ("35.2 mg of it", "for SO<sub>4</sub><sup>2−</sup> 35.2 mg of it"),
     *[(q, "for 5 x<sub>1</sub> of it") for q in ("for 5", "x1 of it", "for 5 x1 of it")], ("for 3 x 4 of it", "for 3×4 of it"), ("for 3x4 of it", "for 3 × 4 of it"), ("for 3 * 4 of it", "for 3 × 4 of it"))
LIST = "<div>{0}</div><div>\n<div><p><span><sup>{0}</sup></span>  Mill, James, it is said</p></div></div>"
rows("the number at the head of a note, a verse or a table's cell is no power of what the block before it ends with", "VERBATIM",
     *[(f"{n} Mill, James, it is said", LIST.format(n)) for n in (1, 2, 10, 13)], ("48:5", "<h2>Verse 48:5</h2>\n<p>\n\n<sup>5</sup>For at the ascent of it"),
     ("5For at the ascent of it", "<h2>Verse 48:10</h2>\n<p>\n\n<sup>5</sup>For at the ascent of it"), *[("some of them 10", f"some of them 10{x} of it") for x in ("</p><p>⁶", "<br>⁶", "</td><td><sup>6</sup>")])
rows("and it may be left out", "VERBATIM", *[("Mill, James, it is said", "10" + LIST.format(n)) for n in (2, 10)])
rows("and it may be left out where no space parts it from the first word", "VERBATIM", ("For at the ascent of it", "<h2>Verse 48:10</h2>\n<p>\n\n<sup>5</sup>For at the ascent of it"),
     ("some of them 2019 by it", "some of them 2019 ⁶ by it"), note=MARKS)
rows("and are not one", "NOT_VERBATIM", ("5.5 in all", "a row of 5</td><td>.5 in all"), ("for 5x1 of it", "for 5 x<sub>1</sub> of it"), ("for 5-35.2 mg", "for SO<sub>4</sub><sup>5−</sup> 35.2 mg of it"))
rows("the space of 5 100 may part two numbers or thousands", "UNVERIFIABLE", ("they took 5", "they took 5 100 mg pills"), ("100 mg pills", "they took 5 100 mg pills"), note=JOINED)
rows("but 3 1/2 is one number", "NOT_VERBATIM", *[(q, f"they took {x} pills in all") for q in ("they took 3", "1/2 pills in all") for x in ("3 1/2", "3½", "3 <sup>1</sup>/<sub>2</sub>")],
     ("they took 5", "they took 5 15/16 pills"), note=INSIDE)
rows("two doubtful figures in one sentence, one kept by the quotation and one left out", "UNVERIFIABLE",
     *[(q, f"so {x} it was") for q in ("so R2 rose in 2019 it was", "R2 rose in 2019", "R² rose in 2019") for x in ("R² rose in 2019³", "R<sup>2</sup> rose in 2019<sup>3</sup>")],
     ("the χ2 test of 2019", "the χ² test of 2019³ was"), ("about 10^n of it", "about 10<sup>n</sup><sup>7</sup> of it"), ("210Po was there in 2019", "so ²¹⁰Po was there in 2019³"), ("an area of 5 km2 of it", "an area of 5 km<sup>2</sup><sup>7</sup> of it"),
     ("(1 + x)^4 grew by 2019", '"(1 + x)<sup>4</sup> grew by 2019³'), ("-5 x2 of 10,000 in all", "it was –5 x² of 10,000<sup>12</sup> in all"), ("so R rose in 2019 it was", "so R² rose in 2019³ it was"), note=DOUBT)
rows("and none is kept that the quotation has only by chance", "UNVERIFIABLE",
     ("7 of (1 + x) and so on", "7 of (1 + x)⁷ and so on"), ("said it was 5 m/s", "said it was 5 m/s<sup>a</sup> then"), ("7 said so in 2019", "7 said so in 2019⁷ then"), ("the US used 30 of it", "the US³ used 30 of it"), note=DOUBT)
rows("nor does it hide a change", "NOT_VERBATIM", *[(q, "so R² rose in 2019³ it was") for q in ("so R3 rose in 2019 it was", "so R2 rose in 2018 it was", "so R2 fell in 2019 it was")])
rows("a letter raised after a unit or a decade may be a note", "UNVERIFIABLE", ("in the 1990s it grew", "in the 1990s<sup>a</sup> it grew"), ("at 5 m/s it grew", "at 5 m/s<sup>b</sup> it grew"), note=DOUBT)
rows("a mark says nothing of the figure after it", "VERBATIM", *[("so many nations grew", f"so many nations{x} grew") for x in ("<sup>3</sup><sup>4</sup>", "³<sup>4</sup>", "<sup>3</sup>,<sup>4</sup>")],
     ("many of them -- 10^6-10^8 in all", "many of them<sup>7</sup> — 10<sup>6</sup>–10<sup>8</sup> in all"), note=MARKS)
rows("nor does the comma before an isotope belong to the note before it", "VERBATIM", *[(f"many nations{x} 14C dates", f"many nations<sup class=reference>3</sup>{x} <sup>14</sup>C dates") for x in (",", ";")], note=NOTES)
rows("a power after a dash and a space", "VERBATIM", ("at 5 m/s2 - 10^-6 of it", "at 5 m/s<sup>2</sup> - 10 <sup>-6</sup> of it"))
rows("and flattened", "NOT_VERBATIM", ("at 5 m/s2 - 10-6 of it", "at 5 m/s<sup>2</sup> - 10 <sup>-6</sup> of it"), note=NUMBER)
rows("beside another number and tied, both", "UNVERIFIABLE", ("106", "they had 5 106–200 of it"), ("106", "they had 5 106 −10–5 of it"), ("2019-12-25", "at 10,000.50 - 2019-12-25 106 of it"), note=TIED)
HIDDEN = [f"about {x} of it" for z in ("&#8203;", "&shy;", "\u2060", "&#8206;", "\ufeff", "&zwnj;") for x in (f"10{z}<sup>6</sup>", f"10<sup>{z}6</sup>", f"10<sup>6{z}</sup>", f"1{z}0{z}⁶", f"10{z} <sup>{z}6</sup>", f"10 {z}<sup>6</sup>", f"10{z}{z}<sup>{z}{z}6</sup>")]
rows("a character nobody sees beside a raised figure or in it changes nothing", "VERBATIM", *[(f"about {q} of it", x) for x in HIDDEN for q in ("10^6", "10⁶")], ("about 10^-6 of it", "about 10<sup>-&#8288;6</sup> of it"), ("3 1/2 of it", "3&#8203;<sup>1</sup>&#8288;/&#8203;<sub>2</sub> of it"), ("5 km2 of it", "5 km&#8288;<sup>&#8203;2</sup> of it"))
rows("and the changed figure is still one", "NOT_VERBATIM", *[(f"about {q} of it", x) for x in HIDDEN for q in ("106", "10")], ("about 10-6 of it", "about 10<sup>-&#8288;6</sup> of it"), note=NUMBER)
rows("a doubtful figure beside one is still doubtful", "UNVERIFIABLE", ("in 2019 the", "in 2019&#8203;<sup>&#8288;3</sup> the"), ("the US said", "the US&#8288;<sup>2</sup> said"), note=DOUBT)
rows("a note mark beside one", "VERBATIM", *[("many nations grew", f"many nations{x} grew") for x in ("&#8203;<sup>3</sup>", "<sup>&#8203;3</sup>", "&#8288;³", "<sup>&#8203;[3]&#8203;</sup>", "&#8203;<sup>&#8203;*</sup>")], note=MARKS)
rows("a raised piece of nothing but such", "VERBATIM", *[("many nations grew", f"many nations{x} grew") for x in ("<sup>&#8203;</sup>", "<sup> </sup>", "<sup></sup>", "<sup>&reg;</sup>", "&#8203;")])
POWER = ("10<sup>- 6</sup>", "10<sup>−&nbsp;6</sup>", "10<sup>&minus; 6 </sup>", "10<sup>–&thinsp;6</sup>", "10<sup>-</sup> <sup>6</sup>", "10<sup>−</sup>\n<sup>6</sup>", "10<sup>−</sup>&nbsp;<sup>6</sup>")
rows("a space inside a power, or between its two halves", "VERBATIM", *[(f"about {q} of it", f"about {x} of it") for x in POWER for q in ("10^-6", "10⁻⁶")])
rows("and flattened, the space or none", "NOT_VERBATIM", *[(f"about {q} of it", f"about {x} of it") for x in POWER for q in ("10-6", "10")], ("about 10- 6 of it", "about 10<sup>- 6</sup> of it"), note=NUMBER)
rows("any space at all between 10 and its power", "VERBATIM", *[(f"about {q} of it", f"about 10{x} of it") for x in ("&hairsp;<sup>6</sup>", "\t<sup>6</sup>", "\r\n<sup>6</sup>", "&emsp;&nbsp;<sup>6</sup>", "  ⁶", "\r\n ⁶", "&hairsp;&hairsp;⁶") for q in ("10^6", "10⁶")])
rows("and left out", "NOT_VERBATIM", *[("about 10 of it", f"about 10{x} of it") for x in ("&hairsp;<sup>6</sup>", "\t<sup>6</sup>", "\r\n<sup>6</sup>", "&emsp;&nbsp;<sup>6</sup>", "  ⁶", "\r\n ⁶", "&hairsp;&hairsp;⁶")], note=NUMBER)
rows("two halves with a word between them are two pieces", "NOT_VERBATIM", ("about 10^-6 of it", "about 10<sup>-</sup> and <sup>6</sup> of it"))
rows("nor is one half at a paragraph's end and one at the next one's head a power", "NOT_VERBATIM", ("about 10^-6 of it", "<p>about 10<sup>-</sup></p><p><sup>6</sup> of it</p>"), note=NUMBER)
BRACKETED = ("3)", "a)", "(1,2)", "(1, 2)", "(1–3)", "(1 - 3)", "(1)(2)", "(1), (2)", "(a,b)", "(iv)", "(1a)", "3, 4)", "*)", "**)", "a,*", "*,a", "a,b,*", "1; *", "*, †")
BARE = ("3/", "a/", "1,a", "1,2,a", "a,1", "1a,2b", "1a", ",4", ", 4", ",a", "3 a", "3, iv", "iv, 3", "3 – 5", "3;4", "3-5", "12;", "3.")
rows("a note mark as statistics offices, journals and German pages write it", "VERBATIM", *[("many nations grew", f"many nations<sup>{x}</sup> grew") for x in BRACKETED + BARE],
     *[("in 2019 the", f"in 2019<sup>{x}</sup> the") for x in BRACKETED if not x[0] in "1"], *[("the US said", f"the US<sup>{x}</sup> said") for x in ("3)", "*)", "(1,2)", "a,*")], ("many nations grew", "many nations<sup>3</sup><sup>,4</sup> grew"), note=MARKS)
rows("and after a number, where it may be a power", "UNVERIFIABLE", *[("in 2019 the", f"in 2019<sup>{x}</sup> the") for x in BARE if x != ", 4"], *[(f"about {b} of it", f"about {b}<sup>{x}</sup> of it") for b in ("10", "2") for x in ("(6)", "(n)", "(1,2)", "(a)")], note=DOUBT)
for want, quote in (("VERBATIM", "10 6 cells of it"), ("NOT_VERBATIM", "106 cells of it")):
    rows("a tag of a page's own parts two numbers, with a colon in its name or without", want, *[(quote, f"<{x}>10</{x}><{x}>6 cells of it</{x}>") for x in ("ui:cell", "x-cell", "g:td", "cell")])
WORD = [(f"<{x}>", f"</{x.split()[0]}>") for x in ('st1:metricconverter ProductID="5 km" w:st="on"', "st2:place", "o:p", "w:sdt", "nobr", "strike", "acronym", "data", "output", "ACRONYM")]
rows("a tag of Word's or of old HTML is no paragraph's edge: a power after it", "NOT_VERBATIM", *[(q, f"about {a}{x}{b}<sup>{e}</sup> of it") for a, b in WORD for q, x, e in (("about 10 of it", "10", "6"), ("about 106 of it", "10", "6"))], note=NUMBER)
rows("and a unit's power", "NOT_VERBATIM", *[("about 5 km of it", f"about {a}5 km{b}<sup>2</sup> of it") for a, b in WORD])
rows("and the same power typed", "VERBATIM", *[(q, f"about {a}{x}{b}<sup>{e}</sup> of it") for a, b in WORD for q, x, e in (("about 10^6 of it", "10", "6"), ("about 5 km2 of it", "5 km", "2"))])
rows("nor does it part a word from what is set against it", "VERBATIM", *[("in Paris's streets for $10,000", f"in {a}Paris{b}'s streets for ${a}10,000{b}") for a, b in WORD])
rows("a note as Word exports it", "VERBATIM", *[("many nations, which grew", f'many nations<a href="#_ftn1"><span class=MsoFootnoteReference><![if !supportFootnotes]><span>{x}</span><![endif]></span></a>, which grew') for x in ("[1]", "[12]", "[1, 2]")], note=MARKS)
rows("a declaration is no paragraph's edge", "NOT_VERBATIM", *[("about 10 of it", f"about 10{x}<sup>6</sup> of it") for x in ("<![CDATA[]]>", "<!x>", "<!>", "<?php ?>", "</ a>", "<![endif]>", "<![endif]-->")], note=NUMBER)
rows("what a drawing sets is not run together", "NOT_VERBATIM", ("about 106 of it", "about <svg><text>10</text><text>6</text></svg> of it"))
rows("nor is Word's mathematics, which is not read", "UNVERIFIABLE", ("about 106 of it", "about <m:oMath><m:sSup><m:e><m:r>10</m:r></m:e><m:sup><m:r>6</m:r></m:sup></m:sSup></m:oMath> of it"), note=UNREAD)
rows("a bracket, a star or a stop that slipped into a power's or a unit's <sup>: it may be that power", "UNVERIFIABLE", *[(f"about {a}", f"(about {a}<sup>{e}</sup> of it") for a, e in (("10", "6)"), ("10", "n)"), ("5 km", "2)"), ("5 km", "2*"), ("5 m/s", "2)"), ("5 metres", "2)"), ("5 metres", "3."), ("5 metres", "4,"))], ("about 10", "(about 10⁶⁾ of it"), note=DOUBT)
rows("and typed with it", "VERBATIM", *[(f"(about {a})", h) for a, h in (("10^6", "(about 10<sup>6)</sup> of it"), ("10^6", "(about 10⁶⁾ of it"), ("5 km2", "(about 5 km<sup>2)</sup> of it"))])
rows("a unit with a stop, and its power", "UNVERIFIABLE", *[(q, f"up to {x}<sup>{e}</sup> of load") for x in ("18,000 lb/in.", "18 lb per in.", "1,200 ft.", "5 cm.", "30 kg/m.") for e in "234" for q in (f"up to {x[:-1]}", f"up to {x}", f"up to {x} of load")], ("it grew by 5 m. The next", "it grew by 5 m.<sup>2</sup> The next"), note=DOUBT)
rows("and typed with its power", "VERBATIM", *[(f"up to {x}{t} of load", f"up to {x}<sup>2</sup> of load") for x in ("18,000 lb/in.", "1,200 ft.") for t in ("2", "^2", "²")])
rows("where nothing raises it, it may be either", "UNVERIFIABLE", *[(f"it grew by {x}", "it grew by 5 m.2 The next") for x in ("5 m.", "5 m")], note=TIED)
rows("after a stop that is no unit's, it is a note", "VERBATIM", *[(f"the place he was born {x}.", f"the place he was born {x}.2 The next") for x in ("in", "there", "5 m away")], ("it grew by 5 m.", "it grew by 5 m.25 The next"))
rows("and raised", "VERBATIM", *[(f"was born {x}. The next", f"was born {x}.<sup>{e}</sup> The next") for x, e in (("in", "2"), ("there", "3"), ("at 5", "2"), ("5 m away", "2"), ("at 5 m", "14"), ("by 5 km)", "2"))], note=MARKS)
rows("marks raised by the character itself, with their brackets", "VERBATIM", *[(f"{w} grew", f"{w}{x} grew") for w in ("many nations", "in 2019 it") for x in ("⁽¹⁾", "⁽¹⁾⁽²⁾", "¹⁾", "⁽¹⁻³⁾", "⁽¹⁾,⁽²⁾")], *[("many nations grew", f"many nations{x} grew") for x in ("¹⁻³", "<sup>1−3</sup>", "<sup>1 − 3</sup>")], note=MARKS)
rows("a space before a decimal point, or none", "VERBATIM", *[(q, f"it was p {s} of it") for q in ("it was p < .001 of it", "it was p <.001 of it") for s in ("&lt; .001", "&lt;.001", "&lt;&nbsp;.001", "&lt;<i> </i>.001")], ("where <i>p</i> = .72 in all".replace("<i>", "").replace("</i>", ""), "where <i>p</i>&nbsp;=&nbsp;.72 in all"), ("where p =.72 in all", "where p = .72 in all"), ("a .5 mm gap", "a .5 mm gap"))
rows("a power is no list of marks", "NOT_VERBATIM", *[(f"about {b} of it", f"about {b}<sup>{x}</sup> of it") for b in ("10", "2") for x in ("n-1", "n–1", "2-n", "n+1", "(n-1)", "(n+1)", "n - 1", "2 - n")], note=NUMBER)
rows("nor is one in brackets", "NOT_VERBATIM", *[(f"about {b} of it", f"about {b}<sup>(-6)</sup> of it") for b in ("10", "2")], note=NUMBER)
rows("a figure and a star after a number may be its power and a note", "UNVERIFIABLE", *[(f"about {q} of it", f"about {q}<sup>{x}</sup> of it") for q in ("10", "2019") for x in ("6*", "6,*", "6†", "3, ‡")], note=DOUBT)
rows("a star, or (3), is a mark after one too", "VERBATIM", *[("in 2019 the", f"in 2019<sup>{x}</sup> the") for x in ("*", "†", "(3)", "*,†")], note=MARKS)
rows("a range of powers with a space on one side", "UNVERIFIABLE", *[(q, x) for q, x in (("about 10^6", "about 10<sup>6</sup>– 10<sup>8</sup> of it"), ("10^8 of it", "about 10<sup>6</sup>– 10<sup>8</sup> of it"), ("about 10^6", "about 10⁶- 10⁸ of it"))], note=TIED)
# the sign itself first or last: "~ 7 mg", of "1:1 ~ 7 mg"
rows("begins at a ~ or a times sign between two figures", "UNVERIFIABLE", *[(f"{q}7 mg of it", f"we put 1:5 {p} 7 mg of it there") for p in ("~", "∼", "〜", "×", "*", "&times;", "&nbsp;~&nbsp;") for sign in [{"&times;": "×", "&nbsp;~&nbsp;": "~"}.get(p, p)] for q in (sign + " ", sign, " " + sign + "  ")], note=TIED)
rows("ends there", "UNVERIFIABLE", *[(f"we put 5{q}", f"so we put 5 {sign} 7 mg of it there") for sign in "~∼〜×*" for q in (" " + sign, sign, "  " + sign + " ")], note=TIED)
rows("begins and ends there", "UNVERIFIABLE", ("~ 7 mg of 5 ×", "we put 5 ~ 7 mg of 5 × 7 mm there"), note=TIED)
rows("where no other figure stands before it, it is there", "VERBATIM", *[(f"{sign} 7 mg of it", f"we put some {sign} 7 mg of it there") for sign in "~∼×*"])
rows("which the page does not have", "NOT_VERBATIM", *[(q, f"we put 5 {p} 7 mg of it there") for p, q in (("~", "~ 8 mg of it"), ("~", "× 7 mg of it"), ("×", "~ 7 mg of it"), ("-", "~ 7 mg of it"), ("–", "× 7 mg of it"), ("~", "we put 6 ~"), ("~", "we put 5 ×"), ("to", "~ 7 mg of it"), ("–", "~ 7 mg of it"), ("–", "we put 5 ~"))], ("~ 7 mg of it", "we put 5 – 7 mg of it there, and ~ 7 g of all"), ("we put 5 ~", "we put 5 – 7 mg of it there, and 25 ~ 70 g"))
rows("nor is one number cut there", "NOT_VERBATIM", ("× 10⁶ cells of", "we put 5 × 10⁶ cells of it there"), ("we put 5 ×", "we put 5 × 10⁶ cells of it there"))
# a times sign between two numbers, or right after one, in each way of setting it
BY = [f"on a 22{x}25 mm square glass of it" for x in (" × ", "x", " x ", "×", "&times;", " X ", " * ")]
rows("one side of two", "UNVERIFIABLE", *[(q, page) for page in BY for q in ("25 mm square glass", "on a 22")], ("10 m wide", "a room of 4 × 10 m wide"), ("2 contingency table", "a 2 × 2 contingency table"), ("3 m deep", "2 × 3 × 3 m deep"), ("a box of 2 × 3", "a box of 2 × 3 × 3 m"), ("a field of 22", "a field of 22 × 10 mm"), ("on a 22x", BY[0]),
     ("magnification of 400", "a magnification of 400× in all"), ("it grew by 5", "it grew by 5x, or more"), ("10 cells in all", "about 10 × 10 cells in all"), note=TIED)
rows("both sides are there", "VERBATIM", *[(q, page) for page in BY for q in ("on a 22 × 25 mm", "on a 22x25 mm square")], *[(f"magnification of 400{x}", "a magnification of 400× in all") for x in "×x"], ("mice were bred", "C57 × DBA mice were bred"))
rows("a number and its power of ten are one, and so are a letter and its figures", "NOT_VERBATIM", *[(q, f"about 5{x}10<sup>6</sup> cells of it") for x in (" × ", "x", "×") for q in ("10^6 cells", "10⁶ cells", "about 5", "6 cells")], ("at address 0", "at address 0x1F of it"), ("1F of it", "at address 0x1F of it"), ("9 of it", "at address 0x9 of it"), ("at 0", "at 0x9 of it"),
     ("2 is small", "so x2 is small"), ("12 is small", "so x12 is small"), ("about 5", "about 5xn of it"), ("xn of it", "about 5xn of it"), note="inside a longer word or number")
rows("and so is one told without its power", "NOT_VERBATIM", *[("about 5 × 10", f"about 5{x}10<sup>6</sup> cells of it") for x in (" × ", "x", "×")], note=NUMBER)
rows("a degree without its scale", "UNVERIFIABLE", *[("it was at 5°", f"it was at 5{x}C in all") for x in ("°", " °", "&nbsp;°")], note=TIED)
rows("thousands parted by spaces are whole with what follows their point or comma", "NOT_VERBATIM",
     *[("a fee of 10 000", f"a fee of 10 000{x} francs") for x in (",50", ".5", ".50", ",5")], note=INSIDE)
rows("a power and a note in one raised piece", "UNVERIFIABLE",
     ("an area of 5 km in all", 'an area of 5 km<sup>2<a href="#n3">[3]</a></sup> in all'), ("the US said so again", 'the US<sup>2<a href="#n3">3</a></sup> said so again'), note=DOUBT)
rows("but what is bare beside a note's link is only its brackets and commas", "VERBATIM",
     ("the US said so again", 'the US<sup>[<a href="#n3">3</a>]</sup> said so again'), ("the US said so again", 'the US<sup><a href="#n3">3</a>, <a href="#n4">4</a></sup> said so again'), note=NOTES)
rows("a power of a unit spelled out, or of a sum in brackets, may be a note", "UNVERIFIABLE",
     ("9.8 meters/second in all", "9.8 meters/second<sup>2</sup> in all"), ("9.8 metres per second in all", "9.8 metres per second² in all"), ("as (1 + x) grows", "as (1 + x)<sup>4</sup> grows"), note=DOUBT)
rows("an isotope at the start of a sentence", "UNVERIFIABLE",
     *[(f"{s} emits more of it", f"so it is. <sup>{n}</sup>{s} emits more of it") for s, n in (("Po", 210), ("C", 14), ("U", 238), ("Cs", 137))], note=DOUBT)
rows("a verse number there, or the initial of a name", "VERBATIM",
     *[(f"he wept. {w} it was so", f"he wept. <sup>6</sup>{w} it was so") for w in ("He", "I", "In", "As", "At", "No", "Be", "Am", "O", "Er", "Es", "La", "Si", "Se", "Ne", "Ni", "Al", "Ce", "The", "C. Smith said", "U.S. law said")], note=MARKS)
rows("2 to the x is not two x", "NOT_VERBATIM", ("about 2x of it", "about 2ˣ of it"), ("about 2i of it", "about 2ⁱ of it"), note=NUMBER)

# ---------------------------------------------------------------- letters and fractions raised after a number, and letters after a word
LETTERED = (("la {} fois", "1ère", "1<sup>ère</sup>"), ("la {} fois", "2ème", "2<sup>ème</sup>"), ("la {} vez", "1ra", "1<sup>ra</sup>"), ("de {} keer", "1ste", "1<sup>ste</sup>"), ("open at {} daily", "8am", "8<sup>am</sup>"),
            ("open at {} daily", "10 pm", "10<sup> pm</sup>"), ("up to {} fast", "100km/h", "100<sub>km/h</sub>"), ("at {} daily", "5h 20m", "5<sup>h</sup> 20<sup>m</sup>"), ("after {} daily", "3d 5h", "3<sup>d</sup> 5<sup>h</sup>"),
            ("in {} mice", "SOD1G93A", "SOD1<sup>G93A</sup>"), ("the {} mutant", "p53R172H", "p53<sup>R172H</sup>"), ("with {} mice", "H-2b", "H-2<sup>b</sup>"), ("the {} network", "5G", "5<sup>G</sup>"), ("vitamin {} is", "B12a", "B12<sub>a</sub>"))
rows("letters raised after a number are written flat: an ordinal's, an hour's, a gene's", "VERBATIM", *[(w.format(q), w.format(h)) for w, q, h in LETTERED])
rows("and leaving them out is noticed", "NOT_VERBATIM", ("la 1 fois", "la 1<sup>ère</sup> fois"), ("open at 8 daily", "open at 8<sup>am</sup> daily"), ("open at 10 daily", "open at 10<sup> pm</sup> daily"), ("in SOD1 mice", "in SOD1<sup>G93A</sup> mice"), ("about 10 of it", "about 10<sup>pH</sup> of it"))
rows("one letter raised after 10 or 2 is a power, but for an ordinal's", "VERBATIM", *[(f"about {b}^{t} of it", f"about {b}<sup>{x}</sup> of it") for b in ("10", "2") for t, x in (("n", "n"), ("-n", "−n"), ("+n", "+n"), ("-n", "–n"), ("n1", "n<sub>1</sub>"), ("m", "m"))], ("la 2e fois", "la 2<sup>e</sup> fois"), ("de 10a eeuw", "de 10<sup>a</sup> eeuw"), ("o 2o lugar", "o 2<sup>o</sup> lugar"))
rows("and set flat", "NOT_VERBATIM", *[(f"about {b}{x} of it", f"about {b}<sup>{x}</sup> of it") for b in ("10", "2", "3") for x in ("n", "x", "k")], *[(f"about {b}n1 of it", f"about {b}<sup>n<sub>1</sub></sup> of it") for b in ("10", "2")], note=NUMBER)
rows("a raised m or h may be a power or a minute and an hour", "UNVERIFIABLE", *[(f"about {b}{x} of it", f"about {b}<sup>{x}</sup> of it") for b in ("10", "2") for x in "bcdfghms"], ("about 3^m of it", "about 3<sup>m</sup> of it"), note=RAISED)
rows("a raised fraction is a part of its number", "VERBATIM", *[(f"about {q} of it", f"about {x} of it") for q in ("3 1/2", "3½") for x in ("3<sup>1/2</sup>", "3 <sup>1/2</sup>", "3<sup> 1/2</sup>")], *[(f"about {q} of it", "about 10 <sup>1/2</sup> of it") for q in ("10 1/2", "10½")], ("about 1/2 of it", "about <sup>1/2</sup> of it"))
rows("and not to be run together with it, nor left out", "NOT_VERBATIM", *[(f"about {q} of it", f"about {x} of it") for q in ("31/2", "3", "1/2") for x in ("3<sup>1/2</sup>", "3 <sup>1/2</sup>")])
rows("after 10 or 2, or where its slash is not raised, it may be the power", "UNVERIFIABLE", *[(f"about {b} 1/2 of it", f"about {b}<sup>1/2</sup> of it") for b in ("10", "2")], ("about 3 1/2 of it", "about 3<sup>1</sup>/2 of it"), ("about 5^(1/2) of it", "about 5<sup>1/2</sup> of it"), note=RAISED)
rows("a power typed with its brackets", "VERBATIM", *[(f"about {q} of it", f"about {x} of it") for q, x in (("10^{6}", "10<sup>6</sup>"), ("10^(6)", "10<sup>6</sup>"), ("10^{-6}", "10<sup>−6</sup>"), ("10^(-6)", "10<sup>−6</sup>"), ("2^(n-1)", "2<sup>n−1</sup>"), ("2^{1/2}", "2<sup>1/2</sup>"), ("2^(1/2)", "2<sup>1/2</sup>"), ("10^pH", "10<sup>pH</sup>"), ("10^-pH", "10<sup>−pH</sup>"), ("km^{2}", "km<sup>2</sup>"))])
rows("and another power", "NOT_VERBATIM", *[(f"about {q} of it", "about 10<sup>6</sup> of it") for q in ("10^(7)", "10^{7}", "10^(-6)")], note=NUMBER)
rows("a letter raised on a function's name may be one", "UNVERIFIABLE", *[(f"so {f} x was", f"and so {f}<sup>{l}</sup> x was in it") for f in "sin cos tan arcsin arccos arctan sinh cosh tanh log ln exp lim max min sqrt".split() for l in "abn"], note=DOUBT)
rows("a letter raised after a short word, a bracket or a rate may be a power", "UNVERIFIABLE", ("A = P(1 + r)", "A = P(1 + r)<sup>n</sup>"), ("in O(log n) time", "in O(log<sup>k</sup> n) time"), ("in O(log n) time", "in O(log<sup>*</sup> n) time"), ("with BuOH it", "with <sup>t</sup>BuOH it"), ("sum (x + y) it", "sum (x + y)<sup>n</sup> it"), ("sum (x + y) it", "sum (x + y)<sup>n, m</sup> it"),
     *[(f"a loss of {u} it", f"a loss of {u}<sup>{n}</sup> it") for u in ("5 mm/year", "5 mm per year", "5 gal/ day") for n in (2, 3)], ("as cosh x it", "as cosh<sup>2</sup> x it"), ("as sinh x it", "as sinh<sup>2</sup> x it"), ("as tanh x it", "as tanh<sup>2</sup> x it"), ("so kappa is", "so kappa<sup>2</sup> is"), note=DOUBT)
rows("but the same letter after a longer word, a word in capitals or the end of a sentence is a mark", "VERBATIM", *[(f"{w} it", f"{w}<sup>{x}</sup> it") for w in ("the bank", "the GDP", "the US", "so it is.", "so he said,”", "and nations") for x in ("p", "r", "a, b", "a,", "b.", "p;", "a/", ", b", "a;b")], ("the bog it", "the bog<sup>a</sup> it"), ("of it (then) it", "of it (then)<sup>a</sup> it"), note=MARKS)
rows("an isotope of dysprosium, or a term symbol", "UNVERIFIABLE", ("so D1 it", "so <sup>3</sup>D<sub>1</sub> it"), ("so Db it", "so <sup>268</sup>Db it"), ("so Dy it", "so <sup>161</sup>Dy it"), note=DOUBT)
rows("⅟, which a figure follows", "VERBATIM", ("about 3 1/8 of it", "about 3⅟8 of it"), ("about 3 1/8 of it", "about 3⅟₈ of it"))
rows("a typed power's brackets, long ones too, and what is no power", "VERBATIM", ("as (1 + x)^{2} is", "as (1 + x)<sup>2</sup> is"), ("as [Cu]^(2) is", "as [Cu]<sup>2</sup> is"), ("about 10^{n+m+k+j-12} of it", "about 10<sup>n+m+k+j−12</sup> of it"), ("about 2^(n+m+k+j-12) of it", "about 2<sup>n+m+k+j−12</sup> of it"),
     ("the note (see p. 3) is", "the note ^(see p. 3) is"), ("the note {see p. 3} is", "the note ^{see p. 3} is"), ("x^{n} is", "so x<sup>n</sup> is"))
rows("a raised fraction of any size, and one after a letter", "VERBATIM", *[(f"about 3 {f} of it", f"about 3<{t}>{f}</{t}> of it") for t in ("sup", "sub") for f in ("1/2", "11/16", "7/128")], ("in E1/2 is", "in E<sub>1/2</sub> is"))
rows("after 10, of any size", "UNVERIFIABLE", *[(f"about 10 {f} of it", f"about 10<sup>{f}</sup> of it") for f in ("11/16", "7/128")], note=RAISED)
rows("one letter raised after any other number is written flat, but for a power's", "VERBATIM", *[(f"about 5{x} of it", f"about 5<sup>{x}</sup> of it") for x in "abcdefghmosABCDEFGHMOS"], *[(f"about 5^{x} of it", f"about 5<sup>{x}</sup> of it") for x in "ijklnpqrtuvwxyzN"],
     ("in SOD1G93 mice", "in SOD1<sup>G93</sup> mice"), ("about 10n of it", "about 10<sub>n</sub> of it"), ("about 10^n of it", "about 10<sup> n</sup> of it"))
rows("an ordinal's letter with a caret typed before it", "UNVERIFIABLE", ("la 10^e fois", "la 10<sup>e</sup> fois"), ("de 10^a eeuw", "de 10<sup>a</sup> eeuw"), note=RAISED)
rows("a letter with an index is no hour", "NOT_VERBATIM", ("about 10m1 of it", "about 10<sup>m<sub>1</sub></sup> of it"), note=NUMBER)
rows("a roman number after a bracket is a mark; so is a figure after the word per ends in", "VERBATIM", *[("the (old) it", f"the (old)<sup>{x}</sup> it") for x in ("iv", "li", "ii")], ("the paper trail it", "the paper trail<sup>2</sup> it"), note=MARKS)
rows("the letters of powers run from i to z", "UNVERIFIABLE", *[("sum (x + y) it", f"sum (x + y)<sup>{x}</sup> it") for x in "ijkmnprxyz"], note=DOUBT)

# ---------------------------------------------------------------- a raised sum: 2^(n+1) is not 2^n + 1
FUNCTIONS_9 = "sin cos tan sinh cosh tanh arcsin arccos arctan cot sec csc log ln lg exp lim max min sup inf det dim ker deg gcd arg Pr".split()
OPS = "±∓=≤≥≈≠~·/*×"
SUMS = [("2^(n+1)", "2<sup>n+1</sup>"), ("2^(n+1)", "2<sup>n + 1</sup>"), ("2^{n+1}", "2<sup>(n+1)</sup>"), ("2^(n + 1)", "2<sup>n+1</sup>"), ("2^{n + 1}", "2<sup><i>n</i>&nbsp;+&nbsp;1</sup>"), ("$2^{n+1}$", "2<sup>n+1</sup>"), ("2<sup>n+1</sup>", "2<sup>n + 1</sup>"), ("2ⁿ⁺¹", "2<sup>n+1</sup>"), ("2^(n+1)", "2ⁿ⁺¹"),
        ("x^(n-1)", "x<sup>n−1</sup>"), ("x^{n-1}", "x<sup>n–1</sup>"), ("xⁿ⁻¹", "x<sup>n−1</sup>"), ("x^(n-1)", "xⁿ⁻¹"), ("(1 + r)^(n-1)", "(1 + r)<sup>n−1</sup>"), ("[Cu]^(n-1)", "[Cu]<sup>n−1</sup>"), ("e^(-x/2)", "e<sup>−x/2</sup>"), ("e^{-x/2}", "e<sup>−<i>x</i>/2</sup>"), ("e^(-kt)", "e<sup>−kt</sup>"),
        ("10^(5-6)", "10<sup>5–6</sup>"), ("10^{5–6}", "10<sup>5-6</sup>"), ("10⁵⁻⁶", "10<sup>5–6</sup>"), ("10^(6-1)", "10<sup>6−1</sup>"), ("10^(2n+1)", "10<sup>2n+1</sup>"), ("2^((n+1)/2)", "2<sup>(n+1)/2</sup>"), ("2^{(n+1)/2}", "2<sup>(n + 1)/2</sup>"), ("2^{n(n+1)}", "2<sup>n(n+1)</sup>"), ("2^(n(n+1)/2)", "2<sup>n(n+1)/2</sup>"),
        ("R^(m×n)", "R<sup>m×n</sup>"), ("R^{m x n}", "R<sup>m × n</sup>"), ("R^(m×n)", "R<sup>m x n</sup>"), ("2^(a·b)", "2<sup>a⋅b</sup>"), ("10^(a*b)", "10<sup>a∗b</sup>"), ("|x|^(n+1)".replace("(n+1)", "2"), "|x|<sup>2</sup>"), ("2^(n+1) − 1", "2<sup>n+1</sup> − 1"), ("2^(n+1)/2", "2<sup>n+1</sup>/2"), ("2^(n+1)(n+2)", "2<sup>n+1</sup>(n+2)"),
        ("e^(kt+1)", "e<sup>kt+1</sup>"), ("10^(pH-pKa)", "10<sup>pH−pKa</sup>"), ("10^{pH-pKa}", "10<sup>pH − pKa</sup>"), ("3.5^(kt+1)", "3.5<sup>kt+1</sup>"), ("(1 + r)^(kt+1)", "(1 + r)<sup>kt+1</sup>"), ("[Cu]^(kt+1)", "[Cu]<sup>kt+1</sup>"), ("2x^(n+1)", "2x<sup>n+1</sup>"), ("x^(6-1)", "x<sup>6−1</sup>"), ("|x|^(n+1)", "|x|<sup>n+1</sup>"), ("$|x|^{n+1}$", "|x|<sup>n+1</sup>"), ("‖x‖^{n+1}", "‖x‖<sup>n+1</sup>"), ("∥x∥^{n+1}", "∥x∥<sup>n+1</sup>"), ("|x|^{2}", "|x|<sup>2</sup>"), ("‖x‖^{2}", "‖x‖<sup>2</sup>"), ("∥x∥^{2}", "∥x∥<sup>2</sup>"),
        ("2^{(n+1)}", "2<sup>(n+1)</sup>"), ("2^{(n+1)}", "2<sup>n+1</sup>"), ("2^((n+1))", "2<sup>n+1</sup>"), ("2^(n+(m-1))", "2<sup>n+(m−1)</sup>"), ("3^(n-1-m)", "3<sup>n−1−m</sup>"), ("5x10^(6-1)", "5×10<sup>6−1</sup>"), ("x10^(6-1)", "x10<sup>6−1</sup>"), ("10⁵⁻⁶", "10⁵⁻⁶"), ("x⁵⁻⁶", "x<sup>5−6</sup>"), ("m2^(n+1)", "m2<sup>n+1</sup>"), ("2⁻ⁿ⁺¹", "2<sup>−n+1</sup>"), ("2ⁿ⁻¹⁺", "2<sup>n−1+</sup>"), ("x′<sup>n+1</sup>", "x′<sup>n+1</sup>"), ("x′ⁿ⁺¹", "x′<sup>n+1</sup>"), ("²ⁿ⁺¹", "<sup>2n+1</sup>"), ("²ⁿ⁺¹⁺²", "<sup>2n+1+2</sup>"), ("10ⁿ⁺¹", "10 <sup>n+1</sup>"), ("10^(n+1)", "10 <sup>n+1</sup>"), ("xⁿ⁺¹", "xⁿ⁺¹"), ("(1 + r)ⁿ⁺¹", "(1 + r)<sup>n+1</sup>"), ("|x|ⁿ⁺¹", "|x|<sup>n+1</sup>"),
        *[(f"10^(n{s}k)", f"10<sup>n{s}k</sup>") for s in OPS], ("10^(n<k)", "10<sup>n&lt;k</sup>"), ("10^(n>k)", "10<sup>n&gt;k</sup>"), ("10^(n ± k)", "10<sup>n±k</sup>"), ("10^(5±1)", "10<sup>5 ± 1</sup>"), ("10^(n∼k)", "10<sup>n~k</sup>")]
rows("a raised sum, told with its brackets", "VERBATIM", *[(q, f"it is about {h} cells in all") for a, h in SUMS for q in (f"is about {a} cells in", f"about {a}", f"{a} cells in all")])
rows("the same in MathML", "VERBATIM", *[(f"is about {q} cells in", f"it is about <math><msup>{b}<mrow>{e}</mrow></msup></math> cells in all") for b, e, q in (("<mn>2</mn>", "<mi>n</mi><mo>+</mo><mn>1</mn>", "2^(n+1)"), ("<mi>x</mi>", "<mi>n</mi><mo>−</mo><mn>1</mn>", "x^{n-1}"), ("<mi>e</mi>", "<mo>−</mo><mi>x</mi><mo>/</mo><mn>2</mn>", "e^(-x/2)"))])
rows("what is raised is told otherwise: 2^(n+1) is not 2^n + 1", "UNVERIFIABLE", *[(f"is about {q} cells in", f"it is about {h} cells in all") for q, h in (("2^(n+1)", "2<sup>n</sup>+1"), ("(1 + r)^(kt+1)", "(1 + r)<sup>kt</sup>+1"), ("[Cu]^(kt+1)", "[Cu]<sup>kt</sup>+1"), ("x′n+1", "x′<sup>n+1</sup>"), ("2^{n+1}", "2<sup>n</sup> + 1"), ("2^(n + 1)", "2ⁿ + 1"), ("2ⁿ⁺¹", "2<sup>n</sup>+1"), ("$2^{n+1}$", "2<sup>n</sup>+1"), ("2^n+1", "2<sup>n+1</sup>"), ("2^n + 1", "2<sup>n+1</sup>"), ("2^n + 1", "2<sup>n + 1</sup>"), ("2ⁿ + 1", "2ⁿ⁺¹"),
     ("x^(n-1)", "x<sup>n</sup>−1"), ("x^n-1", "x<sup>n−1</sup>"), ("x^n - 1", "x<sup>n − 1</sup>"), ("xn-1", "x<sup>n−1</sup>"), ("xn − 1", "x<sup>n − 1</sup>"), ("10^(6-1)", "10<sup>6</sup>-1"), ("10^{6-1}", "10⁶−1"), ("10^5-6", "10<sup>5–6</sup>"), ("e^(-x/2)", "e<sup>−x</sup>/2"), ("e^-x/2", "e<sup>−x/2</sup>"), ("(1 + r)^(n-1)", "(1 + r)<sup>n</sup>-1"), ("(1 + r)^n-1", "(1 + r)<sup>n−1</sup>"),
     ("R^m×n", "R<sup>m×n</sup>"), ("Rm x n", "R<sup>m × n</sup>"), ("x^(n+1)", "x<sub>n+1</sub>"), ("2^n(n+1)", "2<sup>n(n+1)</sup>"),
     ("e^(kt+1)", "e<sup>kt</sup>+1"), ("e^kt+1", "e<sup>kt+1</sup>"), ("ekt+1", "e<sup>kt+1</sup>"), ("10^pH-pKa", "10<sup>pH−pKa</sup>"), ("10^pH - pKa", "10<sup>pH − pKa</sup>"), ("10pH-pKa", "10<sup>pH−pKa</sup>"), ("10^(pH-pKa)", "10<sup>pH</sup>−pKa"), ("x^(6-1)", "x<sup>6</sup>−1"), ("x^(6-1)", "x⁶ − 1"), ("x⁶⁻¹", "x<sup>6</sup>−1"), ("2x^(n+1)", "2x<sup>n</sup>+1"), ("x10^(6-1)", "x10<sup>6</sup>−1"), ("2^(n+(m-1))", "2<sup>n</sup>+(m−1)"), ("2^(n-1-m)", "2<sup>n−1</sup>−m"), ("2^(n-1-m)", "2<sup>n</sup>−1−m"), ("m2^(n+1)", "m2<sup>n</sup>+1"),
     *[(f"10^(n{s}k)", f"10<sup>n</sup>{s}k") for s in OPS], *[(f"10^n{s}k", f"10<sup>n{s}k</sup>") for s in OPS], ("10^(n<k)", "10<sup>n</sup>&lt;k"), ("10^(n>k)", "10<sup>n</sup>&gt;k"), ("10^n<k", "10<sup>n&lt;k</sup>"), ("10^n>k", "10<sup>n&gt;k</sup>"), ("10^(5±1)", "10<sup>5</sup> ± 1"), ("10^5 ± 1", "10<sup>5±1</sup>"), ("10^5±1", "10<sup>5 ± 1</sup>"))], note=SUM)
rows("the same in MathML", "UNVERIFIABLE", ("is about 2^(n+1) cells", "it is about <math><msup><mn>2</mn><mi>n</mi></msup><mo>+</mo><mn>1</mn></math> cells"), ("is about 2^n + 1 cells", "it is about <math><msup><mn>2</mn><mrow><mi>n</mi><mo>+</mo><mn>1</mn></mrow></msup></math> cells"), note=SUM)
rows("a raised sum set flat after a number, or left out, or another", "NOT_VERBATIM", *[(f"is about {q} cells in", f"it is about {h} cells in all") for q, h in (("2n+1", "2<sup>n+1</sup>"), ("2^(n+2)", "2<sup>n+1</sup>"), ("2^(n-1)", "2<sup>n+1</sup>"), ("2^(m+1)", "2<sup>n+1</sup>"), ("2", "2<sup>n+1</sup>"), ("106-1", "10<sup>6−1</sup>"), ("105-6", "10<sup>5–6</sup>"), ("10", "10<sup>2n+1</sup>"), ("2", "2<sup>n−1−m</sup>"))], note=NUMBER)
rows("or another", "NOT_VERBATIM", *[(f"is about {q} cells in", f"it is about {h} cells in all") for q, h in (("2n + 1", "2<sup>n + 1</sup>"), ("2^(n+1)/2", "2<sup>(n+1)/2</sup>"), ("2^((n+1)/2)", "2<sup>n+1</sup>/2"), ("x^(n+2)", "x<sup>n+1</sup>"), ("2^(n+2)", "2<sup>n</sup>+1"), ("3^(n+1)", "2<sup>n</sup>+1"), ("x^(n+1)", "y<sup>n+1</sup>"))])
rows("where the quotation stops in a raised sum, or begins there", "UNVERIFIABLE", *[(q, f"it is about {h} cells in all") for q, h in (("it is about 2^n", "2<sup>n+1</sup>"), ("it is about x^n", "x<sup>n+1</sup>"), ("it is about xn", "x<sup>n−1</sup>"), ("it is about 10^5", "10<sup>5–6</sup>"), ("1 cells in all", "2<sup>n+1</sup>"), ("1 cells in all", "x<sup>n−1</sup>"), ("6 cells in all", "10<sup>5–6</sup>"), ("-1 cells in all", "x<sup>n−1</sup>"), ("2 cells in all", "e<sup>−x/2</sup>"))], note=TIED)
rows("no sum: a charge, a gene's name, a fraction, a list, notes after a word", "VERBATIM", *[(f"is about {q} cells in", f"it is about {h} cells in all") for q, h in (("Ca2+", "Ca<sup>2+</sup>"), ("Fe2+/3+", "Fe<sup>2+/3+</sup>"), ("Lepob/ob", "Lep<sup>ob/ob</sup>"), ("Lep^(ob/ob)", "Lep<sup>ob/ob</sup>"), ("KrasLSL-G12D/+", "Kras<sup>LSL-G12D/+</sup>"), ("Kras^{LSL-G12D/+}", "Kras<sup>LSL-G12D/+</sup>"), ("p53-/-", "p53<sup>−/−</sup>"), ("nations1-3", "nations<sup>1–3</sup>"), ("nations¹⁻³", "nations<sup>1–3</sup>"), ("nations¹⁻³", "nations¹⁻³"), ("nations^(1-3)", "nations<sup>1–3</sup>"), ("US1-3", "US<sup>1–3</sup>"), ("US¹⁻³", "US<sup>1–3</sup>"), ("10^-6", "10<sup>−6</sup>"), ("s-1", "s<sup>−1</sup>"), ("La2-xSrxCuO4", "La<sub>2−x</sub>Sr<sub>x</sub>CuO<sub>4</sub>"), ("xn+1", "x<sub>n+1</sub>"))])
THIRDS = [("x^(2/3)", "x<sup>2/3</sup>"), ("x^{2/3}", "x<sup>2/3</sup>"), ("$x^{2/3}$", "x<sup>2/3</sup>"), ("x<sup>2/3</sup>", "x<sup>2/3</sup>"), ("x^(2/3)", "x<sup>2&frasl;3</sup>"), ("x^(1/2)", "x<sup>½</sup>"), ("10^(1/2)", "10<sup>½</sup>"), ("2^(1/2)", "2<sup>1/2</sup>"), ("10^(2/3)", "10<sup>2/3</sup>"), ("kg^(2/3)", "kg<sup>2/3</sup>"), ("Hz^{1/2}", "Hz<sup>1/2</sup>"), ("M^(-1/3)", "M<sup>−1/3</sup>"), ("(1 + r)^(1/2)", "(1 + r)<sup>1/2</sup>"), ("MPa m^(1/2)", "MPa m<sup>1/2</sup>"), ("x^2/3", "x<sup>2</sup>/3"), ("x2/3", "x<sup>2</sup>/3"), ("10^2/3", "10<sup>2</sup>/3"), ("kg^2/3", "kg<sup>2</sup>/3"), ("3 1/2", "3<sup>1/2</sup>"), ("3½", "3<sup>1/2</sup>"), ("10 1/2", "10 <sup>1/2</sup>"), ("t1/2", "t<sub>1/2</sub>"),
          ("eˣ/²", "e<sup>x/2</sup>"), ("e^(x/2)", "eˣ/²"), ("2²/ˣ", "2<sup>2/x</sup>"), ("10 ˣ", "10<sup>x</sup>"), ("10^(x+1)", "10 ˣ⁺¹"), ("xⁿ⁼¹", "x<sup>n=1</sup>"), ("x^(n=1)", "xⁿ⁼¹"), ("2ⁿ⁼¹", "2<sup>n=1</sup>"),
          ("x²/³", "x<sup>2/3</sup>"), ("x²⁄³", "x<sup>2/3</sup>"), ("x²ᐟ³", "x<sup>2/3</sup>"), ("x²/³", "x²/³"), ("x^(2/3)", "x²/³"), ("x^{2/3}", "x²⁄³"), ("x^(2/3)", "x²ᐟ³"), ("k⁻⁵/³", "k<sup>−5/3</sup>"), ("10⁻³/²", "10<sup>−3/2</sup>"), ("xⁿ⁺¹/²", "x<sup>n+1/2</sup>"), ("kg²/³", "kg<sup>2/3</sup>"), ("x²/y²", "x<sup>2</sup>/y<sup>2</sup>"), ("x²/2³", "x<sup>2</sup>/2<sup>3</sup>"), ("10²/³", "10<sup>2/3</sup>"), ("x⁵/¹²", "x<sup>5/12</sup>"), ("x^(5/12)", "x⁵/¹²"), ("x¹¹/¹²", "x<sup>11/12</sup>"), ("3¹¹/¹⁶", "3<sup>11/16</sup>"), ("3 1/2", "3¹⁄²"), ("3 1/2", "3¹ᐟ²"), ("3 1/12", "3¹/¹²"),
          ("3¹/²", "3<sup>1/2</sup>"), ("3 ¹/²", "3<sup>1/2</sup>"), ("3½", "3¹/²"), ("3 1/2", "3 ¹/²"), ("13¹/²", "13<sup>1/2</sup>"), ("3 1/2", "3<sup>1&frasl;2</sup>"), ("¹/²", "½"), ("½", "¹/²"), ("10½", "10 ¹/²"), ("2 ⁿ⁺¹", "2<sup>n+1</sup>"), ("2^(n+1)", "2 <sup>n+1</sup>"), ("2^(n+1)", "2 <i><sup>n</sup></i><sup>+1</sup>"), ("5 ⁿ⁺¹C", "5 <sup>n+1</sup>C")]
rows("a raised fraction after a letter, a unit or a ten is a power", "VERBATIM", *[(f"is about {q} cells in", f"it is about {h} cells in all") for q, h in THIRDS])
rows("and x^(2/3) is not x^2/3", "UNVERIFIABLE", *[(f"is about {q} cells in", f"it is about {h} cells in all") for q, h in (("x^(2/3)", "x<sup>2</sup>/3"), ("x^2/3", "x<sup>2/3</sup>"), ("x2/3", "x<sup>2/3</sup>"), ("x^½", "x<sup>½</sup>"), ("x½", "x<sup>½</sup>"), ("10^(2/3)", "10<sup>2</sup>/3"), ("10^2/3", "10<sup>2/3</sup>"), ("10½", "10<sup>½</sup>"), ("2^1/2", "2<sup>1/2</sup>"), ("2 1/2", "2<sup>1/2</sup>"), ("3^(1/2)", "3<sup>1/2</sup>"), ("kg^(2/3)", "kg<sup>2</sup>/3"), ("kg^2/3", "kg<sup>2/3</sup>"), ("kg2/3", "kg<sup>2/3</sup>"), ("Hz1/2", "Hz<sup>1/2</sup>"), ("M^(-1/3)", "M<sup>−1</sup>/3"), ("M^-1/3", "M<sup>−1/3</sup>"), ("(1 + r)^(1/2)", "(1 + r)<sup>1</sup>/2"), ("(1 + r)1/2", "(1 + r)<sup>1/2</sup>"), ("t^(1/2)", "t<sub>1/2</sub>"), ("x²/³", "x<sup>2</sup>/3"), ("x²/3", "x<sup>2/3</sup>"), ("x^2/3", "x²/³"), ("x2/3", "x²/³"), ("kg²/³", "kg<sup>2</sup>/3"), ("xⁿ/²", "x<sup>n</sup>/2"), ("10²/³", "10<sup>2</sup>/3"))], note=SUM)
rows("nor is it another", "NOT_VERBATIM", *[(f"is about {q} cells in", f"it is about {h} cells in all") for q, h in (("x^(2/5)", "x<sup>2/3</sup>"), ("x^(1/3)", "x<sup>2/3</sup>"), ("x^2", "y<sup>2/3</sup>"), ("31/2", "3<sup>1/2</sup>"), ("kg^(2/3)", "mg<sup>2/3</sup>"))])
rows("nor the number that it makes set flat", "NOT_VERBATIM", ("is about 102/3 cells in", "it is about 10<sup>2/3</sup> cells in all"), note=NUMBER)
c = check("we counted 7 cells of it", "at last we counted 10<sup>2/3</sup> cells of it"); case("the report has the page's 10^(2/3)", "10^(2/3)" in (c.near_miss or ""), c.near_miss)
rows("a sum told otherwise beside a note mark left out", "UNVERIFIABLE", *[(q, h) for q, h in (("it is about 10^6-8 cells", "it is about 10<sup>6–8</sup><sup>7</sup> cells"), ("and 10^6-8 cells", "it is and<sup>12</sup> 10<sup>6–8</sup> cells"), ("and 10^(6-8) cells", "it is and<sup>12</sup> 10<sup>6</sup>-8 cells"), ("is +5 10^6-8 cells", "it is +5⁷ 10<sup>6–8</sup> cells"), ("10^6-8 Po cells", "it is 10<sup>6–8</sup> <sup>1</sup>Po cells"), ("She 10^6-8 cells", "it is She<sup>3,4</sup> 10<sup>6–8</sup> cells"))], note=SUM)
rows("a mark after a raised fraction or a charge is no part of it", "VERBATIM", ("it is about 3½ cells", "it is about 3<sup>1/2</sup><sup>(a)(b)</sup> cells"), ("it is about 3 1/2 cells", "it is about 3<sup>1/2</sup><sup>*</sup> cells"), ("it is about Fe2+ cells", "it is about Fe<sup>2+</sup><sup>1,a</sup> cells"), ("it is about Ca2+ cells", "it is about Ca<sup>2+</sup><sup>a</sup> cells"), note=MARKS)
rows("or may be", "UNVERIFIABLE", ("it is about 3½ cells", "it is about 3<sup>1/2</sup><sup>a</sup> cells"), ("it is about 3½ cells", "it is about 3<sup>1/2</sup><sup>7</sup> cells"), *[(f"it is about {q} cells", f"it is about {b}^{{{e}}}<sup>7</sup> cells") for b, e in (("10", "2"), ("2", "10"), ("x", "2"), ("10", "-6")) for q in (f"{b}^{e}", f"{b}^{{{e}}}")], *[(f"it is about {b}^{q} cells", f"it is about {b}^{{1/2}}<sup>7</sup> cells") for b in ("2", "10") for q in ("(1/2)", "{1/2}")], note=DOUBT)
rows("but a mark after its bracket is one", "VERBATIM", *[(f"it is about {b}^{q} cells", f"it is about {b}^(1/2)<sup>7</sup> cells") for b in ("2", "10") for q in ("(1/2)", "{1/2}")], note=MARKS)
rows("and a mark after a sum is one", "UNVERIFIABLE", ("is about 2^(n+1) cells", "it is about 2<sup>n+1</sup><sup>3</sup> cells"), note=DOUBT)
FACTORS = [("2^(n log n)", "2<sup>n log n</sup>"), ("2^{n log n}", "2<sup>n&nbsp;log&nbsp;n</sup>"), ("$2^{n \\log n}$", "2<sup><i>n</i> log <i>n</i></sup>"), ("2<sup>n log n</sup>", "2<sup>n log n</sup>"), ("2^(n log n)", "2<sup>(n log n)</sup>"), ("2^((n log n))", "2<sup>n log n</sup>"), ("10^(6 log n)", "10<sup>6 log n</sup>"), ("x^(2 log n)", "x<sup>2 log n</sup>"), ("e^(-k t)", "e<sup>−k t</sup>"), ("5^(n k)", "5<sup>n k</sup>"), ("10^(3 n)", "10<sup>3 n</sup>"), ("2^(n 12)", "2<sup>n 12</sup>"), ("2^(n m k)", "2<sup>n m k</sup>"), ("2^(2n m)", "2<sup>2n m</sup>"), ("2^(n 2m)", "2<sup>n 2m</sup>"), ("2^(x1 x2)", "2<sup>x<sub>1</sub> x<sub>2</sub></sup>"), ("2^(f(n) m)", "2<sup>f(n) m</sup>"), ("2^(log n)", "2<sup>log n</sup>"),
           ("2^(n log n + 1)", "2<sup>n log n + 1</sup>"), ("2^(n log n+1)", "2<sup>n log n + 1</sup>"), ("$2^{n \\log_2 n}$", "2<sup>n log<sub>2</sub> n</sup>"), ("e^(2 x) dx", "e<sup>2 x</sup> dx"), ("(1 + r)^(n log n)", "(1 + r)<sup>n log n</sup>"), *[(f"2^(n {f} x)", f"2<sup>n {f} x</sup>") for f in FUNCTIONS_9]]
rows("a power of factors that a space parts", "VERBATIM", *[(q, f"it is about {h} cells in all") for a, h in FACTORS for q in (f"is about {a} cells in", f"about {a}", f"{a} cells in all")])
rows("is not the power of the first of them", "UNVERIFIABLE", *[(f"is about {q} cells in", f"it is about {h} cells in all") for q, h in (("2^n log n", "2<sup>n log n</sup>"), ("2ⁿ log n", "2<sup>n log n</sup>"), ("$2^n \\log n$", "2<sup>n log n</sup>"), ("2<sup>n</sup> log n", "2<sup>n log n</sup>"), ("2^(n log n)", "2<sup>n</sup> log n"), ("2^(n log n)", "2ⁿ log n"), ("$2^{n \\log n}$", "2<sup>n</sup> log n"), ("10^(6 log n)", "10<sup>6</sup> log n"), ("10⁶ log n", "10<sup>6 log n</sup>"),
     ("x^2 log n", "x<sup>2 log n</sup>"), ("x^(2 log n)", "x² log n"), ("e^-k t", "e<sup>−k t</sup>"), ("e^(-k t)", "e<sup>−k</sup> t"), ("5^n k", "5<sup>n k</sup>"), ("10^3 n", "10<sup>3 n</sup>"), ("2^n m k", "2<sup>n m k</sup>"), ("2^2n m", "2<sup>2n m</sup>"), ("2^n 2m", "2<sup>n 2m</sup>"), ("2^(n 2m)", "2<sup>n</sup> 2m"), ("2^(n log₂ (m))", "2<sup>n</sup> log<sub>2</sub> (m)"), ("2^x1 x2", "2<sup>x<sub>1</sub> x<sub>2</sub></sup>"), ("2^f(n) m", "2<sup>f(n) m</sup>"), ("2^(f(n) m)", "2<sup>f(n)</sup> m"), ("2^(n m) k", "2<sup>n m k</sup>"), ("2log n", "2<sup>log n</sup>"), ("e^2 x dx", "e<sup>2 x</sup> dx"), ("e^(2 x) dx", "e<sup>2</sup> x dx"),
     ("2^(n log n + 1)", "2<sup>n</sup> log n + 1"), ("2^(n log n + 1)", "2<sup>n log n</sup> + 1"), ("2^n log n + 1", "2<sup>n log n + 1</sup>"), ("2^(n log n) + 1", "2<sup>n log n + 1</sup>"), ("2^n log n+1", "2<sup>n log n + 1</sup>"), *[(f"2^n {f} x", f"2<sup>n {f} x</sup>") for f in FUNCTIONS_9])], note=SUM)
rows("nor two powers deep", "UNVERIFIABLE", *[(f"is about {q} cells in", f"it is about {h} cells in all") for q, h in (("10^10^n k", "10<sup>10<sup>n k</sup></sup>"), ("10^(10^n) k", "10<sup>10<sup>n k</sup></sup>"), ("2^2^n log n", "2<sup>2<sup>n log n</sup></sup>"), ("2^(2^(n log n))", "2<sup>2<sup>n</sup></sup> log n"))], note=SUM)
rows("nor is it one set flat, or another", "NOT_VERBATIM", *[(f"is about {q} cells in", f"it is about {h} cells in all") for q, h in (("2n log n", "2<sup>n log n</sup>"), ("106 log n", "10<sup>6 log n</sup>"), ("10", "10<sup>6 log n</sup>"), ("2", "2<sup>n log n</sup>"))], note=NUMBER)
rows("nor does it stop inside", "UNVERIFIABLE", *[(q, f"it is about {h} cells in all") for q, h in (("it is about 2^n", "2<sup>n log n</sup>"), ("it is about 10^6", "10<sup>6 log n</sup>"))], note=TIED); rows("the same, after a space of its own", "UNVERIFIABLE", ("it is about 2^n log", "it is about 2<sup>n log n</sup> cells in all"), note=SUM)
rows("no factors: words that a tag closed too late has raised, and what stands in brackets", "VERBATIM", *[(f"is about {q} cells in", f"it is about {h} cells in all") for q, h in (("10⁶ of the", "10<sup>6 of the</sup>"), ("the 5th century", "the 5<sup>th century</sup>"), ("Ve siècle", "V<sup>e siècle</sup>"), ("5 m2 of land", "5 m<sup>2 of land</sup>"), ("5 m2 in 2019", "5 m<sup>2 in 2019</sup>"), ("10^the word 5", "10<sup>the word 5</sup>"), ("10^6 to n", "10<sup>6 to n</sup>"), ("2^O(n log n)", "2<sup>O(n log n)</sup>"), ("2^{O(n log n)}", "2<sup>O(n log n)</sup>"), ("2^(O(n log n))", "2<sup>O(n log n)</sup>"), ("x^f(n m)", "x<sup>f(n m)</sup>"), ("nations^(2 3)", "nations<sup>2 3</sup>"), ("nations2 3", "nations<sup>2 3</sup>"))])
rows("though brackets may stand beside them", "UNVERIFIABLE", ("is about 2^n log n (m) cells", "it is about 2<sup>n log n (m)</sup> cells in all"), note=SUM)
c = check("we counted 2n log n cells", "at last we counted 2<sup>n log n</sup> cells"); case("the report has a power of factors in brackets", c.verdict == "NOT_VERBATIM" and "we counted 2^(n log n) cells" in (c.near_miss or ""), c.near_miss)
c = check("we counted 2n+1 cells", "at last we counted 2<sup>n+1</sup> cells"); case("the report has a raised sum in brackets", c.verdict == "NOT_VERBATIM" and "we counted 2^(n+1) cells" in (c.near_miss or ""), c.near_miss)
c = check("we counted 2n+1 cells", "at last we counted 2<sup>(n+1)/2</sup> cells"); case("and one that has some of its own", c.verdict == "NOT_VERBATIM" and "we counted 2^((n+1)/2) cells" in (c.near_miss or ""), c.near_miss)
for h, w in (("2<sup>n+1</sup>", "2^{n+1}"), ("|x|<sup>n+1</sup>", "|x|^{n+1}")): case("and so has the page's text", D.strip_markup(f"about {h} cells").split() == ["about", w, "cells"], D.strip_markup(f"about {h} cells"))
rows("two sums, and only one of them told otherwise", "UNVERIFIABLE", *[(f"is about {q} in all", "it is about 2<sup>n</sup>+1 cells of 3<sup>m+1</sup> in all") for q in ("2^(n+1) cells of 3^(m+1)", "2^n+1 cells of 3^m+1", "2^(n+1) cells of 3^m+1", "2^(n+1) cells of 3^m + 1")], note=SUM)
rows("two sums, and one of them is another", "NOT_VERBATIM", *[(f"is about {q} in all", "it is about 2<sup>n</sup>+1 cells of 3<sup>m+1</sup> in all") for q in ("2^(n+1) cells of 3^m+2", "2^(n+2) cells of 3^m+1")])
rows("the same, where the other is told right", "NOT_VERBATIM", ("is about 2^n+1 cells of 3^(m+2) in all", "it is about 2<sup>n</sup>+1 cells of 3<sup>m+1</sup> in all"), note=NUMBER)
rows("a sum elsewhere on the page excuses nothing", "NOT_VERBATIM", *[(q, f"{h}, and it is about 2<sup>n+1</sup> cells in all") for q, h in (("it is 5 / 6 of all", "it is 5/6 of all"), ("it is a+b of all", "it is a + b of all"), ("it is a * b of all", "it is a*b of all"), ("a value 5 of all", "a value 15 of all"))])
rows("but where a mark left out stands before it", "UNVERIFIABLE", ("our data show about 2^n + 1 cells", "our data<sup>3</sup> show about 2<sup>n+1</sup> cells in all"), note=SUM)
rows("and where it is cut at a tie", "UNVERIFIABLE", ("is about 2^n+1", "it is about 2<sup>n+1</sup>-fold in all"), ("is about 2^(n+1)", "it is about 2<sup>n</sup>+1-fold in all"), ("is about 2^n+1", "it is about 2<sup>n+1</sup>+3 cells"), note=SUM)
rows("a sum before a symbol: its brackets are not the page's", "VERBATIM", ("it is about 10 n+1C", "it is about 10 <sup>n+1</sup>C in all"))
rows("nor is it one where the quotation is cut in a word", "NOT_VERBATIM", ("bout 2^n + 1 cells", "it is about 2<sup>n+1</sup> cells in all"), ("bout 2^(n+1) cells", "it is about 2<sup>n</sup> + 1 cells in all"))
rows("a sum in pieces, as Word writes it", "VERBATIM", *[(f"is about {q} cells in", f"it is about {h} cells in all") for q, h in (("2^((n+1)/2)", "2<sup>(n+1)</sup><sup>/2</sup>"), ("2^(1-n)", "2<sup>1</sup><i><sup>−n</sup></i>"), ("2^(1-2n)", "2<sup>1</sup><i><sup>−2n</sup></i>"), ("2^(n+(m-1))", "2<sup>n+</sup><sup>(m−1)</sup>"), ("2^(n+1)", "2<i><sup>n</sup></i><sup>+1</sup>"), ("2^(n+1)", "2<i><sup>n</sup></i><sup>+</sup><sup>1</sup>"), ("2^(n+1)", "2<sup>n+</sup><sup>1</sup>"), ("2^(n+1)", "2<sup>n</sup><sup> + 1</sup>"), ("2^(2n-1)", "2<sup>2</sup><i><sup>n</sup></i><sup>−1</sup>"), ("x^(n+1)", "<i>x<sup>n</sup></i><sup>+1</sup>"), ("e^(-x/2)", "e<sup>−</sup><i><sup>x</sup></i><sup>/2</sup>"))])
rows("and it is no other", "UNVERIFIABLE", *[(f"is about {q} cells in", f"it is about {h} cells in all") for q, h in (("2^n+1", "2<i><sup>n</sup></i><sup>+1</sup>"), ("2^n + 1", "2<i><sup>n</sup></i><sup>+</sup><sup>1</sup>"), ("x^n+1", "<i>x<sup>n</sup></i><sup>+1</sup>"))], note=SUM)
IN = lambda b, e: f"<math><msup>{b}<mrow>{e}</mrow></msup></math>"; TWO, EF, EX, N1, IS = "<mn>2</mn>", "<mi>f</mi>", "<mi>x</mi>", "<mi>n</mi><mo>+</mo><mn>1</mn>", "<mo>|</mo><mi>S</mi><mo>|</mo>"
rows("a power in brackets of its own, in MathML and out of it", "VERBATIM", *[(f"is about {q} cells in", f"it is about {h} cells in all") for q, h in (("2^(n+1)", IN(TWO, f"<mo>(</mo>{N1}<mo>)</mo>")), ("f^(n+1)", IN(EF, f"<mo>(</mo>{N1}<mo>)</mo>")), ("$f^{(n+1)}$", IN(EF, f"<mo>(</mo>{N1}<mo>)</mo>")), ("2^{-(n+1)}", IN(TWO, f"<mo>−</mo><mo>(</mo>{N1}<mo>)</mo>")), ("2^{[n]}", IN(TWO, "<mo>[</mo><mi>n</mi><mo>]</mo>")),
     ("$x^{(i)}$", IN(EX, "<mo>(</mo><mi>i</mi><mo>)</mo>")), ("x^(i)", IN(EX, "<mo>(</mo><mi>i</mi><mo>)</mo>")), ("x^(3)", IN(EX, "<mo>(</mo><mn>3</mn><mo>)</mo>")), ("x^(3)", "x<sup>(3)</sup>"), ("*x*^(3)", "<i>x</i><sup>(3)</sup>"), ("x⁽³⁾", "x<sup>(3)</sup>"), ("x(3)", "x<sup>(3)</sup>"), ("x^(3)", "x³"), ("2^|S|", IN(TWO, IS)), ("2^{|S|}", IN(TWO, IS)), ("$2^{|S|}$", IN(TWO, IS)), ("2^|S|", "2<sup>|S|</sup>"), ("2^{|S|}", "2<sup>|S|</sup>"), ("2^-|S|", "2<sup>−|S|</sup>"), ("2^√n", "2<sup>√n</sup>"), ("e^|x|", "e<sup>|x|</sup>"), ("2^{⌊n/2⌋}", "2<sup>⌊n/2⌋</sup>"), ("2^⌈n⌉", "2<sup>⌈n⌉</sup>"), ("2^‖x‖", "2<sup>‖x‖</sup>"), ("2^⌊x⌋", "2<sup>⌊x⌋</sup>"), ("x^(10)", "x<sup>(10)</sup>"), ("f^(iv)", "f<sup>(iv)</sup>"),
     ("90°", IN("<mn>90</mn>", "<mo>∘</mo>")), ("37°C", IN("<mn>37</mn>", "<mo>∘</mo><mi>C</mi>")), ("f'", IN(EF, "<mo>′</mo>")), ("20th", IN("<mn>20</mn>", "<mi>th</mi>")), ("19€99", "19<sup>€99</sup>"), ("M^(-1/3)", "M<sup>−</sup><sup>1</sup><sup>/</sup><sup>3</sup>"))])
UPS = ["O(n)", "o(n)", "Ω(n)", "f(x)", "g(n)", "h(x)", "a(x)", "poly(n)", "exp(x)", "−O(n)", "±1", "∓1", "+1", "−a", "−e", "−h", ".5", "−.5", "±.5", "∞", "−∞"]
rows("a function raised after a number, or what has a sign or a point before it, is its power", "VERBATIM", *[(f"is about {q} cells in", f"it is about {h} cells in all") for b in ("2", "10", "3", "1.5") for e in UPS for h in (f"{b}<sup>{e}</sup>", IN(f"<mn>{b}</mn>", re.sub(r"([±∓+−])|([a-zA-ZΩ]+(?=\())|([\d.]+)|(\w)|(∞)|([()])", lambda m: f"<mo>{m[1]}</mo>" if m[1] else f"<mi>{m[2]}</mi><mo>&#8289;</mo>" if m[2] else f"<mn>{m[3]}</mn>" if m[3] else f"<mi>{m[4] or m[5]}</mi>" if m[4] or m[5] else f"<mo>{m[6]}</mo>", e)))
                                                                                                                                        for q in (f"{b}^{e}", f"{b}^{{{e}}}", f"{b}^({e})", f"{b}<sup>{e}</sup>")])
rows("and set flat it is another number", "NOT_VERBATIM", *[(f"is about {b}{e} cells in", f"it is about {b}<sup>{e}</sup> cells in all") for b in ("2", "10") for e in UPS], note=NUMBER)
rows("or left out", "NOT_VERBATIM", *[(f"is about {b} cells in", f"it is about {b}<sup>{e}</sup> cells in all") for b in ("2", "10") for e in UPS if "(" not in e], note=NUMBER)
rows("but an ordinal, an hour and a word are not", "VERBATIM", *[(f"is about {q} cells in", f"it is about {h} cells in all") for q, h in (("2a", "2<sup>a</sup>"), ("1o", "1<sup>o</sup>"), ("5h", "5<sup>h</sup>"), ("20th", "20<sup>th</sup>"), ("10pH", "10<sup>pH</sup>"), ("2nk", "2<sup>nk</sup>"), ("1er", "1<sup>er</sup>"), ("90°", "90<sup>o</sup>"), ("90o", "90<sup>o</sup>"))])
rows("with its own brackets on the line it may be the power's flat copy", "UNVERIFIABLE", *[(f"is about 2(n+1) cells in", f"it is about {h} cells in all") for h in (IN(TWO, f"<mo>(</mo>{N1}<mo>)</mo>"), IN(TWO, N1), "2^(n+1)")], note=RAISED)
rows("and set flat it is no longer the page's", "NOT_VERBATIM", *[(f"is about {q} cells in", f"it is about {h} cells in all") for q, h in (("2-(n+1)", IN(TWO, f"<mo>−</mo><mo>(</mo>{N1}<mo>)</mo>")), ("2[n]", IN(TWO, "<mo>[</mo><mi>n</mi><mo>]</mo>")), ("2|S|", IN(TWO, IS)), ("2|S|", "2<sup>|S|</sup>"), ("2-|S|", "2<sup>−|S|</sup>"), ("2√n", "2<sup>√n</sup>"), ("2⌊n/2⌋", "2<sup>⌊n/2⌋</sup>"), ("2⌈n⌉", "2<sup>⌈n⌉</sup>"), ("2⌊x⌋", "2<sup>⌊x⌋</sup>"), ("2‖x‖", "2<sup>‖x‖</sup>"), ("10^(3)", "10(3)"), ("5^(a)", "5(a)"))])
rows("a number and a letter are a base too", "VERBATIM", *[(f"is about {q} cells in", f"it is about {h} cells in all") for q, h in (("2e^(kt+1)", "2e<sup>kt+1</sup>"), ("2x^(6-1)", "2x<sup>6−1</sup>"), ("Dnmt3afl/fl", "Dnmt3a<sup>fl/fl</sup>"), ("Dnmt3a^(fl/fl)", "Dnmt3a<sup>fl/fl</sup>"))])
rows("so its sum is no other", "UNVERIFIABLE", *[(f"is about {q} cells in", f"it is about {h} cells in all") for q, h in (("2e^(kt+1)", "2e<sup>kt</sup>+1"), ("2e^kt+1", "2e<sup>kt+1</sup>"), ("2x^(6-1)", "2x<sup>6</sup>−1"), ("12x^(6-1)", "12x<sup>6</sup>−1"), ("M^-1/3", "M<sup>−</sup><sup>1</sup><sup>/</sup><sup>3</sup>"))], note=SUM)
rows("a sum and a power are kept where a figure is left out", "UNVERIFIABLE", ("the US grows by 3^(m+1) + 2^n cells", "the US<sup>2</sup> grows by 3<sup>m+1</sup> + 2<sup>n</sup> cells in all"), ("the US grows by 3^(m+1) + 2^k cells", "the US² grows by 3<sup>m+1</sup> + 2<sup>k</sup> cells in all"), note=DOUBT)
rows("a mark before its base is none of it", "VERBATIM", *[(q, f"it is about {k}e<sup>(−kt+1)</sup> cells in all") for k in ("<sup>1</sup>", "¹", "①", "<sup>12</sup>") for q in ("e^(-kt+1) cells in", "is about e^(-kt+1) cells in")], note=MARKS)
UPON = lambda a, b, c: f"{a}<sup>{b}<sup>{c}</sup></sup>"; MUP = lambda a, b, c: f"<math><msup>{a}<msup>{b}{c}</msup></msup></math>"; N10, N100, N = "<mn>10</mn>", "<mn>100</mn>", "<mi>n</mi>"
BELL, MBELL = "e<sup>−(x−μ)<sup>2</sup>/2σ<sup>2</sup></sup>", "<math><msup><mi>e</mi><mrow><mo>−</mo><msup><mrow><mo>(</mo><mi>x</mi><mo>−</mo><mi>μ</mi><mo>)</mo></mrow><mn>2</mn></msup><mo>/</mo><mn>2</mn><msup><mi>σ</mi><mn>2</mn></msup></mrow></msup></math>"
rows("a power of a power is two", "VERBATIM", *[(f"is about {q} cells in", f"it is about {h} cells in all") for qs, hs in (
    (("10^10^100", "10^(10^100)", "10^{10^{100}}", "10^{10^100}", "$10^{10^{100}}$", "10¹⁰^¹⁰⁰"), (UPON(10, 10, 100), MUP(N10, N10, N100), "10^10^100", "10^(10^100)", "10<sup>10¹⁰⁰</sup>", "10<sup>10^100</sup>", "10<sup>10&#8288;<sup>100</sup></sup>", "10<sup><b>10</b><sup><b>1</b>00</sup></sup>")),
    (("2^2^n", "2^(2^n)", "$2^{2^n}$"), (UPON(2, 2, "n"), UPON(2, 2, "<i>n</i>"), MUP(TWO, TWO, N))), (("2^(2^n)+1", "2^2^n+1", "$2^{2^n}+1$"), (UPON(2, 2, "n") + "+1", "2<sup>2ⁿ</sup>+1")),
    (("2^(2^(n+1))", "2^{2^{n+1}}", "$2^{2^{n+1}}$"), (UPON(2, 2, "n+1"), MUP(TWO, TWO, f"<mrow>{N1}</mrow>"))), (("2^(2^n+1)", "$2^{2^n+1}$"), ("2<sup>2<sup>n</sup>+1</sup>",)), (("2^(2^(n+1)/2)",), ("2<sup>2<sup>n+1</sup>/2</sup>",)),
    (("10^-10^6", "10^(-10^6)"), ("10<sup>−10<sup>6</sup></sup>", "10<sup>−10⁶</sup>")), (("2^(k^2)", "2^(k²)", "2^k2"), (UPON(2, "k", 2),)), (("x^10^2", "x^(10^2)"), (UPON("x", 10, 2),)), (("2^(10_2)", "2^10_2"), ("2<sup>10<sub>2</sub></sup>",)),
    (("e^(-x^2)", "e^{-x^2}", "e^(-x²)", "e-x2"), ("e<sup>−x<sup>2</sup></sup>", "e<sup>−x²</sup>")), (("e^(-x^2/2)", "$e^{-x^2/2}$"), ("e<sup>−x<sup>2</sup>/2</sup>", "e<sup>−x²/2</sup>")), (("e^(-(x-μ)^2/2σ^2)", "$e^{-(x-\\mu)^{2}/2\\sigma^{2}}$", "e^(-(x-μ)²/2σ²)"), (BELL, MBELL)),
    (("10^6", "10⁶"), ("10<sup><sup>6</sup></sup>", "10<sup> <sup>6</sup></sup>")), (("10^-6",), ("10<sup>−<sup>6</sup></sup>",)), (("Ca2+",), ("Ca<sup>2<sup>+</sup></sup>",)), (("37°C",), ("37<sup>°<sub>C</sub></sup>",)), (("SO4^2-", "SO42-", "SO₄²⁻"), ("SO<sub>4<sup>2−</sup></sub>",)), (("10^10^100",), ("10<sup>10<b></b><i></i><sup>100</sup></sup>", "10<sup>10<!-- a --><sup>100</sup></sup>", "10<sup>10<sup>100<b></b></sup><i></i></sup>"))) for q in qs for h in hs])
rows("whatever stands before it, and however deep", "VERBATIM", *[(f"is about {q} cells in", f"it is about {h} cells in all") for q, h in (("(1 + r)^((1 + s)^2)", UPON("(1 + r)", "(1 + s)", 2)), ("x^((1+s)^2)", UPON("x", "(1+s)", 2)), ("10^(2^k)", "10<sup>2<sup></sup><sup>k</sup></sup>"), ("2^(2^n)", "10<sup>2<sup>n<p>that is about 2<sup>2<sup>n</sup></sup>"), ("2^(2^(2^n))", UPON(2, 2, "2<sup>n</sup>")), ("2^2^2^n", UPON(2, 2, "2<sup>n</sup>")), ("10^10^10^100", UPON(10, 10, "10<sup>100</sup>")), ("2^(2^((n+1)/2))", UPON(2, 2, "(n+1)/2")), ("2^{2^{(n+1)/2}}", UPON(2, 2, "(n+1)/2")), ("$2^{2^{2^{n}}}$", UPON(2, 2, "2<sup>n</sup>")), ("2^(2^(2^(n)))", UPON(2, 2, "2<sup>n</sup>")))])
h = "x" + "<sup>2" * 12 + "</sup>" + "y</sup>" * 11; case("twelve deep: nine are kept apart, and what stands after each stays where it is", D.strip_markup(h).strip() == "x" + "2^{" * 8 + "2^222yyy" + "}y" * 8, D.strip_markup(h))
rows("and no other number", "NOT_VERBATIM", *[(f"is about {q} cells in", f"it is about {h} cells in all") for qs, hs in ((("2^(2^2n)", "2^2^2n", "2^2^2"), (UPON(2, 2, "2<sup>n</sup>"),)), (("10^2k",), ("10<sup>2<sup></sup><sup>k</sup></sup>",)), (("2^2n",), ("10<sup>2<sup>n<p>that is about 2<sup>2<sup>n</sup></sup>",)), (("10^10100", "10^10", "10^100", "1010100", "10^(10100)", "$10^{10100}$"), (UPON(10, 10, 100), MUP(N10, N10, N100), "10^10^100", "10<sup>10¹⁰⁰</sup>")), (("2^2n", "2^(2n)", "2^2", "22n"), (UPON(2, 2, "n"),)), (("10^-106",), ("10<sup>−10<sup>6</sup></sup>",)), (("x^102", "x102"), (UPON("x", 10, 2),)), (("2^102",), ("2<sup>10<sub>2</sub></sup>",)), (("10^10^100",), ("10<sup>10100</sup>",)), (("2^(2^n)",), ("2<sup>2n</sup>",))) for q in qs for h in hs], note=NUMBER)
rows("a note inside a power is left out", "VERBATIM", *[(f"is about {q} cells in", f"it is about {h} cells in all") for q in ("10^6", "10⁶") for h in ("10<sup>6<sup>[1]</sup></sup>", "10<sup>6<sup class='reference'><a href='#n1'>[1]</a></sup></sup>")], note=MARKS)
rows("nor is its sum another's", "UNVERIFIABLE", *[(f"is about {q} cells in", f"it is about {h} cells in all") for qs, hs in ((("2^(2^n+1)", "2^2^n+1"), (UPON(2, 2, "n+1"), MUP(TWO, TWO, f"<mrow>{N1}</mrow>"))), (("2^(2^(n+1))", "2^2^n+1"), ("2<sup>2<sup>n</sup>+1</sup>",)), (("2^(2^n+1)", "2^(2^(n+1))"), (UPON(2, 2, "n") + "+1",)), (("e-(x-μ)2/2σ2",), (BELL,))) for q in qs for h in hs], note=SUM)
for e, w in (("n+1", "n+1"), ("−n−1", "-n-1"), ("n+1+m", "n+1+m"), ("n+(m−1)", "n+(m-1)"), ("2<sup>n+1</sup>", "2^(n+1)"), ("10<sup>n+1</sup>", "10^(n+1)"), ("2<sup>n+1+m</sup>", "2^(n+1+m)"), ("2<sup>n+(m−1)</sup>", "2^(n+(m-1))"), ("2<sup>n+1</sup>+1", "2^(n+1)+1"), ("2<sup>n+1</sup>+3<sup>m+1</sup>", "2^(n+1)+3^(m+1)"), ("−2<sup>n+1</sup>", "-2^(n+1)"), ("1+2<sup>n+1</sup>", "1+2^(n+1)"), ("2<sup>n</sup>+1", "2^n+1"), ("1+2<sup>n</sup>", "1+2^n")):
    c = check(f"we counted 5{re.sub('<[^<>]*>', '', e)} cells", f"at last we counted 5<sup>{e}</sup> cells"); case(f"the report has 5^({w})", c.verdict == "NOT_VERBATIM" and f"we counted 5^({w}) cells" in (c.near_miss or ""), c.near_miss)
c = check("we counted 52-n-1 cells", "at last we counted 5<sup>2<sup>−n−1</sup></sup> cells"); case("the report has 5^2^(-n-1)", c.verdict == "NOT_VERBATIM" and "we counted 5^2^(-n-1) cells" in (c.near_miss or ""), c.near_miss)
rows("a power that holds a power, left out", "NOT_VERBATIM", *[(f"we counted {b} cells of it", f"at last we counted {b}<sup>{e}</sup> cells of it") for b in ("5", "10") for e in ("2<sup>n</sup>", "2<sup>n−1</sup>", "2<sup>n+1</sup>", "10<sup>2</sup>", "2<sup>−n</sup>", "−2<sup>n+1</sup>")], note=NUMBER)
rows("an icon's own character is a space, whatever plane it is in", "VERBATIM", *[(q, h.format(i)) for i in ("\uf015", "\U000f0001", "\U000f02dc", "&#xf0001;", "&#983041;", "\U0010fc00") for q, h in (("our home page of it", "our {} home page of it"), ("our home page of it", "our{}home page of it"), ("n+1 cells of 5 / 6", "n+1 cells{}of 5 / 6"))])
rows("and none poses as a sum's", "NOT_VERBATIM", *[("it is 5 / 6 of all", f"it is {i} 5/6 of all") for i in ("\uf015", "\U000f0001", "&#xf0001;", "&#xfdd0;", "&#64976;")])
FRAC = lambda a, b, slash="\u2044", outer="frac": f'<span class="{outer}"><span class="num">{a}</span>{slash}<span class="den">{b}</span></span>'; READ_OUT = '<span class="sr-only">/</span>'
WAYS = [FRAC(1, 2), FRAC(1, 2, "&frasl;"), FRAC(1, 2, "&#8260;"), FRAC(1, 2, READ_OUT, "sfrac tion"), FRAC(1, 2, '<span typeof="mw:Entity">\u2044</span>'), "<small>1/2</small>", "<font size='-1'>1/2</font>", "<small><b>1</b>/<b>2</b></small>", "<small><i>1</i>/2</small>"]
rows("a fraction in a tag of its own is no part of the number before it", "VERBATIM", *[(f"is about {q} cells in", f"it is about {n}{h} cells in all") for n in ("3", "10", "<b>3</b> of the 12") for h in WAYS for q in (f"{re.sub('<[^<>]*>', '', n)} 1/2", f"{re.sub('<[^<>]*>', '', n)}½")],
     ("is about 3 11/16 cells", "it is about 3" + FRAC(11, 16) + " cells in all"), ("is about 11/2 cells", "it is about 1<wbr>1/2 cells in all"), ("is about 3 1/2 cells", "it is about 3&#8203;<small>&shy;1<!-- a > b -->/&#8203;2</small> cells in all"), ("is about 3 1/2 cells", "it is about 3<small class='a > b'>&#49;&#47;&#50;</small> cells in all"), ("is about 1 1/2 cells", "it is about <b>1</b><small>1/2</small> cells in all"), ("is about 1 1/2 cells", "it is about <b>1</b>" + FRAC(1, 2) + " cells in all"), ("is about 1 1/2 cells", "it is about <b>1</b><i><small>1/2</small></i> cells in all"), ("is about 11/2 cells", "it is about <b>1<i></i>1/2</b> cells in all"), ("is about 11/2 cells", "it is about <small>1</small>1/2 cells in all"), ("is about 31 km/h", "it is about <b>3</b><small>1 km/h</small> in all"), ("is about 11/2 cells", "it is about 1<!-- <b> -->1/2 cells in all"), ("is about 111/2 cells", "it is about 11<wbr>1/2 cells in all"), ("is about 11/2 cells", "it is about <span>1</span><span>1/2</span> cells in all"), ("is about 31 km/h", "it is about 3<b>1</b> km/h in all"), ("is about 31/km", "it is about 3<b>1</b>/km in all"), ("is about 31, 2", "it is about 3<b>1</b>, 2 in all"), ("is about 2015 in", "it is about 20<b>15</b> in all"))
rows("a note of two numbers is no fraction beside it", "VERBATIM", ("of 51 patients", 'here 40 of 51<sup class="reference">1/2</sup> patients'), ("of 51 patients who", 'here 40 of 51<sup class="reference"><a href="#n1">1</a>/<a href="#n2">2</a></sup> patients who left'), note=NOTES)
rows("nor do the two make another", "NOT_VERBATIM", *[(f"is about {n}1/2 cells in", f"it is about {n}{h} cells in all") for n in ("3", "10") for h in WAYS], ("is about 11/2 cells", "it is about <b>1</b><small>1/2</small> cells in all"), ("is about 11/2 cells", "it is about <b>1</b>" + FRAC(1, 2) + " cells in all"))
rows("a mark after a power is no part of a sum", "UNVERIFIABLE", *[("is about 2^n cells", f"it is about 2<sup>n</sup><sup>{x}</sup> cells") for x in (",1", "(1)", "*", "1")], note=DOUBT)
rows("nor after a sum", "UNVERIFIABLE", *[("is about 2^(n+1) cells", f"it is about 2<sup>n+1</sup><sup>{x}</sup> cells") for x in (",1", "a", "1", "1,2")], note=DOUBT)
rows("raised pieces beside each other that are no sum", "VERBATIM", *[(f"all {q} of the", f"for all {h} of the world") for q, h in (("xn+1", "x<sub>n</sub><sub>+1</sub>"), ("NOx+y", "NO<sub>x</sub><sub>+y</sub>"))])
rows("nor a list of marks", "VERBATIM", *[("all nations of the", f"for all nations<sup>{a}</sup><sup>–</sup><sup>{b}</sup> of the world") for a, b in ("ac", "13")], note=MARKS)
rows("the brackets of what is no sum say nothing", "VERBATIM", *[(f"is about {q} cells in", f"it is about {h} cells in all") for q, h in (("Trp53^(fl/fl)", "Trp53<sup>fl/fl</sup>"), ("Trp53fl/fl", "Trp53<sup>fl/fl</sup>"), ("Trp53fl/fl", "Trp53ᶠˡ<sup>/fl</sup>".replace("ᶠˡ<sup>", "<sup>fl")), ("nations^{1-3}", "nations<sup>1–3</sup>"), ("nations¹⁻³", "nations¹⁻³"), ("nations1-3", "nations¹⁻³"), ("10^(1/2)", "10<sup>1/2</sup>"), ("x^{1/2}", "x<sup>1/2</sup>"), ("T25°C", "T<sup>25°C</sup>"), ("s^(-1)", "s<sup>−1</sup>"), ("10^(-6)", "10<sup>−6</sup>"), ("10⁻⁶", "10<sup>−6</sup>"), ("Ca^(2+)", "Ca<sup>2+</sup>"), ("V5+", "V<sup>5+</sup>"), ("U4+", "U<sup>4+</sup>"), ("U⁴⁺", "U<sup>4+</sup>"), ("10^exp", "10<sup>exp</sup>"), ("2^axb", "2<sup>axb</sup>"), ("f^{(3)}", "f<sup>(3)</sup>"), ("(95% CI)3-5", "(95% CI)<sup>3–5</sup>"), ("²¹⁰Po", "<sup>210</sup>Po"), ("Ca²⁺", "Ca<sup>2+</sup>"), ("10^(2.5)", "10<sup>2.5</sup>"), ("a^(b)", "a<sup>b</sup>"))])
YEARS = [f"in the years to 1998{m} and for every nation{m} there" for m in ("<sup class='reference'>3–5</sup>", "<sup><a href='#n3'>3–5</a></sup>")]
rows("notes after a number or a name, set flat", "VERBATIM", *[("for every nation3-5 there", h) for h in YEARS]); rows("or left out", "VERBATIM", *[("years to 1998 and for every nation there", h) for h in YEARS], note=NOTES)
for h, w in (("2<sup>n+1</sup>", "2^(n+1)"), ("2<sup>−n+1</sup>", "2^(-n+1)"), ("2<sup>(n+1)/2</sup>", "2^((n+1)/2)"), ("2<sup>n(m+1)</sup>", "2^(n(m+1))"), ("2<sup>n−1−m</sup>", "2^(n-1-m)"), ("2<sup>n+(m−1)</sup>", "2^(n+(m-1))"), ("|x|<sup>n+1</sup>", "|x|n+1")):
    c = check("we counted 7 cells of it", f"at last we counted {h} cells of it"); case(f"the report has the page's {w}", w in (c.near_miss or "") and D._HIGH not in (c.near_miss or ""), c.near_miss)
for q, w in (("At last we counted 2^(n+1) cells of it", "VERBATIM"), ("At last we counted 2^n+1 cells of it", "UNVERIFIABLE")): c = check(q, "", head="<title>At last we counted 2<sup>n+1</sup> cells of it</title>"); case(f"a title's sum is one: {w}", c.verdict == w, (c.verdict, c.near_miss))
for q, w in (("At last we counted x′<sup>n+1</sup> cells of it", "VERBATIM"), ("At last we counted x′n+1 cells of it", "UNVERIFIABLE")): c = check(q, "", head="<title>At last we counted x′<sup>n+1</sup> cells of it</title>"); case(f"a title's sum after a sign is one: {w}", c.verdict == w, (c.verdict, c.near_miss))
case("a page's text has none of this program's marks", D.strip_markup("about x′<sup>n+1</sup> cells").split() == ["about", "x′n+1", "cells"], D.strip_markup("about x′<sup>n+1</sup> cells"))
case("a quotation's own <sup> is a sum", D.quoted("about 2<sup>n+1</sup> cells") == D.quoted("about 2^(n+1) cells") != D.quoted("about 2^n+1 cells"), D.quoted("about 2<sup>n+1</sup> cells"))
# ---------------------------------------------------------------- raised by its style, and no <sup>
RAISERS = ['<span class="superscript">{}</span>', "<span class='x Superscript\n y'>{}</span>", "<span class=superscript>{}</span>", '<span style="font-size: 70%; vertical-align: super">{}</span>', "<span STYLE='VERTICAL-ALIGN:super;'>{}</span>", '<span class="sup">{}</span>',
           '<span style="vertical-align:super"><span style="font-size:0.6em;vertical-align:super;">{}</span></span>', '<span class="superscript"><b>{}</b></span>', '<span class="superscript"><span class="k">{}</span></span>', '<b><span class="superscript">{}</span></b>', '<span class="superscript"><sup>{}</sup></span>', '<sup><span class="superscript">{}</span></sup>']
LOWERERS = ['<span class="subscript">{}</span>', '<span style="vertical-align: sub; font-size: small">{}</span>', '<span class="a subscript">{}</span>', "<span style='vertical-align :SUB'>{}</span>"]
rows("a power is one however the page raises it", "VERBATIM", *[(q, h) for r in RAISERS for q, h in (("is about 10^6 cells in all", f"it is about 10{r.format(6)} cells <span>in all</span> of it"), ("is about 5 km2 in all", f"it is about 5 km{r.format(2)} in all"), ("the 20th of May", f"it was the 20{r.format('th')} of May"))])
rows("and set flat it is another number", "NOT_VERBATIM", *[("is about 106 cells in all", f"it is about 10{r.format(6)} cells in all") for r in RAISERS], *[("is about 10 cells in all", f"it is about 10{r.format(6)} cells in all") for r in RAISERS], *[("is about 52 cells in all", f"it is about 5{r.format(2)} cells in all") for r in LOWERERS], note=NUMBER)
rows("a mark so raised is left out", "VERBATIM", *[("in nations it grew by 5%", f"in nations{r.format(3)} it grew by 5% in all") for r in RAISERS], note=MARKS)
rows("a note's link so raised", "VERBATIM", *[(q, h) for r in RAISERS for q, h in (("in nations it grew by 5%", f"in nations{r.format('<a href=#fn3>3</a>')} it grew by 5% in all"), ("of 51 people who left", f"40 of 51{r.format('<a href=#fn3>3</a>')} people who left"))], ("in nations it grew by 5%", 'in nations<a href="#fn3"><span class="superscript">3</span></a> it grew by 5% in all'), note=NOTES)
rows("or may be one", "UNVERIFIABLE", *[("in the US it grew", f"in the US{r.format(2)} it grew") for r in RAISERS], note=DOUBT)
rows("lowered", "VERBATIM", *[(q, h) for r in LOWERERS for q, h in (("the CO2 it emits", f"the CO{r.format(2)} it emits"), ("is 5_2 of it", f"it is 5{r.format(2)} of it"))])
rows("these raise nothing", "VERBATIM", *[("is about 106 cells in all", f"it is about 10<span {a}>6</span> cells in all") for a in ('class="super"', 'class="sub"', 'class="sub-heading"', 'class="superscript-x"', 'class="x-superscript"', 'class="superscripted"', 'class="supper"', 'class="subscription"', 'class="sup_2"', 'class="nav-sub__link"', 'data-x="superscript"', 'data-class="superscript"', 'id="superscript"', 'style="vertical-align: baseline"', 'style="vertical-align: -0.25em"', 'style="x: super"', 'class="vertical-align: super"', 'style="superscript"', "")])
rows("and it ends where it closes, or with its paragraph", "VERBATIM", *[("is about 10^6 cells of 25 people in all", h) for h in ('it is about 10<span class="superscript">6</span> cells of <span>25</span> people in all', '</span></span>it is about 10<span class="superscript">6</span> cells of 25 people in all', '<span>it is about 10<span class="superscript">6</span> cells of 25 people in all</span>', '<span class="superscript"><p></span>it is about 10<span class="superscript">6</span> cells of 25 people in all',
     'it is about 10<span class="superscript"><span><span>6</span></span></span> cells of 25 people in all', '<span class="k"><p>it is about 10<span class="superscript">6</span> cells of 25 people in all', 'it is about 10<span class="superscript">6</span> cells of 2<span class="k">5</span> people in all')])
rows("not with a span inside it", "VERBATIM", ("in nations it grew", 'in nations<span class="superscript"><span class="k">1</span>,2</span> it grew'), note=MARKS)
rows("a raised one that the page hides", "VERBATIM", ("as of 2020 it grew", 'as of 2020<span class="superscript" style="display: none">[update]</span> it grew'), ("as of 2020 it grew", 'as of 2020<span class="superscript" style="display:none">6</span> it grew'))
# A note's own link, which a style sheet alone raises: Substack's, or an article's in PubMed Central.
FLAT = ['<a data-component-name="FootnoteAnchor" id="footnote-anchor-{0}-144" href="#footnote-{0}-144" target="_self" rel="">{0}</a>', '<a href="#fn{0}">{0}</a>', '<a href="#fn{0}"><span class="fn">{0}</span></a>', '<a href="notes.html#note-{0}" role="doc-noteref"> {0} </a>', "<A HREF='#bib{0}'><b>\n<i>{0}</i>\n</b></A >", '<a class="usa-link" href="#B{0}">{0}</a>']
rows("a note's link right against what it belongs to is a note", "VERBATIM", *[(q, h) for f in FLAT for q, h in [("we counted 15 people in all", f"we counted 15{f.format(1)} people in all"), ("in nations it grew by 5%", f"in nations{f.format(12)} it grew by 5% in all"), ("it grew by 5% in all", f"in nations it grew by 5%{f.format(123)} in all")] +
     [(f"it grew in May{c} The next", f"it grew in May{c}{f.format(4)} The next year") for c in (".", "!", "?", ",", ";", ":", ")", "]", ".”", ".’", '."', ".'", " »", "…", " 5°", " 5€", " 50+", " 5′", " 5″", " ›", " Ca²⁺", " F⁻", " f⁽ⁿ⁾", " x^{10^{10}}", " Kevlar®", " Kevlar™")] + [("it grew in May. The next", f"it grew in May.{f.format(4)}{b}{f.format(6)} The next year") for b in ("", ",", ", ", ";", "–", "-")]], note=NOTES)
rows("and none of the number before it, or after it", "NOT_VERBATIM", *[(q, h) for f in FLAT for q, h in (("we counted 151 people in all", f"we counted 15{f.format(1)} people in all"), ("it grew by 512 in all", f"it grew by 5{f.format(12)} in all"))], note=NUMBER)
rows("nor of the one after it", "NOT_VERBATIM", *[("then 15 people came to it", f"and then {f.format(1)}5 people came to it") for f in FLAT], note=NUMBER)
rows("which stays whole", "VERBATIM", *[("then 5 people came to it", f"and then {f.format(1)}5 people came to it") for f in FLAT], note=NOTES)
rows("and may begin the quotation", "VERBATIM", *[("5 people came to it", f"{f.format(1)}5 people came to it") for f in FLAT])
rows("the mark may be kept", "VERBATIM", *[("in nations3 it grew", f"in nations{f.format(3)} it grew") for f in FLAT])
CUT = ['<a href="#fn12"><!-- -->12<!-- --></a>', '<a href="#fn12">&#x31;&#50;</a>', '<a href="#fn12"><span>1</span><span>2</span></a>', '<a href="#fn12">1<wbr>&shy;2</a>', '<a href="#fn12">&#8203;12&#8203;</a>', '<a href="#fn12">12</a <b>', '<a href="#fn12"><u><code>12</code></u></a>']      # React's comments, an editor's spans
rows("whatever nobody sees cuts its number", "VERBATIM", *[("we counted 15 people in all", f"we counted 15{f} people in all") for f in CUT], *[("then 5 people came to it", f"and then {f}{b}5 people came to it") for f in CUT for b in ("", "<!-- -->", "&shy;", "<b>")], note=NOTES)
rows("nor is that number read into another", "NOT_VERBATIM", *[("we counted 1512 people in all", f"we counted 15{f} people in all") for f in CUT], *[("then 125 people came to it", f"and then {f}{b}5 people came to it") for f in CUT for b in ("", "<!-- -->", "&shy;", "<b>")], note=NUMBER)
rows("a link that a block parts from the text is none", "NOT_VERBATIM", ("we counted 15 people", 'we counted 15<a href="#n1"><div>1</div></a> people'), ("we counted 15 people", 'we counted 15<a href="#n1">1<br></a> people'), ("we counted 15 people", 'we counted 15<a href="#n1"><br>1</a> people'))
rows("after a charge too", "VERBATIM", *[(q, f"in SO<sub>4</sub><sup>2{m}</sup>{f.format(7)} it grew") for m in ("−", "-", "+") for f in FLAT[:2] for q in ("in SO4^2" + m + " it grew",)], note=NOTES)
rows("after a mark that the page hides", "VERBATIM", ("we counted 15 people", 'we counted 15<sup style="display: none">[x]</sup><a href="#fn1">1</a> people'), note=NOTES)
rows("a power's base may stand in a link", "VERBATIM", ("about 10^6 cells", 'about <a href="#n1">10</a><sup>6</sup> cells'))
rows("a link that holds a raised piece and a number is no note", "VERBATIM", ("nations2b1 of them", 'in nations<sup>2</sup><a href="#n1"><sup>b</sup>1</a> of them'), ("in km2c12 of them", 'and in <a href="#n1">km<sup>2</sup>c<b>12</b></a> of them'))
rows("and its number belongs to the text", "NOT_VERBATIM", *[(f"of a kind {w} of them", f'and in <a href="#n1">km<sup>2</sup> of a kind {"".join(f"<i>{x}</i>" for x in w)}<b>12</b></a> of them') for w in ("c", "cd", "cde", "cdef", "cdefg", "cdefgh", "cdefghi", "cdefghij")])
rows("only what follows it at once settles a number in a link", "VERBATIM", ("see 1 of the 5 people", 'see <a href="#n1">1</a> of the 5 people'), ("see 1 of 5 people", 'see <a href="#n1">1</a> of <b>5</b> people'))
rows("a link's end that has no beginning is nothing", "VERBATIM", ("we counted 15 of them", 'in nations<a href="#fn3">3</a> we counted 1</a>5 of them'), ("we counted 15 of them", 'the <a href="#x">kind</a> we counted 15</a> of them'))
SPLIT = ("3<small>1<span>/</span>2</small>", "3<small><span>1</span><span>/</span><span>2</span></small>", "3<small>1/<span>2</span></small>", "3<small>1<!-- -->/<wbr>2</small>")
rows("a fraction of its own that tags cut in pieces", "VERBATIM", *[("it took 3 1/2 hours", f"it took {f} hours") for f in SPLIT], ("it took 3 11/16 hours", "it took 3<small>1<span>1</span>/16</small> hours"))
rows("is not run into the number before it", "NOT_VERBATIM", *[("it took 31/2 hours", f"it took {f} hours") for f in SPLIT], ("it took 311/16 hours", "it took 3<small>1<span>1</span>/16</small> hours"), ("it took 31 1/16 hours", "it took 3<small>1<span>1</span>/16</small> hours"))
rows("the span within a raised one is no second one", "VERBATIM", ("we saw 10^12 cells", 'we saw 10<span class="superscript">1<span class="k">2</span></span> cells'))
rows("x^10 after a number is no product", "VERBATIM", ("x^10 + 1 of it", "we take 3 x^10 + 1 of it"), ("we take 3", "we take 3 x^10 + 1 of it"), ("1.5 x 10^6 of it", "we take 1.5 x 10^6 of it"), ("1.5x10^6 of it", "we take 1.5 x 10^{6} of it"))
rows("a power, or a note: nobody can say", "UNVERIFIABLE", *[("we counted 10 people in all", f"we counted 10{f} people in all") for f in ('<a href="#B6">6</a>', '<a href="/footnotes.html#B6" class="usa-link">6</a>')], note=DOUBT)
rows("unless its place, its class, its id or its role says so", "VERBATIM", *[("we counted 10 people in all", f"we counted 10{f} people in all") for f in ('<a href="#fn6">6</a>', '<a href="#x6" class="footnote-anchor">6</a>', '<a href="#x6" id="fnref6">6</a>', '<a href="#x6" role="doc-noteref">6</a>')], note=NOTES)
rows("and no other link of a number", "NOT_VERBATIM", ("see Table for more", 'see Table <a href="#t1">1</a> for more'), ("by them it grew", 'by them (<a href="#B1">1</a>) it grew'), ("The st of May", 'The <a href="#n1">1</a>st of May'), ("of 5 km2, of them", 'of 5 km<sup>2</sup>, <a href="#t1">1</a> of them'), ("in nations of a kind", 'in nations<a href="#fn3">3</a> of <a href="#t1">1</a> a kind'))
rows("whatever was raised before it", "VERBATIM", ("in nations it grew", 'of 5 km<sup>2</sup> in nations<a href="#B3">3</a> it grew'), note=NOTES)
rows("and beside a mark", "VERBATIM", ("in nations it grew", 'in nations<sup>3</sup>, <a href="#B4">4</a> it grew'), note=MARKS)
rows("where it is raised already, it is read once", "VERBATIM", *[("in nations it grew", f"in nations{h} it grew") for h in ('<sup>[<a href="#fn1">1</a>]</sup>', '<sup>(<a href="#fn1">1</a>)</sup>', '<sup><a href="#fn1">1</a>, <a href="#fn2">2</a></sup>')], note=NOTES)
rows("a link of a number is no note where it stands apart, or is no link to a place on a page, or holds more", "VERBATIM", *[(q, h) for q, h in (("see Table 1 for more", 'see Table <a href="#t1">1</a> for more'), ("see Table 1 for more", 'see Table&nbsp;<a href="#t1">1</a> for more'), ("by them (1) it grew", 'by them (<a href="#B1">1</a>) it grew'), ("of 1–3 it grew", 'of 1–<a href="#B3">3</a> it grew'), ("we counted 151 people", 'we counted 15<a href="/n1">1</a> people'), ("we counted 151 people", "we counted 15<a>1</a> people"), ("we counted 151 people", 'we counted 15<a name="#n1">1</a> people'),
     ("we counted 151 of them", 'we counted 15<a href="#n1">1 of them</a>'), ("in 12019 it grew", 'in 1<a href="#y">2019</a> it grew'), ("we counted 1,2 of them", 'we counted <a href="#n1">1</a>,2 of them'), ("we counted 151a of them", 'we counted 15<a href="#n1">1a</a> of them'))])
rows("and before a word it is read as it stands", "VERBATIM", ("then 1 man came to it", 'and then <a href="#n1">1</a> man came to it'), ("The 1st of May", 'The <a href="#n1">1</a>st of May'))
# ---------------------------------------------------------------- small print of the rules above: each row holds one of them
rows("a raised character after a space is no power of a longer number", "VERBATIM", *[(f"in {n} 3 the end", f"in {n} ³ the end") for n in ("2010", "1.10", "1,10", "10^10", "2012")])
rows("and of 10 or 2 it is", "VERBATIM", *[(f"about {q} of it", f"about {x} of it") for q, x in (("2^6", "2 ⁶"), ("1.5x10^6", "1.5x10 ⁶"), ("1.5X10^6", "1.5X10 ⁶"), ("1.5×10^6", "1.5 × 10 ⁶"), ("1.5x10^6", "1.5 x 10 ⁶"))])
rows("but ¹⁄₂ is a half there, and ¹⁴C is carbon", "VERBATIM", ("about 10 1/2 of it", "about 10 ¹⁄₂ of it"), ("about 10 14C dates", "about 10 ¹⁴C dates"), ("about 10 1/2 of it", "about 10 ¹/₂ of it"))
rows("cut at the dash of a range of powers, or below zero", "UNVERIFIABLE", ("about 5^2", "about 5<sup>2</sup>–6 of it"), *[("from 10", f"from 10–{c}5 of it") for c in "-‐‒–−"], note=TIED)
rows("a charge's sign, whichever dash is set for it, ties nothing", "VERBATIM", *[("some SO4^2- 5 mg", f"some SO<sub>4</sub><sup>2{c}</sup> 5 mg of it") for c in "-‐‑‒–−"], *[("5 mg of it", f"some SO<sub>4</sub><sup>2{c}</sup> 5 mg of it") for c in "-‐‑‒–−"])
rows("nor does a hyphen or a minus sign after a bracket, a letter or another", "VERBATIM", *[("5 is a term", f"{x}{c}5 is a term") for x in ("f(x)", "a[x]") for c in "-–−"], *[("$5 million in all", f"sold it{c}$5 million in all") for c in "–−"], ("5 of them", "it was so −−5 of them"), ("5 of them", "it was so --5 of them"))
rows("an index in square brackets, or a degree, that a letter follows", "UNVERIFIABLE", ("as [x]", "as [x]n grows"), ("n grows", "as [x]n grows"), ("at 5°", "it was at 5°C in all"), note=TIED)
rows("a degree that ends there is whole", "VERBATIM", ("it was at 5°", "it was at 5° in all"), ("it was at 5°", "it was at 5°, in all"))
rows("a range that is cut at its dash, after a sign", "UNVERIFIABLE", ("-10° of it", "from 5°–10° of it"), ("-10 € of it", "from 5 €–10 € of it"), ("-10% of it", "from 5%–10% of it"), ("10–−5 °C of it", "from -10–−5 °C of it"), note=TIED)
rows("the caret of a note's line, after any other number", "VERBATIM", *[(f"in {n}", f"in {n} ^ {k} The next") for n in ("2010", "1.10", "1,10", "23") for k in (6, 12)], *[("page 10", f"page 10 ^ {k} The next") for k in ("2019", "1234567")])
rows("a power typed with spaces about its caret", "VERBATIM", *[(f"about {b} ^ {s}6 of it", f"about {b}<sup>{s}6</sup> of it") for b in ("10", "2") for s in ("", "-", "+", "−", "–")], ("about 10 ^6 of it", "about 10<sup>6</sup> of it"), ("about 10^ 6 of it", "about 10<sup>6</sup> of it"))
TIMES = ("×", "x", "X", "*")
rows("a sign of multiplication, however it is typed", "VERBATIM", *[(f"about 3{s}{c}{s}4 m of it", "about 3 × 4 m of it") for c in TIMES for s in ("", " ")], *[(q, "about 1.5×10<sup>6</sup> of it") for c in TIMES for q in (f"about 1.5 {c}10^6 of it", f"about 1.5{c} 10^6 of it")])
rows("a space before a mark that ends or closes, or after one that opens", "VERBATIM", *[(f"was it so{c}", f"was it so {c} The next") for c in ",;:!?."], ("was it [so]", "was it [ so ] then"), ("was it (so)", "was it ( so ) then"), ("up by 5%", "up by 5 % then"))
rows("a star after 10 is a mark", "VERBATIM", *[("some 10 of it", f"some 10<sup>{x}</sup> of it") for x in ("*", "†", "*,†")], note=MARKS)
rows("four figures raised after a word are no mark", "NOT_VERBATIM", ("the firm grew", "the firm<sup>2019</sup> grew"))
rows("marks in every form that lists of them take", "VERBATIM", *[("the firm grew", f"the firm<sup>{x}</sup> grew") for x in ("li", "a;b", "(1);(2)", ", b", ";b", "a,", "b.", "a;", "i, iv.")], note=MARKS)
rows("but a capital among them may be something else", "UNVERIFIABLE", ("the firm grew", "the firm<sup>a, B</sup> grew"), note=DOUBT)
rows("a quotation that begins at the comma of a number", "UNVERIFIABLE", (",1415 of it", "about 3,1415 of it"), note=TIED)
rows("a raised figure is no base of the next one, which may be a note", "UNVERIFIABLE", *[(f"as (1 + r){t} is", "as (1 + r)<sup>2</sup><sup>7</sup> is") for t in ("^2", "2")], ("so R2 is", "so R<sup>2</sup><sup>7</sup> is"), ("so R10 is", "so R<sup>10</sup><sup>7</sup> is"), note=DOUBT)
rows("nor is a unit's", "UNVERIFIABLE", *[(f"at 5 W m{t} is", "at 5 W m<sup>−2</sup><sup>7</sup> is") for t in ("-2", "^-2")], note=DOUBT)
rows("and a power is whole before one", "UNVERIFIABLE", *[("about 10^-6 of it", f"about 10<sup>−</sup>{s}<sup>6</sup><sup>7</sup> of it") for s in ("", " ")], note=DOUBT)
rows("a power in two raised pieces, a letter among them", "VERBATIM", ("about 10^-n of it", "about 10<sup>−</sup><sup>n</sup> of it"), ("about 10^-6K of it", "about 10<sup>-</sup> <sup>6</sup>K of it"), ("about 10^+6 of it", "about 10<sup>+ 6</sup> of it"), ("about 2^-n of it", "about 2<sup>- n</sup> of it"))
rows("what is no such power", "VERBATIM", ("about 10-6 of it", "about 10<sup>-</sup><sub>6</sub> of it"), ("about 10 2 of it", "about 10 <sub>2</sub> of it"), ("about 5 km2 of it", "about 5 km<sup> 2</sup> of it"))
rows("a charge, or a sign, and then a mark", "VERBATIM", ("some Cl- was", "some Cl<sup>−</sup><sup>*</sup> was"), ("some Cl+ was", "some Cl<sup>+</sup><sup>7</sup> was"), ("about 10- of it", "about 10<sup>-</sup><sup>*</sup> of it"), note=MARKS)
rows("a power and then a figure that may be a note", "UNVERIFIABLE", ("about 10^6 of it", "about 10<sup>6</sup><sup>7</sup> of it"), note=DOUBT)
rows("a mark with a space in it, at the start of a sentence, or after a closing quotation mark", "VERBATIM", ("it was so. The next", "it was so.<sup> 2</sup>The next"), ('he said "it was food security" then', "he said “it was food security [1]” then"), ("food security is", "food security [1 ,2] is"), *[(f"{q}The next", f"{q}<sup>2</sup>The next") for q in ('so he said."', "so he said.'", "so he said.’", "so he said.”")], note=MARKS)
rows("a year in square brackets is the sentence's own", "NOT_VERBATIM", ("in the report we saw", "in the report [2019] we saw"))
rows("helium in a sentence is an element, and Ir and Os are anywhere", "UNVERIFIABLE", ("such as He was", "such as <sup>4</sup>He was"), *[(f"{w} emits more of it", f"so it is. <sup>192</sup>{w} emits more of it") for w in ("Ir", "Os", "Bi", "Ac")], note=DOUBT)
rows("what the page calls a note stays one before what may be an element", "VERBATIM", ("so 10 In 2019 it", 'so 10 <sup class="reference">3</sup>In 2019 it'), note=NOTES)
rows("and says nothing of the figure after it", "VERBATIM", ("so many nations grew", 'so many nations<sup class="reference">3</sup><sup>4</sup> grew'), note=MARKS)
rows("a slash that is lowered with its denominator", "VERBATIM", ("about 10^6 or 1/2 of it", "about 10^6 or 1<sub>⁄2</sub> of it"))
rows("a figure set flat against a bracket", "UNVERIFIABLE", ("as [Cu]", "as [Cu]4 grows"), ("as (UN)", "as (UN)4 grows"), note=DOUBT)
rows("a lowered figure left out", "NOT_VERBATIM", ("about 10 of it", "about 10<sub>2</sub> of it"), note=NUMBER)
rows("a menu with a figure in it", "UNVERIFIABLE", ("Home Prices 10 Contact Us", "HomePrices10ContactUs"), note=JOINED)
rows("what is kept, and what is left out, of two doubtful figures", "UNVERIFIABLE", ("they say that R2 rose in 2019 it was", "they say that R² rose in 2019³ it was"), ("so it rose in 2019 of 93 it", "so it rose in 2019³ of 93 it"), ("so in 2019 and in 201912 it", "so in 2019<sup>1</sup> and in 201912 it"), ("about 5 km2 of 23 it", "about 5 km<sup>2</sup><sup>3</sup> of 23 it"), ("3 of a[x] and so on", "3 of a[x]³ and so on"), note=DOUBT)
rows("whatever stands before a doubtful figure that is kept", "UNVERIFIABLE", *[(f"so 5 x 10 m {w}of R2 in 2019 it", f"so 5 × 10 m {w}of R² in 2019³ it") for w in ("", "x ", "at ", "sum ", "none ", "width ")], note=DOUBT)
rows("a doubtful letter that a word follows, kept while a figure is left out", "UNVERIFIABLE", ("in 1 tBuOH it", "in 1<sup>7</sup> <sup>t</sup>BuOH it"), ("so the US tBuOH it", "so the US<sup>7</sup> <sup>t</sup>BuOH it"), note=DOUBT)
rows("the 2 of a half or of a ratio is no base, a space or none", "VERBATIM", *[(f"in {n} tBuOH it", f"in {n} <sup>t</sup>BuOH it") for n in ("10 1/2", "1:2", "10½", "10 ¹⁄₂")], *[(f"in {n} 3 the end", f"in {n} ³ the end") for n in ("1/2", "1:2", "½")], *[(f"in {n}", f"in {n} ^ 6 The next") for n in ("1/2", "1:2")])
rows("a number that begins with its point, after a word or a sign", "VERBATIM", ("about 2^x", "about 2<sup>x</sup> .5 of it"), ("about 2^x .5 of it", "about 2<sup>x</sup> .5 of it"), ("a share of", "a share of .5 of it"), *[(f"it was p {s}{b}.05 of it", f"it was p {t}{c}.05 of it") for s, t in (("<", "&lt;"), (">", "&gt;"), ("=", "="), ("≤", "≤"), ("≥", "≥"), ("≈", "≈"), ("~", "~"), ("±", "±")) for b, c in (("", " "), (" ", ""))])
rows("a raised fraction, or an hour, at a dash", "UNVERIFIABLE", ("2^(1/2) of it", "about 10.5 — 2<sup>1/2</sup> of it"), ("about 10h", "about 10<sup>h</sup>-long days"), ("2 1/2 of it", "about 10.5 — √2<sup>1/2</sup> of it"), note=RAISED)
rows("nor is a price, or the end of a range, one that a space parts from a power", "VERBATIM", *[(f"in {n} tBuOH it", f"in {n} <sup>t</sup>BuOH it") for n in ("$10", "£10", "€2", "¥10", "5–10", "5 – 10")], *[(f"in {n} 3 the end", f"in {n} ³ the end") for n in ("$10", "£10", "€2", "¥10")], *[(f"in {n}", f"in {n} ^ 6 The next") for n in ("$10", "£10", "€2", "¥10")])
rows("a letter raised after a quotation mark that opens", "UNVERIFIABLE", ('in Fe "tBuOH it', 'in Fe<sup>12</sup> "<sup>t</sup>BuOH it'), ('in Fe "BuOH it', 'in Fe "<sup>t</sup>BuOH it'), note=DOUBT)
rows("a quotation that begins with a figure like the note's", "UNVERIFIABLE", ("8am She came", "at 8<sup>am</sup><sup>7</sup><sup>,8</sup> She came"), ("8am She came", "at 8<sup>am</sup><sup>8</sup> She came"), note=DOUBT)
rows("a percent sign belongs to the number before it, a space or none; and to the one after it where nothing stands before", "VERBATIM", ("up by 5% in all", "up by 5 % in all"), ("up by 5‰ in all", "up by 5 ‰ in all"), ("bu yıl çelikte", "bu yıl çelikte %3 oldu"), ("bu yıl %3 oldu", "bu yıl %3 oldu"), ("at 5°C in all", "at 5 °C in all"), ("given in", "given in °C or °F"))
rows("and is not left out of it", "UNVERIFIABLE", ("bu yıl çelikte %3", "bu yıl çelikte %3-5 oldu"), ("up by 5", "up by 5 % in all"), ("up by 5", "up by 5 ‰ in all"), note=TIED)
rows("a dash that stands apart, and a minus sign", "UNVERIFIABLE", *[(f"{m}5% in all", f"Inflation {d} 5% in all") for m in ("-", "−", "–") for d in ("–", "-", "—")], ("-$5 in all", "The price – $5 in all"), note=TIED)
rows("a dash that stands apart, as it stands", "VERBATIM", *[(f"{m} 5% in all", f"Inflation {d} 5% in all") for m in ("-", "–", "—") for d in ("–", "-", "—")], *[(f"{m}5% in all", f"it was {d}5% in all") for m in ("-", "−", "–") for d in ("-", "−", "–")])
rows("a power that a space parts from its base, after a dash", "VERBATIM", *[(f"{n} - 10^6 of it", f"{n} {d} 10 <sup>6</sup> of it") for n in ("1000", "10^5", "$5", "the UN") for d in ("–", "-", "—")])
rows("and what leaves it out", "UNVERIFIABLE", *[(f"{n} - 10 of it", f"{n} {d} 10 <sup>6</sup> of it") for n in ("1000", "$5") for d in ("–", "-", "—")], ("1000 - 10 of it", "1000 – 10  ¹⁶ of it"), note=DOUBT)
rows("a letter raised after a number and a space belongs to the word it begins", "VERBATIM", *[(f"in {n} tBuOH it", f"in {n} <sup>t</sup>BuOH it") for n in ("5×10", "5 x 10", "1.5x10", "10", "2", "5-10")])
rows("and what cuts the range there", "UNVERIFIABLE", ("10^6 of it", "5±1 — 10 <sup>6</sup> of it"), ("2^10 of it", "10 — 2 <sup>10</sup> of it"), note=TIED)
rows("a figure or a star raised after a lowered word is no note mark", "UNVERIFIABLE", *[(f"the {a}{b} of it", f"the {a}<sub>{b}</sub><sup>{c}</sup> of it") for a, b, c in (("T", "eff", "4"), ("v", "rms", "2"), ("v", "escape", "2"), ("x", "max", "*"), ("E", "kinetic", "2"))], note=DOUBT)
rows("and with it", "VERBATIM", ("the Teff4 of it", "the T<sub>eff</sub><sup>4</sup> of it"), ("the xmax* of it", "the x<sub>max</sub><sup>*</sup> of it"), ("the Teff of it", "the T<sub>eff</sub> of it"))
rows("a note mark after a word that is not", "VERBATIM", ("the escape of it", "the escape<sup>2</sup> of it"), ("the maximum of it", "the maximum<sup>*</sup> of it"), note=MARKS)
rows("half of something, and what a space parts from it", "VERBATIM", ("in 1/2 3 the end", "in 1⁄2 ³ the end"), ("in 1/2 3 the end", "in 1⁄2 <sup>3</sup> the end"))
rows("but a letter over 2 is raised to a power", "NOT_VERBATIM", ("a rate of a/2 in all", "a rate of a/2 <sup>6</sup> in all"), ("a rate of a/2 in all", "a rate of a/2 ⁶ in all"), note=NUMBER)
rows("an isotope after a number", "VERBATIM", ("in 10 14C atoms", "in 10 ¹⁴C atoms"), ("in 10 14C atoms", "in 10 <sup>14</sup>C atoms"), ("in 2 210Po atoms", "in 2 ²¹⁰Po atoms"))
rows("a letter after a bracket, in any of the three scripts", "UNVERIFIABLE", *[("the sum of (1 + r)", f"the sum of (1 + r){c} in all") for c in "nzαпñß"], note=TIED)
rows("a gene's own letters and figures", "VERBATIM", ("in SOD1G93 mice", "in SOD1<sup>G93</sup> mice"), ("in SOD1G93A mice", "in SOD1<sup>G93A</sup> mice"))
rows("two doubtful pieces, of which the quotation has one", "UNVERIFIABLE", ("in 102 cases the R0 rose", "in 102 cases the R<sub>0</sub><sup>2</sup> rose"), ("we saw that the tBuOH rose in 2019 it", "we saw that the <sup>t</sup>BuOH rose in 2019<sup>3</sup> it"), ("the road the M25 and the road the M rose", "the road the M25 and the road the M<sup>2</sup> rose"), note=DOUBT)
rows("a range from a power, by two hyphens", "UNVERIFIABLE", ("5 m of it", "from 3^2--5 m of it"), ("5 m of it", "from 3<sup>2</sup>--5 m of it"), note=TIED)
rows("a rate by a slash and a space, and a second alone", "UNVERIFIABLE", ("0.5 mm / year of it", "0.5 mm / year<sup>2</sup> of it"), ("some 5 seconds of it", "some 5 seconds<sup>2</sup> of it"), note=DOUBT)
rows("a power, a space and a letter that begins no word", "VERBATIM", ("some 10^n of it", "some 10 <sup>n</sup> of it"), ("about 10^6m of it", "about 10 <sup>6</sup>m of it"))
rows("and left out", "UNVERIFIABLE", ("some 10 of it", "some 10 <sup>n</sup> of it"), note=DOUBT)
rows("a space inside a raised letter's tag", "VERBATIM", ("in x^n of it", "in x<sup> n</sup> of it"))
rows("two pieces side by side, the first no sign", "UNVERIFIABLE", ("in 2019 it grew", "in 2019<sup>a</sup><sup>3</sup> it grew"), ("in 2019 it grew", "in 2019<sup>x</sup><sup>3</sup> it grew"), note=DOUBT)
rows("a power, and then a note by its link", "VERBATIM", ("5 km2 of many nations grew", '5 km<sup>2</sup> of many nations<sup><a href="#n3">3</a></sup> grew'), ("in 5 km2 many nations grew", '5 km<sup>2</sup> it was; in 5 km<sup>2</sup> many nations<a href="#n3"><sup>3</sup></a> grew'), note=NOTES)
rows("a product by a star", "VERBATIM", ("about 5x3 of it", "about 5*3 of it"), ("about 5*3 of it", "about 5×3 of it"), ("about 5X3 of it", "about 5x3 of it"))
rows("the second end of a range, with its unit's sign", "UNVERIFIABLE", ("-10° in all", "5°–10° in all"), ("-10€ in all", "5€–10€ in all"), ("-10% in all", "5%–10% in all"), note=TIED)
rows("a note mark after a word that only begins with a raised letter", "VERBATIM", ("in the tBuOH it", "in the <sup>t</sup>BuOH<sup>3</sup> it"), ("the 20thcentury men", "the 20<sup>th</sup>century<sup>3</sup> men"), note=MARKS)
rows("a power as a character after a lowered word", "UNVERIFIABLE", ("the Teff of it", "the T<sub>eff</sub>⁴ of it"), ("the vrms of it", "the v<sub>rms</sub>² of it"), note=DOUBT)
rows("a mark, and then a figure, after a word", "VERBATIM", ("many nations grew", "many nations<sup>*</sup><sup>3</sup> grew"), ("many nations grew", "many nations<sup>*</sup>³ grew"), note=MARKS)
rows("a figure right after a raised sign", "UNVERIFIABLE", *[(f"5 m s- of it", f"5 m s<sup>{c}</sup><sup>1</sup> of it") for c in "-−"], *[(f"the {q} levels rose", f"the {x}<sup>−</sup><sup>12</sup> levels rose") for q, x in (("NO3-", "NO<sub>3</sub>"), ("Cl-", "Cl"), ("HCO3-", "HCO<sub>3</sub>"))], note=DOUBT)
rows("and with it", "VERBATIM", ("5 m s-1 of it", "5 m s<sup>−</sup><sup>1</sup> of it"), ("the NO3-12 levels rose", "the NO<sub>3</sub><sup>−</sup><sup>12</sup> levels rose"), ("the NO13-12 levels rose", "the NO<sub>13</sub><sup>−</sup><sup>12</sup> levels rose"))
rows("two halves after a number, be it another than 10", "VERBATIM", ("at 5^-2 of it", "at 5<sup>–</sup><sup>2</sup> of it"), ("at 5x10^-2 of it", "at 5x10<sup>-</sup><sup>2</sup> of it"), ("at 100^-2 of it", "at 100<sup>−</sup> <sup>2</sup> of it"))
rows("a note mark between a power and the next", "VERBATIM", ("at 10-6 of it", '10<sup>−</sup> it was; at 10-6<sup class="reference">3</sup> of it'), note=NOTES)
B = chr(92)
rows("« » and the spaces in them, typed as a keyboard has them, or as they stand", "VERBATIM", *[(q, h) for h in ("il a dit « oui » hier", "il a dit «&nbsp;oui&nbsp;» hier", "il a dit «oui» hier", "il a dit ‹ oui › hier", "il a dit ‹oui› hier") for q in ('il a dit "oui" hier', "il a dit 'oui' hier", "il a dit “oui” hier", "il a dit « oui » hier", "il a dit «oui» hier")],
     ("(il a dit 'oui')", "(il a dit « oui »)"), ("dit 'oui' (hier) et", "dit « oui » (hier) et"), ("'oui ! bien' dit il", "« oui ! bien » dit il"), ("il a dit 'oui', 'non'. Et", "il a dit « oui », « non ». Et"), ("er sagte 'ja' und 'ja.' und", "er sagte »ja« und »ja.« und"), ("er sagte 'ja!' und 'ja?' und", "er sagte »ja!« und »ja?« und"), ("er sagte 'ja (so)' und", "er sagte »ja (so)« und"), ("er sagte '(ja)' und '[ja]' und", "er sagte »(ja)« und »[ja]« und"), ("er sagte 'ja,' und 'ja;' und 'ja:' und", "er sagte »ja,« und »ja;« und »ja:« und"))
rows("a word is not cut from its 's", "UNVERIFIABLE", *[("according to the company", f"according to the company{a}{s} critics it was") for a in ("'", "’", "&#8217;") for s in ("s", "a")], ("so said we", "so said we’re told"), ("so said they", "so said they've it"), ("but she", "but she'll go"), ("as he", "as he'd go"), ("Türkiye", "Türkiye'nin sesi"), ("the company", "the company's own words"), ("we saw that he can", "we saw that he can“try” it"), note=TIED)
rows("nor its 's from the word", "UNVERIFIABLE", ("s critics said it", "the company's critics said it"), ("t be effective in it", "it can't be effective in it"), ("re told that it is", "so we're told that it is"), ("ve told it so that", "we've told it so that"), ("ll go there and be", "she'll go there and be"), ("d go there and be", "he’d go there and be"), ("m told that it is so", "I'm told that it is so"), note=TIED)
rows("can is not can't, and that is no doubt", "NOT_VERBATIM", ("the drug can", "the drug can't help"), ("the drug can", "the drug can’t help"), note=INSIDE)
rows("a word that an elision stands before is whole, and one before a closing quotation mark", "VERBATIM", ("homme est un loup", "l'homme est un loup"), ("homme est un loup", "l’homme est un loup"), ("arte di fare", "dell'arte di fare"), ("food security", "the 'food security' of it"), ("the boys", "the boys' school"), ("food security", "so “food security”1 it"), ("says the men", "says the men' own"), ("90s were", "the '90s were"))
rows("C# is not C", "UNVERIFIABLE", ("it was written in C", "it was written in C# by"), ("it was written in F", "it was written in F#."), ("programs in C", "programs in C#"), ("a bag of 5", "a bag of 5# flour"), note=TIED)
rows("a heading's own link to itself is no part of it", "VERBATIM", *[("Getting started with NumPy", f'Getting started with NumPy<a class="headerlink" href="#start">{c}</a>') for c in "#¶§"], ("Getting started with NumPy#", 'Getting started with NumPy<a href="#start">#</a>'), ("What is new in NumPy 2.10", 'What is new in NumPy 2.10<a href="#new">#</a>'))
rows("a power after a hidden piece", "VERBATIM", *[("about 10^6 of it", f"about 10 {x} <sup>6</sup> of it") for x in ('<sup style="display: none">x</sup>', '<sup style="display:none">[1]</sup>')])
rows("a mark's brackets, raised by themselves; and the trademark signs of Québec", "VERBATIM", ("the nations said it", "the nations<sup>[</sup><sup>1</sup><sup>]</sup> said it"), ("the nations said it", "the nations<sup>(</sup><sup>1</sup><sup>)</sup> said it"), *[("the nations said it", f'the nations<sup>{a}</sup><sup><a href="#n3">3</a></sup><sup>{b}</sup> said it') for a, b in ("[]", "()")], *[("les clients de RBC ont", f"les clients de RBC<sup>{s}</sup> ont") for s in ("MC", "MD", "mc", "md", "TM", "SM")], note=MARKS)
rows("Markdown's own signs in a quotation", "VERBATIM", ("infected with *E. coli* in", "infected with <i>E. coli</i> in"), ("infected with _E. coli_ in", "infected with <i>E. coli</i> in"), ("it was **very** effective", "it was <b>very</b> effective"), ("it was __very__ effective", "it was very effective"), ("it was ***very*** effective", "it was very effective"), ("it was ___very___ effective", "it was very effective"), (f"a cost of {B}$5 a year", "a cost of $5 a year"), (f"a rise of 5{B}% a year", "a rise of 5% a year"), (f"it is 5{B}*3 of it", "it is 5*3 of it"),
     ("the `print` function writes", "the <code>print</code> function writes"), ("the [UN](https://un.org/en) said", "the UN said"), ("about $10^6$ cells were", "about 10<sup>6</sup> cells were"), ("about $10^{-6}$ cells were", "about 10<sup>−6</sup> cells were"), ("the $CO_2$ and $R_{10}$ of it", "the CO<sub>2</sub> and R<sub>10</sub> of it"), ("*p* < 0.05 and (*n* = 5) in", "<i>p</i> &lt; 0.05 and (<i>n</i> = 5) in"), ("*in vitro*", "<i>in vitro</i>"), ("*a* and *b* are", "a and b are"), (f"so {B}*it{B}* is and *it* was", "so *it* is and it was"))
rows("and what the page holds as it is written", "VERBATIM", ("infected with *E. coli* in", "infected with *E. coli* in"), ("it is 5*3*2 of it", "it is 5*3*2 of it"), ("p < 0.05*, 0.01** in all", "p &lt; 0.05*, 0.01** in all"), ("the snake_case_name of it", "the snake_case_name of it"), ("so __init__ and __main__ are", "so __init__ and __main__ are"), ("from $5 to $10 a year", "from $5 to $10 a year"), (f"so {B}(x{B}) and `y` are", f"so {B}(x{B}) and `y` are"), ("the [UN](https://un.org) said", "the [UN](https://un.org) said"))
rows("Markdown's signs excuse no other words", "NOT_VERBATIM", ("infected with *E. coli* in few", "infected with <i>E. coli</i> in most"), ("from $5 to $10 a year", "from 5 to 10 a year"), ("from $ 5 to $ 10 a year", "from 5 to 10 a year"), ("from $5 to $ 10 a year", "from 5 to 10 a year"), ("from $ 5 or 10$ a year", "from 5 or 10 a year"),
     ("the value*a* of it", "the valuea of it"), ("so (* 3*) it", "so ( 3) it"), ("so (*3 *) it", "so (3 ) it"), ("the value_a_ of it", "the valuea of it"), ("so (_ 3_) it", "so ( 3) it"), ("so (_3 _) it", "so (3 ) it"), ("so *3*2 of it", "so 32 of it"), ("so _a_b of it", "so ab of it"), ("the *effective* drug", "the ineffective drug"), ("a 5*3*2 of it", "a 532 of it"), ("a snake_case_name of it", "a snakecasename of it"), ("so 5 * 3 * 2 it", "so 5 3 2 it"), ("so (* 3 *) it", "so ( 3 ) it"), ("the value* and other* of", "the value and other of"), ("the a_b and c_d of", "the ab and cd of"))
rows("and a power set flat is one in Markdown too", "NOT_VERBATIM", ("about **106** cells were", "about 10<sup>6</sup> cells were"), ("about *10* cells were", "about 10<sup>6</sup> cells were"), ("about $10_6$ cells were", "about 106 cells were"), note=NUMBER)
rows("what is in doubt stays so in Markdown", "UNVERIFIABLE", ("in *2019* it grew", "in 2019<sup>3</sup> it grew"), note=DOUBT)
rows("a figure as a character after a lowered word of any length", "UNVERIFIABLE", ("the Ekinetic of it", "the E<sub>kinetic</sub>² of it"), ("the vescape of it", "the v<sub>escape</sub>⁴ of it"), note=DOUBT)
rows("a mutation's letter and number", "VERBATIM", ("in p53R175 mice", "in p53<sup>R175</sup> mice"), ("in T4L99 mice", "in T4<sup>L99</sup> mice"))
rows("a minus and then a note", "VERBATIM", *[("at 10- of it", f"at 10<sup>−</sup>{n} of it") for n in ('<sup class="reference">3</sup>', '<a href="#n3"><sup>3</sup></a>', '<sup><a href="#n3">3</a></sup>')], note=NOTES)
rows("two halves with a note between them", "UNVERIFIABLE", ("at 10- of it", 'at 10<sup>−</sup><sup class="reference">3</sup><sup>6</sup> of it'), note=DOUBT)
rows("a power in the text before a fraction whose slash is raised", "VERBATIM", ("about 10^6 x 3/2 of it", "about 10^6 x 3<sup>/</sup><sub>2</sub> of it"))
rows("the same figure kept in one place and left out in another", "UNVERIFIABLE", ("in the US3 and the CO2 US it was", "in the US<sup>3</sup> and the CO<sup>2</sup> US<sup>3</sup> it was"), ("so in 2019^3 and in 1989 it was", "so in 2019<sup>3</sup> and in 1989<sup>3</sup> it was"), ("so in 2019 and in 1989^3 it was", "so in 2019<sup>3</sup> and in 1989<sup>3</sup> it was"), note=DOUBT)
rows("signs that stand on the page are the page's", "VERBATIM", ("the `5`", "the `5` and the 56"), ("the *5* of", "the *5* of 5"), ("a_b_ c", "a_b_ c"), ("the $x$ of", "the $x$ of"))
rows("a quotation in TeX", "VERBATIM",
     ("about $3 \\times 10^6$ cells", "about 3 × 10<sup>6</sup> cells"), ("about $3 \\times 10^{6}$ cells", "about 3×10⁶ cells"), ("about \\(3 \\times 10^{6}\\) cells", "about 3×10<sup>6</sup> cells"), ("about 3$\\times$10$^6$ cells", "about 3×10<sup>6</sup> cells"),
     ("a load of $\\mathrm{CO}_2$ in", "a load of CO<sub>2</sub> in"), ("a load of $\\text{CO}_2$ in", "a load of CO₂ in"), ("a load of $\\ce{CO2}$ in", "a load of CO₂ in"), ("a load of \\(CO_2\\) in", "a load of CO₂ in"),
     ("a rise of $5\\%$ in", "a rise of 5% in"), ("a dose of $5\\,\\mu\\mathrm{g}$ in", "a dose of 5 µg in"), ("a dose of $5\\ \\mu g$ in", "a dose of 5 μg in"), ("a dose of $5 \\mathrm{~mg}$ in", "a dose of 5 mg in"),
     ("at $37^\\circ$C in", "at 37°C in"), ("at $37^{\\circ}$C in", "at 37 °C in"), ("at $37\\,^\\circ\\mathrm{C}$ in", "at 37 °C in"), ("at 37$\\degree$C in", "at 37°C in"),
     ("where $p \\leq 0.05$ in", "where p ≤ 0.05 in"), ("where $p < 0.05$ in", "where p &lt; 0.05 in"), ("where $\\alpha = 0.05$ in", "where α = 0.05 in"), ("where $\\lambda_{max}$ is", "where λ<sub>max</sub> is"), ("where $\\Delta G$ is", "where ∆G is"), ("a mean of $5 \\pm 2$ in", "a mean of 5 ± 2 in"), ("a mean of $\\sim$5 in", "a mean of ~5 in"),
     ("a sum of $10{,}000$ in", "a sum of 10,000 in"), ("a value of $x$ in", "a value of <i>x</i> in"), ("in $10^{-3}$-fold", "in 10<sup>−3</sup>-fold"), ("$E = mc^2$ holds", "<i>E</i> = <i>mc</i><sup>2</sup> holds"),
     ("where x_{max} and C_{60} are", "where x<sub>max</sub> and C<sub>60</sub> are"), ("the `x_{max}` of", "the x<sub>max</sub> of"), ("sold for $5 to $10 in", "sold for $5 to $10 in"), ("sold for $5–$10 in", "sold for $5-$10 in"), ("the \\$x\\$ of", "the $x$ of"))
rows("a power in TeX that is not the page's", "NOT_VERBATIM", ("about $3 \\times 10^7$ cells", "about 3 × 10<sup>6</sup> cells"), ("about \\(10^6\\) cells", "about 10<sup>7</sup> cells"), ("about $10_6$ cells", "about 10<sup>6</sup> cells"), note=NUMBER)
rows("a quotation in TeX with another figure", "NOT_VERBATIM",
     ("$H_3O$ holds", "H<sub>2</sub>O holds"), ("$E = mc^3$ holds", "<i>E</i> = <i>mc</i><sup>2</sup> holds"), ("a value of $\\foo{x}$ in", "a value of <i>x</i> in"), ("sold for \\$5 to \\$10 in", "sold for $5 to $11 in"), ("sold for $5-$10 in", "sold for 5-10 in"), ("where $p \\geq 0.05$ in", "where p ≤ 0.05 in"))
rows("a quotation with links as Markdown writes them", "VERBATIM",
     ('the [United Nations](/wiki/United_Nations "United Nations") said', 'the <a href="/wiki/United_Nations">United Nations</a> said'), ('the planet [Mercury](/wiki/Mercury_(planet) "Mercury (planet)") is', 'the planet <a href="/wiki/Mercury_(planet)">Mercury</a> is'),
     ("the nations[[1]](#cite_note-1) agreed", 'the nations<sup class="reference"><a href="#cite_note-1">[1]</a></sup> agreed'))
rows("a quotation with tags", "VERBATIM", ("the <em>E. coli</em> of it", "the <em>E. coli</em> of it"), ('the <a href="https://x.test/">E. coli</a> of it', "the E. coli of it"), ("the <I>E. coli</I> and <b>10</b><sup>6</sup> of it", "the <i>E. coli</i> and 10<sup>6</sup> of it"), ("where a < b and c > d in", "where a &lt; b and c &gt; d in"), ("an <a-b> of it", "an &lt;a-b&gt; of it"),
     *[(f"the <{x}>very</{x.split()[0]}> best of it", "the very best of it") for x in ("a", "abbr", "b", "cite", "code", "em", "i", "mark", "small", "span", "strong", "u", "EM", 'span class="x"')])
rows("what is no tag stays", "NOT_VERBATIM", ("set <bar> to it", "set to it"), ("set <table> to it", "set to it"), ("set <bar>x</bar> to it", "set x to it"))
# A page on HTML shows tags to its reader. In a quotation, one with no partner is such a word, and so is a pair that holds nothing.
SHOWN = [("<b>", "&lt;b&gt;"), ("<b></b>", "&lt;b&gt;&lt;/b&gt;"), ("<b> </b>", "&lt;b&gt; &lt;/b&gt;"), ("</b>", "&lt;/b&gt;"), ("<b>x</b>", "&lt;b&gt;x&lt;/b&gt;"), ("x<sup>2</sup>", "x&lt;sup&gt;2&lt;/sup&gt;"), ("a<sup>2</sup>b<sub>3</sub>", "a&lt;sup&gt;2&lt;/sup&gt;b&lt;sub&gt;3&lt;/sub&gt;")]
rows("a tag that the page shows", "VERBATIM", *[(f"{a}{c}{q}{c}{b}", f"write <code>{p}</code> in the text") for q, p in SHOWN for c in ("", "`") for a, b in (("", " in the text"), ("write ", ""), ("write ", " in the"))])
rows("and another one", "NOT_VERBATIM", *[(f"{a}{c}{re.sub(chr(92) + 'bb(?=>)', 'i', q).replace('2', '4')}{c}{b}", f"write <code>{p}</code> in the text") for q, p in SHOWN for c in ("", "`") for a, b in (("", " in the text"), ("write ", ""), ("write ", " in the"))])
rows("a tag with no partner, where the page has none", "NOT_VERBATIM", ("<em> is bold", "it is bold"), ("it is <em>", "it is bold"), ("it is </em>", "it is bold"), ("in <em>E. coli and", "in <i>E. coli</i> and"), ("coli</em> and", "in <i>E. coli</i> and"), ("so <i>x</b> is", "so x is"), ("so <i>x</i> is <i>", "so x is it"))
rows("tags in pairs", "VERBATIM", ("in <EM>E. coli</em> and", "in <i>E. coli</i> and"), ("in <em>E. coli</EM> and", "in <i>E. coli</i> and"), ('in <a href="x"><b>E. coli</b></a> and', "in <i>E. coli</i> and"), ("in <em>E. coli</em> and <em>S. aureus</em> too", "in <i>E. coli</i> and <i>S. aureus</i> too"), ("in <em>E. coli</em> and <b>S. aureus</b> too", "in <i>E. coli</i> and <i>S. aureus</i> too"))
rows("a dollar inside a formula", "VERBATIM", (f"a cost of ${B}$5 {B}times 10^6$ in all", "a cost of $5 × 10<sup>6</sup> in all"), ("so $a$ and $b$ of it", "so a and b of it"), (f"a cost of {B}$5 ($x$) of it", "a cost of $5 (x) of it"))
rows("other signs of TeX's", "VERBATIM", (f"the ${B}operatorname{{max}} x$ of it", "the max x of it"), (f"the ${B}mathrm {{CO}}_2$ of it", "the CO<sub>2</sub> of it"), *[(f"about $5{B}{c}10$ of it", "about 5 10 of it") for c in ",;: "], ("about $5~x$ of it", "about 5 x of it"))
rows("a sign with a backslash opens and closes nothing", "VERBATIM", *[(f"so {a} of it", f"so {b} of it") for c in "*_" for a, b in ((f"{B}{c}a{c}", f"{c}a{c}"), (f"{c}a{B}{c} b{c}", f"a{c} b"), (f"{c}a{c} and {c}b{c}", "a and b"))])
rows("a backslash before a sign", "VERBATIM", *[(f"the a{B}{c}b of it", f"the a{c}b of it") for c in "!#$%&()*+,-./:;=?@[]^_`{|}~"])
rows("a quotation with <sup> and Markdown", "VERBATIM", ("**about 10<sup>6</sup>** cells were", "about 10<sup>6</sup> cells were"), ("*about* 10<sup>6</sup> cells were", "about 10<sup>6</sup> cells were"), ("the `print the whole of the list of names` line", "the <code>print the whole of the list of names</code> line"))
rows("one sign under two characters", "VERBATIM",
     ("a change ΔG of it", "a change ∆G of it"), ("a change ∆G of it", "a change ΔG of it"), *[(f"from A {q} B it goes", f"and from A {there} B it goes on") for short, long in zip("←→↔⇐⇒⇔", "⟵⟶⟷⟸⟹⟺") for q, there in ((short, long), (long, short))], ("a sum Σ of it", "a sum ∑ of it"), ("a set |V| of it", "a set ∣V∣ of it"), ("a set ∣V∣ of it", "a set |V| of it"), ("a norm ‖x‖ of it", "a norm ∥x∥ of it"), ("a product Π of it", "a product ∏ of it"), ("about ~5 mg of it", "about ∼5 mg of it"), ("about ~5 mg of it", "about ˜5 mg of it"), ("in m·s of it", "in m⋅s of it"), ("in m·s of it", "in m∙s of it"), ("a ratio 1:3 of it", "a ratio 1∶3 of it"), ("and/or some of it", "and∕or some of it"), ("x * y of it", "x ∗ y of it"), ("the nations* agreed", "the nations<sup>∗</sup> agreed"),
     ("it is ≥5 of it", "it is ≧5 of it"), ("it is ≥5 of it", "it is ⩾5 of it"), ("it is ≤5 of it", "it is ≦5 of it"), ("it is ≤5 of it", "it is ⩽5 of it"), ("in 2010-2012 it", "in 2010⁃2012 it"),
     *[('he said "yes" to it', f"he said {a}yes{b} to it") for a, b in ("❝❞", "〝〞", "‟”", "„“", "‶″", "〝〟", ("``", "''"), ("‘‘", "’’"), ("« “", "” »"), ("“«", "»”"))], *[("he said 'yes' to it", f"he said {a}yes{b} to it") for a, b in ("❛❜", "‛’", "‚‘", "‵′")], ("they don't say it", "they donʹt say it"), ("in Hawai'i it is", "in Hawaiʻi it is"), ("they don't say it", "they donʼt say it"), ("a 5'' gun of it", "a 5″ gun of it"), ("they don't say it", "they don´t say it"), ("they don't say it", "they don`t say it"))
rows("a degree sign in all its forms", "VERBATIM",
     *[(q, f"at {p} in it") for q in ("at 37 °C in it", "at 37°C in it", "at 37oC in it") for p in ("37 <sup>o</sup>C", "37<sup>o</sup>C", "37<sup>0</sup>C", "37 <sup>0</sup>C", "37⁰C", "37<sup>o</sup> C", "37 <sup>o</sup> C", "37<sup>∘</sup>C", "37◦C", "37<sup>°</sup>C", "37° C", "37 ºC", "37ºC", "37 ˚C", "37ᵒC", "37 ℃")], ("at 98 °F in it", "at 98 <sup>o</sup>F in it"), ("at 37^oC in it", "at 37 °C in it"), ("at 37^o C in it", "at 37 °C in it"), ("at 37 ^oC in it", "at 37<sup>o</sup>C in it"), ("at 37 ^0C in it", "at 37<sup>0</sup>C in it"),
     ("at 37° 12' N in it", "at 37º 12′ N in it"), ("at 37° N in it", "at 37º N in it"), ("at 12°O in it", "at 12ºO in it"), ("el 1º de mayo", "el 1º de mayo"), ("el 1o de mayo", "el 1º de mayo"), ("at 5 of 10 in it", "at 5 of 10 in it"), ("at 5 OF 10 in it", "at 5 of 10 in it"), ("is 20 0 C3 in it", "is 20 0 C3 in it"), ("the 5 o'clock of it", "the 5 o'clock of it"))
rows("370C is not 37°C", "NOT_VERBATIM", ("at 370C in it", "at 37<sup>0</sup>C in it"), ("at 370 C in it", "at 37⁰C in it"), ("at 37 °C in it", "at 370C in it"), ("at 38 °C in it", "at 37<sup>o</sup>C in it"), ("at 37 °F in it", "at 37<sup>o</sup>C in it"), ("at 37° north in it", "at 37 north in it"), ("a mean of 10°CF units", "a mean of 10 0CF units"), ("a mean of 10°CF units", "a mean of 10 oCF units"))
rows("a degree is not left behind", "UNVERIFIABLE", ("at 37", "at 37<sup>∘</sup>C in it"), ("at 37°", "at 37ºC in it"), ("at 37", "at 37 ºC in it"), note=TIED)
rows("a raised o before C is a degree or a mark", "UNVERIFIABLE", ("at 37", "at 37 <sup>o</sup>C in it"), ("at 37 C in it", "at 37 <sup>o</sup>C in it"), note=DOUBT)
rows("a minus sign ties nothing to the words before it", "VERBATIM",
     *[(q, f"{q}{x}5 in all") for q in ("a temperature of", "a minimum (R)", "a minimum t, °C") for x in (" −", " -", " –", "</td><td>−", "</td><td>-", "<br>−", " −$")],
     *[(q, f"{q}</td><td>{x}5 in all") for q in ("a minimum in 2019", "a minimum of 5%", "a price of $5") for x in "−-–"], ("-5 in all", "a minimum in 2019</td><td>−5 in all"), ("units, a mean", "of 10<sup>6</sup> units, a mean −5 in all"), ("a reign of 10", "a reign of 10 –</td><td>20 in all"), ("a reign of 10", "a reign of 10</td><td>– 20 in all"), ("in 2019-5 in all", "a minimum in 2019</td><td>−5 in all"))
rows("but a number is tied to its own", "UNVERIFIABLE", *[("5 in all", f"a minimum{x}5 in all") for x in (" −", " -", "</td><td>−", "</td><td>-", " (−", "<br>−")], *[("a minimum in 2019", f"a minimum in 2019{x}5 in all") for x in ("−", " −", "–", " – ")], note=TIED)
rows("a tie is a tie where a tag stands in it", "UNVERIFIABLE", ("said that Isaac Newton", "said that <a>Isaac Newton</a>'s beliefs"), ("the cost", "the <b>cost</b>-effective drug"), ("effective drug", "the cost-<b>effective</b> drug"), ("a dose of 5", "a dose of <b>5</b>% in"), ("a dose of 5 mg", "a dose of 5 <i>mg</i>/kg in"), note=TIED)
rows("an ordinal's o and a degree sign are typed for each other", "VERBATIM", *[(f"{a} de mayo de", f"el {b} de mayo de 1886") for a in ("1º", "1°", "1o", "1^o") for b in ("1º", "1°", "1<sup>o</sup>", "1ᵒ", "1˚")], ("il 1° maggio", "il 1º maggio"), ("at 40°N in it", "at 40ºN in it"), ("at 40°O in it", "at 40ºO in it"), ("at 40°E in it", "at 40ºE in it"), ("at 40°S in it", "at 40ºS in it"), ("at 40°W in it", "at 40ºW in it"), ("the 20° of it", "the 20º of it"), ("unas 5", "unas 5 o 6 personas"), ("the 5oz of it", "the 5oz of it"), ("in 10^0 of it", "in 10<sup>0</sup> of it"), ("the h2o of it", "the H<sub>2</sub>O of it"), ("the n2o of it", "the N₂O of it"))
rows("and the numero sign", "VERBATIM", *[(f"le {a} 5 de la", f"le {b} 5 de la") for a in ("n°", "nº", "no") for b in ("n<sup>o</sup>", "nº", "n°", "n˚", "no")], ("le N° 5 de la", "le N<sup>o</sup> 5 de la"), ("le n°5 de la", "le n<sup>o</sup>5 de la"), ("there was no 5 in it", "there was no 5 in it"))
rows("no more than those", "NOT_VERBATIM", ("on° x of it", "ono x of it"), ("the 5°z of it", "the 5oz of it"), ("at 40°NE in it", "at 40oNE in it"), ("in 1° of it", "in 10 of it"), ("in 10° of it", "in 100 of it"))
# ---------------------------------------------------------------- other ways to set a mark, a range, a bound and a power
rows("a ringed figure is not the number's own", "NOT_VERBATIM", *[(f"rose by 5{n} in all", f"rose by 5{c} in all") for c, n in RINGS], note=NUMBER)
rows("a ringed figure left out after a number", "UNVERIFIABLE", *[(f"rose by 5 in all", f"rose by 5{c} in all") for c, _ in RINGS], ("rose by 5", "rose by 5① in all"), note=DOUBT)
rows("a ringed figure left out after a word", "VERBATIM", *[("said in China that", f"said in China{x} that") for x in [c for c, _ in RINGS] + ["<sup>①</sup>", "①②"]], ("First of all", "①First of all"), note=MARKS)
rows("a ringed figure kept", "VERBATIM", *[(f"rose by 5{c} in all", f"rose by 5{c} in all") for c, _ in RINGS], ("① First of all", "① First of all"), ("First of all", "① First of all"), ("1. First of all", "⒈ First of all"))
RANGES = (("5", "~", "10"), ("5", "∼", "10"), ("5", "〜", "10"), ("5", "˜", "10"), ("5", " ~ ", "10"), ("5", "…", "10"), ("5", "..", "10"), ("5", "...", "10"), ("5%", "~", "10%"), ("$5", "~", "$10"), ("0.5", "~", ".9"), ("5°", "~", "10°"))
rows("one end of such a range", "UNVERIFIABLE", *[(q, f"a layer of {a}{dash}{b} μm") for a, dash, b in RANGES for q in (f"a layer of {a}", f"{b} μm")], note=TIED)
rows("such a range as it stands, and with another dash", "VERBATIM", *[(f"a layer of {q} μm", f"a layer of {r} μm") for r in ("5~10", "5∼10", "5〜10", "5 ~ 10", "5…10", "5–10") for q in ("5~10", "5∼10", "5-10", "5–10", "5 ~ 10", "5...10")])
rows("$~3 is about three dollars, and none below", "NOT_VERBATIM", *[(f"a loss of {a}{x}3 bn in", f"a loss of {a}{y}3 bn in") for a in ("$", "US$", "€", "a €") for x, y in (("-", "~"), ("–", "~"), ("~", "-"), ("~", "–"), ("-", "..."))])
rows("and is found as it stands", "VERBATIM", *[(f"a loss of {a}~3 bn in", f"a loss of {a}~3 bn in") for a in ("$", "US$", "€")])
rows("no such range", "VERBATIM", ("in 2019", "in 2019 ~5 million people"), ("~5 million people", "in 2019 ~5 million people"), ("in 2019", "in 2019 ... 5 people"), ("in 2019", "in 2019... 5 people"), ("5 people", "in 2019 … 5 people"), ("they wait", "they wait...10 people"), ("in 2019", "in 2019 ~<br>5 people"), ("in 2019", "in 2019<br>~ 5 people"))
rows("a bound left out", "UNVERIFIABLE", *[("10 Myr of", f"a mass of {c}10 Myr of") for c in "≃≅≪≫≲≳⪅⪆"], *[(f"{n} Myr of", f"a mass of {c}{n} Myr of") for c in "≲▲" for n in (".5", "$5", "$.5")], note=TIED)
rows("a bound kept", "VERBATIM", *[(f"a mass of {c}{n} Myr of", f"a mass of {c}{n} Myr of") for c in "≃≅≪≫≲≳⪅⪆" for n in ("10", ".5", "$.5")], *[(f"a mass of {c} 10 Myr of", f"a mass of {c} 10 Myr of") for c in "≃≅≪≫≲≳⪅⪆"])
rows("feet without the inches, degrees without the minutes", "UNVERIFIABLE", ("he is 5", "he is 5′10″ tall"), ("he is 5", "he is 5'10\" tall"), ("he is 5", "he is 5’10” tall"), ("10\" tall", "he is 5′10″ tall"), ("at 37°", "at 37°12′ N"), ("12′ N", "at 37°12′ N"), ("it rose by 5", 'he said "it rose by 5"3 and'), note=TIED)
rows("the whole of them, and a quotation's end", "VERBATIM", ("he is 5'10\" tall", "he is 5′10″ tall"), ("at 37°12' N", "at 37°12′ N"), ("it rose by 5", 'he said "it rose by 5" and'), ("it rose by 5", "he said “it rose by 5” and"), ("at 37°", "at 37° N"))
rows("a power of a program's", "VERBATIM", *[(q, "about 10**6 cells") for q in ("about 10**6 cells", "about 10^6 cells", "about 10⁶ cells")], ("about 10**6 cells", "about 10<sup>6</sup> cells"), *[(f"about 10**{a}6 M", f"about 10<sup>{b}6</sup> M") for a in "-−–" for b in "-−–"], ("about 10**+6 M", "about 10<sup>+6</sup> M"))
rows("and what is none", "VERBATIM", ("of 0.25", "of 0.25** and 0.31"), ("of 0.25** and 0.31", "of 0.25** and 0.31"), ("of 0.25", "of 0.25 ** 0.31 *"), ("of 0.25", "<td>of 0.25</td><td>**</td><td>0.31</td>"))
rows("it is not 106, and not 10", "NOT_VERBATIM", ("about 10 cells", "about 10**6 cells"), ("about 10", "about 10**6 cells"), ("about 10 M", "about 10**-6 M"), ("about 106 cells", "about 10**6 cells"), ("about 10**6 cells", "about 106 cells"), ("about 10**6 cells", "about 10<sup>7</sup> cells"), note=NUMBER)
rows("nor is a power's figure a number", "NOT_VERBATIM", ("6 cells", "about 10**6 cells"), note=INSIDE)
rows("and is cut nowhere, with its money, its points and its spaces", "UNVERIFIABLE", *[(q, f"a price of {r} each") for q, r in (("a price of 5€", "5€~10€"), ("a price of 5 €", "5 €~10 €"), ("a price of 5 €", "5 €…10 €"), ("10 € each", "5&nbsp;€~10&nbsp;€"), ("a price of 5€", "5€ ~ 10€"), ("a price of 5€", "5€…10€"), ("a price of $5", "$5…$10"), ("a price of $5", "$5~$10"),
     ("10€ each", "5€…10€"), ("a price of .5", ".5….6"), ("a price of .5", ".5~.6"), (".6 each", ".5….6"), ("a price of 5¢", "5¢–10¢"), ("a price of 5¢", "5¢ – 10¢"), ("a price of 5₠", "5₠–10₠"), ("a price of 5", "5–¢10"), ("a price of 5", "5 – ₠10"),
     ("a price of 5", "5  ~ 10"), ("a price of 5", "5 ~  10"), ("a price of 5", "5\n     ~\n     10"), ("a price of 5", "5~ 10"), ("10 each", "5~ 10"), ("10 each", "5  ~  10"))], note=TIED)
rows("but ~10 after a space is about ten", "VERBATIM", ("in group 5", "in group 5 ~10 people came"), ("~10 people came", "in group 5 ~10 people came"), ("10 people came", "in group 5~</p><p>10 people came"))
rows("a power typed on the page: cut from its unit", "UNVERIFIABLE", ("a flux of 5 W m", "a flux of 5 W m^-2 in all"), ("a flux of 5 W m", "a well-known sun has a flux of 5 W m^-2 in all"), note=TIED)
rows("x**2 is not x2", "NOT_VERBATIM", ("the value x2 grows", "the value x**2 grows"))
rows("10⁷ after a range may be a note's", "UNVERIFIABLE", *[(f"about {q} of it", f"about {r}<sup>7</sup> of it") for q, r in (("5~10", "5~10"), ("5~10", "5∼10"), ("5~10", "5〜10"), ("5~10", "5 ~ 10"), ("5~10", "5 ∼ 10"), ("5~10", "5 〜 10"), ("5...10", "5…10"), ("5-10", "5–10"), ("5-10", "5 – 10"))], note=DOUBT)
rows("nor is ~10⁷ a 10", "NOT_VERBATIM", ("10 of it", "about ~10<sup>7</sup> of it"))
rows("but not after about", "NOT_VERBATIM", ("about ~10 of it", "about ~10<sup>7</sup> of it"), ("10 of it", "about … 10<sup>7</sup> of it"), ("about ~ 10 of it", "about ~ 10<sup>7</sup> of it"), note=NUMBER)
rows("the stress mark that Russian sets for learners", "VERBATIM", ("Луна — спутник Земли", "Луна́ — спутник Земли"), ("Луна́ — спутник Земли", "Луна — спутник Земли"), ("Москва — столица", "Москва&#769; — столица"), ("the café of it", "the cafe\u0301 of it"))
rows("but an accent is a letter's", "NOT_VERBATIM", ("the cafe of it", "the café of it"), ("the cafe of it", "the cafe\u0301 of it"), ("the x of it", "the x\u0301 of it"))
for want, *places in ((True, "a 3| 1/2 cup", "a 3 |1/2 cup", "a 3 1|/2 cup", "a 3 1/|2 cup", "a 3| 5/16 inch", "a 3| 11/128 inch", "a 3 11/1|28 inch", "a fee of 10| 000 francs", "a fee of 10 |000 000 francs", "a fee of 10 000 |000 francs",
                             "a fee of 10 000|,50 francs", "a fee of 10 000,|50 francs", "a fee of 10 000|.50 francs", "a fee of 10|\"000 francs", "some 10|^6 of", "some 10^|6 of", "some 10^|-6 of", "some 10^-|6 of", "some 10^|+6 of", "some 10^+|6 of",
                             "some 10|_2 of", "some 10_|2 of", "some 10^2|.5 of", "some 10^2.|5 of", "some 10^1|/2 of", "some 10^1/|2 of", "in 3|,5 of", "in 3,|75 of", "at 10|:30 in", "of 10|·5 in"),
                      (False, "on 5| 1/2019 it", "some 10^3| 1/2 of", "in 2019| 1/2 of", "of 10| 2019 it", "in 5|, 6 of", "on 5|. 6 of")):
    for text in places:
        case(f"the place marked | in {text!r} is {'' if want else 'not '}inside a number", D._inside(text.replace("|", ""), text.index("|")) == want)
case("a page that begins with a caret is read whole", D.strip_markup("^2019 ") == " ^2019 ", D.strip_markup("^2019 "))
case("a block's edge is shown as a space", D.strip_markup("<p>a</p><p>b</p>").split() == ["a", "b"] and "\v" not in D.strip_markup("<p>a</p><p>b</p>"))
case("a comma after the last mark of a page", D.strip_markup("nations<sup>*</sup>,") == " nations*,", D.strip_markup("nations<sup>*</sup>,"))
case("the marks of a pile are counted from each character they stand on", len(D._compat("a" + "\u0332" * 20 + "—" + "\u0332" * 20)) == 42)

# ---------------------------------------------------------------- the rule for a raised piece, row by row
for want, *pairs in [
    ("mark", ("the firm", "2"), ("the firm", "3,5"), ("the firm", "3–5"), ("the firm", "1 2"), ("the firm", "3;5"), ("the firm", "3-5"), ("the firm", "12a"), ("the firm", "3."), ("the firm", "3,"),
             ("the workers'", "2"), ("5 metres", "5"), ("of metres", "a"), ("the seconds hand", "2"), ("in a meteor", "2"), ("the firm", "a"), ("the firm", "a,b"), ("the firm", "iv"), ("the EU", "a"),
             ("the firm", "(3)"), ("the firm", "(a)"), ("the firm", "*"), ("the firm", "1,*"), ("the firm", "†‡"), ("the firm", "§¶‖#"), ("the firm", "※1"), ("the firm", "⁎"), ("the firm", "∗"), ("the firm", "✉"), ("p = 0.05", "*"),
             ("x", "[3]"), ("the firm", "[citation needed]"), ("the firm", "[" + "x" * 58 + "]"), ("X", "®"), ("X", "©"), ("X", "TM"), ("X", "SM"), ("Acme", "sm")),
    ("part", ("some 10", "6"), ("some 10 ", "6"), ("some 10\n", "6"), ("some 2", "10"), ("1.5x10", "6"), ("1.5X10", "6"), ("1.5*10", "6"), ("1.5 x 10", "6"), ("1.5 ×10", "6"), ("(10", "6"), ("10", "-6"), ("10", "n+1"),
             *[(f"a {u}m", "2") for u in "kcdmnµμ"], ("a cm", "3"), ("9.8 m/s", "2"), ("per m", "2"), ("kg·m", "2"), ("kg⋅ m", "2"), ("4 K", "4"),
             *[(f"5 {u}", "2") for u in ("m", "ft", "in", "yd", "mi", "s", "K")],
             ("XIX", "e"), ("N", "o"), ("x", "n"), ("20", "th"), ("SO4", "2-"), ("β", "+"), ("We do", "not"), ("the firm", "[" + "x" * 60)),
    ("unclear", *[(f"5 {u}", "2") for u in ("metres", "Meters", "centimeter", "metre/second", "metres per second", "minutes", "hours", "foot", "feet", "inches", "yards", "miles", "volts", "amps", "amperes", "alpha", "Beta", "gamma", "delta", "epsilon", "theta", "lambda", "sigma", "omega")],
             ("5 metres", "3"), ("5 metres", "4"), *[(f"({x})", "4") for x in ("1 + x", "a = b", "x^2", "2×3", "1 − x")], ("in 2019", "3"), ("in 2019", "3,5"), ("in 2010", "6"), ("v1.10", "6"), ("1,10", "6"), *[(c + "10", "6") for c in "$£€¥"], ("some 10", "3,5"), ("in 2019", "a"), ("2", "n"),
             ("the EU", "2"), ("and", "2"), ("χ", "2"), ("1,200 km", "14"), ("hmm", "2"), ("at 5 pm", "2"), ("believed in", "2"), ("the 1990s", "2"),
             ("the firm", "A"), ("f", "(3)"), ("ψ", "*"), ("(1 + x)", "2"), ("[Cu]", "3"), ("∇", "2")),
    ("unclear", *[("9.8 m/s", x) for x in "abcd"], ("5 x2", "3"), ("1⁄2", "7"), ("1/2", "7"), ("1:2", "7")),
    ("unclear", *[(f"so {w}", x) for w in ("the", "of", "tBu") for x in "ijnyz"]), ("mark", ("so the", "h"), ("so that", "n"), ("the EU", "n"), ("so the.", "n"), ("so ”the”", "n"), ("(so the)", "a")), ("unclear", ("(so the)", "n"), ("so [the]", "n")), ("part", ("so the", "in")),
    ("part", ("10^5 –10", "6"), ("10^5– 10", "6"), ("10^5 – 10", "6"), ("10⁵/10", "6"), ("10^-6-10", "8"), ("10^+6-10", "8"), ("10^−6-10", "8"), ("10^–6-10", "8"), ("the UN – 10", "7"), ("some 2 ", "10"), ("1.5x10 ", "6"), ("1.5X10 ", "6"), ("1.5×10 ", "6"), ("1.5 x 10 ", "6")),
    ("lead", ("(5 km)", "4"), ("in 2010 ", "3"), ("in v1.10 ", "3"), ("in 1,10 ", "3"), ("in 10^10 ", "3")),
    ("first", ("said.\"", "2"), ("said.'", "2"), ("said.’", "2"), ("said.” ", "2")),
    ("lead", ("", "14"), ("such as ", "14"), ("wept, ", "6"), ("(see above)", "14"), ("(", "14"), ("(2019)", "4"), ("(a non-profit)", "4"), ("(1 + x) and (y)", "4"), ("in 2019 ", "3"), ("some 10\v", "6"), ("some 10    \v ", "6")),
    ("first", ("said.", "2"), ("said.” ", "2"), ("said!", "2"), ("said? ", "2")),
]:
    for left, piece in pairs:
        got = D._raised(left, piece)
        case(f"raised {piece!r} after {left!r} is {want}", got == want, got)
SYMBOLS = ("H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In "
           "Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U Np Pu Am "
           "Cm Bk Cf Es Fm Md No Lr Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og").split()
case("every element is known, and only they", len(SYMBOLS) == 118 and all(D._ELEMENT.match(s) for s in SYMBOLS)
     and not any(D._ELEMENT.match(w) for w in ("We", "So", "The", "A", "If", "It", "Hence", "Ina", "x", "to")),
     [s for s in SYMBOLS if not D._ELEMENT.match(s)])

case("what is written after a number", [D._written(*x) for x in (("10", "6", "sup"), ("10", "-6", "sup"), ("10", "n", "sup"), ("10", "2", "sub"), ("km", "2", "sup"), ("3", "*", "sup"))]
     == ["^6", "^-6", "^n", "_2", "2", "*"])
case("an ordinal is no power", all(D._written(n, w, "sup") == w for n in ("1", "2", "10") for w in "st nd rd th er re e o a os as TH E".split()))

# ---------------------------------------------------------------- characters
rows("characters", "VERBATIM",
     ("a cost‑effective plan", "a cost-effective plan"), ("a cost-effective plan", "a cost‑effective plan"),
     ("it fell to -5 degrees", "it fell to −5 degrees"), ("an act of cooperation", "an act of co&shy;operation"),
     ("input/output device drivers", "input/&#8203;output device drivers"), ("the end of it. Then", "the end of it&#8288;. Then"),
     ("the value 42 was found", "the value &lrm;42&lrm; was found"), ("about 10 km away", "about 10 km away"),
     ("he is 5' 10\" tall", "he is 5′ 10″ tall"), ("it's the people's own", "it´s the people’s own"), ("in Hawai'i that year", "in Hawaiʻi that year"),
     ("it's the people's own", "it＇s the peopleʼs own"), ("the `tag` is closed", "the 'tag' is closed"), ("if a<b and c>d then it holds", "if a&lt;b and c&gt;d then it holds"),
     ("the firm — which fell — sold", "the firm—which fell—sold"), ("the firm -- which fell", "the firm — which fell"),
     ("at 20°C it froze over", "at 20 °C it froze over"), ("a crop of 5 x 3 rows", "a crop of 5×3 rows"),
     ("open the menu now", "open the &#xe801; menu now"))
case("a symbol font's glyph does not run two numbers together", D.normalize("103") != D.normalize("103") == "103", D.normalize("103"))
case("different numbers stay different", len({D.normalize(x) for x in ("10⁶", "106", "10₆", "10 6", "1/06", "10-6", "10⁻⁶")}) == 7)
served("<html><head><title>T</title></head><body>".encode() + FILLER.encode() + b"<p>the company\x92s own words \x96 its last</p></body></html>", charset="iso-8859-1")
c = D.check_citation(D.Citation("third_party_analysis", "https://example.test/p", "the company's own words - its last", "claim", 1))
case("a page that says iso-8859-1 is read as a browser reads it", c.verdict == "VERBATIM", c.near_miss)
case("and by its other names", {D.decode_text(b"\x92\xe9", x) for x in ("ISO-8859-1", " iso8859-1", "latin-1", "Latin1", "ascii", "us-ascii")} == {"’é"})
case("another charset is as declared", D.decode_text("é".encode("iso-8859-2"), "iso-8859-2") == "é")

# ---------------------------------------------------------------- tags
WIKI = """<span about="#mwt1" data-mw='{"parts":[{"wt":"a > b","n":"<ref name=x>y</ref>"}]}' id="mwA">"""
rows("tags", "VERBATIM",
     ("the first part of the sentence", f"the first {WIKI}part</span> of the sentence"),
     ("the first part of the sentence", 'the first <a title="a > b" href="/x">part</a> of the sentence'),
     ("the first part of the sentence", "the first <!-- a > b, <sup> -->part of the sentence"),
     ("the first part of the sentence", "the first <!-->part of the sentence"), ("the first part of the sentence", "the first <!-->part of the sentence<!-- x -->"),
     ("the company's own words", 'the company<link rel="mw:x" href="./y">’s own words'),
     ("the first part of the sentence", "the first <script>if (a > b) x('<sup>')</script>part of the sentence"),
     ("As of 2020, the firm grew", 'As of 2020<sup style="font-size:9px; display: none">[update]</sup>, the firm grew'),
     ("if x < 3 and y > 2 then stop", "if x < 3 and y > 2 then stop"),
     ("a pair of words", "a pair<sup> </sup>of words"),
     ("a number 2 pencil", "a number <sup><button>2</button></sup> pencil"),
     ("the last words here", "an unclosed <sup>2 mark</p><p>the last words here"),
     ("words after a script", "<script>never closed <p>words after a script"),
     ("words after a comment", "<!-- never closed <p>words after a comment"))
case("a raised piece that nothing closes is kept", D.strip_markup("about 10<sup>6").split() == ["about", "10^6"], D.strip_markup("about 10<sup>6"))
case("where no tag ends, what is left is text", D.normalize(D.strip_markup("<p>the last words <here and on")) == "the last words <here and on",
     D.strip_markup("<p>the last words <here and on"))
rows("a mark with a button in it", "VERBATIM", ("the company said on Monday", "the company<sup><button>2</button></sup> said on Monday"), note=MARKS)
rows("text of a script or a hidden mark", "NOT_VERBATIM", ("words that a script holds", "<script>words that a script holds</script>x"),
     ("As of 2020[update], the firm", 'As of 2020<sup style="display:none">[update]</sup>, the firm'))
for name, head in [("name first", '<meta name="description" content="Words that only the head &gt; holds, 10⁶ of them">'),
                   ("content first", "<meta content='Words that only the head > holds, 10⁶ of them' property=og:description>")]:
    c = check("only the head > holds, 10^6 of them", "x", head)
    case(f"a page's description is text, {name}", c.verdict == "VERBATIM", c.near_miss)
case("another <meta> is not", check("only the head holds", "x", '<meta name="keywords" content="only the head holds">').verdict == "NOT_VERBATIM")

# ---------------------------------------------------------------- a quotation with no word in it
for q in (" ", "—", "​", "..."):
    case(f"no word in {q!r}: not found", check(q, "anything — at all ...").verdict == "NOT_VERBATIM", check(q, "x").verdict)
rows("but signs that say something are found as they stand", "VERBATIM", *[(q, f"it has {p} now, he said") for q, p in (("★★★★☆", "★★★★☆"), ("★★★", "★★★☆☆"), ("☆☆", "★★★☆☆"), ("★ ★", "★ ★"), ("→", "→"), ("👍", "👍"), ("$$$", "$$$"), ("€€", "€€"), ("< > <= >=", "&lt; &gt; &lt;= &gt;="), ("+ -", "+ -"), ("+ −", "+ -"), ("⁺/⁻", "⁺/⁻"))])
rows("and no others are", "NOT_VERBATIM", *[(q, f"it has {p} now, he said") for q, p in (("★★★", "★★★★★"), ("★★★★★", "★★★"), ("☆", "☆☆"), ("★★★★☆", "★★★☆☆"), ("★★", "★ ★ ★"), ("👎", "👍"), ("$$", "$$$"), ("< > =", "&lt; &gt; &lt;="), ("→", "←"), ("(...)", "(...)"), ("* / %", "* / %"), ("- -", "- -"))])
# two cells of a table, or a heading and its text, make no number with its thousands parted
CELLS = [f"{a}it had 449{b}501{b}967{c}" for a, b, c in (("<table><tr><td>", "</td><td>", "</td></tr></table>"), ("<table><tr><td>", "</td>\n    <td> ", "</td></tr></table>"), ("<ul><li>", "</li><li>", "</li></ul>"), ("<p>", "</p>\n\n<p>", "</p>"), ("<h2>", "</h2><h3>", "</h3>"), ("<div>", "&nbsp;</div> <div>", "</div>"), ("<p>", "<br>", "</p>"))]
rows("a figure in a cell of its own", "VERBATIM", *[(q, page) for page in CELLS for q in ("it had 449", "449", "501", "967", "501 967", "449 501", "it had 449 501 967")], ("Chapter 12", "<h2>Chapter 12</h2><p>345 people</p>"), ("345 people", "<h2>Chapter 12</h2><p>345 people</p>"))
rows("and none that no cell has", "NOT_VERBATIM", *[(q, page) for page in CELLS for q in ("it had 449,501", "it had 449501", "it had 449.501", "it had 501")])
rows("nor both run together, however long", "NOT_VERBATIM", *[(q, page.replace("it had", "and so in the end of the year it had")) for page in CELLS for q in ("and so in the end of the year it had 449501", "the end of the year it had 449501967")])
rows("a space of the writer's own left out beside them", "UNVERIFIABLE", *[("theend of the year it had 449 501 967", page.replace("it had", "and so in the end of the year it had")) for page in CELLS], note=JOINED)
rows("nor a part of one", "NOT_VERBATIM", *[(q, page) for page in CELLS for q in ("it had 44", "49 501", "01 967")], note=INSIDE)
rows("a space alone may part the thousands", "UNVERIFIABLE", *[("it had 449", f"<p>it had 449{x}501 francs</p>") for x in (" ", "&nbsp;", "\n", "&#8239;", "</b> ", "<!-- --> ")], note=JOINED)
rows("a character that is no text parts no number", "NOT_VERBATIM", *[("it had 449", f"<p>it had 449{x}501 francs</p>") for x in ("\0", "\ufdd0", "\uffff")], note=INSIDE)
# a standard and its year: the colon between them is no time's or ratio's
rows("a standard without its year, or the year without it", "UNVERIFIABLE", *[(q, f"we are certified to {p} by them") for q, p in (("certified to ISO 9001", "ISO 9001:2015"), ("ISO 9001", "ISO 9001:2015"), ("to IEC 80000-13", "IEC 80000–13:2008"), ("ISO 6892", "ISO 6892:1998"), ("2015 by them", "ISO 9001:2015"), ("to ISO 9001:2015 and ISO 14001", "ISO 9001:2015 and ISO 14001:2015"))], note=TIED)
rows("told with it, or with another", "VERBATIM", ("to ISO 9001:2015 by them", "we are certified to ISO 9001:2015 by them"), ("ISO 9001:2015", "we are certified to ISO 9001:2015 by them"))
rows("nor is it another", "NOT_VERBATIM", *[(q, "we are certified to ISO 9001:2015 by them") for q in ("to ISO 9001:2016 by them", "to ISO 9001 by them", "to ISO 9001 2015 by them", "to ISO 9001-2015 by them")])
rows("nor is it cut inside either", "NOT_VERBATIM", *[(q, "we are certified to ISO 9001:2015 by them") for q in ("to ISO 9001:201", "to ISO 900", "15 by them", "to ISO 9001:20", "to ISO 9001:2", "001:2015 by them")], note=INSIDE)
rows("a time, a ratio and a verse are one number", "NOT_VERBATIM", *[(q, page) for q, page in (("they met at 10", "they met at 10:30 that day"), ("a scale of 1", "a scale of 1:1000 in all"), ("a scale of 1", "a scale of 1:20000 in all"), ("a scale of 1", "a scale of 1:2100 in all"), ("in John 3", "in John 3:16 it says"), ("a scale of 1", "a scale of 1:1850 in all"))], note=INSIDE)

# ---------------------------------------------------------------- a mark before a number, and what stands beside one
MARKED, NOTED = ("<sup>1</sup>", "¹", "①", "<sup><sup>1</sup></sup>"), ('<sup class="note">1</sup>', '<sup><a href="#n1">1</a></sup>')
rows("a mark before a number is no figure of it", "NOT_VERBATIM", *[(f"in all {q} people died", f"in all {m}{x} people died") for m in MARKED + NOTED for q, x in (("15", "5"), ("1.5", ".5"), ("1250", "250"), ("11/2", "½"))], note=NUMBER)
rows("nor its thousands, nor a whole number before its half", "NOT_VERBATIM", *[(f"in all {q} people died", f"in all {m}{x} people died") for m in MARKED + NOTED for q, x in (("1 250", "250"), ("1 1/2", "½"), ("1 1/2", "1/2"))])
rows("nor a lowered one", "NOT_VERBATIM", *[(f"in all {q} people died", f"in all {m}{x} people died") for m in ("<sub>1</sub>", "₁") for q, x in (("15", "5"), ("1.5", ".5"), ("1250", "250"), ("11/2", "½"))])
rows("nor with every raised figure", "NOT_VERBATIM", *[(f"in all {n}5 people died", f"in all {c}5 people died") for n, c in enumerate("⁰¹²³⁴⁵⁶⁷⁸⁹")],
     *[(f"in all {n}5 people died", f"in all {c}5 people died") for c, n in RINGS if n.isdigit()], ("in all 21/2 people", "in all <sup>2</sup>½ people"), ("in all 201/2 people", "in all ⑳½ people"), note=NUMBER)
rows("nor a lowered one, whichever it is", "NOT_VERBATIM", *[(f"in all {n}5 people died", f"in all {c}5 people died") for n, c in enumerate("₀₁₂₃₄₅₆₇₈₉")])
rows("nor a power's 10", "NOT_VERBATIM", ("about 10^5 people died", "about ¹⁰5 people died"), ("about 10^5 people died", "about <sup>10</sup>5 people died"), ("about 10^5 people died", "about ⑩5 people died"), note=NUMBER)
rows("the number itself, without it", "VERBATIM", *[(f"it killed {x} people", f"it killed {m}{x} people") for m in MARKED for x in ("5", "250", ".5", "½")], ("it killed 5 people", "it killed <sup>*</sup>5 people"), note=MARKS)
rows("the same, where the page says it is a note", "VERBATIM", *[(f"it killed {x} people", f"it killed {m}{x} people") for m in NOTED for x in ("5", "250", ".5", "½")], note=NOTES)
rows("or where the quotation begins with it", "VERBATIM", *[(f"{x} people died", f"{m}{x} people died") for m in MARKED + NOTED for x in ("5", "250", ".5", "½")])
rows("a letter before it, kept", "VERBATIM", ("a5 people died in all", "<sup>a</sup>5 people died in all"), ("among nations12 and more", 'among nations<sup><a href="#a">1</a></sup><sup><a href="#b">2</a></sup> and more'), ("among nations12 and more", "among nations<sup>1</sup><sup>2</sup> and more"))
rows("a power after such a mark is one", "VERBATIM", *[("among 10^6 cells", f"among {x} cells") for x in ("<sup>1</sup>10<sup>6</sup>", "<sup>1</sup>10 <sup>6</sup>", "①10⁶", "¹10 ⁶")], note=MARKS)
rows("or after a letter's", "VERBATIM", *[("among 10^6 cells", f"among {x} cells") for x in ("<sup>a</sup>10<sup>6</sup>", "<sup>a</sup>10 <sup>6</sup>", "<sup>*</sup>10 ⁶")], note=MARKS)
rows("and its 10 is no 10 there", "NOT_VERBATIM", *[("among 10 cells", f"among {x} cells") for x in ("<sup>a</sup>10<sup>6</sup>", "<sup>a</sup>10 <sup>6</sup>", "<sup>*</sup>10⁶")], note=NUMBER)
rows("and is not set flat", "NOT_VERBATIM", *[(q, f"among {x} cells in all") for x in ("<sup>1</sup>10<sup>6</sup>", "<sup>1</sup>10 <sup>6</sup>", "①10⁶", "¹10 ⁶") for q in ("106 cells in all", "among 106 cells", "among 10 cells")], note=NUMBER)
rows("log₁₀ 5 is not 105", "NOT_VERBATIM", ("about log105 of it", "about log₁₀5 of it"), ("about log105 of it", "about log<sub>10</sub>5 of it"), ("about log10.5 of it", "about log₁₀.5 of it"), ("about log101/2 of it", "about log₁₀½ of it"))
rows("a raised figure and a lowered one", "NOT_VERBATIM", ("where x12 is the mean", "where x₁² is the mean"), ("where x12 is the mean", "where x<sub>1</sub><sup>2</sup> is the mean"), *[(f"where 5{n}1 is the mean", f"where 5{c}₁ is the mean") for n, c in ((0, "⁰"), (1, "¹"), (2, "²"), (3, "³"), (9, "⁹"))], note=NUMBER)
rows("log₁₀ 5, with a space or without", "VERBATIM", *[(q, f"about {x} of it") for x in ("log₁₀5", "log<sub>10</sub>5", "log₁₀ 5") for q in ("about log10 5 of it", "about log₁₀ 5 of it", "about log₁₀5 of it")])
rows("a star after ¹log is still a power's or a note's", "UNVERIFIABLE", ("log n grows slowly", "¹log<sup>*</sup> n grows slowly"), ("log n grows slowly", "<sup>1</sup>log<sup>*</sup> n grows slowly"), note=DOUBT)
rows("a ringed figure after 10 is no power", "UNVERIFIABLE", ("about 10 cells", "about 10② cells"), ("10 cells in all", "10⑥ cells in all"), note=DOUBT)
SIGNS = "√∛▲▼△▽→←↑↓⇒≲≳≪≫≃≅∝∼÷±∓≈≠≤≥<>=+~฿₿₽₹€£¥$"
rows("a number cut from the sign before it", "UNVERIFIABLE", *[("5.3 points in all", f"{c}5.3 points in all") for c in SIGNS if c != "$"], ("5.3 points in all", "$5.3 points in all"), (".5 points in all", "√.5 points in all"), note=TIED)
rows("and from the sign after it", "UNVERIFIABLE", *[("a rise of 5.3", f"a rise of 5.3{c} in all") for c in "→↑▲÷±≈<>=+฿€£¥°%‰‱"], note=TIED)
rows("Turkish sets its percent sign first", "UNVERIFIABLE", *[("5 of them", f"about {c}5 of them") for c in "%‰‱"], note=TIED)
rows("a word from its sign", "UNVERIFIABLE", *[("half of all women", f"{c}half of all women") for c in ("≈", "&lt;", *">~=+±∓≠≤≥$€")], ("costs in US", "costs in US$ alone"), ("written in C", "written in C++ alone"), ("at an angle", "at an angle° of it"), note=TIED)
rows("but a mark of a list, an upright line and © are none", "VERBATIM", *[("Five new things", f"{c}Five new things") for c in "→►▲■●✓"], *[("read the paper", f"read the paper{c} now") for c in "→►↗✓"], ("2020 results", "2019|2020 results"), ("results of 2019", "results of 2019|2020"), ("2019 The Authors", "©2019 The Authors"), ("5 new things", "► 5 new things"), ("a rise of 5", "a rise of 5 → 10"))
rows("a point of another kind inside a number", "UNVERIFIABLE", *[(q, f"about 3{c}5 of it") for c in "‧•・٫٬" for q in ("about 3", "5 of it")], note=TIED)
rows("a page's other percent sign", "VERBATIM", ("about 5% of it", "about 5٪ of it"))
rows("a doubtful figure kept at one place and left out at another, with a note after it", "UNVERIFIABLE", *[("in all of the US rose as in all of the US2 fell", f"in all of the US<sup>2</sup>{x} rose as in all of the US<sup>2</sup> fell") for x in ("", "<sup class=note>7</sup>", "<sup class=note>7</sup><sup class=note>8</sup>")], note=DOUBT)
rows("a quotation that begins at a mark, in a sentence with another", "UNVERIFIABLE", *[("2 rises in 2019 and", f"{x}<sup>2</sup> rises in 2019<sup>3</sup> and") for x in ("(1 + r)", "[1 + r]")], note=TIED)
rows("or inside the word before it", "NOT_VERBATIM", *[(q, "in all the US<sup>2</sup> rose in 2019<sup>3</sup> and") for q in ("s2 rose in 2019 and", "2 rose in 2019 and", "ll the US2 rose in 2019")], ("5 rose in 2019 and", "in all the US<sup>25</sup> rose in 2019<sup>3</sup> and"), note=INSIDE)
for mark, typed in (("7", "7"), ("\uff17", "7"), ("[\u6ce8\uff11]", "[\u6ce81]"), ("\ufb01", "fi"), ("\u2163", "iv"), ("[A]", "[a]")):
    left = "".join(t for _, t in D.left_out([("", "so people"), ("mark", mark), ("", " rose in spring"), ("mark", "8"), ("", " again")], "mark", quote=D._tied(f"so people{typed} rose in spring again")))
    case(f"a mark that the quotation has is known in whatever characters: {mark!r}", left == f"so people{mark} rose in spring again", left)
rows("one kept and one left out: told apart by what stands about them", "UNVERIFIABLE",
     ("in all of the US, as in all of the US21 fell", "in all of the US<sup>2</sup>, as in all of the US<sup>21</sup> fell"), ("in that (1 + r), as in that (1 + r)nt rose", "in that (1 + r)<sup>n</sup>, as in that (1 + r)<sup>nt</sup> rose"), ("in all of the US rose as in all of the US2 ran", "in all of the US<sup>2</sup> rose as in all of the US<sup>2</sup> ran"),
     ("in 2019 we saw all of the US2", "in 2019<sup>3</sup> we saw all of the US<sup>2</sup> rise"), ("in 10^6 US firms as in the US2 firms", "in 10<sup>6</sup> US<sup>2</sup> firms as in the US<sup>2</sup> firms"), ("in all of the US firms as in the UAS2 firms", "in all of the US<sup>2</sup> firms as in the UAS<sup>2</sup> firms"), note=DOUBT)
rows("a mark that the quotation seems to keep, and does not", "UNVERIFIABLE", ("at 10 pm COVID-19 spread", "at 10 pm<sup>1</sup> COVID-19 spread, 10 mm<sup>2</sup>"), ("10 of them died", "10 ¹of them died"), ("10 of them died", "10 <sup>1</sup>of them died"), ("10 don't agree", "10 ¹don't agree"), ("10 l’homme", "10 ¹l’homme"), ("10 14 people", "10 ②14 people"), ("10 5 people", "10 ②5 people"), ("10 5 people", "10 ²5 people"), ("10 5 people", "10 <sup>2</sup>5 people"), ("10 14 people", "10 <sup>2</sup>14 people"), ("10 14 people", "10 ²14 people"), ("10 11 people died", "of 10 <sup>1</sup>11 people died"),
     ("2 in US said so", "2 in US<sup>2</sup> said so"), ("2 in US said so", "2 in US<sup>2</sup><sup>*</sup> said so"), ("3 of the 2019 cases", "3 of the 2019<sup>3</sup> cases"), ("3 of the 2019 cases", "3 of the 2019³ cases"), note=DOUBT)
rows("and one that it keeps", "VERBATIM", ("2 in US2 said so", "2 in US<sup>2</sup> said so"), ("among US2", "among US<sup>2</sup> said so"))
rows("or keeps with a space of its own", "UNVERIFIABLE", ("10 1 of them died in the first year", "10 <sup>1</sup>of them died in the first year"), note=JOINED)
rows("a range of powers, one left out", "NOT_VERBATIM", ("from 10^12-10 cells", "from 10<sup>12</sup>–10<sup>14</sup> cells"), ("from 10^12-10 cells", "from 10¹²–10¹⁴ cells"), note=NUMBER)
rows("a mark after a raised character is no power of it", "UNVERIFIABLE", ("the (1 + r)² of it", "the (1 + r)²<sup>7</sup> of it"), ("the (1 + r)^2 of it", "the (1 + r)<sup>2</sup><sup>7</sup> of it"), note=DOUBT)
rows("a raised figure and a lowered one are not one number", "NOT_VERBATIM", ("the yield12 of it", "the yield<sup>1</sup><sub>2</sub> of it"), note=NUMBER)
rows("10 in the wide figures of Chinese type", "NOT_VERBATIM", ("among 10 cells", "among １０<sup>6</sup> cells"), ("among 10 cells", "among １０⁶ cells"), note=NUMBER)
rows("and its one letter for km", "NOT_VERBATIM", ("a field of 5 km in all", "a field of 5 ㎞<sup>2</sup> in all"))
rows("a raised letter, or a figure, that begins a word", "VERBATIM", ("with 10 tBuOH in all", "with 10 <sup>t</sup>BuOH in all"), ("with 10 tBuOH in all", "with 10 ᵗBuOH in all"), ("with 210Po in all", "with <sup>210</sup>Po in all"), ("with 210Po in all", "with ²¹⁰Po in all"))
rows("a power for all its space, and then its unit", "VERBATIM", *[(q, f"about {x} of it") for x in ("10 ⁶m", "10 <sup>6</sup>m") for q in ("about 10^6m of it", "about 10⁶m of it")])

# ---------------------------------------------------------------- the same page, its source written otherwise
DEEP = "\n" + " " * 30
for name, gap in (("a line's end", "\n"), ("an indented line", DEEP), ("two spaces", "  "), ("tabs", "\t\t")):
    at = lambda *pairs: [(q, h.replace("_", gap)) for q, h in pairs]
    rows(f"{name} in the source, before a power: it changes nothing", "VERBATIM", *at(("about 10^6 cells", "about 10_<sup>6</sup> cells"), ("about 1.5 x 10^6 cells", "about 1.5_×_10_<sup>6</sup> cells"), ("about 10^-6 cells", "about 10_<sup>−_6_</sup>cells")))
    rows(f"{name}, and the power left out or set flat", "NOT_VERBATIM", *at(("about 10 cells", "about 10_<sup>6</sup> cells"), ("about 106 cells", "about 10_<sup>6</sup> cells")), note=NUMBER)
    rows(f"{name}, and a unit's power left out", "NOT_VERBATIM", *at(("an area of 5 m", "an area of 5_m<sup>2</sup> in all")), note=INSIDE)
    rows(f"{name}, and what may be a note", "UNVERIFIABLE", *at(("about 5-10 of it", "about 5 –_10<sup>7</sup> of it"), ("5 km per year", "5 km per_year<sup>2</sup> in all")), note=DOUBT)
    rows(f"{name} inside a note mark", "VERBATIM", *at(("food security.", "food security_[1,_2]."), ("in nations that", "in nations<sup>1 –_3</sup> that"), ("in nations that", "in nations<sup>_1,_2_</sup> that")), note=MARKS)
rows("a comment and a <wbr> part no word", "NOT_VERBATIM", *[(q, h.replace("|", c)) for c in ("<!-- -->", "<!-- <b> -->", "<wbr>", "<wbr/>", "<![if !x]>", "<!-- --><!-- -->") for q, h in (("Client handles it", "the Http|Client handles it"), ("the Http", "the Http|Client handles it"),
     ("O in all", "of H₂|O in all"), ("able to", "un|able to"), ("Donald said", "Mac|Donald said"))], note=INSIDE)
rows("and the whole word stands", "VERBATIM", *[(q, h.replace("|", c)) for c in ("<!-- -->", "<wbr>") for q, h in (("the HttpClient handles it", "the Http|Client handles it"), ("5 items are", "5| items are"), ("about 10^6 cells", "about 10|<sup>6</sup>| cells"), ("Mr. Donald said", "Mr. |Donald said"))])
rows("but a tag beside one does, before a capital", "VERBATIM", *[("The drug was", f"<b>Abstract</b>{c}<b>The drug was</b> given") for c in ("<!-- -->", "<wbr>", "")], ("The drug was", "<b>Abstract<!-- --></b>The drug was given"), ("The drug was", "<b>Abstract</b><wbr>The drug was given"), ("The drug was", "<b>Abstract</b><!-- -->The drug was given"))
rows("and inside a word it may", "UNVERIFIABLE", ("able to walk", "<em>un</em><!-- -->able to walk"), note=JOINED)
PIECES = [("10^12", "10<sup>1</sup><sup>2</sup>"), ("10^12", "10 <sup>1</sup><sup>2</sup>"), ("10^123", "10<sup>1</sup><sup>2</sup><sup>3</sup>"), ("10^-12", "10<sup>−</sup><sup>1</sup><sup>2</sup>"), ("10^-12", "10<sup>−1</sup><sup>2</sup>"), ("10^-6", "10 <sup>−</sup><sup>6</sup>"), ("10^2.5", "10<sup>2</sup><sup>.</sup><sup>5</sup>"),
          ("10^2.55", "10<sup>2</sup><sup>.</sup><sup>5</sup><sup>5</sup>"), ("10^12.5", "10<sup>1</sup><sup>2</sup><sup>.</sup><sup>5</sup>"), ("3 1/2", "3<sup>1</sup><sup>/</sup><sup>2</sup>"), ("3 11/2", "3<sup>1</sup><sup>1</sup><sup>/</sup><sup>2</sup>"), ("3 1/2", "3<sup>1</sup><sup>/2</sup>"), ("3 1/2", "3<sup>1/</sup><sup>2</sup>"), ("3 1/16", "3<sup>1</sup><sup>/</sup><sup>16</sup>"), ("10^2.5", "10<sup>2</sup><sup>.5</sup>"), ("2^2n", "2<sup>2</sup><sup>n</sup>"), ("s-1", "s<sup>–</sup><sup>1</sup>"), ("5 W m-12", "5 W m<sup>−1</sup><sup>2</sup>"), ("210Po", "<sup>2</sup><sup>1</sup><sup>0</sup>Po"),
          ("210Po", "<sup>21</sup><sup>0</sup>Po"), ("C12H22O", "C<sub>1</sub><sub>2</sub>H<sub>2</sub><sub>2</sub>O"), ("log10 5", "log<sub>1</sub><sub>0</sub> 5"), ("5_12", "5<sub>1</sub><sub>2</sub>"), ("20th", "20<sup>t</sup><sup>h</sup>"), ("Fe2+", "Fe<sup>2</sup><sup>+</sup>"), ("SO42-", "SO<sub>4</sub><sup>2</sup><sup>−</sup>")]
rows("a fraction raised piece by piece is one", "VERBATIM", ("about 3 11/16 inches", "it is about 3<sup>1</sup><sup>1</sup><sup>/</sup><sup>1</sup><sup>6</sup> inches"), ("about 3 1/16 inches", "it is about 3<sup>1</sup><sup>/</sup><sup>1</sup><sup>6</sup> inches"), ("about 2^(n+1) of", "it is about 2<sup>n</sup><sup>+</sup><sup>1</sup> of"))
rows("a run of pieces is what its first one is", "UNVERIFIABLE", ("so men of", "so men<sup>4</sup><sup>*</sup><sup>*</sup> of it"), note=DOUBT)
SUMS = [(f"{b}^({e})", f"{b}{h}") for b, e, h in (("2", "n+1", "<sup>n+1</sup>"), ("2", "n+1", "<sup>(n+1)</sup>"), ("2", "n+1", "^(n+1)"), ("2", "n+1", "^{n+1}"), ("10", "2/3", "<sup>2/3</sup>"), ("x", "2/3", "<sup>2/3</sup>"), ("x", "2/3", "^{2/3}"))]
for typed, page in SUMS:
    rows("a figure beside a power that is a sum is no part of it", "NOT_VERBATIM", (f"about {typed[:-1]}7) of", f"it is about {page}<sup>7</sup> of"), (f"about {typed[:-1]}12) of", f"it is about {page}<sup>1</sup><sup>2</sup> of"), note=NUMBER)
    rows("as it is set", "VERBATIM", *[(f"about {typed}{seven} of", f"it is about {page}<sup>7</sup> of") for seven in ("⁷", "^7")], (f"about {typed}^12 of", f"it is about {page}<sup>1</sup><sup>2</sup> of"))
    rows("and without it nobody can say", "UNVERIFIABLE", (f"about {typed} of", f"it is about {page}<sup>7</sup> of"), note=DOUBT)
TOWER = "10<sup>10<sup>6</sup></sup>"                                              # 10^10^6 is a whole power: a figure raised after it is no figure of its 6
rows("nor does a figure go on from a power of a power", "NOT_VERBATIM", *[(f"about {q} of it", f"about {TOWER}{h} of it") for h, qs in (("<sup>7</sup>", ("10^10^67", "10^(10^67)", "$10^{10^{67}}$")), ("<sup>1</sup><sup>2</sup>", ("10^10^612", "10^(10^612)"))) for q in qs], note=NUMBER)
rows("as it is set", "VERBATIM", ("about 10^10^6⁷ of it", f"about {TOWER}<sup>7</sup> of it"), ("about 10^10^6¹² of it", f"about {TOWER}<sup>1</sup><sup>2</sup> of it"), ("about 10^(10^67) of it", "about 10<sup>10<sup>67</sup></sup> of it"))
rows("and without it", "UNVERIFIABLE", *[(f"about {q} of it", f"about {TOWER}<sup>7</sup> of it") for q in ("10^10^6", "10^(10^6)")], note=DOUBT)
rows("a number raised or lowered piece by piece is one", "VERBATIM", *[(f"about {q} of it", f"about {h} of it") for q, h in PIECES])
rows("and set flat, or a piece left out, it is not", "NOT_VERBATIM", *[(f"about {q} of it", f"about {h} of it") for q, h in (("1012", "10<sup>1</sup><sup>2</sup>"), ("10", "10<sup>1</sup><sup>2</sup>"), ("10", "10 <sup>1</sup><sup>2</sup>"), ("10^2", "10<sup>1</sup><sup>2</sup>"), ("10^2", "10<sup>2</sup><sup>.</sup><sup>5</sup>"),
     ("5", "5<sub>1</sub><sub>2</sub>"), ("512", "5<sub>1</sub><sub>2</sub>"))], note=NUMBER)
rows("nor a number cut in the middle", "NOT_VERBATIM", ("10Po of it", "about <sup>2</sup><sup>1</sup><sup>0</sup>Po of it"), ("0Po of it", "about <sup>21</sup><sup>0</sup>Po of it"), ("about C1", "about C<sub>1</sub><sub>2</sub>H of it"), note=INSIDE)
rows("a note goes on with no power, and a ringed mark with no number", "NOT_VERBATIM", *[(f"about {q} of it", f"about {h} of it") for q, h in (("10^62", '10<sup>6</sup><sup class="note">2</sup>'), ("10^62", '10<sup>6</sup><sup><a href="#n2">2</a></sup>'), ("10^62", "10⁶②"), ("10^62", "10<sup>6</sup><sup>②</sup>"),
     ("1210Po", "<sup>①</sup><sup>210</sup>Po"))], note=NUMBER)
rows("nor is a half in pieces left out, or run into such a mark", "NOT_VERBATIM", ("about 3 of it", "about 3 <sup>1</sup><sup>/</sup><sup>2</sup> of it"), ("about 3 of it", "about 3 <sup>1/2</sup> of it"), ("about 11/2 of it", "about <sup>①</sup><sup>1</sup>/<sub>2</sub> of it"))
rows("a bare figure beside a power may be a note's", "UNVERIFIABLE", *[(f"{q} of it", f"{h} of it") for q, h in (("about 10^6", "about 10<sup>6</sup><sup>2</sup>"), ("about 10^6", "about 10 <sup>6</sup><sup>2</sup>"), ("about 10^6", "about 10⁶<sup>2</sup>"), ("in 2019", "in 2019<sup>1</sup><sup>2</sup>"), ("in 2019", "in 2019<sup>12</sup><sup>3</sup>"), ("about 5 km2", "about 5 km<sup>2</sup><sup>12</sup>"), ("about 3 1/2", "about 3<sup>1/2</sup><sup>7</sup>"), ("about 10^2.5", "about 10<sup>2.5</sup><sup>7</sup>"), ("in 2019", "in 2019<sup>2</sup><sup>/</sup>"), ("about 10^6", "about 10<sup>6</sup><sup>.</sup>"), ("at 5 s-", "at 5 s<sup>–</sup><sup>1</sup>"))], note=DOUBT)
rows("but not one with a space between them", "VERBATIM", ("about 10^6 of it", "about 10<sup>6</sup> <sup>7</sup><sup>8</sup> of it"), ("with 2H atoms", "with<sup>1</sup> <sup>2</sup>H atoms"), ("said. In all", "said. <sup>1</sup><sup>2</sup>In all"), ("about tBuOH of it", "about <sup>1</sup><sup>t</sup>BuOH of it"), ("food – they", "food –<sup>7</sup> they"), note=MARKS)
rows("a mark in pieces is one", "VERBATIM", *[("in nations that", f"in nations{m} that") for m in ("<sup>1</sup><sup>2</sup>", "<sup>2</sup><sup>/</sup>", "<sup>2</sup><sup>.</sup>", "<sup>1</sup><sup>,</sup><sup>2</sup>", "<sup>1</sup><sup>, </sup><sup>2</sup>", "<sup>1</sup><sup>,</sup><sup>a</sup>", "<sup>7</sup><sup>–</sup><sup>9</sup>", "<sup>7</sup><sup>-</sup><sup>12</sup>", "<sup>a</sup><sup>b</sup>", "<sup>*</sup><sup>)</sup>", "<sup>[</sup><sup>2</sup><sup>]</sup>", "<sup>(</sup><sup>2</sup><sup>)</sup>")], note=MARKS)
LISTS = ["<sup>7</sup><sup>,</sup><sup>8</sup>", "<sup>7</sup><sup>,</sup><sup>8</sup><sup>,</sup><sup>9</sup>", "<sup>7</sup><sup>, </sup><sup>8</sup>", "<sup>7</sup><sup>;</sup><sup>12</sup>", "<sup>7</sup><sup>–</sup><sup>9</sup>", "<sup>7</sup><sup>-</sup><sup>9</sup>", "<sup>7,</sup><sup>8</sup>", "<sup>7</sup><sup>,8</sup>"]
AFTER = [("in 2019", "in 2019"), ("about 10^6", "about 10<sup>6</sup>"), ("about 10^6", "about 10⁶"), ("about 5 km2", "about 5 km<sup>2</sup>"), ("about 5 W m-2", "about 5 W m<sup>−2</sup>")]
rows("a list of notes in pieces, after a number or a power: whose it is, the page does not say", "UNVERIFIABLE", *[(f"{q} of it", f"{h}{m} of it") for m in LISTS for q, h in AFTER], ("about 10^6 of it", "about 10<sup>6</sup><sup>,</sup><sup>7</sup> of it"), note=DOUBT)
rows("and the power left out before one", "NOT_VERBATIM", *[("about 10 of it", f"about 10<sup>6</sup>{m} of it") for m in LISTS], note=NUMBER)
MINUS2 = [("5 W m-2", "5 W m<sup>−2</sup>"), ("5 W m^-2", "5 W m<sup>-2</sup>"), ("5 W m-2", "5 W m⁻²"), ("9.8 m s-2", "9.8 m s<sup>–2</sup>"), ("5 W m-2", "5 W m<sup>‑2</sup>"), ("about 10^-2", "about 10<sup>−2</sup>"), ("about 10^-10", "about 10<sup>−10</sup>")]
rows("a mark after a space, and a unit raised to minus two before it: that 2 is no base", "VERBATIM", *[(f"{q} {w}", f"{h} {m}{w}") for q, h in MINUS2 for m, w in (("<sup>12</sup>", " and"), ("<sup>3,4</sup>", " and"), ("¹²", " and"), ("<sup>2</sup>", "(see"), ("②", "(see"), ("<sup>7</sup><sup>,</sup><sup>8</sup>", " and"))], note=MARKS)
rows("right beside it, it may belong to the number", "UNVERIFIABLE", *[(f"{q} and", f"{h}{m} and") for q, h in MINUS2 for m in ("<sup>12</sup>", "<sup>3,4</sup>")], note=DOUBT)
TOWERS = [("x<sup>10<sup>2</sup></sup>", "x^(10^2)", "x^102"), ("x<sup>10²</sup>", "x^(10^2)", "x^102"), ("x<sup>2<sup>10</sup></sup>", "x^(2^10)", "x^210"), ("(1 + r)<sup>10<sup>2</sup></sup>", "(1 + r)^(10^2)", "(1 + r)^102"),
          ("X<sup>10<sup>2</sup></sup>", "X^(10^2)", "X^102"), ("X<sup>2<sup>10</sup></sup>", "X^(2^10)", "X^210"), ("x<sup>2<sup>3</sup></sup>", "x^(2^3)", "x^23")]
rows("a power of a power before a dash or a plus is no charge", "VERBATIM", *[(f"about {q}{d} of it", f"about {page}{d} of it") for page, q, _ in TOWERS for d in "–—-−+"])
rows("and its two numbers are not one", "NOT_VERBATIM", *[(f"about {q}{d} of it", f"about {page}{d} of it") for page, _, q in TOWERS for d in "–—-−+"], note=NUMBER)
rows("nor one number two", "NOT_VERBATIM", *[(f"about x^(10^2){d} of it", f"about x<sup>102</sup>{d} of it") for d in "–—-−+"], note=NUMBER)
rows("a square of what has an index is no charge, though 1 is added or taken", "NOT_VERBATIM", ("about X22-1 of it", "about X<sub>2</sub><sup>2</sup>−1 of it"), ("about X22-1 of it", "about X2^2-1 of it"), ("about X22+1 of it", "about X<sub>2</sub><sup>2</sup>+1 of it"), ("about X22+1 of it", "about X2^2+1 of it"), note=NUMBER)
rows("a charge is typed with its sign or without the caret", "VERBATIM", *[(f"about {q} of it", f"about {page} of it") for page, qs in (
    ("C<sub>60</sub><sup>2−</sup>", ("C60^2-", "C602-")), ("O<sub>2</sub><sup>2−</sup>", ("O2^2-", "O22-")), ("Hg<sub>2</sub><sup>2+</sup>", ("Hg2^2+", "Hg22+")), ("Fe(CN)<sub>6</sub><sup>4−</sup>", ("Fe(CN)6^4-", "Fe(CN)64-")),
    ("[PtCl<sub>6</sub>]<sup>2−</sup>", ("[PtCl6]^2-", "[PtCl6]2-")), ("NH<sub>4</sub><sup>+</sup>", ("NH4^+", "NH4+"))) for q in qs])
rows("a lowered figure beside a raised one is another", "VERBATIM", ("about SO42- of it", "about SO<sub>4</sub><sup>2−</sup> of it"))
rows("a unit that ends in a stop, its power, and a mark right after it", "UNVERIFIABLE", *[(q, f"an area of 5 {u}<sup>{p}</sup>{m} in all") for u in ("ft.", "lb/in.") for p in "234" for m in ("<sup>7</sup>", "<sup>12</sup>", "<sup>7</sup><sup>,8</sup>", "") for q in (f"area of 5 {u}", f"area of 5 {u[:-1]}")], note=DOUBT)
rows("but not a mark that comes in two", "VERBATIM", *[("it grew by 5.", f"it grew by 5.{m} The next") for m in ("<sup>7</sup>", "<sup>2</sup><sup>7</sup>", "<sup>27</sup>", "<sup>2</sup><sup>,</sup><sup>7</sup>")], note=MARKS)
WRAPS = ["<a href='#n3'><span><sup>{}</sup></span></a>", '<a href="#n3"><small class=x><b><sup>{}</sup></b></small></a>', '<a href="#n3"><sup><i>{}</i></sup></a>', '<A HREF="#n3"><FONT size=1><sup>{}</sup></FONT>\n</A>', '<a href="#n3"><em><strong><sup>{}</sup> </strong> </em> </a>', '<a href="#n3"><i><sup>{}</sup></i></a>']
rows("a link to a note, with a tag between it and the mark", "VERBATIM", *[(f"{q} of it", f"{q}{w.format(m)} of it") for w in WRAPS for q, m in (("in 2019", "12"), ("in nations", "3"), ("5 metres", "2"))], note=NOTES)
rows("but a linked 3 after m/s may be a power", "UNVERIFIABLE", *[("at 5 m/s of it", f"at 5 m/s{w.format('3')} of it") for w in WRAPS], note=DOUBT)
rows("money is no TeX, whatever nobody sees in it", "NOT_VERBATIM", *[(q, "about 5–10 of it") for q in ("about $5-$10 of it", "about $5–$\u200b10 of it", "about $5\u2060-$\u200b10 of it", "about $5\u00ad–\u00ad$\u00ad10 of it")])
APART = ["<span>{}</span>", "<b>{}</b>", "<a href=/x>{}</a>"]
rows("a word cut at its apostrophe, with a tag there", "UNVERIFIABLE", *[
    (q, page) for a in APART for o in ("'", "\u2019", "&rsquo;") for q, page in (
        ("said to O", f"said to O{a.format(o)}Brien that"), ("said to O", f"said to {a.format('O' + o)}Brien that"), ("said to O", f"said to O{o}{a.format('Brien')} that"),
        ("wrote in L", f"wrote in L{o}{a.format('Express')} that"), ("wrote in l", f"wrote in {a.format('l' + o)}Express that"), ("dit qu", f"dit qu{o}{a.format('Anne')} vient"), ("dit Qu", f"dit Qu{o}{a.format('Airbus')} vient"))], note=TIED)
rows("and the whole of it, or a quoted word before a tag", "VERBATIM", *[(q, page) for a in APART for o in ("'", "\u2019") for q, page in (
    ("said to O'Brien that", f"said to O{a.format(o)}Brien that"), ("wrote in L'Express that", f"wrote in L{o}{a.format('Express')} that"), ("Express that", f"wrote in L{o}{a.format('Express')} that"),
    ("the 5' UTR of", f"see the 5{o}{a.format('UTR')} of it"), ("he said 'yes' The next", f"he said 'yes{o}{a.format('The next')} day"), ("he said 'yes'", f"he said 'yes{o}{a.format('The next')} day"))])
rows("10 ^ 6 over two lines", "VERBATIM", *[(f"about 10{a}^{b}6 cells", f"about {p} cells") for a in (" ", "\n", "\n    ", "\t", "\u00a0", "") for b in (" ", "\n", "\n    ", "") for p in ("10<sup>6</sup>", "10 ^ 6", "10\u2076")])
rows("but not from one paragraph to the next", "NOT_VERBATIM", ("of 10^2 the", "<p>a list of 10</p><p>^ 2 the census</p>"), ("of 10^2 the", "<p>a list of 10 ^</p><p>2 the census</p>"))
# ---------------------------------------------------------------- formulas: MathML, and the copies that KaTeX and MathJax draw of it
def mi(x): return f"<mi>{x}</mi>"
def mn(x): return f"<mn>{x}</mn>"
def mo(x): return f"<mo>{x}</mo>"
def msup(a, b): return f"<msup>{a}{b}</msup>"
def msub(a, b): return f"<msub>{a}{b}</msub>"
def math(x, attrs="", p=""):
    return re.sub("<(/?)(?=m)", lambda m: m[0] + p, f"<math{attrs}>{x}</math>")
NEG6 = f"<mrow>{mo('−')}{mn(6)}</mrow>"
def drawn(base, up): return (f'<span class="base"><span class="strut" style="height:0.8141em;"></span>{base}<span class="msupsub"><span class="vlist-t"><span class="vlist-r"><span class="vlist" style="height:0.8em;"><span style="top:-3.063em;">'
                             f'<span class="pstrut"></span><span class="sizing reset-size6 size3 mtight"><span class="mord mtight">{up}</span></span></span></span></span></span></span></span>')
KATEX = '<span class="katex"><span class="katex-mathml">{}</span><span class="katex-html" aria-hidden="true">' + drawn('<span class="mord">1</span><span class="mord">0</span>', "6") + "</span></span>"
def chtml(*parts): return '<span class="mjx-chtml MathJax_CHTML" id="MathJax-Element-1-Frame"><span id="MJXc-Node-1" class="mjx-math" aria-hidden="true"><span id="MJXc-Node-2" class="mjx-mrow">' + "".join(parts) + "</span></span>{}</span>"
def char(x): return f'<span class="mjx-mn"><span class="mjx-char MJXc-TeX-main-R" style="padding-top: 0.4em;">{x}</span></span>'
CHTML = chtml('<span class="mjx-msubsup"><span class="mjx-base">' + char(10) + '</span><span class="mjx-sup" style="font-size: 70.7%; vertical-align: 0.6em;">' + char(6) + "</span></span>")
JAX = '<span class="math" id="MathJax-Span-1"><span><span class="mrow"><span class="msubsup"><span style="top: -4em;"><span class="mn">10</span></span><span style="top: -4.3em; left: 1em;"><span class="mn">6</span></span></span></span></span></span>'
TEN6 = [math(msup(mn(10), mn(6))), math(mn(1) + msup(mn(0), mn(6))), math(f"<semantics><mrow>{msup(mn(10), mn(6))}</mrow><annotation encoding='application/x-tex'>10^{{6}}</annotation></semantics>", ' xmlns="http://www.w3.org/1998/Math/MathML" alttext="10^{6}"'),
        math(f"<semantics><mstyle displaystyle='true'>\n  {msup(f'<mrow class=x>{mn(10)}</mrow>', f'<mrow>{mn(6)}</mrow>')}\n</mstyle><annotation-xml>10 6</annotation-xml></semantics>", " display='inline'"), math(msup(mn(10), mn(6)), "", "mml:"),
        math(msup(mn(10), mn(6))).upper(), math(msup(mn(10), mn(6)), ' alttext="x > 5" title="a<b"'), "10" + math(msup(mi(""), mn(6))), math(mn(10)) + "<sup>6</sup>",
        KATEX.format(math(f"<semantics><mrow>{msup(mn(10), mn(6))}</mrow><annotation encoding='application/x-tex'>10^6</annotation></semantics>")), KATEX.format(math(mn(1) + msup(mn(0), mn(6)))),
        f'<span class="MathJax" role="presentation"><nobr aria-hidden="true">{JAX}</nobr><span class="MJX_Assistive_MathML">{math(msup(mn(10), mn(6)))}</span></span><script type="math/tex">10^6</script>', CHTML.format('<span class="MJX_Assistive_MathML" role="presentation">' + math(msup(mn(10), mn(6))) + "</span>"), f'<mjx-container jax="CHTML"><mjx-math aria-hidden="true"><mjx-c class="mjx-c31"></mjx-c></mjx-math><mjx-assistive-mml unselectable="on">{math(msup(mn(10), mn(6)))}</mjx-assistive-mml></mjx-container>']
rows("a power in MathML", "VERBATIM", *[(q, f"at last we gave {f} cells per dose") for f in TEN6 for q in ("we gave 10^6 cells", "gave 10⁶ cells", "10^6 cells per dose", "at last we gave 10^6", "gave $10^6$ cells", "at last we gave", "cells per dose")])
rows("set flat, or left out", "NOT_VERBATIM", *[(q, f"at last we gave {f} cells per dose") for f in TEN6 for q in ("we gave 106 cells", "106 cells per dose", "at last we gave 106", "at last we gave 10", "we gave 10 cells", "10 cells per dose")], note=NUMBER)
rows("or cut", "NOT_VERBATIM", *[("6 cells per dose", f"at last we gave {f} cells per dose") for f in TEN6], note=INSIDE)
TEN6 += [re.sub("<(/?)(?=[a-z])", r"<\1mml:", TEN6[2])]
LISTS = [(c, b) for c in ("katex-html", "mjx-math") for b in (f"big {c}", f"{c} big", f"a b\n{c}", f"{c}\tb")]             # a copy may have other classes too
for want, found, note in (("VERBATIM", ("we gave 10^6 cells", "at last we gave 10^6"), None), ("NOT_VERBATIM", ("we gave 106 cells", "at last we gave 10"), NUMBER)):
    rows("a copy with other classes beside its own", want, *[(q, f"at last we gave {x.replace(c, b)} cells per dose") for x in TEN6 for c, b in LISTS if c in x for q in found], note=note)
TEN6 += [x.replace(f'class="{c}"', f"class={c}") for x in TEN6 for c in ("katex-html", "math") if f'class="{c}"' in x]      # an attribute may stand with no quotes
ALONE = [KATEX.format("").replace('<span class="katex-mathml"></span>', ""), f'<span class="MathJax"><nobr>{JAX}</nobr></span>', CHTML.format(""), f"<m:oMath><m:sSup><m:e><m:r>10</m:r></m:e><m:sup><m:r>6</m:r></m:sup></m:sSup></m:oMath>", math(f"<mover>{mn(10)}{mn(6)}</mover>"), math(f"<mmultiscripts>{mn(10)}{mn(6)}<none/></mmultiscripts>"), math(f"<mfrac>{mn(10)}{mn(6)}</mfrac>")]
rows("a copy drawn with no MathML beside it, or a formula that is more than powers", "UNVERIFIABLE", *[(q, f"at last we gave {f} cells per dose") for f in ALONE for q in ("we gave 106 cells", "106 cells per dose", "at last we gave 106", "at last we gave 10", "we gave 10 cells", "10 cells per dose", "6 cells per dose", "10 6 cells per dose", "we gave 10^6 cells")], note=UNREAD)
rows("and so with other classes beside its own", "UNVERIFIABLE", *[(q, f"at last we gave {x.replace(c, b)} cells per dose") for x in ALONE for c, b in LISTS if c in x for q in ("we gave 106 cells", "at last we gave 10", "6 cells per dose")], note=UNREAD)
rows("and what stands beside it", "VERBATIM", *[(q, f"at last we gave {f} cells per dose") for f in ALONE for q in ("at last we gave", "cells per dose")])
FORMS = [("the speed v0 of", msub(mi("v"), mn(0))), ("the energy E = mc^2 of", mi("E") + mo("=") + mi("m") + msup(mi("c"), mn(2))), ("the energy E = mc² of", mi("E") + mo("=") + mi("m") + msup(mi("c"), mn(2))), ("the value f(x, y) of", mi("f") + mo("(") + mi("x") + mo(",") + mi("y") + mo(")")), ("a p < 0.05 of", mi("p") + mo("&lt;") + mn("0.05")),
         ("the sin x of", mi("sin") + mo("&#x2061;") + mi("x")), ("the 2x of", mn(2) + mo("&#8290;") + mi("x")), ("a turn of 90° in", msup(mn(90), mo("&#8728;"))), ("the f'(x) of", msup(mi("f"), mo("&prime;")) + mo("(") + mi("x") + mo(")")), ("the H+ of", msup(mi("H"), mo("+"))), ("the log10 x of", msub(mi("log"), mn(10)) + mo("&#8289;") + mi("x")),
         ("some 1.5 × 10^6 of", mn("1.5") + mo("×") + msup(mn(10), mn(6))), ("some 1.5 x 10^-6 of", mn("1.5") + mo("&times;") + msup(mn(10), NEG6)), ("the 14C of", msup("<mrow></mrow>", mn(14)) + mi("C")), ("an x0^2 of", f"<msubsup>{mi('x')}{mn(0)}{mn(2)}</msubsup>"), ("the x^(n+1) of", msup(mi("x"), f"<mrow>{mi('n')}{mo('+')}{mn(1)}</mrow>")), ("the x^{n+1} of", msup(mi("x"), f"<mrow>{mi('n')}{mo('+')}{mn(1)}</mrow>")),
         ("the a/b of", mi("a") + mo("/") + mi("b")), ("an area of 5 m^2 of", mn(5) + "<mspace width='1em'/>" + msup(mi("m"), mn(2))), ("an area of 5 m2 of", mn(5) + "<mspace width='1em'></mspace>" + msup(mi("m"), mn(2))), ("true if x ≥ 5 of", "<mtext>if </mtext>" + mi("x") + mo("≥") + mn(5)), ("a value n = -5 of", mi("n") + mo("=") + mo("−") + mn(5)), ("the |x| of", mo("|") + mi("x") + mo("|")),
         ("the 10,000 of", mn(10) + f"<mrow>{mo(',')}</mrow>" + mn("000")), ("the sin(x) of", mi("sin") + mo("&#x2061;") + mo("(") + mi("x") + mo(")")), ("the f(x) = −x of", mi("f") + mo("(") + mi("x") + mo(")") + mo("=") + mo("−") + mi("x")), ("the (-1, -2) of", mo("(") + mo("−") + mn(1) + mo(",") + mo("−") + mn(2) + mo(")")), ("the x - 5 of", mi("x") + mo("−") + mn(5)), ("the v0 of", mi("v") + msub("<mi></mi>", mn(0))),
         ("the x + y of", mi("x") + "<mo>+<!-- + --></mo>" + mi("y")), ("the xy of", "<mi>x<!-- 5 -->y</mi>"), ("the xy of", "<mpadded width='0'>" + mi("x") + mi("y") + "</mpadded>"), ("the x of", mi("x") + "<!-- y"), ("the xz of", mi("xz") + "<!-- <mn>5</mn>"), ("a turn of 5 m^2 in", "<mrow>" + mn(5) + "<mspace width='1em'/>" + msup(mi("m"), mn(2)) + "</mrow>"), ("the x* of", msup(mi("x"), mo("∗"))), ("the 5 of", mn(5) + "<ANNOTATION>6</ANNOTATION>"),
         ("the (x + y)^2 of", msup(f"<mrow>{mo('(')}{mi('x')}{mo('+')}{mi('y')}{mo(')')}</mrow>", mn(2))), ("the log5_2 of", mi("log") + msub(mn(5), mn(2))), ("the x^2 of", msup(mi("x"), mn(2)) + "<!-- 5 -->")]
for q, f in FORMS:
    words = {"the speed v0 of": "the speed", "an area of 5 m^2 of": "an area of", "an area of 5 m2 of": "an area of", "a turn of 90° in": "a turn of", "a turn of 5 m^2 in": "a turn of", "true if x ≥ 5 of": "true", "a value n = -5 of": "a value"}.get(q, " ".join(q.split()[:2]) if "energy" in q or "value" in q else q.split()[0])
    rows("a formula with powers and indices, as it is typed", "VERBATIM", (q, f"and {words} {math(f)} {q.split()[-1]} it"))
CLOSE = [(f"{a}x{b}", mo(a) + mi("x") + mo(b)) for a, b in ("()", "[]", "{}", "||", "‖‖")] + [(f"5{c}", mn(5) + mo(c)) for c in "!%'′″‴∘°"] + [(f"x{c}y", mi("x") + mo(c) + mi("y")) for c in "/.\u2062\u2063\u2064"]
rows("a sign with no spaces about it, beside one that has them", "VERBATIM", *[(f"the {q} = z of", f"the {math(f + mo('=') + mi('z'))} of it") for q, f in CLOSE])
rows("a sign of its own is the number's", "VERBATIM", ("-5 of it", f"and a change of {math(mo('−') + mn(5))} of it"), ("n = -5 of it", f"and a value {math(mi('n') + mo('=') + mo('−') + mn(5))} of it"))
rows("an index with nothing before it", "VERBATIM", *[("in all", f"{math(f)} in all") for f in (msub("<mi></mi>", mn(0)), msub("<mi/>", mn(0)), "<msub></msub>", "<msub/>", "", "</mi>", "<msubsup><mi/><mi/><mi/></msubsup>")])
rows("its index or its power left out", "NOT_VERBATIM", *[(q, f"and the speed {math(f)} of it") for q, f in (("the speed v of", msub(mi("v"), mn(0))), ("the speed x of", msup(mi("x"), mn(2))))])
rows("and where the quotation stops", "NOT_VERBATIM", *[(q, f"and the speed {math(f)} of it") for q, f in (("and the speed v", msub(mi("v"), mn(0))), ("and the speed x", msup(mi("x"), mn(2))), ("and the speed x", msup(mi("x"), mi("n"))))], note=INSIDE)
rows("or of a number", "NOT_VERBATIM", *[(q, f"and the speed {math(f(mn(5), x))} of it") for f in (msub, msup) for x, y in ((mn(2), "2"), (mi("n"), "n")) for q in ("and the speed 5", f"and the speed 5{y}", "the speed 5 of it", f"the speed 5{y} of it") if (f, y) != (msub, "n")], note=NUMBER)
rows("the whole formula left out", "NOT_VERBATIM", *[(q, f"at last we gave {f} cells per dose") for f in TEN6 + ALONE for q in ("at last we gave cells per dose", "we gave cells per")])
rows("another formula right before a copy, or after it, is not its MathML", "NOT_VERBATIM", *[(q, page) for f in ALONE[:3] for q, page in (("of n in cells per dose", f"of {math(mi('n'))} in {f} cells per dose"), ("we gave in n cells", f"we gave {f} in {math(mi('n'))} cells"))])
rows("nor one with another element in it", "UNVERIFIABLE", *[(q, f"at last we gave {math(f'<{x}>' + mn(10) + mn(6) + f'</{x}>')} cells per dose") for x in ("mfrac", "msqrt", "mroot", "mover", "munder", "mmultiscripts", "mtable", "menclose", "mphantom", "b", "span", "msubsups") for q in ("we gave 106 cells", "at last we gave 10", "we gave 10 6 cells")], note=UNREAD)
rows("a formula that is not well formed is not guessed at", "UNVERIFIABLE", *[(q, f"at last we gave {math(f)} cells per dose") for f in ("<msup><mn>10</mn></mrow><mn>6</mn></msup>", "<msup>10<mn>6</mn></msup>", "<msup><mn>10</mn>6</msup>", "<msup><mrow><mn>10</mn></msup><mn>6</mn></mrow>", "<msup><mn>10<mn>6</mn></msup>", "</msup>10<mn>6</mn>", "<msup><b>10</b><mn>6</mn></msup>")
                                                                        for q in ("we gave 106 cells", "106 cells per dose", "at last we gave 106", "at last we gave 10", "we gave 10 cells", "6 cells per dose")], note=UNREAD)
HALF, ROOT, MEAN = (math(x) for x in ("<mfrac><mi>x</mi><mn>2</mn></mfrac>", "<msqrt><mn>2</mn></msqrt>", "<mover><mi>x</mi><mo>¯</mo></mover>"))
rows("a formula that cannot be read is passed over, where the words on both sides are the page's", "UNVERIFIABLE", *[(q, f"and a value of {f} was found in it") for f in (HALF, ROOT, MEAN) for q in ("a value of x/2 was found", "a value of x / 2 was found", "x/2 was found in it", "and a value of x/2", "a value of sqrt(2) was found", "a value of x̄ was found", "a value of $\\frac{x}{2}$ was found", "a value of 5 was found",
                                                                                "a value of log 2 was found", "a value of arctan x was found", "a value of sinh x, was found", "a value of min(x, y) was found", "a value of x was found")], note=UNREAD)
rows("two of them, and one right after another", "UNVERIFIABLE", ("from x/2 to y/3 in all of", f"and from {HALF} to {HALF} in all of them"), ("it goes from x/2 to y/3", f"and it goes from {HALF} to {HALF} in all of them"), ("from x/2 y/3 in all of", f"and from {HALF} {HALF} in all of them"), ("from x/2y/3 in all of", f"and from {HALF}{HALF} in all of them"), ("from x/2 to y/3 to z/4", f"and from {HALF} to {HALF} to {HALF} in all"),
     ("a value of x/2 was", f"a {HALF} and a value of {HALF} was found"), ("a value of x/2 was", f"a value of {HALF} is not a value of {HALF} was found"), ("a value of x/2 was", f"a value<sup>3</sup> of {HALF} was found"), ("a well-known value of x/2", f"a well-known value of {HALF} was found"), ("x/2 a well-known value", f"at {HALF} a well-known value was found"), note=UNREAD)
rows("but no word of the quotation is", "NOT_VERBATIM", *[(q, f"and a value of {f} was found in it") for f in (HALF, ROOT, MEAN) for q in ("a value of pressure was found", "a value of x/2 is found", "a value of x/2 on was found", "a number of x/2 was found", "a value of was found", "a value of x/2 was fou", "alue of x/2 was found", "x/2", "of x/2 was", "a value of " + "x + " * 20 + "2 was found", "a value of blood, was found", "a value of was: 2 was found")])
rows("nor a word between two of them", "NOT_VERBATIM", ("from x/2 up y/3 in all of", f"and from {HALF} to {HALF} in all of them"), ("from x/2 to y/3 of all of", f"and from {HALF} to {HALF} in all of them"))
TIGHT = [("where E=mc^2 holds", mi("E") + mo("=") + mi("m") + msup(mi("c"), mn(2))), ("where p<0.05 holds", mi("p") + mo("&lt;") + mn("0.05")), ("where f(x,y) holds", mi("f") + mo("(") + mi("x") + mo(",") + mi("y") + mo(")")), ("where 1.5×10^6 holds", mn("1.5") + mo("×") + msup(mn(10), mn(6))), ("where 1.5x10^6 holds", mn("1.5") + mo("×") + msup(mn(10), mn(6))), ("where 1,000 holds", mn(1) + mo(",") + mn("000")), ("where n=-5 holds", mi("n") + mo("=") + mo("−") + mn(5)), ("where a=5 m^2 holds", mi("a") + mo("=") + mn(5) + "<mspace width='1em'/>" + msup(mi("m"), mn(2))),
         ("where y=sin x holds", mi("y") + mo("=") + mi("sin") + mo("&#x2061;") + mi("x")), ("where a+b=c holds", mi("a") + mo("+") + mi("b") + mo("=") + mi("c"))]
rows("a formula typed with no spaces about its signs", "VERBATIM", *[(q, f"and where {math(f)} holds for it") for q, f in TIGHT])
rows("the same in a longer quotation", "VERBATIM", *[(f"{q} for all of the patients in the two groups", f"and where {math(f)} holds for all of the patients in the two groups") for q, f in TIGHT])
c = check("where nothing holds for patients", f"and where {math(TIGHT[1][1])} holds for patients"); case("the report has a formula as it is typed with spaces", c.verdict == "NOT_VERBATIM" and "where p < 0.05 holds for patients" in (c.near_miss or ""), c.near_miss)
rows("and the note after it left out", "VERBATIM", ("where p<0.05 holds in all", f"and where {math(TIGHT[1][1])} holds<sup class=note>2</sup> in all"), note=NOTES)
rows("or two of them", "VERBATIM", ("where p<0.05 and n=-5 hold", f"and where {math(TIGHT[1][1])} and {math(TIGHT[6][1])} hold"))
for q, k in (("E=mc holds", 0), ("E=mc^3 holds", 0), ("p<0.5 holds", 1), ("p>0.05 holds", 1), ("f(x) holds", 2), ("f(xy) holds", 2), ("1.00 holds", 5), ("1000 holds", 5), ("n=5 holds", 6), ("a=5 m holds", 7), ("y=sin2x holds", 8), ("y=sin holds", 8), ("a+bc holds", 9)):
    rows("and it is no other for that", "NOT_VERBATIM", (f"where {q}", f"and where {math(TIGHT[k][1])} holds for it"))
rows("nor is its power another", "NOT_VERBATIM", *[(f"where {q} holds", f"and where {math(TIGHT[k][1])} holds for it") for q, k in (("1.5×106", 3), ("1.5×10", 3), ("1.5x106", 4), ("1.5x10^5", 4), ("1.5 × 106", 3), ("1.5 x 10^5", 4))], note=NUMBER)
rows("a formula by itself on its line", "VERBATIM", *[(q, f"is given by{math(mi('E') + mo('=') + mn(5), a)}where it") for a in (' display="block"', " display=block", ' class="x" DISPLAY = "block"') for q in ("is given by E = 5 where it", "is given by", "where it")])
rows("one in the middle of a word", "VERBATIM", ("the nth of them", f"the {math(mi('n'))}th of them"), ("the nth of them", f"the {math(mi('n'))}th of them {math(mi('x'), ' display=block')}"), ("a non-x one", f"a non-{math(mi('x'))} one"))
LINE = [f'<span class="katex"><span class="katex-html" aria-hidden="true"><span class="base"><span class="strut" style="height:0.4306em;"></span><span class="mord mathnormal">{x}</span></span></span></span>' for x in ("n", "106")]
rows("a drawn copy with nothing above or below its line is text, where there is no MathML", "VERBATIM", *[(f"a value {x} of", f"a value {h} of it") for x, h in zip(("n", "106"), LINE)], ("a value 106 of", "a value " + chtml(char(106)).format("") + " of it"), ("a value n of", 'a value <span class="MathJax"><nobr><span class="math"><span><span class="mrow"><span class="mi">n</span></span></span></span></nobr></span> of it'))
rows("and so it is where another further on has a power", "VERBATIM", *[("a value n of", f"a value {LINE[0]} of it, or {x}") for x in ALONE[:3]])
rows("a copy with something above its line, and no MathML", "UNVERIFIABLE", *[("a value of 12 was found", "a value of " + chtml('<span class="mjx-' + x + '">' + char(1) + char(2) + "</span>").format("") + " was found") for x in ("mfrac", "msqrt", "mroot", "mover", "munder", "munderover", "mtable", "menclose", "mmultiscripts", "msub", "msup", "msubsup")], note=UNREAD)
for f in TEN6: case("a page's text has a formula as it is typed", D.strip_markup(f"about {f} cells").split() == ["about", "10^6", "cells"], D.strip_markup(f"about {f} cells"))
rows("a space of the formula's own", "VERBATIM", ("the a b of", f"the {math(mi('a') + mo('&nbsp;') + mi('b'))} of it"), ("the a b of", f"the {math(mi('a') + '<mtext>&nbsp;</mtext>' + mi('b'))} of it"), ("the ab of", f"the {math(mi('a') + '<mo> </mo>' + mi('b'))} of it"))
FX, IT, GAP, KBAR = mo("&#x2061;"), mo("&#x2062;"), "<mspace width='0.2em'/>", '<mi mathvariant="normal">∣</mi>'; mrow = lambda *x: "<mrow>" + "".join(x) + "</mrow>"; LOG, SIN, COS, MAX, X2, CARD = mi("log") + FX, mi("sin") + FX, mi("cos") + FX, mo("max") + FX, msup(mi("x"), mn(2)), mo("|") + mi("V") + mo("|")
NAMED = [(mi("n") + LOG + mi("n"), ["n log n", "nlog n", "nlogn", "$n \\log n$", "$n\\log n$"]), (mi("n") + IT + mrow(LOG, mi("n")), ["n log n", "nlogn", "$n\\log n$"]), (mi("n") + mi("log") + mi("n"), ["n log n", "nlogn", "$n\\log n$"]), (mn(2) + LOG + mi("n"), ["2 log n", "2log n", "2logn", "$2 \\log n$", "$2\\log n$"]),
         (mo("(") + mi("a") + mo("+") + mi("b") + mo(")") + LOG + mi("n"), ["(a + b) log n", "(a+b) log n", "(a + b)log n", "(a+b)logn", "$(a+b)\\log n$"]), (X2 + LOG + mi("n"), ["x² log n", "x^2 log n", "x²log n", "x<sup>2</sup> log n", "$x^2 \\log n$", "$x^2\\log n$"]), (mo("[") + mi("a") + mo("]") + LOG + mi("n"), ["[a] log n"]), (mo("{") + mi("a") + mo("}") + LOG + mi("n"), ["{a} log n"]),
         (mi("n") + mo("!") + LOG + mi("n"), ["n! log n"]), *[(mi("f") + mo(c) + LOG + mi("n"), ["f' log n", "f′ log n"][:1 if c != "′" else 2]) for c in "'′"], *[(mi("f") + mo(c) + LOG + mi("n"), [f"f{c} log n"]) for c in "″‴"], (mo("(") + CARD + LOG + CARD + mo(")"), ["(|V| log |V|)", "(|V|log|V|)", "(|V|log |V|)", "$(|V| \\log |V|)$", "$(|V|\\log|V|)$"]), (mo("|") + LOG + mi("x") + mo("|"), ["|log x|", "$|\\log x|$"]),
         (mn(2) + mo("|") + LOG + mi("x") + mo("|"), ["2|log x|", "$2|\\log x|$"]), (CARD + mo("|") + LOG + mi("x") + mo("|"), ["|V||log x|"]), (KBAR + mi("V") + KBAR + LOG + KBAR + mi("V") + KBAR, ["|V| log |V|", "∣V∣ log ∣V∣", "$|V| \\log |V|$", "|V|log|V|"]), ('<mo stretchy="true" fence="true">∣</mo>' + mi("x") + "<mo fence=true>∣</mo>".replace("=true", "='true'") + mo("=") + mi("z"), ["|x| = z", "|x|=z", "$|x| = z$"]), ('<mi>∥</mi>' + mi("x") + '<mi>∥</mi>', ["‖x‖", "∥x∥"]),
         (mo("{") + mi("x") + mo("∈") + mi("R") + mo("∣") + mi("x") + mo("≥") + mn(0) + mo("}"), ["{x ∈ R | x ≥ 0}", "{x ∈ R ∣ x ≥ 0}", "{x∈R|x≥0}"]), (mi("P") + mo("(") + mi("A") + mo("∣") + mi("B") + mo(")"), ["P(A | B)", "P(A|B)"]), (mi("A") + mi("B") + mo("∥") + mi("C") + mi("D"), ["AB ∥ CD", "AB ‖ CD"]), (msup(mn(2), mrow(KBAR, mi("S"), KBAR)), ["2^|S|", "2^{|S|}", "$2^{|S|}$", "2<sup>|S|</sup>"]),
         (mo("|") + mi("a") + mo("|") + mo("=") + MAX + mo("(") + mi("a") + mo(",") + mo("−") + mi("a") + mo(")"), ["|a| = max(a, −a)", "|a|=max(a,−a)", "$|a| = \\max(a, -a)$"]), (MAX + mo("{") + mi("a") + mo(",") + mi("b") + mo("}"), ["max{a, b}"]), (SIN + mo("[") + mi("x") + mo("]"), ["sin[x]"]), (mi("H") + mo("=") + mo("−") + mo("∑") + msub(mi("p"), mi("i")) + LOG + msub(mi("p"), mi("i")), ["H = −∑ pᵢ log pᵢ", "H = −∑ p<sub>i</sub> log p<sub>i</sub>", "$H = -\\sum p_i \\log p_i$"]),
         (mi("A") + COS + mi("ω") + mi("t") + mo("+") + mi("B") + SIN + mi("ω") + mi("t"), ["A cos ωt + B sin ωt", "A cos ωt+B sin ωt", "$A\\cos\\omega t + B\\sin\\omega t$", "Acosωt + Bsinωt"]), (SIN + mi("x") + COS + mi("x"), ["sin x cos x", "sinxcosx", "$\\sin x \\cos x$"]), (LOG + mn(2), ["log 2", "$\\log 2$"]), (mi("log") + mn(2), ["log 2", "log2"]), (msub(mi("log"), mn(2)) + FX + mi("n"), ["log₂ n", "log<sub>2</sub> n", "$\\log_2 n$", "log₂n"]), (msub(mi("log"), mrow(mn(10))) + FX + mi("n"), ["log<sub>10</sub> n", "$\\log_{10} n$"]),
         (msup(mi("log"), mn(2)) + FX + mi("n"), ["log² n", "log^2 n", "log²n", "$\\log^2 n$"]), (msup(mi("sin"), mn(2)) + FX + mi("x") + mo("+") + msup(mi("cos"), mn(2)) + FX + mi("x") + mo("=") + mn(1), ["sin² x + cos² x = 1", "sin²x + cos²x = 1", "$\\sin^2 x + \\cos^2 x = 1$", "$\\sin^2x+\\cos^2x=1$"]), (LOG + LOG + mi("n"), ["log log n", "$\\log\\log n$"]), (msup(mn(2), mrow(LOG, mi("n"))), ["2^(log n)", "$2^{\\log n}$", "2<sup>log n</sup>"]), (msup(mi("n"), mrow(mn(2), LOG, mi("n"))), ["n^(2 log n)", "$n^{2\\log n}$", "n<sup>2 log n</sup>", "n<sup>2log n</sup>"]),
         (msup(mn(2), mrow(LOG, mn(2), mi("n"))), ["2^(log 2n)", "$2^{\\log 2n}$"]), (msub(mi("m"), mi("max")), ["m<sub>max</sub>", "$m_{max}$", "$m_{\\mathrm{max}}$"]), (msub(mi("m"), mrow(mn(2), mi("max"))), ["m<sub>2 max</sub>", "m<sub>2max</sub>"]), (mi("n") + mi("rank") + FX + mo("(") + mi("A") + mo(")"), ["n rank(A)", "nrank(A)"]), (mn(5) + mi("kg"), ["5 kg", "5kg"]), (mn(5) + "<mtext>kg</mtext>", ["5 kg", "5kg"]), (mn(5) + GAP + mi("kg"), ["5 kg"]), ("<mtext>if</mtext>" + mi("x"), ["if x", "ifx"]), ("<mtext>if </mtext>" + mi("x"), ["if x"]), (mi("a") + mo("mod") + mi("n"), ["a mod n"]), (mi("a") + "<mtext> mod </mtext>" + mi("n"), ["a mod n"]),
         (mi("Δ") + mi("G") + mo("=") + mo("−") + mi("R") + mi("T") + mi("ln") + FX + mi("K"), ["ΔG = −RT ln K", "ΔG=−RT ln K", "$\\Delta G = -RT\\ln K$", "ΔG = −RTlnK"]), (mn(2) + mi("NaCl") + mo("+") + msub(mi("H"), mn(2)), ["2NaCl + H₂", "2 NaCl + H2"]), (mn(3) + mo("∑") + LOG + mi("n"), ["3 ∑ log n"]), (mi("x") + mo("=") + LOG + mi("n"), ["x = log n", "x=log n", "$x=\\log n$"]), (mo("(") + LOG + mi("n") + mo(")"), ["(log n)", "$(\\log n)$"]), (mi("n") + LOG + mo("(") + mi("n") + mo(")"), ["n log(n)", "nlog(n)", "$n\\log(n)$"]), (mi("n") + MAX + mo("{") + mi("a") + mo(",") + mi("b") + mo("}"), ["n max{a, b}", "nmax{a, b}"]), (mi("n") + MAX + mo("[") + mi("a") + mo(",") + mi("b") + mo("]"), ["n max[a, b]"]), (mi("x") + mo("=") + mi("n") + mo("!") + LOG + mi("n"), ["x=n! log n", "x = n! log n"]), (mi("n") + LOG + mo("|") + LOG + mi("x") + mo("|"), ["n log |log x|", "$n \\log |\\log x|$"]),
         (mi("n") + LOG + mo("||") + LOG + mi("x") + mo("||"), ["n log ||log x||"]), (mo("||") + mi("V") + mo("||") + LOG + mi("n") + LOG + mi("m"), ["||V|| log n log m"]), (mn(2) + LOG + mi("n") + "<mtext> if </mtext>" + mi("x"), ["2log n if x", "2 log n if x", "2logn if x"]), (re.sub("<[^<>]*>", lambda m: m[0].upper(), KBAR + mi("V") + KBAR + LOG + mi("n")), ["|V| log n"]), ((KBAR + mi("V") + KBAR + LOG + mi("n")).replace("<m", "<m:m").replace("</m", "</m:m"), ["|V| log n"]),
         (mi("a") + '<mo fence="false">∣</mo>' + mi("b"), ["a | b", "a ∣ b", "a|b"]), ('<mo fence="true">∥</mo>' + mi("x") + '<mo fence="true">∥</mo>' + mo("=") + mi("z"), ["‖x‖ = z", "∥x∥ = z"]), ('<mo fence="true">∣</mo>' + mi("x") + '<mo fence="true">∣</mo>' + mo("=") + mi("z"), ["|x| = z", "∣x∣ = z"])]
rows("a name of several letters in a formula stands apart from the rest", "VERBATIM", *[(f"where {q} holds", f"and where {math(f)} holds for it") for f, qs in NAMED for q in qs])
rows("and it is another's no more for that", "NOT_VERBATIM", *[(f"where {q} holds", f"and where {math(f)} holds for it") for f, qs in ((msup(mi("log"), mn(2)) + FX + mi("n"), ("log 2n", "log 2 n", "log n", "log³ n")), (msub(mi("log"), mn(2)) + FX + mi("n"), ("log 2n", "log 2 n", "$\\log 2n$", "log n", "log₃ n")), (LOG + mn(2) + mi("n"), ("log₂n", "log₂ n", "log² n", "$\\log_2 n$", "$\\log_2n$", "log<sub>2</sub>n")),
     (msup(mi("n"), mn(2)) + LOG + mi("n"), ("n² log m", "2 log n")), (msup(mn(2), mrow(LOG, mn(2), mi("n"))), ("$2^{\\log_2 n}$", "2<sup>log₂n</sup>", "2^(log₂n)")), (mn(5) + mi("kg"), ("5 g", "15 kg", "5 k g")), (mi("n") + LOG + mi("n"), ("n lg n", "n log m", "n lo g n")), (msup(mn(2), mrow(mi("n"), LOG, mi("n"))), ("2 n log n",)), (mn(2) + LOG + mi("n"), ("2|log n|", "2 - log n"))) for q in qs])
rows("nor may it begin inside a letter's own figures", "NOT_VERBATIM", ("12 holds for it", f"and where {math(mi('x') + mn(12))} holds for it"), ("12 holds for it", f"and where {math(mi('x12'))} holds for it"), note=INSIDE)
rows("nor is it with its power set flat", "NOT_VERBATIM", *[(f"where {q} holds", f"and where {math(f)} holds for it") for f, qs in ((msup(mn(10), mn(6)) + LOG + mi("n"), ("106 log n", "10 log n")), (msup(mn(2), mi("n")) + LOG + mi("n"), ("2n log n",))) for q in qs], note=NUMBER)
rows("nor with it raised where it is not", "UNVERIFIABLE", *[(f"where {q} holds", f"and where {math(f)} holds for it") for f, qs in ((msup(mi("n"), mrow(mn(2), LOG, mi("n"))), ("n² log n", "$n^2 \\log n$", "$n^2\\log n$", "n²log n")), (msup(mi("n"), mn(2)) + LOG + mi("n"), ("n<sup>2log n</sup>", "n^(2 log n)", "n<sup>2 log n</sup>")), (msup(mn(10), mn(6)) + LOG + mi("n"), ("10<sup>6log n</sup>", "$10^{6\\log n}$")),
     (msup(mn(2), mrow(mi("n"), LOG, mi("n"))), ("2ⁿ log n", "2^n log n", "$2^n\\log n$")), (msup(mn(2), mi("n")) + LOG + mi("n"), ("2^(n log n)", "$2^{n\\log n}$", "2<sup>n log n</sup>"))) for q in qs], note=SUM)
for f, w in ((mi("n") + LOG + mi("n"), "n log n"), (mi("n") + IT + mi("m"), "nm"), (SIN + mo("(") + mi("x") + mo(")"), "sin(x)"), (LOG + mn(2), "log 2")): case(f"a page's text has {w!r} as a person types it", D.strip_markup(f"where {math(f)} holds").strip() == f"where {w} holds", repr(D.strip_markup(f"where {math(f)} holds")))
UNSEEN_9 = [chr(c) for c in (0xad, 0x200b, 0x2060, 0x2061, 0x2062, 0x2063, 0x2064)] + [f"&#x{c:x};" for c in range(0x2060, 0x2065)]
rows("what nobody sees parts no number and no word, beside a formula or without one", "NOT_VERBATIM", *[(q, f"and {p.replace('|', c)} there{f}") for c in UNSEEN_9 for f in ("", f" and {math(mi('n') + LOG + mi('n'))} of it") for q, p in (("6 cells survived", "about 10|6 cells survived"), ("effective in most patients", "it was in|effective in most patients"))], note=INSIDE)
rows("nor does it part a number and its power", "NOT_VERBATIM", *[("26 it is so", f"and about 2{c}<sup>6</sup> it is so there{f}") for c in UNSEEN_9 for f in ("", f" and {math(mi('n') + LOG + mi('n'))} of it")], note=NUMBER)
rows("and it is no part of either", "VERBATIM", *[(q, f"and {p.replace('|', c)} there{f}") for c in UNSEEN_9 for f in ("", f" and {math(mi('n') + LOG + mi('n'))} of it") for q, p in (("about 106 cells survived", "about 10|6 cells survived"), ("ineffective in most patients", "in|effective in most patients"), ("about 2^6 it is so", "about 2|<sup>6</sup> it is so"))])
looks = [0]; look = D._find_on
def looked(*a): looks[0] += 1; return look(*a)
D._find_on = looked
for f, q, most in (("no formula", "not a word of it", 1), (math(mi("x")), "not a word of it", 1), (math(mi("x") + mo("=") + mi("y")), "not a word of it", 2), (math(mi("x") + mo("=") + mi("y")), "where x = y holds", 1), (math(mi("x") + mo("=") + mi("y")), "where x=y holds", 2), (math(LOG + mi("n")), "not a word of it", 2), (math(mn(2) + LOG + mi("n")), "not a word of it", 3), (math(mi("x") + mo("=") + mn(2) + LOG + mi("n")), "not a word of it", 6), (math(mi("x") + mo("=") + mn(2) + LOG + mi("n")), "where x = 2 log n holds", 1)):
    looks[0] = 0; D.find_quote(D.quoted(q), f"<p>and where {f} holds for it</p>"); case(f"a page is looked at once in each way that it is written: {q!r} on {re.sub('<[^<>]*>', ' ', f).split()}", looks[0] == most, looks[0])
D._find_on = look
c = check("a value of x/2 was seen in all of the patients", f"a value of {math('<mfrac><mi>x</mi><mn>2</mn></mfrac>')} was found in all of the patients")
case("the report shows that a formula stands there", c.verdict == "NOT_VERBATIM" and "a value of [formula] was found" in (c.near_miss or ""), c.near_miss)
rows("an ordinary <nobr>, and a class of another name", "VERBATIM", *[("a price of $5 in all", f"a price of <{t}><span class={c}>$5</span></{t}> in all, see math and katex-html") for t in ("nobr", "span") for c in ("price", '"math-price"', '"katex"', '"price" title="math"', '"price" title="katex-html"')])
rows("no formula: a word that begins like it, or one that is never closed", "VERBATIM", *[("a price of 5 in all", f"a price of {x} in all") for x in ("<mathx>5</mathx>", "<math>5", "5</math>", "<math>5</p>", "<math><math>5</math>", '<span class="katex-html"><span>5</span>', '<span class="katex-html"><span>5')])
rows("an index with nothing in it", "VERBATIM", *[("about 10 cells", f"about <math><msub><mn>10</mn>{x}</msub></math> cells") for x in ("<mrow></mrow>", "<mi> </mi>", "<mi/>")], ("about 10^6 cells", "about <math><msubsup><mn>10</mn><mrow></mrow><mn>6</mn></msubsup></math> cells"))
for x in ('<span class="katex-html"><span>5 cells. ', '<nobr><span class="math">5 cells. '):
    rows("a copy that is never closed, and whole ones after it", "VERBATIM", *[("about 10^6 cells", f"{x * n}So about {TEN6[k]} cells") for n in (1, 2, 5) for k in range(len(TEN6))])
rows("a word that only begins like a formula's name, or is no copy of one", "VERBATIM", ("a price of 5 and 6 in all", "a price of <mathx>5 <b>and</b> 6</mathx> in all"), *[("at last the mover of it", f"at last the {h} of it") for h in ("<nobr>mover</nobr>", '<nobr><span class="math-price">mover</span></nobr>', '<span class="katex-html-price">mover</span>',
     '<nobr><span class="x" title="math">mover</span></nobr>', '<span class="x" title="katex-html">mover</span>', '<nobr><span class="x-math">mover</span></nobr>', '<span class="x-katex-html">mover</span>')])
rows("in a formula: what is close about its signs, as it is typed", "VERBATIM", ("the n = 10,000 of", "the <math><mi>n</mi><mo>=</mo><mn>10</mn><mrow><mo>,</mo></mrow><mn>000</mn></math> of it"), ("the y = x^(n+1) of", "the <math><mi>y</mi><mo>=</mo><msup><mi>x</mi><mrow><mi>n</mi><mo>+</mo><mn>1</mn></mrow></msup></math> of it"),
     ("the y = sin(x) of", "the <math><mi>y</mi><mo>=</mo><mi>sin</mi><mo>⁡</mo><mo>(</mo><mi>x</mi><mo>)</mo></math> of it"), ("the xy of", "the <math><mi>x</mi> <mi>y</mi> </math> of it"), ("the z = xy of", "the <math><mi>z</mi> <mo>=</mo> <mi>x</mi>\n<mi>y</mi></math> of it"), ("where p<c holds", "where <math><mi>p</mi><mo>&lt;</mo><mi>c</mi></math> holds in it"), ("where p < c holds", "where <math><mi>p</mi><mo>&lt;</mo><mi>c</mi></math> holds in it"),
     ("a value n = ±5 of", "a value <math><mi>n</mi><mo>=</mo><mo>±</mo><mn>5</mn></math> of it"), ("a value n = ∓5 of", "a value <math><mi>n</mi><mo>=</mo><mo>∓</mo><mn>5</mn></math> of it"), ("a value n = +5 of", "a value <math><mi>n</mi><mo>=</mo><mo>+</mo><mn>5</mn></math> of it"), ("a value (±5, ±6) of", "a value <math><mo>(</mo><mo>±</mo><mn>5</mn><mo>,</mo><mo>±</mo><mn>6</mn><mo>)</mo></math> of it"), ("a value (+5) = x of", "a value <math><mo>(</mo><mo>+</mo><mn>5</mn><mo>)</mo><mo>=</mo><mi>x</mi></math> of it"),
     ("a value 5 of", "a value <math><msup><mi></mi><mi></mi></msup><mn>5</mn></math> of it"), ("a sum 5! of", "a sum <math><mn>5</mn><mo>!</mo></math> of it"), ("a rate 5% of", "a rate <math><mn>5</mn><mo>%</mo></math> of it"), ("a turn of 90° of", "a turn of <math><mn>90</mn><mo>°</mo></math> of it"), ("a turn of 90° of", "a turn of <math><msup><mn>90</mn><mo>∘</mo></msup></math> of it"))
N5 = "<math><mi>n</mi><mo>=</mo><mn>5</mn></math>"
rows("a power with a sign of its own, and one of nothing", "VERBATIM", ("the y = 2^-n of", "the <math><mi>y</mi><mo>=</mo><msup><mn>2</mn><mrow><mo>−</mo><mi>n</mi></mrow></msup></math> of it"), ("the y = 2^(-n) of", "the <math><mi>y</mi><mo>=</mo><msup><mn>2</mn><mrow><mo>−</mo><mi>n</mi></mrow></msup></math> of it"), ("the 210Po of", "the <math><msup><mrow></mrow><mn>210</mn></msup><mi>Po</mi></math> of it"), ("the ²¹⁰Po of", "the <math><msup><mrow></mrow><mn>210</mn></msup><mi>Po</mi></math> of it"))
rows("a power with a dash for its minus", "VERBATIM", *[(f"a rate of {q} in", f"a rate of <math><msup><mn>10</mn><mrow><mo>–</mo><mn>6</mn></mrow></msup></math> in it") for q in ("10^-6", "10^–6", "10⁻⁶", "$10^{-6}$")])
rows("is no range", "NOT_VERBATIM", *[(f"a rate of {q} in", f"a rate of <math><msup><mn>10</mn><mrow><mo>–</mo><mn>6</mn></mrow></msup></math> in it") for q in ("10-6", "10–6")], note=NUMBER)
rows("a formula's signs with spaces or with none, and a doubt beside it", "UNVERIFIABLE", *[(f"where {q} and 2019 was", f"where {N5} and 2019<sup>3</sup> was the case") for q in ("n = 5", "n=5")], note=DOUBT)
rows("a minus sign of a formula's number is not left out", "UNVERIFIABLE", *[("5 of it", f"a change of <math><mo>{s}</mo><mn>5</mn></math> of it") for s in "−-"], note=TIED)
SPAN = '<span class="katex"><span class="katex-html" aria-hidden="true"><span class="base"><span class="strut" style="height:1.04em;"></span><span class="mord {0}"><span class="vlist-t vlist-t2"><span class="vlist-r"><span class="vlist" style="height:0.9em;"><span style="top:-3em;"><span class="pstrut"></span><span class="mord">2</span></span></span></span></span></span></span></span></span>'
rows("KaTeX's copy of a root, an accent, a sum or a line over it, with no MathML", "UNVERIFIABLE", *[("a value of 2 was found in it", f"a value of {SPAN.format(k)} was found in it") for k in ("sqrt", "accent", "mop op-limits", "overline")], note=UNREAD)
HALF = "<math><mfrac><mi>x</mi><mn>2</mn></mfrac></math>"
rows("over a formula: a name of a function is no word", "UNVERIFIABLE", *[(f"a value of {q} was found", f"a value of {HALF} was found") for q in ("min(x)", "min x", "max x", "sqrt x", "sqrt(x)", "lim x", "exp x", "ln x")], ("in all of x/2 a z", f"in all of {HALF} a z"), ("a value of x/2 it is so", f"a value of {HALF} it is so"), ("it goes from x/2 to y/3 in all", f"it goes from {HALF} to {HALF} in all"), ("it goes from " + "x+" * 38 + "1 to y/3 in all", f"it goes from {HALF} to {HALF} in all"), note=UNREAD)
rows("but another word is, and what is there is the page's", "NOT_VERBATIM", *[(f"a value of {q} was found", f"a value of {HALF} was found") for q in ("sink", "sinks", "logs", "minimum")], ("a value of was found in it", f"a value of {HALF} was found in it"), ("a value ofwas found in it", f"a value of {HALF} was found in it"), ("a value of () was found in it", f"a value of ({HALF}) was found in it"), ("in 123456789 b", f"in {HALF} b"), ("in 1234 of", f"in {HALF} of"), ("a 12345678 b", f"a {HALF} b"), ("a/2 b/3 c/4 d/5 e/6 a", f"{HALF} b {HALF} a"), ("it goes from " + "x+" * 45 + "1 to y/3 in all", f"it goes from {HALF} to {HALF} in all"))
# ---------------------------------------------------------------- what a page says of itself comes after its text
SELF = ['<meta name="description" content="{}">', '<meta content="{}" property="og:description">', '<meta name="twitter:description" content="{}">', '<meta property="og:title" content="{}">', "<title>{}</title>", "<TITLE lang=en>{}</TITLE >", "<svg><title>{}</title></svg>"]
rows("a power that its description or title sets flat", "NOT_VERBATIM", *[(q, f"{tag.format('We gave ' + flat + ' cells per dose')} we gave 10<sup>6</sup> cells per dose") for tag in SELF for q, flat in (("gave 106 cells per", "106"), ("gave 10 cells per", "10"), ("we gave 106 cells per dose", "106"))], note=NUMBER)
rows("nor where its figures end a longer number of the text", "NOT_VERBATIM", *[("106 cells per dose", f"{tag.format('We gave 106 cells per dose')} we gave 10<sup>6</sup> cells per dose, not 5106 cells per dose") for tag in SELF], note=NUMBER)
rows("and the power itself", "VERBATIM", *[("we gave 10^6 cells", f"{tag.format('We gave 106 cells per dose')} we gave 10<sup>6</sup> cells per dose") for tag in SELF])
rows("words that only they have", "VERBATIM", *[(q, f"{tag.format(told)} and nothing of the sort") for tag in SELF for q, told in (("the 10 best ways", "The 10 best ways to do it"), ("about 10^6 cells", "with about 10⁶ cells &amp; more"), ("cells & more", "with about 10⁶ cells &amp; more"))])
rows("and that its text has with a note", "VERBATIM", *[("in 2019 it grew", f"{tag.format('In 2019 it grew')} in 2019<sup>3</sup> it grew") for tag in SELF])
rows("a note in the text is told as one, whatever they say", "VERBATIM", *[("in nations it grew", f"{tag.format('In nations it grew')} in nations<sup>3</sup> it grew") for tag in SELF], note=MARKS)
rows("a word of theirs cut short", "NOT_VERBATIM", *[("effective in most", f"{tag.format('Ineffective in most cases')} and nothing of the sort") for tag in SELF], note=INSIDE)
rows("or at its hyphen", "UNVERIFIABLE", *[("effective in most", f"{tag.format('Cost-effective in most cases')} and nothing of the sort") for tag in SELF], note=TIED)
rows("whole in one of the two", "VERBATIM", *[("effective in most", f"{tag.format('Effective in most cases')} it is {w}effective in most cases") for tag in SELF for w in ("in", "cost-")])
case("its title and its text are two in what the report shows", D.find_quote("nothing here", "<title>one of them</title>two cells")[1] == "one of them two cells", D.find_quote("nothing here", "<title>one of them</title>two cells")[1])
rows("a title with tags in it", "VERBATIM", *[(q, f"<title>{told}</title> and nothing of the sort") for q, told in (("the E. coli genome", "The <i>E. coli</i> genome"), ("about 10^6 cells", "About 10<sup>6</sup> cells"), ("a <b> tag", "What a &lt;b&gt; tag is"), ("cells & more", "10<b>6</b> cells &amp; more"))])
rows("and its power is one", "NOT_VERBATIM", *[(q, "<title>We gave 10<sup>6</sup> cells per dose</title> and nothing of the sort") for q in ("we gave 106 cells", "we gave 10 cells")], note=NUMBER)
rows("a drawing's title is not in the sentence round it", "VERBATIM", ("read more of it now", 'read more <svg><title>an arrow</title><path d="M0"/></svg>of it now'), ("a title that never", "<title>a title that never ends"))
# ---------------------------------------------------------------- copied sign by sign, and a minus raised alone
COPIES = ("x½²", "2⁺5", "Ca2⁺influx", "O2⁻is", "a₂⁻c", "χ²₁", "σ²₂", "R²₂ and", "10²₁", "10⁻6", "5⁻6", "2⁻n", "2⁻n-fold", "b)²⁻c", "1⁻−3", "½²", "²₂", "x₁²", "½⁺²", "2⁺⁺", "1 2⁺a")
rows("what is copied sign by sign", "VERBATIM", *[(f"we found {s} in it", f"we found {s} in it") for s in COPIES], *[(f"we found {s}", f"we found {s} in it") for s in COPIES], *[(f"{s} in it", f"we found {s} in it") for s in COPIES if s != "1 2⁺a"])
rows("in a source of several lines, and with its signs by name", "VERBATIM", ("we found x½² of it", "we found x½²\n   of it"), ("we found x½² \n of it", "we found x½² of it"), ("we found x½² of it", "we found x&frac12;&sup2; of it"), ("a term x½² <b> of it", "a term x½² &lt;b&gt; of it"), ("a term x½² & y of it", "a term x½² &amp; y of it"))
rows("the page's text says it otherwise, and its data in characters", "VERBATIM", ("we found 2⁺5 in it", '<script type="application/ld+json">{"abstract": "we found 2⁺5 in it"}</script>we found 2<sup>+5</sup> in it'))
rows("and is cut nowhere", "UNVERIFIABLE", ("1 of it", "a rate of 5 s⁻1 of it"), ("a rate of 5 s", "a rate of 5 s⁻1 of it"), ("we found 1⁺a", "we found 1⁺a−3 in it"), ("5⁺c in it", "we found b-5⁺c in it"), note=TIED)
rows("nor inside a number", "NOT_VERBATIM", ("we found b5⁺2", "we found b5⁺25 in it"), note=INSIDE)
rows("nor before its last figure", "NOT_VERBATIM", ("we found x½²", "we found x½²³ in it"), note=NUMBER)
rows("and is no copy of another", "NOT_VERBATIM", ("we found 2⁺5 in it", "we found 2+5 in it"), ("we found 10⁻6 in it", "we found 10-6 in it"), ("we found 10⁻6 in it", "we found 10⁻65 in it"), ("we found χ²₁ in it", "we found χ²₂ in it"), ("we found χ²₁ in it", "we found χ21 in it"), note=NUMBER)
rows("nor of one with another power", "NOT_VERBATIM", ("we found x½² in it", "we found x½³ in it"))
rows("χ²₁ in characters has an index", "VERBATIM", *[(f"with {q} = 5 in", "with χ²₁ = 5 in <b>all</b>") for q in ("χ²₁", "χ^2_1", "$\\chi^2_1$", "$\\chi^{2}_{1}$", "χ<sup>2</sup><sub>1</sub>")])
rows("and is no χ21", "NOT_VERBATIM", ("with χ21 = 5 in", "with χ²₁ = 5 in all"), ("with 1021 = 5 in", "with 10²₁ = 5 in all"), note=NUMBER)
RAISED_ALONE = [(b, e, f"{b}{m}{e}") for b, e in (("10", "6"), ("5", "6"), ("2", "n"), ("10", "n")) for m in ("⁻", "<sup>−</sup>", "<sup>-</sup>", "<sup>–</sup>", "<b>⁻</b>")]
rows("a minus raised alone before a figure or a letter", "NOT_VERBATIM", *[(f"a dose of {b}{m}{e} in it", f"a dose of {p} in it") for b, e, p in RAISED_ALONE for m in "-–−"], note=NUMBER)
rows("is a power's", "VERBATIM", *[(f"a dose of {q.format(b, e)} in it", f"a dose of {p} in it") for b, e, p in RAISED_ALONE for q in ("{}^-{}", "{}^{{-{}}}", "${}^{{-{}}}$", "{}⁻{}", "{}<sup>-{}</sup>")])
rows("but a name's is its own", "VERBATIM", *[(f"the {q} of it", f"the {p} of it") for p, q in (("CD4⁻T cells", "CD4-T cells"), ("CD4<sup>−</sup>T cells", "CD4-T cells"), ("CD4⁻ cells", "CD4- cells"), ("NO<sub>3</sub><sup>−</sup>N", "NO3-N"), ("O<sub>2</sub><sup>−</sup>is", "O2-is"), ("NO<sub>3</sub><sup>−</sup><sup>12</sup>", "NO3-12"), ("CD4<sup>−</sup><sub>6</sub>", "CD4-6"), ("a <b>2⁻n-fold</b> rise", "a 2⁻n-fold rise"))])
IN_TWO = [(u, e, f"{u}{m}<sup>{e}</sup>") for u in ("5 μmol L", "5 cm", "a rate of 5 s", "the factor e", "the ion Cl") for m in ("<sup>−</sup>", "<sup>-</sup>", "⁻", "<sup><i>–</i></sup>") for e in ("1", "12", "2.5", "x", "kt", "1,2")]
rows("a minus and what is raised after it, each in a tag of its own", "VERBATIM", *[(f"{u}{q} of it in all", f"so {p} of it in all") for u, e, p in IN_TWO for q in (f"-{e}", f"−{e}")])
rows("and a quotation begins between the two", "UNVERIFIABLE", *[(f"{e} of it in all", f"so {p} of it in all") for u, e, p in IN_TWO], note=TIED)
rows("but a note's mark stands apart", "VERBATIM", *[(f"{e} of it in all", f"so the ion Cl<sup>−</sup>{m} of it in all") for e, m in (("6", '<sup><a href="#n6">6</a></sup>'), ("6", '<sup class="reference">6</sup>'), ("a", "<sup>a</sup>"), ("* some", "<sup>*</sup> some"))])
rows("and a gene's two alleles are a pair of signs", "VERBATIM", *[(q, f"so all p53<sup>−</sup>{m} mice of it") for m in ("<sup>/</sup><sup>−</sup>", "<sup>/−</sup>") for q in ("so all p53-/- mice", "so all p53⁻/⁻ mice", "mice of it")])

# ---------------------------------------------------------------- a PDF: no markup, and spaces that say nothing
def in_pdf(quote, text):
    D.pdf_text = lambda body: text
    served(b"%PDF-1.4 x", "application/pdf", None)
    c = D.check_citation(D.Citation("t", "https://example.test/p.pdf", quote, "claim", 1))
    return c.verdict, c.unreadable or ""
FOUND, CUT, NOTHING = ("VERBATIM", ""), "inside a longer word or number, or with a note mark set flat", "quote not found"
for quote, text, want in [
    ("so $\\alpha_2$ rose", "and so α² rose in all", LEVEL), ("so $\\alpha^2$ rose", "and so α² rose in all", FOUND),
    ("the growth of it was -5% in spring", "for the gro wth of it was — 5% in spring", TIED), ("the growth of it was — 5% in spring", "for the gro wth of it was -5% in spring", TIED), ("the growth of it was -5% in spring", "for the gro wth of it was −5% in spring", FOUND),
    ("the growth of it was -5% in spring", "for the gro wth of it was — 5% in spring, and the gro wth of it was -5% in spring after that", FOUND),      # one of the two places
    ("the number of 449 501 of them rose", "so the num ber of 449\v501 of them rose", FOUND), ("the number of 449\v501 of them rose", "so the num ber of 449 501 of them rose", FOUND), ("of 449\v501 of them it rose by −5% in all", "so of 449 501 of th em it rose by −5% in all", FOUND), ("of 449\v501 of them it rose by −5% in all", "so of 449 501 of th em it rose by — 5% in all", TIED),
    ("and more words", "Some words — and more words ...", FOUND), ("—", "Some words — and more words ...", NOTHING), ("no such words", "Some words — and more words ...", NOTHING),
    ("generative models of speech", "the gen erative mod els of speech were", FOUND), ("generative models of speech", "the generativemodels ofspeech were", FOUND),
    ("a town of 300,000 people in all", "a town of 300,0 00 people in all", FOUND), ("the whole of the text", "the whole of the text", FOUND),
    ("abcde fghij klmno pqrst", "an abc de fghij klmno pqrst.", FOUND), ("abcde fghij klmno pqrs", "an abc de fghij klmno pqrs.", NOTHING),      # twenty letters, and nineteen
    ("a very long run of words on vitamin B", "a very longrun of words on vitamin B12 in all", CUT),
    ("effective in most patients", "it was cost-effective in most patients", CUT), ("effective in most patients", "it was cost-effective in mostpatients", CUT), ("a dose of 10", "a dose of 10–20 units", CUT), ("a dose of 5", "a dose of 5  ~  10 units", CUT), ("a dose of 5", "a dose of 5  ~ 10 units", CUT), ("a dose of 5", "a dose of 5 ~  10 units", CUT), ("5 million in the whole of it", "a sum of $ 5 million in thewhole of it", FOUND), ("it fell to -5", "it fell to – 52 in all", CUT),
    ("for cooperation in", "for coo\u00adperation in all", FOUND), ("a dose of 10", "a dose of 10\u200b2 units", CUT), ("a cost-effective drug", "a cost–effective drug", FOUND), ("cost-effective in most patients", "it was cost‑effective in mostpatients", FOUND),
    ("effective in most patients", "it was effective in most patients.", FOUND), ("effective in most patients", "it was ineffective in most patients.", CUT),
    ("effective in most patients", "it was ineffective in mostpatients.", CUT), ("effective in most patients", "it was effective in mostpatientssince", CUT),
    ("effective in most patients", "it was ineffective in mostpatients, but effective inmost patients over sixty", FOUND),
    ("effective in most patients", "ineffective in most patients, but effective in most patients over sixty", FOUND),
    ("effective in most patients", "ineffective in most patients, but effective inmost patients over sixty", FOUND), ("a short one", "is a short oneself", CUT),
    *[(f"the value of {q} rose", f"Then the value of {p} rose in all", want) for up, qs in ((1, ("$R^2$", "R²", "R<sup>2</sup>", "R^2")), (0, ("$R_2$", "R₂", "R<sub>2</sub>", "R_{2}"))) for q in qs for p, want in (("R²", FOUND if up else LEVEL), ("R₂", LEVEL if up else FOUND), ("R2", FOUND))], ("the value of R2 rose", "Then the value of R² rose in all", FOUND), ("the value of $R_2$ fell", "Then the value of R² rose in all", NOTHING), ("Then the value of $R_2$ rose in all of the men and of no women", "Then the value of R² rose in all of the men and of all women", NOTHING), ("$R_2$ rose", "R² rose, and maxR₂ rose", LEVEL), ("rose $R_2$", "R₂ rose in roseR₂a, and it rose R²", LEVEL),
    ("infected with *E. coli* in", "infected with E. coli in most", FOUND), ("a dose of **10**", "a dose of 102 units", CUT), ("infected with *E. coli* in", "infected with none in most", NOTHING), ("a dose of *10* units", "a dose of *10* units", FOUND),
    ("5 `b` was", "so 15 `b` was, and 5 b was in it", FOUND), ("5 $n=3$ was", "so 15 n=3 was, and 5 n = 3 was in it", FOUND), ("5 $n=3$ was", "so 15 n = 3 was, and 5 n=3 was in it", FOUND), ("5 `b` was", "so 15 `b` was, and 15 b was in it", CUT),      # as it is typed, with a formula's spaces, and without: the reading that is there whole counts
    ("sold in 35 countries", "sold in 35 countries1, all of them", CUT), ("a dose of 10", "a dose of 102 units", CUT), ("a dose of 10", "a dose of 10 units", FOUND),
    ("a dose of 10<sup>6</sup> units", "a dose of 10^6 units", FOUND), ("a dose of **10<sup>6</sup>** units", "a dose of 10^6 units", FOUND), ("a dose of *10<sup>6</sup>* units", "a dose of *10^6* units", FOUND), ("a dose of 10<sup>6</sup> units", "a dose of 106 units", NOTHING), ("a dose of 5<sup>th</sup> units", "a dose of 5th units", FOUND),
    *[(f"in all {q} people", f"in all {x} people", NOTHING) for q, x in (("15", "¹5"), ("25", "²5"), ("35", "³5"), ("05", "⁰5"), ("95", "⁹5"), ("15", "①5"), ("1.5", "¹.5"), ("11/2", "¹½"), ("1 250", "¹250"), ("10^5", "¹⁰5"), ("log105", "log₁₀5"), ("log10.5", "log₁₀.5"), ("log101/2", "log₁₀½"), ("x12", "x₁²"),
                                                                             ("501", "5⁰₁"), ("511", "5¹₁"), ("521", "5²₁"), ("531", "5³₁"), ("591", "5⁹₁"), ("106", "10⁶"), ("51", "5①"), ("52", "5₂"), ("31/2", "3½"), ("3^1/2", "3¹⁄₂"), ("x12", "x¹₂"), ("x22", "x²₂"), ("x32", "x³₂"), ("x02", "x⁰₂"), ("x42", "x⁴₂"), ("x92", "x⁹₂"))],
    *[(f"in all {q} people", f"in all {x} people", FOUND) for q, x in (("3 1/2", "3½"), ("3 1/2", "3¹⁄₂"), ("3 1/2", "3¹/₂"), ("log10 5", "log₁₀5"), ("10^6", "10⁶"), ("10^6", "10 ⁶"), ("3^-6", "3 ⁻⁶"), ("3^-6", "3  ⁻⁶"), ("10^6", "10  ⁶"), ("10^6", "10\n⁶"), ("¹5", "¹5"), ("①5", "①5"), ("10 14C", "10 ¹⁴C"))]]:
    verdict, said = in_pdf(quote, text)
    case(f"in a PDF, {quote!r} on {text!r}", (verdict, said) == want if want == FOUND else verdict == "UNVERIFIABLE" and want in said, (verdict, said))

# ---------------------------------------------------------------- archived copies are read the same way
for want, q in [("as set", "generative models of speech"), (None, "erative models of speech"), (None, "generative model of it"), (None, "no such words"), ("as set", "generative *models* of speech"), (None, "generative *model* of it"), ("as set", "and $R^2$ too"), ("level", "and $R_2$ too")]:
    D.pdf_text = lambda body: "the generative mod els of speech, a non-generative model of it, and R² too"
    got = D._quote_in(D.Fetched(200, b"%PDF-1.4 x", "application/pdf", None), q)
    case(f"an archived PDF, {q!r}: {want}", got == want, got)
def archived(q, html_):
    return D._quote_in(D.Fetched(200, f"<p>{html_}</p>".encode(), "text/html", "utf-8"), q)
for want, q, page in [(None, "a total of about 106 cells", "a total of about 10<sup>6</sup> cells"), (None, "effective in most patients", "it was ineffective in most patients"),
                      (None, "—", "a — b"), (None, "words that are nowhere", "other words"), ("as set", "the company said so", "the company said so"), ("as set", "the *company* said so", "the company said so"), (None, "the *company* said no", "the company said so"),
                      ("marks", "the company said so", "the company<sup>2</sup> said so"), ("notes", "the company said so", 'the company<sup class="note">2</sup> said so'),
                      ("unclear", "in 2019 the firm grew", "in 2019<sup>3</sup> the firm grew"), ("joined", "a very long run of words indeed", "a verylong run of words indeed"),
                      ("tied", "effective in most patients", "it was cost-effective in most patients")]:
    case(f"an archived copy, {q!r} on {page!r}: {want}", archived(q, page) == want, archived(q, page))
c = check("about 10<sup>9</sup> cells in all", "about 10<sup>6</sup> cells in all")
D.wayback_snapshots = lambda url, timeout=90: [("20200101000000", url)]
D.fetch_page = lambda url, timeout=30, retries=2: D.Fetched(200, b"<title>T</title><p>about 10<sup>9</sup> cells in all</p>", "text/html", "utf-8", final_url=url)
D.check_archive(c)
case("a quotation written with <sup> is looked for in the archive too", c.verdict == "ARCHIVED_ONLY", (c.verdict, c.archive_note))
case("and nothing is said to be in doubt", "in doubt" not in c.archive_note, c.archive_note)
def from_archive(quote, live, then, stamp):    # a stamp of its own: dissent keeps the copies it has read
    c = check(quote, live)
    D.wayback_snapshots = lambda url, timeout=90: [(stamp, url)]
    D.fetch_page = lambda url, timeout=30, retries=2: D.Fetched(200, then, "text/html", "utf-8", final_url=url)
    return D.check_archive(c)
c = from_archive("in 2019 the firm grew", "nothing of the sort", b"<title>T</title><p>in 2019<sup>3</sup> the firm grew</p>", "20200102000000")
case("a doubtful find in the archive says so", c.verdict == "ARCHIVED_ONLY" and c.archive_note.endswith(f"(in doubt: {D._SAID['unclear']})"), (c.verdict, c.archive_note))
for n, (how, then) in enumerate([("tied", b"it was cost-effective in most patients"), ("joined", b"it was <em>in</em>effective in most patients"), ("level", b"it was H<sub>2</sub> effective in most patients")]):
    c = from_archive("H^2 " * (how == "level") + "effective in most patients", "nothing of the sort", b"<title>T</title><p>" + then + b"</p>", f"2020010400000{n}")
    case(f"and why: {how}", c.verdict == "ARCHIVED_ONLY" and c.archive_note.endswith(f"(in doubt: {D._SAID[how]})"), (c.verdict, c.archive_note))
c = from_archive("effective in most patients", "nothing of the sort", b"<title>T</title><p>it was ineffective in most patients</p>", "20200103000000")
case("a longer word in the archive is no evidence", c.verdict == "NOT_VERBATIM" and "quote in none" in c.archive_note, (c.verdict, c.archive_note))

# ---------------------------------------------------------------- what is printed
def out(c):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = D.report([c], [], use_color=False)
    return code, buf.getvalue()
code, text = out(check("about 106 cells in all", "about 10<sup>6</sup> cells in all"))
case("the report says a number was changed, and fails the run", code == 1 and "!! the words are on the page, but a number is not the same there" in text
     and "does NOT appear" not in text and "10^6" in text, text)
code, text = out(check("the company said on Monday", "the company<sup>2</sup> said on Monday"))
case("the report says what was left out, and passes", code == 0 and "note  : found once what looks like a note mark is left out" in text, text)
code, text = out(check("in 2019 the firm grew", "in 2019<sup>3</sup> the firm grew"))
case("the report of a doubt is no accusation", code == 0 and "NOT an accusation" in text and "it may be a note mark" in text, text)
code, text = out(check("effective in most patients", "it was ineffective in most patients"))
case("the report shows the longer word, and fails the run", code == 1 and "!! the words are on the page only inside a longer word or number" in text
     and "it was ineffective in most patients" in text and "does NOT appear" not in text, text)
code, text = out(check("words that are nowhere", "about 10<sup>6</sup> cells"))
case("an invented quotation is reported as before", code == 1 and "!! quoted text does NOT appear on the page" in text, text)
case("the note is in the JSON", D.citation_json(check("in all 106", "in all 10⁶"))["text_note"].startswith("the words are on the page"))
case("and absent when there is nothing to say", "text_note" not in D.citation_json(check("in all 106", "in all 106")))

NEAR = ["wordy", "eight", "seven", "three", "forty", "fifty", "sixty", "ninth"]; FAR = (" and so on" * 20).join(NEAR)
for k in range(len(NEAR)): case(f"the page's words that are shown are the same in each run: {NEAR[k]!r} comes first", NEAR[k] in (D.best_window(FAR, " ".join(NEAR[k:] + NEAR[:k])) or "") and D.best_window(FAR, " ".join(NEAR[k:] + NEAR[:k])).count("and so on") > 8, D.best_window(FAR, " ".join(NEAR[k:] + NEAR[:k])))
case("and the longest comes before them", "longest" in D.best_window(FAR + " and so on" * 20 + " longest", " ".join(NEAR) + " longest"), D.best_window(FAR + " and so on" * 20 + " longest", " ".join(NEAR) + " longest"))
# ---------------------------------------------------------------- the same page again: raised letters, code in an attribute, a script that names a formula
def same(title, *pairs):
    """Two ways for a page to say one thing: a quotation must get the same answer on both."""
    for quote, page, other in pairs:
        a, b = (check(quote, x) for x in (page, other))
        case(f"{title}: {quote!r} on {page!r} and on {other!r}", (a.verdict, a.text_note, a.unreadable) == (b.verdict, b.text_note, b.unreadable), (a.verdict, b.verdict, a.text_note or a.unreadable, b.text_note or b.unreadable))
RAISED_LETTERS = {"k": "ᵏ", "n": "ⁿ", "m": "ᵐ", "a": "ᵃ", "b": "ᵇ", "N": "ᴺ", "T": "ᵀ", "x": "ˣ", "th": "ᵗʰ", "n+1": "ⁿ⁺¹", "k+1": "ᵏ⁺¹"}
same("a letter raised by its character, or by <sup>", *[(q.format(b=b, x=x), f"about {b}<sup>{x}</sup> cells", f"about {b}{c} cells") for x, c in RAISED_LETTERS.items() for b in ("2", "10", "x", "US", "the bank", "5 m/s", "(1 + r)") for q in ("about {b}{x} cells", "about {b}^{x} cells", "about {b} cells", "about {b}")
                                                          if not (x == "n+1" and b in ("x", "US", "the bank", "5 m/s", "(1 + r)")) and not (x == "k+1" and not b.isdigit())])
rows("a letter raised by its character", "NOT_VERBATIM", *[(q, f"about 2{c} cells") for x, c in RAISED_LETTERS.items() if x not in ("th", "a", "b", "m") for q in (f"about 2{x} cells",)], ("about 10^10 of it", "about 10<sup>10ᵏ</sup> of it"), note=NUMBER)
rows("a letter raised by its character in a power, a power of that power", "VERBATIM", *[(f"about {q} of it", f"about {b}<sup>{b}{c}</sup> of it") for b in ("10", "2") for x, c in (("k", "ᵏ"), ("n", "ⁿ"), ("N", "ᴺ")) for q in (f"{b}^{b}^{x}", f"{b}^({b}^{x})")])
rows("which is no letter beside it", "NOT_VERBATIM", *[(f"about {q} of it", f"about {b}<sup>{b}{c}</sup> of it") for b in ("10", "2") for x, c in (("k", "ᵏ"), ("n", "ⁿ"), ("N", "ᴺ")) for q in (f"{b}^{b}{x}", f"{b}^({b}{x})", f"{b}^{b}")], note=NUMBER)
rows("one that a number can have beside it: 5 minutes, or the 2nd in Spanish", "UNVERIFIABLE", ("about 2m cells", "about 2ᵐ cells"), ("about 2b cells", "about 2ᵇ cells"), note=RAISED)
rows("a quotation with a raised letter in it", "VERBATIM", *[(f"about {b}{c} cells", f"about {b}<sup>{x}</sup> cells") for x, c in RAISED_LETTERS.items() for b in ("2", "10", "x", "(1 + r)")])
# Every letter that Unicode has raised, but the three of an ordinal (2ᵃ, 2ᵉ, 2ᵒ), a trade mark's, and the reading marks of kanbun.
for c in map(chr, range(0x80, 0x20000)):
    plain = unicodedata.normalize("NFKC", c)
    if unicodedata.decomposition(c).startswith("<super>") and plain.isalpha() and plain.lower() not in ("a", "e", "o", "sm", "tm", "mc", "md", "mr") and not 0x3190 <= ord(c) < 0x31a0:
        got = D.find_written(f"about 2{plain} cells", f"about 2{c} cells")[0]
        case(f"a raised letter is no letter on the line: U+{ord(c):04X} {plain!r}", got not in D._FOUND, got)
rows("an ordinal", "VERBATIM", ("the 2a of May", "the 2ᵃ of May"), ("the 1st of May", "the 1ˢᵗ of May"), ("the 2nd of May", "the 2ⁿᵈ of May"), ("the 5th of May", "the 5ᵗʰ of May"), ("the 1ˢᵗ of May", "the 1st of May"))
SPAN6 = [('style="vertical-align: super"', x) for x in ('style="vertical-align&#58; super"', 'style="vertical-align: s&#117;per"', 'style="vertical&#x2d;align: super"', 'style="vertical-align: super&#59;"')] + [('class="sup"', x) for x in ('class="su&#112;"', 'class="&#115;up"', 'class="&#x73;&#x75;&#x70;"')]
same("an attribute with a letter in code", *[(q, f"about 10<span {a}>6</span> cells", f"about 10<span {b}>6</span> cells") for a, b in SPAN6 for q in ("about 106 cells", "about 10^6 cells", "about 10 cells")])
rows("and so its number is not set flat", "NOT_VERBATIM", *[("about 106 cells", f"about 10<span {b}>6</span> cells") for _, b in SPAN6], note=NUMBER)
rows("a link to a note, its address in code", "VERBATIM", ("about 20 cells", 'about 20<a href="&#35;fn1">1</a> cells'), ("about 20 cells", 'about 20<a href="#f&#110;1">1</a> cells'), note=NOTES)
rows("a page that shows the code of a figure, and not the figure", "NOT_VERBATIM", *[(q, f"about 10&amp;{x} cells") for x in ("#54;", "#054;", "#x36;", "#X36;", "#54") for q in ("about 106 cells", "about 10 cells")])
rows("whichever figure it is", "NOT_VERBATIM", *[(f"about 1{k} cells", f"about 1&amp;#{code} cells") for k in range(10) for code in (f"{48 + k};", f"00{48 + k};", f"x{0x30 + k:x};", f"X00{0x30 + k:x};", f"x{0x30 + k:x}")])
rows("a letter's code that a feed has escaped twice is that letter", "VERBATIM", ("in București", "in Bucure&amp;#537;ti"), ("the Ξ particle", "the &amp;#x39e; particle"), ("the Α particle", "the &amp;#x391; particle"), ("the café", "the caf&amp;eacute;"))
rows("as it shows it", "VERBATIM", *[(f"about 10&{x} cells", f"about 10&amp;{x} cells") for x in ("#54;", "#x36;")], ("about 106 cells", "about 10&#54; cells"), ("about 106 cells", "about 10&#x36; cells"))
UNSEEN = ["<script>var a = '<math>';</script>", "<!-- <math> -->", "<style>/* <math> */</style>", "<noscript><math></noscript>", "<script>'<span class=\"katex-html\">'</script>", "<!-- <nobr><span class=math> -->", "<SCRIPT>'<math>'</SCRIPT >", "<!-- <math><mn>5</mn></math> -->", "<style>/* <span class=\"katex-html\"> */</style>", "<noscript><span class=\"katex-html\"></noscript>", "<style>/* <nobr><span class=math> */</style>", "<noscript><nobr><span class=math></noscript>"]
rows("a script or a comment that names a formula opens none", "VERBATIM", *[(q, f"{x}It was strong in most cases") for x in UNSEEN for q in ("strong in most", "It was strong in most cases")], *[("strong in most", f"It was strong in most cases{x}") for x in ("<script>'<math>'", "<!-- <math>", "<style><math>")])
SIX = "about <math><msup><mn>10</mn><mn>6</mn></msup></math> cells"
OWN = ("title-bar", "style-guide", "script-note", "noscript-x", "math-box", "math-field", "styled", "titled", "title.x", "title:x", "maths")
rows("an element whose name begins like one of these is another", "VERBATIM", *[("about 10^6 cells", f"so <{x}>{p}</{x}> of it{y} in all") for x in OWN for p in (SIX, "about 10<sup>6</sup> cells") for y in ("", "</style>", "</script>", "</title>", "</noscript>", "</math>")])
rows("and what it holds is no other number", "NOT_VERBATIM", *[("about 106 cells", f"so <{x}>{p}</{x}> of it{y} in all") for x in OWN for p in (SIX, "about 10<sup>6</sup> cells") for y in ("", "</style>", "</script>", "</title>", "</noscript>", "</math>")], note=NUMBER)
rows("nor is a script at its end", "VERBATIM", *[("about 10^6 cells", f"<{x}>'</{x}{y}><math>'</{x}{z}>{SIX}") for x in ("script", "style", "noscript") for y in ("-note", "s", ".x") for z in ("", " ", "/", "\n", " a=1")])
rows("nor with a formula's end after it", "VERBATIM", *[("It was strong in most cases", f"<{x}>'</{x}{y}><math>'</{x}{z}>It was strong in most cases</math>") for x in ("script", "style", "noscript") for y in ("-note", "s", ".x") for z in ("", " ", "/")], *[("It was strong in most cases", f"<{x}{y}>'<math>'</{x}{z}>It was strong in most cases</math>") for x in ("script", "style", "noscript") for y in ("", " ", "\n", "/", " a='1'") for z in ("", " ", "/")])
rows("and what it holds is not on the page", "NOT_VERBATIM", *[("hidden words of it", f"<{x}{w}>'</{x}{y}>hidden words of it'</{x}> and more") for x in ("script", "style", "noscript") for w in ("", " ", "/") for y in ("-note", "s", ".x")])
rows("a copy with <math-box> beside it, which is no MathML", "VERBATIM", *[("a value n of it", f'a value <span class="katex-html"><span>n</span></span>{s}<{x}> of it</{x}>') for x in ("math-box", "maths", "math.x") for s in ("", " ")])
rows("its name ends at a space, a line or a slash", "VERBATIM", *[("about 10^6 cells", f"<script{y}>'<math>'</script{z}>{SIX}") for y in ("", " ", "\n", "/", " a='1'") for z in ("", " ", "\n", "/")], *[("about 10^6 cells", SIX.replace("<math>", f"<math{y}>").replace("</math>", f"</math{z}>")) for y in ("", " ", "\n", " a='1'") for z in ("", " ", "\n")])
STRAY = ("</math>", "</span> <math><mn>5</mn></math>", "</nobr> <math><mn>5</mn></math>")
rows("nor with a closing tag after it that closes nothing", "VERBATIM", *[(q, f"{x}It was strong in most cases{y}") for x in UNSEEN for y in STRAY for q in ("strong in most", "It was strong in most cases")])
for x in ("<math>", '<span class="katex-html">', "<nobr><span class=math>"):
    for y in ("", *STRAY):
        for name in ("title", "TITLE"):
            served(f"<html><head><{name}>The {x} element</{name}></head><body>{FILLER}<p>It was strong in most cases{y} of it</p></body></html>".encode())
            c = D.check_citation(D.Citation("third_party_analysis", "https://example.test/p", "It was strong in most cases", "claim", 1))
            case(f"a title that names {x} opens none, before {y!r}, <{name}>", c.verdict == "VERBATIM" and not c.text_note, (c.verdict, c.text_note, c.unreadable))
rows("and the formula after it is read", "VERBATIM", *[("about 10^6 cells", x + SIX) for x in UNSEEN], ("about 10^6 cells", SIX.replace("<msup>", "<!-- </math> --><msup>")))
rows("as it is", "NOT_VERBATIM", *[("about 106 cells", x + SIX) for x in UNSEEN], ("about 106 cells", SIX.replace("<msup>", "<!-- </math> --><msup>")), note=NUMBER)
for want, quote, note in (("VERBATIM", "about 10^6 cells", None), ("NOT_VERBATIM", "about 106 cells", NUMBER)):
    rows("a comment that ends where it begins hides nothing", want, *[(quote, x + SIX + y) for x in ("<!-->", "<!--->") for y in ("<!-- x -->", "-->", "")], note=note)
TALL = ["10<sup>10 <sup>100</sup></sup>", "10<sup>10<sup> 100 </sup></sup>", "10<sup>10\n<sup>100</sup>\n</sup>", "10<sup><i>10 </i><sup>100</sup></sup>", "10<sup><i>10</i> <sup>100</sup></sup>", "10<sup> 10 <sup>100</sup></sup>", "10<sup>10 <b> </b><sup>100</sup></sup>", "10<sup>10 <b> </b><i> </i><sup>100</sup></sup>"]
rows("a power of a power, with spaces in it", "VERBATIM", *[(f"about {q} of it", f"about {x} of it") for x in TALL for q in ("10^10^100", "10^(10^100)")])
rows("is neither of the two", "NOT_VERBATIM", *[(f"about {q} of it", f"about {x} of it") for x in TALL for q in ("10^10", "10^10100", "1010^100")], note=NUMBER)
rows("nor a number after the first", "NOT_VERBATIM", *[(f"about {q} of it", f"about {x} of it") for x in TALL for q in ("10^10 100", "10 10 100")])
rows("a word that is raised, and another raised beside it", "VERBATIM", *[(f"so {q} of it", f"so mice<sup>{w} <sup>{x}</sup></sup> of it") for w in ("Trp53", "Lep", "the word") for x in ("fl", "2") for q in (f"mice^{w} {x}", f"mice^({w} {x})")])
rows("only the space right before it goes", "VERBATIM", *[(f"so {q} of it", f"so 10<sup>the word <{t}>{b}</{t}><sup>{x}</sup></sup> of it") for t in "bi" for b in ("10", "n") for x in ("2", "k", "100") for q in (f"10^(the word {b}^{x})", f"10^the word {b}^{x}")])
rows("a sum in brackets, raised, with a sum raised on it", "VERBATIM", *[(f"so {q} of it", f"so {b}<sup>(1 + r)<sup>{x}</sup></sup> of it") for b in ("10", "e") for x in ("n+1", "-6") for q in (f"{b}^((1 + r)^({x}))", f"{b}^((1 + r)^{{{x}}})", f"{b}^{{(1 + r)^{{{x}}}}}")])
rows("whose own brackets are needed", "UNVERIFIABLE", *[(f"so {q} of it", f"so {b}<sup>(1 + r)<sup>n+1</sup></sup> of it") for b in ("10", "e") for q in (f"{b}^((1 + r)^n+1)", f"{b}^{{(1 + r)^n+1}}", f"{b}^((1 + r)n+1)")], note=RAISED)
EMPTY = [f"10<sup>10{x * n}<sup>2</sup></sup>" for x in ("<sup></sup>", "<sub></sub>", "<sup> </sup>", "<sub><!-- x --></sub>") for n in (1, 5)]
rows("raised pieces with nothing in them, before one that has", "VERBATIM", *[(f"about {q} of it", f"about {x} of it") for x in EMPTY for q in ("10^10^2", "10^(10^2)")])
rows("and the last one counts", "NOT_VERBATIM", *[(f"about {q} of it", f"about {x} of it") for x in EMPTY for q in ("10^102", "10^10", "10102")], note=NUMBER)
TYPED = [("2", "k+1", "2ᵏ⁺¹"), ("2", "k-1", "2ᵏ⁻¹"), ("2", "n+k", "2ⁿ⁺ᵏ"), ("10", "k+m", "10ᵏ⁺ᵐ"), ("x", "a+b", "xᵃ⁺ᵇ"), ("2", "N+1", "2ᴺ⁺¹"), ("2", "2k+1", "2²ᵏ⁺¹")]
rows("a sum in raised letters, as the page has it and as it is typed", "VERBATIM", *[(f"about {q} of it", f"about {x} of it") for b, e, x in TYPED for q in (x, f"{b}^({e})", f"{b}^{{{e}}}", f"{b}<sup>{e}</sup>")], *[(f"about {x} of it", f"about {b}<sup>{e}</sup> of it") for b, e, x in TYPED])
rows("without its brackets", "UNVERIFIABLE", *[(f"about {b}^{e} of it", f"about {x} of it") for b, e, x in TYPED], note=RAISED)
rows("on the line", "NOT_VERBATIM", *[(f"about {b}{e} of it", f"about {x} of it") for b, e, x in TYPED if b.isdigit()], note=NUMBER)
PIECES = [(b, one + two, f"{b}<sup>{one}</sup><sup>{two}</sup>") for b in ("x", "(1 + r)", "10") for one, two in (("1", "-2n"), ("1", "+2n"), ("1", "/2n"), ("12", "-10k"), ("1", "-n"))]
rows("one and minus 2n, raised in two pieces", "VERBATIM", *[(f"about {b}^({w}) of it", f"about {x} of it") for b, w, x in PIECES])
rows("which is a sum, and so has its brackets", "UNVERIFIABLE", *[(f"about {b}^{w} of it", f"about {x} of it") for b, w, x in PIECES], note=RAISED)
LOW = [(x, f"10<sup>10{gap}<sub>{x}</sub></sup>") for gap in ("", " ", " <b> </b>", "<b></b>", "<b> </b>") for x in ("2", "k")]
rows("a figure lowered in a power, whatever stands before it", "VERBATIM", *[(f"about 10^10_{x} of it", f"about {h} of it") for x, h in LOW])
rows("and that power is no other number", "NOT_VERBATIM", *[(f"about {q} of it", f"about {h} of it") for x, h in LOW for q in ("10^10" + x, "10^10", "1010_" + x)], note=NUMBER)
rows("a power, and a sum raised beside it", "UNVERIFIABLE", *[(f"about {q} of it", f"about 2<sup>2</sup><sup>{s}1</sup> of it") for s in "+-/" for q in (f"2^2{s}1",)], note=RAISED)
rows("which is one power", "VERBATIM", *[(f"about 2^(2{s}1) of it", f"about 2<sup>2</sup><sup>{s}1</sup> of it") for s in "+-/"])
rows("whatever sign it begins with", "VERBATIM", *[("about 2^(2-1) of it", f"about 2<sup>2</sup><sup>{s}1</sup> of it") for s in "−–‐‒"])
rows("a figure raised after a word, and a sign and a figure raised beside it", "VERBATIM", ("the bank of it", "the bank<sup>2</sup><sup>-1</sup> of it"), note=MARKS)
rows("and the first alone is not the whole", "NOT_VERBATIM", *[(f"about {q} of it", f"about 2<sup>2</sup><sup>{s}1</sup> of it") for s in "+-/" for q in ("2^2", f"22{s}1", "2") if (s, q) != ("-", "2")], note=NUMBER)
rows("a unit goes on after a bracket", "UNVERIFIABLE", *[("a dose of 5 mg", f"a dose of 5 mg{x} in all") for x in ("/(kg·d)", "/[kg]", "·(kg·d)", "/(kg)", "·[kg]")], *[("d in all", f"a rate {x}d in all") for x in ("(a/b)/", "[a/b]/", "(a)·", "[a]·")], note=TIED)
rows("a letter raised after a bracket or a function may be its power", "UNVERIFIABLE", *[(f"so {b} it", f"so {b}<sup>a</sup> it") for b in ("(1 + r)", "(x − y)", "(n = 5)", "sin", "cos", "log", "ln", "exp", "max", "arctan", "sinh")], *[(f"so {b} it", f"so {b}<sup>{x}</sup> it") for b, x in (("2", "md"), ("X", "sm"), ("x", "md"))], note=DOUBT)
rows("and after a word is a mark", "VERBATIM", *[(f"so {b} it", f"so {b}<sup>a</sup> it") for b in ("(then)", "sine", "logs", "maxima", "the bog")], *[(f"so {b} it", f"so {b}<sup>{x}</sup> it") for b, x in (("X", "SM"), ("X", "TM"), ("Acme", "sm"), ("Acme", "md"))], note=MARKS)
rows("a power in brackets", "VERBATIM", *[(f"about 10^{s}{n} of it", f"about 10<sup>({s}{n})</sup> of it") for s in "-−+–" for n in ("6", "12", "123", "2019", "183800")], ("about 10^(-6) of it", "about 10<sup>-6</sup> of it"), ("about 10^(-12) of it", "about 10<sup>(-12)</sup> of it"), ("about 10^(-183800) of it", "about 10<sup>(-183800)</sup> of it"))
rows("set flat", "NOT_VERBATIM", *[(f"about 10{s}{n} of it", f"about 10<sup>({s}{n})</sup> of it") for s in "-+" for n in ("6", "12", "123", "2019")], *[("about 10 of it", f"about 10<sup>(-{n})</sup> of it") for n in ("6", "12", "123", "2019")], note=NUMBER)
rows("a fraction raised in two pieces keeps its brackets", "VERBATIM", *[(f"so {q} of it", f"so x<sup>{a}</sup><sup>{b}</sup> of it") for a, b in (("1", "/2"), ("1/", "2"), ("12", "/13")) for q in (f"x^({a}{b})", f"x^{{{a}{b}}}")], ("so x^2.5 of it", "so x<sup>2</sup><sup>.5</sup> of it"))
rows("and without them nobody can say", "UNVERIFIABLE", *[(f"so {q} of it", f"so x<sup>{a}</sup><sup>{b}</sup> of it") for a, b in (("1", "/2"), ("1/", "2"), ("12", "/13")) for q in (f"x^{a}{b}", f"x{a}{b}")], note=RAISED)
SAYS = '<meta name="description" content="Cells grow in the dark, about 10"><meta property="og:description" content="6 cells in most cases">'
for want, quote in (("VERBATIM", "grow in the dark"), ("VERBATIM", "in the dark, about 10"), ("VERBATIM", "6 cells in most cases"), ("NOT_VERBATIM", "about 10 6 cells"), ("NOT_VERBATIM", "about 106 cells"), ("NOT_VERBATIM", "the dark, about 10 6 cells in")):
    c = check(quote, "other words", SAYS); case(f"a page's title and its descriptions are apart: {quote!r}", c.verdict == want and "\ufdd1" not in repr(D.citation_json(c)), (c.verdict, c.near_miss))
case("and nothing of that is seen in the page's text", "\ufdd1" not in D.strip_markup(f"<title>T</title>{SAYS}<p>words</p>"), D.strip_markup(f"<title>T</title>{SAYS}<p>words</p>"))
for words, want in ((FILLER, "NOT_VERBATIM"), ("<p>Just a moment... Checking your browser before you go on.</p>", "UNVERIFIABLE"), ("", "UNVERIFIABLE")):
    for quote, page in (("effective in most patients", "it was ineffective in most patients"), ("about 106 cells", "about 10<sup>6</sup> cells")):
        served(f"<html><head><title>{'T' if words == FILLER else 'Just a moment...'}</title></head><body>{words}<p>{page}</p></body></html>".encode()); D._fetch_once = lambda *a: D.Fetched(None, err="no network")
        c = D.check_citation(D.Citation("t", "https://example.test/p", quote, "claim", 1)); case(f"a page that says little of its own accuses nobody: {quote!r}, {len(words)} characters", c.verdict == want, (c.verdict, c.unreadable, c.text_note))
for mark in ("*", "1", "^6", "a", "†", "[1]", "6"):
    for tag in ("sup", "sub", "sup class=note"):
        got = D.find_written("cells of it", f"<{tag}>{mark}</{tag[:3]}>cells of it were counted")[0]; case(f"a text that begins with a mark is read: {mark!r} in <{tag}>", got in (*D._FOUND, *D._DOUBTS), got)
        case(f"and it has no other words: {mark!r} in <{tag}>", D.find_written("cells of them", f"<{tag}>{mark}</{tag[:3]}>cells of it were counted")[0] is None)

ONES = [c for c in map(chr, range(0x2b0, 0x1f000)) if re.match(f"[{D._UP}]", c) and re.fullmatch(r"[^\W\d_]", unicodedata.normalize("NFKC", c))]
rows("2 to a raised letter and one", "VERBATIM", *[(f"about {q} of it", f"about {h} of it") for c in ONES for n in [unicodedata.normalize("NFKC", c)] for q, h in ((f"2^({n}+1)", f"2{c}⁺¹"), (f"2{c}⁺¹", f"2<sup>{n}+1</sup>"))])
rows("a quotation with raised letters", "VERBATIM", *[(f"about {q} of it", f"about {h} of it") for q, h in (("2ᵏᵐ(x)", "2<sup>km</sup>(x)"), ("12ʰ", "12<sup>h</sup>"), ("5ʰ", "5<sup>h</sup>"), ("2ᵏ", "2<sup>k</sup>"), ("1.5ᵏ", "1.5<sup>k</sup>"), ("1ˢᵗ", "1<sup>st</sup>"), ("10⁶ᵏ", "10<sup>6k</sup>"), ("xᵏ", "x<sup>k</sup>"))])
rows("a sum of figures in two pieces", "VERBATIM", *[(f"about {q} of it", f"about {h} of it") for q, h in (("2^(3/4)", "2<sup>(3</sup><sup>/4)</sup>"), ("2^(3/4)", "2<sup>3</sup><sup>/4</sup>"), ("2^(3-4)", "2<sup>3</sup><sup>-4</sup>"), ("2^(3-4)", "2<sup>3</sup><sup>–4</sup>"), ("2^(3+4)", "2<sup>3</sup><sup>+4</sup>"))])
rows("but no figure and a sign", "NOT_VERBATIM", ("about 10-6 of it", "about 10<sup>*</sup><sup>-6</sup> of it"), ("about 10^6 of it", "about 10<sup>*</sup><sup>-6</sup> of it"), note=NUMBER)
rows("a star between the two is left out", "VERBATIM", *[(f"about 10{typed} of it", "about 10<sup>*</sup><sup>-6</sup> of it") for typed in ("^-6", "⁻⁶")], note=MARKS)
rows("a trade mark after a word of two letters is one", "VERBATIM", *[("in the US of it", f"in the US<sup>{x}</sup> of it") for x in ("md", "tm", "mc")], note=MARKS)
rows("a comment that is shut at once", "VERBATIM", *[("about 10^6 cells", f"about {c}<math><msup><mn>10</mn><mn>6</mn></msup></math><!-- x --> cells of it") for c in ("<!-->", "<!--->", "<!-- x -->")])
# ---------------------------------------------------------------- a sign raised on a name
# Foxp3⁺ and p53⁻/⁻ are names and 0⁺ is a limit: no power is in them, so ^ and the raised character are one with the sign set flat
SIGNED_NAMES = ("CD4", "CD103", "Foxp3", "Sox2", "PD-1", "Ki-67", "F4/80", "Kv1.3", "100", "10", "2", "0", "1/2", "H-2")
def signed(name, sign, up): return [f"{name}{sign}", f"{name}{up}", f"{name}^{sign}", f"{name}^{{{sign}}}", f"{name}^({sign})", f"{name}$^{{{sign}}}$", f"{name}<sup>{sign}</sup>"] + ([f"{name}$^{sign}$"] if len(sign) == 1 else [])
rows("a sign raised on a name or a number is that sign, however it is typed", "VERBATIM", *[(f"some {q} cells", f"found some {name}<sup>{s}</sup> cells in it") for name in SIGNED_NAMES for s, up in (("+", "⁺"), ("−", "⁻"), ("-", "⁻"), ("+/−", "⁺/⁻"), ("−/−", "⁻/⁻"), ("+/+", "⁺/⁺")) for q in signed(name, s, up)],
     *[(f"some 5{q} levels", f"found some 5<sup>*</sup> levels in it") for q in ("*", "^*", "^{*}", "^(*)")])
rows("whatever ends it", "VERBATIM", *[(f"some {q}{after} x", f"found some Foxp3<sup>{s}</sup>{after} x in it") for s, up in (("+", "⁺"), ("−", "⁻")) for q in ("Foxp3^" + s, "Foxp3" + up) for after in (",", ";", ":", "!", "?", ")", "]", '"', "/Oct4", "-type", ".")], ("some Foxp3^+", "found some Foxp3<sup>+</sup>"))
rows("a number may, after a space", "VERBATIM", *[(f"some {n}{q} 5 days", f"found some {n}<sup>−</sup> 5 days in it") for n in ("CD4", "Foxp3", "0") for q in ("^-", "⁻", "-", "^{-}")], ("from 10^- to 10^+ of", "was from 10<sup>−</sup> to 10<sup>+</sup> of it"))
rows("a letter may follow it", "VERBATIM", *[(f"some {q} cells", f"found some {p} cells in it") for q, p in (("CD4⁺T", "CD4<sup>+</sup>T"), ("CD4⁻T", "CD4<sup>−</sup>T"), ("CD19⁺B220⁻", "CD19<sup>+</sup>B220<sup>−</sup>"), ("Lin⁻Sca-1⁻c-Kit⁺", "Lin<sup>−</sup>Sca-1<sup>−</sup>c-Kit<sup>+</sup>"),
     ("CD4^+CD25^+Foxp3^+", "CD4<sup>+</sup>CD25<sup>+</sup>Foxp3<sup>+</sup>"), ("CD4⁺CD25⁺Foxp3⁺", "CD4<sup>+</sup>CD25<sup>+</sup>Foxp3<sup>+</sup>"), ("CD4⁻cells and", "CD4<sup>−</sup>cells and"), ("CD4^{+}T", "CD4<sup>+</sup>T"), ("CD4$^{+}$T", "CD4<sup>+</sup>T"))])
rows("and the other sign is not it, nor none", "NOT_VERBATIM", *[(f"some {q} cells", f"found some {name}<sup>{s}</sup> cells in it") for name in ("Foxp3", "PD-1", "0") for s, other, up in (("+", "-", "⁻"), ("−", "+", "⁺")) for q in signed(name, other, up)[:4]],
     *[("some p53^-/- mice", f"some p53<sup>{s}</sup> mice in it") for s in ("+/−", "+/+")], ("some p53⁺/⁻ mice", "some p53<sup>−/−</sup> mice in it"), ("some Foxp3 cells", "found some Foxp3<sup>+</sup> cells in it"))
# and who stops right before the sign has cut the name: CD4⁻ cells are not CD4
NAMED = [(name, page) for name in ("CD4", "Foxp3", "PD-1", "0", "Cl", "[Cl]", "NO<sub>3</sub>") for page in (f"{name}<sup>−</sup>", f"{name}<sup>-</sup>", f"{name}<sup>–</sup>", f"{name}⁻", f"{name}<sup>+</sup>", f"{name}⁺", f"{name}<sup>−/−</sup>", f"{name}⁻/⁻", f"{name}<sup>+/−</sup>")]
rows("a name cut from its raised sign", "UNVERIFIABLE", *[("they were " + D.normalize(D.strip_markup(name)), f"for they were {page}{after}") for name, page in NAMED for after in (" and small", ".", ", and small", ") and small")], note=TIED)
rows("what follows the sign is whole", "VERBATIM", *[(q, f"for the {page} cells were small") for name, page in NAMED for q in ("cells were small",)], *[(f"the {name}{sign}", f"for the {name}{raised} cells were small") for name in ("CD4", "Cl") for sign, raised in (("-", "<sup>−</sup>"), ("−", "⁻"), ("+", "<sup>+</sup>"), ("⁻", "<sup>–</sup>"))])
rows("a pair and a charge in tags of their own", "VERBATIM", *[(f"mice in p53{q} and", "mice in p53<sup>−</sup>/<sup>−</sup> and so on") for q in ("-/-", "⁻/⁻", "^-/-")], *[(f"of {q} in it", "some of SO<sub>4</sub><sup>2</sup><sup>−</sup> in it") for q in ("SO42-", "SO4^2-", "SO₄²⁻", "$SO_4^{2-}$")],
     *[(f"of {q} in it", "some of Hg<sub>2</sub><sup>2+</sup> in it") for q in ("Hg22+", "Hg2^2+", "Hg₂²⁺")], ("of CD4-T cells", "some of CD4<sup>−</sup>T cells"), ("of CD4⁻T cells", "some of CD4<sup>−</sup>T cells"), ("T cells were", "some CD4<sup>−</sup>T cells were small"))
rows("and cut there", "UNVERIFIABLE", ("mice in p53", "mice in p53<sup>−</sup>/<sup>−</sup> and so on"), ("mice in p53-", "mice in p53<sup>−</sup>/<sup>−</sup> and so on"), ("some of SO42", "some of SO<sub>4</sub><sup>2</sup><sup>−</sup> in it"), ("some of Hg22", "some of Hg<sub>2</sub><sup>2+</sup> in it"), ("some CD4", "some CD4<sup>−</sup>T cells"), note=TIED)
A_ROOT = "<math><msqrt><mi>y</mi></msqrt></math>"; OBJECT = "\ufffc"             # what a copy may hold in place of a picture
rows("a character that stands for a picture is one like others", "VERBATIM", (f"value of {OBJECT} was", f"the value of {OBJECT} was found"), ("found today", f"the value {OBJECT} found today"))
rows("and is no formula that cannot be read", "UNVERIFIABLE", (f"value of {OBJECT} was found", f"the value of {A_ROOT} was found today"), note="holds more than powers and indices")
rows("nor is it there where it is not", "NOT_VERBATIM", (f"value of {OBJECT} was found", "the value of y was found today"), ("value of y was found", f"the value of {OBJECT} was found today"))
rows("a number beside a formula that cannot be read may be a part of it", "UNVERIFIABLE", ("the value 5", f"the value 5{A_ROOT} was found"), ("5 was found", f"the value {A_ROOT}5 was found"), note=TIED)
for c in "\ufdd0\ufdd1\ufdd2\ufdd3\ufdd4\ufdd5\ufdd6\ufdd7\ufdd8\ufdef\ufffe\uffff":                          # a program's own characters: _HIGH, _APART, _LONE …
    own = f"a character that is no text, U+{ord(c):04X}"
    rows(f"{own}: parts no word", "NOT_VERBATIM", ("effective in most of them", f"it was in{c}effective in most of them"), ("a dose of 10", f"a dose of 10{c}2 mg of it"), note=INSIDE)
    rows(f"{own}: is not read", "VERBATIM", ("it was ineffective in most", f"it was in{c}effective in most of them"), (f"it was in{c}effective in most", "it was ineffective in most of them"), ("a dose of 102 mg", f"a dose of 10{c}2 mg of it"))
    rows(f"{own}: makes no power of a sum", "UNVERIFIABLE", (f"so 2^n{c}+1 is", "so 2<sup>n+1</sup> is odd"), note=SUM)
rows("one sign of a pair is not the pair", "UNVERIFIABLE", *[(f"in p53{q}", f"mice in p53{page} and so on") for page in ("<sup>−/−</sup>", "⁻/⁻", "-/-", "<sup>−/+</sup>", "⁻/⁺") for q in ("⁻", "-", "^-")], *[(f"in p53{q}", f"mice in p53{page} and so on") for page in ("<sup>+/−</sup>", "⁺/⁻", "+/-") for q in ("⁺", "+")], note=TIED)
rows("nor is it with more after it", "NOT_VERBATIM", *[(f"in p53{q} and", f"mice in p53{page} and so on") for page in ("<sup>−/−</sup>", "⁻/⁻") for q in ("⁻", "-", "")])
rows("a charge cut from its minus", "UNVERIFIABLE", *[(f"a solution of {q}", f"it is a solution of {page}{after}") for q, page in (("SO42", "SO<sub>4</sub><sup>2−</sup>"), ("SO42", "SO<sub>4</sub><sup>2-</sup>"), ("SO42", "SO₄²⁻"), ("SO42", "SO4^2-"), ("(SO4)2", "(SO<sub>4</sub>)<sup>2−</sup>"), ("O2", "O<sup>2−</sup>"), ("O²", "O²⁻"), ("O2", "O<sup>2–</sup>")) for after in (" and water", ".", ", and water")], note=TIED)
rows("a dash after a word is no raised minus", "VERBATIM", *[("they were small", f"for they were small{dash}and so on") for dash in (" - ", " – ", "—", "- ", " −")], ("in 2019", "it was in 2019 - and so on"))
# but a sign with something raised after it is part of a power
rows("a sign before a raised figure or letter is no sign alone", "VERBATIM", *[(f"about {q} of it", f"was about {p} of it all") for p, qs in (("10<sup>−6</sup>", ("10⁻⁶", "10⁻ ⁶", "10⁻6", "10^-6", "10^- 6", "10^{-6}")), ("2<sup>−n</sup>", ("2⁻ⁿ", "2⁻n", "2^-n", "2^{-n}")), ("2<sup>−k</sup>", ("2⁻ᵏ", "2^-k")), ("10<sup>−pH</sup>", ("10^-pH", "10^{-pH}")), ("5<sup>−n</sup>", ("5⁻ⁿ", "5⁻n", "5^-n")),
     ("10<sup>±n</sup>", ("10^±n", "10^{±n}", "10^(±n)", "$10^{\\pm n}$")), ("2<sup>∓k</sup>", ("2^∓k", "2^{∓k}")), ("10<sup>±pH</sup>", ("10^±pH", "10^{±pH}")), ("3 <sup>−6</sup>", ("3^-6", "3^{-6}", "3⁻⁶", "3 ⁻⁶", "3  ⁻⁶")), ("7 <sup>−k</sup>", ("7^-k", "7⁻ᵏ", "7 ⁻ᵏ")), ("x <sup>−n+1</sup>", ("x^{-n+1}", "x^(-n+1)")), ("5 m <sup>−2</sup>", ("5 m^-2", "5 m⁻²", "5 m-2", "5 m -2", "5 m ⁻²")), ("3 ⁶", ("3 ⁶",)), ("3 ⁻⁶", ("3^-6", "3⁻⁶", "3 ⁻⁶")), ("3 <sup>−</sup><sup>6</sup>", ("3^-6", "3⁻⁶")), ("7 <sup>–n</sup>", ("7^-n", "7⁻ⁿ", "7 ⁻ⁿ")), ("5 <sup>-.5</sup>", ("5^-.5", "5^{-.5}")),
     ("2<sup>−|S|</sup>", ("2^-|S|", "2^{-|S|}")), ("2<sup>−√n</sup>", ("2^-√n",)), ("2<sup>−∞</sup>", ("2^-∞", "2^{-∞}")), ("2<sup>∞</sup>", ("2^{∞}", "2^∞")), ("10<sup>−.5</sup>", ("10^-.5",)), ("2<sup>−(n+1)</sup>", ("2^{-(n+1)}",))) for q in qs])
rows("so none of these is set flat", "NOT_VERBATIM", *[(f"about {q} of it", f"was about {p} of it all") for q, p in (("10-6", "10<sup>−6</sup>"), ("10- 6", "10⁻⁶"), ("10^- 6", "10-6"), ("10⁻ ⁶", "10-6"), ("10⁻6", "10-6"), ("2-n", "2<sup>−n</sup>"), ("2⁻n", "2-n"), ("2∞", "2<sup>∞</sup>"),
     ("2^{∞}", "2∞"), ("10-.5", "10<sup>−.5</sup>"), ("10±n", "10<sup>±n</sup>"), ("2±k", "2<sup>±k</sup>"), ("2∓k", "2<sup>∓k</sup>"), ("3±a", "3<sup>±a</sup>"), ("10^±n", "10±n"), ("3-6", "3 <sup>−6</sup>"), ("3 -6", "3 <sup>−6</sup>"), ("3-6", "3 ⁻⁶"), ("7-n", "7 <sup>−n</sup>"), ("7-n", "7 ⁻ⁿ"), ("3 ⁻⁶", "3-6"))], note=NUMBER)
rows("but on the line these are what they say", "VERBATIM", *[(f"about {q} of it", f"was about {q} of it all") for q in ("10 ± n", "10±n", "2∓k", "3 -6", "3 –6", "5 - n")], ("in 2019 -5 of it", "was in 2019 -5 of it all"))
rows("a word with a sign, raised on a number: told flat it may be a name", "UNVERIFIABLE", ("about 10±pH of it", "was about 10<sup>±pH</sup> of it all"), ("about 2∓eV of it", "was about 2<sup>∓eV</sup> of it all"), note=RAISED)
rows("a sum raised after a space, told flat", "UNVERIFIABLE", ("found x −n+1 of it", "we found x <sup>−n+1</sup> of it"), ("found x-n+1 of it", "we found x <sup>−n+1</sup> of it"), note=RAISED)
rows("a sign alone after a space is no part of the word", "VERBATIM", ("found CD4", "we found CD4 <sup>−</sup> cells in it"), ("found CD4 - cells", "we found CD4 <sup>−</sup> cells in it"))
rows("a sign alone typed as a power, whatever ends it", "VERBATIM", *[(f"found PD-1^{c}{end} it", f"we found PD-1<sup>{c}</sup>{end} it was") for c in "+-*" for end in (". So", ", so", "; so", ": so", "! So", "? So", ") so", "] so", '" so', "/CD8 so", "-cells so")],
     ("found PD-1^{+}T in", "we found PD-1<sup>+</sup>T in it"), ("found 5^{†} in", "we found 5<sup>†</sup> in it"), ("found 5^{+}7 in", "we found 5<sup>+</sup>7 in it"))
rows("a figure or a letter with a sign, raised on a name that ends in a figure, is no power", "VERBATIM", *[(f"found {q} in", f"we found {p} in it") for p, qs in (("CD4<sup>+T</sup>", ("CD4+T", "CD4^+T", "CD4^{+T}", "CD4⁺T")), ("CD8<sup>+9</sup>", ("CD8+9", "CD8^+9")), ("p53<sup>−a</sup>", ("p53-a", "p53−a")), ("p53<sup>–a</sup>", ("p53-a", "p53^–a")), ("ERK2<sup>+T</sup>", ("ERK2+T",)), ("Fe3<sup>+2</sup>", ("Fe3+2", "Fe3⁺²")),
     ("Foxp3<sup>+9</sup>", ("Foxp3+9",)), ("SO<sub>4</sub><sup>-2</sup>", ("SO4-2", "SO4−2", "SO4^-2", "SO₄⁻²", "SO$_4^{-2}$")), ("PO4<sup>−3</sup>", ("PO4-3", "PO4⁻³")), ("Cr<sub>2</sub>O<sub>7</sub><sup>−2</sup>", ("Cr2O7-2", "Cr₂O₇⁻²")), ("5 g CO<sub>2</sub><sup>−1</sup>", ("5 g CO2-1", "5 g CO2^-1", "5 g CO₂⁻¹")), ("N2<sup>−4</sup>", ("N2-4",)),
     ("C60<sup>−1</sup>", ("C60-1",)), ("X2<sup>−1</sup>", ("X2-1",)), ("CD4⁺T", ("CD4^+T", "CD4$^+$T", "CD4^{+}T")), ("FLT3<sup>-ITD</sup>", ("FLT3-ITD", "FLT3^-ITD")), ("Sox2<sup>-GFP</sup>", ("Sox2-GFP",)))for q in qs])
rows("but on another word or a letter it may be one", "UNVERIFIABLE", *[(f"found {q} in", f"we found {p} in it") for q, p in (("PD-1+T", "PD-1<sup>+T</sup>"), ("IL-2+9", "IL-2<sup>+9</sup>"), ("k1-1", "k1<sup>−1</sup>"), ("n2-n", "n2<sup>−n</sup>"), ("N2-n", "N2<sup>−n</sup>"), ("CO2-5", "CO2<sup>−5</sup>"), ("CO2-12", "CO2<sup>−12</sup>"), ("Sox2+T", "Sox2<sup>+T</sup>"),
     ("Sox2+9", "Sox2<sup>+9</sup>"), ("M10-3", "M10<sup>−3</sup>"), ("log2-n", "log2<sup>−n</sup>"), ("log2-1", "log2<sup>−1</sup>"), ("it of10-6", "it of10<sup>−6</sup>"), ("with10-6", "with10<sup>−6</sup>"), ("the2-6", "the2<sup>−6</sup>"), ("Sox2N", "Sox2<sup>N</sup>"))], note=RAISED)
rows("and on a number it is one", "NOT_VERBATIM", *[(f"found {q} in", f"we found {p} in it") for q, p in (("N×2-n", "N×2<sup>−n</sup>"), ("N×2n", "N×2<sup>n</sup>"), ("N×10-6", "N×10<sup>−6</sup>"), ("N×5-3", "N×5<sup>−3</sup>"), ("5x10-6", "5x10<sup>−6</sup>"), ("5x2-3", "5x2<sup>−3</sup>"), ("5X2-3", "5X2<sup>−3</sup>"), ("(X10-6)", "(X10<sup>−6</sup>)"), ("x−2-n", "x−2<sup>−n</sup>"),
     ("CD49", "CD4<sup>9</sup>"), ("IL-29", "IL-2<sup>9</sup>"))], note=NUMBER)
rows("with a space too", "NOT_VERBATIM", ("found 10+ 6 in", "we found 10<sup>+ 6</sup> in it"))
rows("a sign and a space, raised or lowered", "VERBATIM", ("found Co-5+ a in", "we found Co-5<sup>+ a</sup> in it"), ("found x+ a in", "we found x<sub>+ a</sub> in it"), ("found 10^+6 in", "we found 10<sup>+ 6</sup> in it"), ("found 10^+.5 in", "we found 10<sup>+ .5</sup> in it"), ("found 10^-n in", "we found 10<sup>− n</sup> in it"))
rows("what is lowered after a figure is told on the line, but for a figure", "VERBATIM", *[(f"found {q} in", f"we found {p} in it") for q, p in (("VO2max(est)", "VO2<sub>max(est)</sub>"), ("k2f(x)", "k2<sub>f(x)</sub>"), ("k2∞", "k2<sub>∞</sub>"), ("C2-5", "C2<sub>-5</sub>"), ("C2−5", "C2<sub>−5</sub>"), ("5-1", "5₋₁"), ("5+", "5₊"), ("5n", "5ₙ"))])
rows("which is another number", "NOT_VERBATIM", *[(f"found {q} in", f"we found {p} in it") for q, p in (("52", "5<sub>2</sub>"), ("5.5", "5<sub>.5</sub>"), ("52", "5₂"))], note=NUMBER)
rows("and lowered it is a name", "VERBATIM", *[(f"found {b}{s} in it", f"we found {b}<sub>{s}</sub> in it") for b in ("VO2", "C3", "k2", "5", "10") for s in ("-max", "−max", "–eq", "+rho", "max", "-n")])
rows("nor of these", "NOT_VERBATIM", *[(f"about {q} of it", f"was about {p} of it all") for q, p in (("2-|S|", "2<sup>−|S|</sup>"), ("2-√n", "2<sup>−√n</sup>"), ("2-(n+1)", "2<sup>−(n+1)</sup>"))])
# a mutation, a genotype, a strain
rows("a name with figures in it, raised on a name, is a name", "VERBATIM", *[(f"some {q} mice", f"found some {name}<sup>{r}</sup> mice in it") for name, r in (("SOD1", "G93A"), ("Trp53", "R172H"), ("JAK2", "V617F"), ("H-2", "K1b"), ("Rosa26", "tdT2a")) for q in (f"{name}^{r}", f"{name}{r}", f"{name}^{{{r}}}", f"{name}^({r})", f"{name}$^{{{r}}}$")])
rows("and another is another", "NOT_VERBATIM", *[("some SOD1^G93A mice", f"found some SOD1<sup>{r}</sup> mice in it") for r in ("G93R", "G85A", "G37R")])
rows("nor is a letter with its number one, on a 2 or a 10", "NOT_VERBATIM", ("about 2k2 of it", "was about 2<sup>k2</sup> of it all"), ("about 10n1 of it", "was about 10<sup>n1</sup> of it all"), note=NUMBER)
rows("a formula in TeX inside the signs of Markdown", "VERBATIM", *[(f"about {s}$10^6${s} cells", f"was about <em>10<sup>6</sup></em> cells in all") for s in ("_", "__", "*", "**", "***")], *[(f"where {s}$n \\approx m${s}{end} so", f"and where <i>n ≈ m</i>{end} so it is") for s in ("_", "*") for end in ("", ",", ".")])
rows("a price before a formula in brackets is no formula", "VERBATIM", *[(f"rose by $5 million {a}$p < 0.05${b} in", f"it rose by $5 million {a}p &lt; 0.05{b} in all") for a, b in ("()", "[]")])

# ---------------------------------------------------------------- an allele on a gene's name, and a power on a product
ALLELES = (("Stat3", "f/f"), ("Stat3", "F/F"), ("Atg5", "Δ/Δ"), ("Atg5", "Δ/+"), ("Brca1", "Δ11/Δ11"), ("Brca1", "Δ11/+"), ("TAR", "Δ23-39"), ("TAR", "A48U/C49G/U50A"), ("BRAF", "V600E/K"), ("EGFR", "L858R/T790M"), ("Trp53", "R172H/R172H"), ("p53", "R172H/+"),
           ("p53", "f/f"), ("Kras", "LSL-G12D/+"), ("Lep", "ob/ob"), ("Lep", "ob/db"), ("Kit", "W/W-v"), ("Pten", "fl/Δ"), ("Nav1.7", "fl/fl"), ("IL-17", "fl/fl"), ("IL-17", "KO/KO"), ("IL-17", "null/WT"), ("Il2", "null/WT"), ("PD-1", "fl/−"), ("TDP-43", "Q331K/WT"), ("Mecp2", "−/y"), ("Mecp2", "null/y"),
           ("Ki-67", "high/low"), ("CD25", "hi/lo"), ("CD127", "lo/−"), ("pp60", "c-src"), ("gp91", "phox/y"), ("p21", "Cip1/Waf1"), ("p21", "Cip1/2"), ("Foxp3", "YFP-Cre"), ("Dnmt3a", "fl/fl"), ("miR-155", "fl/fl"), ("H-2", "b/b"), ("caspase-3", "fl/fl"), ("miR‑155", "fl/fl"), ("Stat3", "lnc/WT"), ("Stat3", "Cln/WT"), ("lnc13", "fl/Δ"))
rows("an allele is told as it stands on its gene's name", "VERBATIM", *[(f"the {q} mice were", f"then the {n}<sup>{a}</sup> mice were bred") for n, a in ALLELES for q in (f"{n}{a}", f"{n}{a.replace('−', '-')}", f"{n}<sup>{a}</sup>", f"{n}^({a})", f"{n}^{{{a}}}")],
     *[(f"the {n}^{a} mice were", f"then the {n}<sup>{a}</sup> mice were bred") for n, a in ALLELES if n in ("Lep", "Kras", "Pten", "TAR", "BRAF", "EGFR") and len(a) > 3], ("the CD8+Treg cells", "then the CD8<sup>+Treg</sup> cells were"), ("the FLT3-ITD cells", "then the FLT3<sup>−ITD</sup> cells were"), ("the FLT3^-ITD cells", "then the FLT3-ITD cells were"))
rows("nobody can say whether a letter is part of a name that ends in a number", "UNVERIFIABLE", *[(f"the {n}{a} cells were", f"then the {n}<sup>{a}</sup> cells were bred") for n, a in (("Cas9", "N"), ("HER2", "R"), ("Tn5", "L"), ("CD3", "ε/ζ"), ("IL-17", "A/F"), ("Cn2", "n"), ("H-2", "Kb/Db"), ("TCR", "α/β"), ("p53", "N"), ("IL-17", "N"), ("PD-1", "T"))],
     *[(f"the {n}^{a} cells were", f"then the {n}<sup>{a}</sup> cells were bred") for n, a in (("Atg5", "f/f"), ("Brca1", "Δ11/Δ11"), ("p53", "f/f"))], note=RAISED)
rows("after a letter and a number it is a power", "NOT_VERBATIM", *[(f"in O({n}{a}) steps", f"runs in O({n}<sup>{a}</sup>) steps or so") for n, a in (("n2", "n"), ("k2", "k"), ("n10", "n"), ("x2", "x"), ("p5", "n"))], note=NUMBER)
PRODUCTS = [(b, p) for b in ("n2", "mn2", "Cn2", "Cn", "ar", "Ae", "I0e", "3n2", "n10") for p in ("log n", "n log n", "nk+1", "kn−1", "kd/2", "−Ea/RT", "qV/kT", "log n/2", "sin x", "rank+1", "i(kx−t)")] + [("abc", "log n"), ("abc", "−Ea/RT"), ("size", "i(kx−t)"), ("log2", "nk/m"), ("log2", "KO/m"), ("max", "nk/m"), ("log10", "nk/m"), ("size", "kd/2"), ("Area", "nk+1"), ("size", "rank-1"), ("n2", "kn/n"), ("n2", "n/nk"), ("Ae", "E1T/k"), ("e", "−E12T/k"), ("e", "E12T/k"), ("(1 + r)", "E12T/k"), ("2", "E12T/k"), ("10", "E12T/k"), ("n2", "rank/m"), ("mn2", "rank/m"), ("p5", "nk/m")]
A_LETTER = [(b, p) for b, p in PRODUCTS if b[-1].isdigit() and (p[1] == "(" or p[1] in " /" and b in ("n2", "3n2", "n10"))]      # the first letter after the number is a power by itself
rows("a power on a product is not told flat", "UNVERIFIABLE", *[(f"so it is {b}{p} in all", f"and so it is {b}<sup>{p}</sup> in all") for b, p in PRODUCTS if (b, p) not in A_LETTER], note=SUM)
rows("nor one that begins with a letter alone", "NOT_VERBATIM", *[(f"so it is {b}{p} in all", f"and so it is {b}<sup>{p}</sup> in all") for b, p in A_LETTER], note=NUMBER)
rows("but with its brackets", "VERBATIM", *[(f"so it is {q} in all", f"and so it is {b}<sup>{p}</sup> in all") for b, p in PRODUCTS for q in (f"{b}^({p})", f"{b}^{{{p}}}", f"{b}<sup>{p}</sup>")])
LESS = (("10", "−pH"), ("10", "-pH"), ("10", "−pKa"), ("2", "−ΔΔCt"), ("2", "−λt"), ("n2", "−λt"), ("5 x10", "−pH"), ("5 × 10", "−pH"), ("log2", "−λt"), ("10", "+pH"), ("10", "–pH"))
rows("a word with a minus sign is a power of a number", "VERBATIM", *[(f"is about {q} in all", f"it is about {b}<sup>{p}</sup> in all") for b, p in LESS for q in (f"{b}^{p}", f"{b}^{p.replace('−', '-')}", f"{b}^({p})", f"{b}^{{{p}}}", f"{b}<sup>{p}</sup>")], ("is about 10⁻ᵖᴴ in all", "it is about 10<sup>−pH</sup> in all"))
rows("and is not told flat", "UNVERIFIABLE", *[(f"is about {b}{q} in all", f"it is about {b}<sup>{p}</sup> in all") for b, p in LESS for q in (p, p.replace("−", "-"))], ("is about 10^-pH in all", "it is about 10-pH in all"), note=SUM)
# ---------------------------------------------------------------- a formula as TeX has it
def tex(want, *pairs, note=None):
    """A formula typed in TeX, with the spaces of the source or without them, on a page that has it with spaces, without, and in italics."""
    for quote, page in pairs:
        for q in (quote, quote.replace("$", "\\(", 1).replace("$", "\\)", 1)):
            rows("in TeX", want, (f"where {q} holds", f"and where {page} holds for it"), note=note)
tex("VERBATIM", *[(q, p) for sign, char in (("\\leq", "≤"), ("\\geq", "≥"), ("\\neq", "≠"), ("\\ne", "≠"), ("\\le", "≤"), ("\\approx", "≈"), ("\\to", "→"), ("\\pm", "±"), ("\\cdot", "·"), ("\\times", "×"), ("\\in", "∈"), ("\\circ", "∘"), ("=", "="), ("<", "&lt;"), ("+", "+"), ("-", "−"))
                  for q in ((f"$x {sign} y$", f"$x{sign} y$") if sign[0] == "\\" else (f"$x {sign} y$", f"$x{sign}y$")) for p in (f"x {char} y", f"x{char}y", f"<i>x</i> {char} <i>y</i>")])
tex("VERBATIM", *[(q, p) for q, p in (("$n = -5$", "n = −5"), ("$n=-5$", "n = -5"), ("$n = -5$", "n=−5"), ("$10^{-6}$", "10<sup>−6</sup>"), ("$3 \\times 10^6$", "3 × 10<sup>6</sup>"), ("$3\\times10^{6}$", "3 x 10<sup>6</sup>"), ("$2^{n+1}$", "2<sup>n+1</sup>"), ("$2^{n + 1}$", "2<sup>n+1</sup>"), ("$2^{n+1}$", "2<sup>n + 1</sup>"),
    ("$|x|^{n+1}$", "|x|<sup>n+1</sup>"), ("$2^{2^n}+1$", "2<sup>2<sup>n</sup></sup>+1"), ("$2^{2^n}+1$", "2<sup>2<sup>n</sup></sup> + 1"), ("$[a, b]$", "[a, b]"), ("$|x|$", "|x|"), ("$\\partial f$", "∂f"), ("$\\forall x$", "∀x"), ("$\\exists x$", "∃x"), ("$\\neg p$", "¬p"), ("$\\infty$", "∞"), ("$x \\to \\infty$", "x → ∞"), ("$<5$", "&lt; 5"), ("$\\geq 5$", "≥5"), ("$\\pm 5$", "±5"), ("$-x$", "−x"),
    ("$a_1, \\ldots, a_n$", "a<sub>1</sub>, …, a<sub>n</sub>"), ("$a_1, \\dots, a_n$", "a<sub>1</sub>, ..., a<sub>n</sub>"), ("$x^{(i+1)}$", "x<sup>(i+1)</sup>"), ("$x^{(i+1)}$", "x<sup>(i + 1)</sup>"), ("$\\left(x+1\\right)$", "(x + 1)"), ("$\\left( x+1 \\right)$", "( x + 1 )"), ("$a \\quad b$", "a b"), ("$p \\land q$", "p ∧ q"), ("$p \\lor q$", "p ∨ q"),
    ("$O(n \\log n)$", "O(n log n)"), ("$O(n\\log n)$", "O(<i>n</i> log <i>n</i>)"), ("$\\log_2 n$", "log<sub>2</sub> n"), ("$2\\log n$", "2 log n"), ("$(a+b)\\log n$", "(a + b) log n"), ("$\\sin\\theta$", "sin θ"), ("$\\sin(x)$", "sin(x)"), ("$\\max(a, b)$", "max(a, b)"), ("$2^{\\log n}$", "2<sup>log n</sup>"), ("$e^{-x}$", "e<sup>−x</sup>"), ("$\\min_i x$", "min<sub>i</sub> x"), ("$\\exp(-x)$", "exp(−x)"))])
OPERATORS = "=<>+*−±∓×÷·∈∉∋∖∗∘∝∧∨∩∪∼≃≅≈≍≠≡≢≣≤≥≦≧≨≩≪≫≲≳⊂⊃⊄⊅⊆⊇⊕⊗⊢⊥⊨⋅⋆←↑→↔⇐⇒⇔⇿⟵⟶⟹⟺⟿"
tex("VERBATIM", *[(q, p.replace("<", "&lt;").replace(">", "&gt;")) for c in OPERATORS for q, p in ((f"$x{c}y$", f"x {c} y"), (f"$x {c} y$", f"x{c}y"), (f"$x{c} y$", f"x {c} y"))])
FUNCTIONS = "sin cos tan sinh cosh tanh arcsin arccos arctan cot sec csc log ln lg exp lim max min sup inf det dim ker deg gcd arg Pr".split()
tex("VERBATIM", *[(q, p) for f in FUNCTIONS for q, p in ((f"$a\\{f} x$", f"a {f} x"), (f"$2\\{f} x$", f"2 {f} x"), (f"$(a)\\{f}\\theta$", f"(a) {f} θ"), (f"$\\{f}(x)$", f"{f}(x)"), (f"$x^{{a}}\\{f} x$", f"x<sup>a</sup> {f} x"))])
tex("VERBATIM", *[(q, p) for q, p in (("$x \\star y$", "x ⋆ y"), ("$x \\gets y$", "x ← y"), ("$a + \\cdots + b$", "a + ⋯ + b"), ("$a \\qquad b$", "a b"), ("$\\maxima$", "\\maxima"), ("$-5$", "−5"), ("$+5$", "+5"), ("$±5$", "±5"), ("$∓5$", "∓5"), ("$−5$", "−5"), ("$(-5)$", "(−5)"), ("$[-5]$", "[−5]"), ("$x, -5$", "x, −5"), ("$x,-5$", "x,−5"), ("$x_+$", "x<sub>+</sub>"), ("$x_-$", "x<sub>−</sub>"), ("$x_*$", "x<sub>*</sub>"), ("$x_+ + 1$", "x<sub>+</sub> + 1"), ("$a \\odot b$", "a ⊙ b"), ("$a \\preceq b$", "a ≼ b"), ("$a \\preceq b$", "a ⪯ b"), ("$a \\succeq b$", "a ≽ b"), ("$a \\succeq b$", "a ⪰ b"), ("$A \\models B$", "A ⊨ B"), ("$A \\vDash B$", "A ⊧ B"), ("$a \\dashv b$", "a ⊣ b"), ("$x=-5$", "x = −5"), ("$10{,}000$", "10,000"), ("$x_1$", "x<sub>1</sub>"))])
INLINE, MI, MN, MO = (lambda x: f"<math>{x}</math>"), (lambda x: f"<mi>{x}</mi>"), (lambda x: f"<mn>{x}</mn>"), (lambda x: f"<mo>{x}</mo>")
tex("VERBATIM", *[(q, p) for q, *ps in (("$2 \\pi r$", "2πr", INLINE(MN(2) + MI("π") + MI("r"))), ("$2\\pi r$", "2πr"), ("$E = m c^2$", "E = mc<sup>2</sup>", "E=mc²", INLINE(MI("E") + MO("=") + MI("m") + f"<msup>{MI('c')}{MN(2)}</msup>")), ("$E = mc^{2}$", "E = mc²"), ("$x y$", "xy", INLINE(MI("x") + MI("y"))), ("$\\alpha \\beta$", "αβ", "α β"), ("$2 x + 3 y$", "2x + 3y", "2x+3y", "2 x + 3 y"),
    ("$F = m a$", "F = ma", "F=ma", "F = m a"), ("$P V = n R T$", "PV = nRT", "PV=nRT"), ("$5 mg$", "5 mg", "5mg"), ("$5 \\, mg$", "5 mg"), ("$5\\,\\mathrm{mg}$", "5 mg"), ("$5\\ \\mathrm{mg}$", "5 mg"), ("$5~\\text{mg}$", "5 mg"), ("$n = 5 cm$", "n = 5 cm", "n=5 cm"), ("$10 000$", "10 000"), ("$x = 1 \\text{ for all } n$", "x = 1 for all n"), ("$x > 0 \\text{ and } y > 0$", "x &gt; 0 and y &gt; 0"),
    ("$\\sigma (x)$", "σ(x)", "σ (x)"), ("$f (x) = 2 x$", "f(x) = 2x", "f(x)=2x"), ("$2 \\pi (r + h)$", "2π(r + h)", "2π(r+h)"), ("$\\Delta H - T \\Delta S$", "ΔH − TΔS", "ΔH-TΔS"), ("$a b c$", "abc", "a b c"), ("$x _1 + x _2$", "x<sub>1</sub> + x<sub>2</sub>"), ("$x ^2$", "x<sup>2</sup>"), ("$x^2 y$", "x<sup>2</sup>y", "x² y"), ("$x^2 y^2$", "x²y²"), ("$c^{2} t$", "c²t"), ("$10^6 M$", "10<sup>6</sup> M"), ("$10^{6} M$", "10<sup>6</sup> M"), ("$2 a 10^{-6} M$", "2a 10<sup>−6</sup> M"),
    ("$k_B T$", "k<sub>B</sub>T", "k<sub>B</sub> T"), ("$k_{B} T$", "k<sub>B</sub>T"), ("$h \\nu$", "hν"), ("$90 ^\\circ$", "90°"), ("$90^\\circ$", "90°"), ("$90 ^{\\circ}$", "90°"), ("$90 \\degree$", "90°", "90 °"), ("$1 \\ldots 5$", "1 … 5"), ("$2 a \\ldots 5$", "2a … 5"), ("$x_1 \\ldots x_n$", "x<sub>1</sub> … x<sub>n</sub>"), ("$f(x,y)$", "f(x, y)", "f(x,y)"), ("$x,y \\in A$", "x, y ∈ A"), ("$(1,2)$", "(1,2)"), ("$10,000 x$", "10,000x"), ("$f' (x)$", "f′(x)"), ("$n! k$", "n!k"), ("$[a] b$", "[a]b"), ("$(a) b$", "(a)b"), ("$x [i]$", "x[i]"), ("$\\pi 5$", "π5"), ("$\\alpha _1$", "α<sub>1</sub>"),
    ("$x \\, < \\, y$", "x &lt; y", "x&lt;y"), ("$\\sin x \\cos x$", "sin x cos x"), ("$2 x \\sin y$", "2x sin y", "2 x sin y"), ("$2 x, \\sin y$", "2x, sin y"), ("$(2 x) \\sin y$", "(2x) sin y"), ("$2 x + \\sin y$", "2x + sin y"), ("$2 x \\, y$", "2x y"), ("$|V| \\log |V|$", "|V| log |V|"), ("$|V|\\log|V|$", "|V| log |V|"), ("$|\\log x|$", "|log x|"), ("$2|\\log x|$", "2|log x|"), ("$|a| + |\\log x|$", "|a| + |log x|"), ("$\\log |x|$", "log |x|"), ("$2 a \\text{ if } b$", "2a if b")) for p in ps])
tex("NOT_VERBATIM", *[(q, p) for q, p in (("$5 10$", "510"), ("$2 5 x$", "25x"), ("$1 0^6$", "10<sup>6</sup>"), ("$x^2 2$", "x<sup>22</sup>"), ("$x_1 2$", "x<sub>12</sub>"), ("$x y$", "x and y"), ("$2 \\pi r$", "2π"), ("$2 x^2 5$", "2x<sup>25</sup>"), ("$10^6 5$", "10<sup>65</sup>"), ("$10^6 5$", "1065"))])
tex("NOT_VERBATIM", ("$2 n$", "2<sup>n</sup>"), note=NUMBER); tex("UNVERIFIABLE", ("$E = m c$", "E = mc<sup>2</sup>"), ("$2 \\pi r$", "2πr<sup>2</sup>"), note=DOUBT)
for q, p in (("$10^6 k$", "10<sup>6k</sup>"), ("$2^n k$", "2<sup>nk</sup>"), ("$2^{n} k$", "2<sup>nk</sup>"), ("$2^{-n} k$", "2<sup>−nk</sup>"), ("$2^-n k$", "2<sup>−nk</sup>"), ("$10^12 k$", "10<sup>12k</sup>"), ("$2_n k$", "2<sub>nk</sub>"), ("$3 1/2$", "31/2")):
    c = check(f"where {q} holds", f"and where {p} holds for it"); case(f"in TeX: {q} is not {p}", c.verdict != "VERBATIM", (c.verdict, c.text_note))
rows("a formula's spaces, beside Markdown and x^(i)", "VERBATIM", ("the **x^(i)** of it", "the x(i) of it"), ("the $a b^(i)$ of it", "the ab(i) of it"), ("the *word* is $m a$ and", "the word is ma and more"))
rows("what the page has as it is typed counts first", "VERBATIM", ("so the *word* of it", "so the *word* of it, and so the word<sup class='reference'>1</sup> of it"), ("so $5 mg$ of it", "so $5 mg$ of it, and so 5<sup class='reference'>1</sup> mg of it"))
calls = [0]; whole = D.find_quote
def counted(*a): calls[0] += 1; return whole(*a)
D.find_quote = counted
for q, most in (("not a word of it", 1), ("not *a word* of it", 2), ("not $2 x$ of it", 3), ("not $x = 5$ of it", 3), ("not $2 x = 5$ of it", 5), ("not <b>a</b> word", 3)):
    calls[0] = 0; D.find_written(q, "<p>Other words than these.</p>"); case(f"each form of {q!r} is looked for once", calls[0] == most, calls[0])
D.find_quote = whole
tex("NOT_VERBATIM", *[(q, p) for q, p in (("$x \\leq y$", "x ≥ y"), ("$x \\leq y$", "x &lt; y"), ("$a \\neq b$", "a = b"), ("$x - 5$", "x = -5"), ("$x \\cdot y$", "x + y"), ("$x \\to y$", "x ← y"), ("$O(n\\log n)$", "O(n)"), ("$\\sin x$", "cos x"), ("$x$", "y"), ("$n = 5$", "n = 6"), ("$n=5$", "n = −5"), ("$|x|$", "|y|"))])
tex("NOT_VERBATIM", *[(q, p) for q, p in (("$n = 10^6$", "n = 10<sup>7</sup>"), ("$n=10^6$", "n = 106"), ("$n = 106$", "n = 10<sup>6</sup>"), ("$3 \\times 10^6$", "3 × 10<sup>-6</sup>"))], note=NUMBER)
tex("UNVERIFIABLE", ("$2^{n+1}$", "2<sup>n</sup>+1"), ("$2^{2^n}+1$", "2<sup>2<sup>n</sup>+1</sup>"), note=RAISED)
rows("and money is not TeX", "VERBATIM", ("costs $5-$10 a day", "it costs $5-$10 a day"), ("costs $5 to $10 a day", "it costs $5 to $10 a day"), ("between $5 million and $10 million", "between $5 million and $10 million in all"))
rows("nor does it lose its signs", "NOT_VERBATIM", ("costs $5-$10 a day", "it costs 5-10 a day"), ("costs $5 to $10 a day", "it costs $5 - $10 a day"), ("costs 5$-10$ a day", "it costs 5-10 a day"), ("costs 5$, 10$ a day", "it costs 5, 10 a day"), ("costs 5$/kg to 10$/kg a day", "it costs 5/kg to 10/kg a day"),
     *[(f"costs $5{x}$kg a day", f"it costs 5{x}kg a day") for x in "/:+"], ("costs $1,250.50/$kg a day", "it costs 1,250.50/kg a day"))
rows("money after its number is money too", "VERBATIM", *[(q, f"it {q} in all") for q in ("costs 5$-10$ a day", "costs 5$, 10$ a day", "costs 5$/kg to 10$/kg a day", "costs $5/$kg a day")])
rows("and a formula beside a figure or a letter is one", "VERBATIM", ("a $3-$dimensional one", "it is a 3-dimensional one"), ("some $5+$ years of it", "some 5+ years of it"), ("the $n$th of", "the <i>n</i>th of it"), ("a rate of 2$x$ in", "a rate of 2<i>x</i> in it"), ("a rate of 5$^2$ in", "a rate of 5² in it"), ("a rate of 2\\(+1\\) in", "a rate of 2+1 in it"), ("a rate of 10$^{-6}$ in", "a rate of 10<sup>−6</sup> in it"), ("the $x/$y of", "the x/y of it"))
rows("a bar, two bars and a bullet between two letters", "VERBATIM", *[(f"so ${a} \\{name} {b}$ is", f"and so {a}{s}{sign}{s}{b} is in it") for a, b in (("P(A", "B)"), ("a", "b"), ("x", "2")) for name, signs in (("mid", "|∣"), ("parallel", "∥‖"), ("nmid", "∤"), ("nparallel", "∦"), ("bullet", "•")) for sign in signs for s in (" ", "")])
rows("and none is another", "NOT_VERBATIM", ("so $a \\mid b$ is", "and so a ∥ b is in it"), ("so $a \\nmid b$ is", "and so a ∣ b is in it"), ("so $a \\mid b$ is", "and so ab is in it"), ("so $a \\bullet b$ is", "and so a · b is in it"))

SIGNED = [("H^+ + Cl^-", "H<sup>+</sup> + Cl<sup>−</sup>"), ("Na^+ = 5", "Na<sup>+</sup> = 5"), ("x^* = 5", "x<sup>*</sup> = 5"), ("x^\\pm = 5", "x<sup>±</sup> = 5"), ("a^{\\pm 1} = 5", "a<sup>±1</sup> = 5"), ("a^{+1} = 5", "a<sup>+1</sup> = 5"), ("(+x) = y", "(+x) = y"), ("[+x] = y", "[+x] = y"), ("\\{+x\\} = y", "{+x} = y"), ("f(x,+y) = z", "f(x,+y) = z"), ("x = +y", "x = +y"), ("x=+y", "x = +y"), ("x = -y", "x = −y"), ("x -5 = y", "x − 5 = y"), ("x- 5 = y", "x − 5 = y"), ("x-5 = y", "x − 5 = y"), ("x−5 = y", "x − 5 = y"),
          *[(f"{a} 5 < x", f"{b}5 &lt; x") for a, b in (("+", "+"), ("-", "−"), ("−", "−"), ("\\pm", "±"), ("\\mp", "∓"))], ("-5", "−5"), ("-x = y", "−x = y"), ("= 5", "= 5"), ("<5 = x", "&lt; 5 = x"), ("2 \\pi \\log n", "2π log n"), ("2 \\pi \\log |n|", "2π log |n|"), ("|V| \\log |V|", "|V| log |V|"), ("|V|\\log|V|", "|V| log |V|"), ("|\\log x| = 2", "|log x| = 2"), ("2|\\log x| = 2", "2|log x| = 2"), ("|a|+|\\log x|", "|a| + |log x|")]
rows("a sign in TeX, raised or at the beginning of something, is no operator", "VERBATIM", *[(f"where ${a}$ holds", f"and where {b} holds for it") for a, b in SIGNED])
rows("and it is no other sign for that", "NOT_VERBATIM", *[(f"where ${a}$ holds", f"and where {b} holds for it") for a, b in (("H^+ + Cl^-", "H<sup>+</sup> − Cl<sup>−</sup>"), ("H^+ = Cl^-", "H<sup>+</sup> + Cl<sup>−</sup>"), ("x^* = 5", "x<sup>+</sup> = 5"), ("x = +y", "x = −y"), ("+5 < x", "−5 &lt; x"), ("|V| \\log |V|", "V log |V|"))])
# TeX as writers and models type it in chemistry, physics, statistics and medicine
WRITTEN = [("Ca<sup>2+</sup> ions", ["$Ca^{2+}$ ions", "$\\mathrm{Ca}^{2+}$ ions", "$\\text{Ca}^{2+}$ ions", "$\\ce{Ca^2+}$ ions", "Ca^{2+} ions", "Ca2+ ions", "\\(Ca^{2+}\\) ions"]),
        ("SO<sub>4</sub><sup>2−</sup> ions", ["$SO_4^{2-}$ ions", "$\\mathrm{SO_4^{2-}}$ ions", "$\\mathrm{SO}_4^{2-}$ ions", "SO4^2- ions"]),
        ("Na<sup>+</sup> channels", ["$Na^+$ channels", "$\\mathrm{Na}^+$ channels", "$\\mathrm{Na^+}$ channels", "Na^+ channels", "$Na^{+}$ channels"]),
        ("Na<sup>+</sup>/K<sup>+</sup>-ATPase is", ["$Na^+/K^+$-ATPase is", "$\\mathrm{Na}^+/\\mathrm{K}^+$-ATPase is", "Na+/K+-ATPase is"]),
        ("H<sub>2</sub>O<sub>2</sub> was", ["$H_2O_2$ was", "$\\mathrm{H_2O_2}$ was", "$\\ce{H2O2}$ was", "$H_{2}O_{2}$ was"]),
        ("<sup>14</sup>C dating", ["$^{14}C$ dating", "$^{14}\\mathrm{C}$ dating", "$\\mathrm{^{14}C}$ dating", "$^{14}$C dating", "14C dating"]),
        ("<sup>99m</sup>Tc scans", ["$^{99m}Tc$ scans", "$^{99\\mathrm{m}}\\mathrm{Tc}$ scans", "$^{99m}$Tc scans"]),
        ("5 μg/mL of", ["$5\\ \\mu g/mL$ of", "$5\\,\\mu\\mathrm{g/mL}$ of", "5 $\\mu$g/mL of", "$5~\\mu g/mL$ of"]),
        ("3.2 × 10<sup>−5</sup> M", ["$3.2 \\times 10^{-5}$ M", "$3.2\\times10^{-5}$ M", "$3.2 \\times 10^{-5}\\,\\mathrm{M}$", "$3.2 \\cdot 10^{-5}$ M"][:3]),
        ("(p &lt; 0.001) in", ["($p < 0.001$) in", "$(p < 0.001)$ in", "($p<0.001$) in"]), ("P = 0.03 for", ["$P = 0.03$ for", "$P=0.03$ for"]),
        ("R<sup>2</sup> = 0.95 for", ["$R^2 = 0.95$ for", "$R^{2} = 0.95$ for", "$R^2=0.95$ for"]), ("χ<sup>2</sup> = 5.3, df = 2", ["$\\chi^2 = 5.3$, df = 2", "$\\chi^{2} = 5.3$, $df = 2$", "$\\chi^2=5.3$, df = 2"]),
        ("95% CI", ["$95\\%$ CI", "95\\% CI"]), ("a 50% rise", ["a $50\\%$ rise", "a 50\\% rise"]), ("37 °C for", ["$37^\\circ$C for", "$37^{\\circ}C$ for", "$37\\,^\\circ\\mathrm{C}$ for", "$37 ^\\circ C$ for", "37$^\\circ$C for", "37 $^{\\circ}$C for", "$37°C$ for"]),
        ("m<sup>−2</sup> s<sup>−1</sup> of", ["$m^{-2} s^{-1}$ of", "$\\mathrm{m^{-2}\\,s^{-1}}$ of", "m$^{-2}$ s$^{-1}$ of", "$\\mathrm{m}^{-2}\\,\\mathrm{s}^{-1}$ of"]),
        ("100 km<sup>2</sup> of", ["$100 km^2$ of", "$100\\ \\mathrm{km}^2$ of", "100 km$^2$ of", "$100\\,\\text{km}^2$ of"]), ("α-helix is", ["$\\alpha$-helix is", "\\(\\alpha\\)-helix is"]), ("TNF-α levels", ["TNF-$\\alpha$ levels", "$\\mathrm{TNF}$-$\\alpha$ levels"]),
        ("CD4<sup>+</sup> T cells", ["CD4$^+$ T cells", "$CD4^+$ T cells", "$\\mathrm{CD4}^+$ T cells", "CD4^+ T cells", "CD4+ T cells"]), ("IC<sub>50</sub> of", ["$IC_{50}$ of", "$\\mathrm{IC}_{50}$ of", "IC$_{50}$ of", "$\\text{IC}_{50}$ of", "IC50 of"]),
        ("K<sub>m</sub> values", ["$K_m$ values", "$K_{m}$ values", "$K_\\mathrm{m}$ values", "$K_{\\mathrm{m}}$ values", "$K_\\text{m}$ values"]), ("n = 24, mean", ["$n = 24$, mean", "$n=24$, mean"]), ("≥ 65 years", ["$\\geq 65$ years", "$\\ge 65$ years", "$\\geq$ 65 years", "$\\geq$65 years"][:3]),
        ("5 ± 2 mm in", ["$5 \\pm 2$ mm in", "$5\\pm2$ mm in", "5 $\\pm$ 2 mm in"]), ("O(n<sup>2</sup>) time", ["$O(n^2)$ time", "$\\mathcal{O}(n^2)$ time", "$O(n^{2})$ time"]), ("O(n log n) time", ["$O(n \\log n)$ time", "$\\mathcal{O}(n\\log n)$ time", "$O(n\\log{n})$ time"][:2]),
        ("x<sub>i</sub> + y<sub>i</sub> is", ["$x_i + y_i$ is", "$x_{i}+y_{i}$ is"]), ("f(x) = ax + b is", ["$f(x) = ax + b$ is", "$f(x)=ax+b$ is", "$f(x) = a x + b$ is"]), ("e<sup>−x</sup> is", ["$e^{-x}$ is", "$\\mathrm{e}^{-x}$ is", "$e^{- x}$ is"]), ("10<sup>−19</sup> J is", ["$10^{-19}$ J is", "$10^{-19}\\,\\mathrm{J}$ is", "$10^{−19}$ J is"]),
        ("ΔG° = −30 kJ", ["$\\Delta G^\\circ = -30$ kJ", "$\\Delta G^{\\circ} = -30\\,\\mathrm{kJ}$"]), ("|x − y| ≤ 1 is", ["$|x - y| \\leq 1$ is", "$|x-y|\\le 1$ is", "$\\lvert x - y\\rvert \\leq 1$ is"][:2]), ("x ∈ [0, 1] is", ["$x \\in [0, 1]$ is", "$x\\in[0, 1]$ is"]), ("A ∪ B is", ["$A \\cup B$ is", "$A\\cup B$ is"]),
        ("a<sub>1</sub>, a<sub>2</sub>, …, a<sub>n</sub> are", ["$a_1, a_2, \\ldots, a_n$ are", "$a_1,a_2,\\dots,a_n$ are"]), ("v<sub>0</sub> = 5 m/s is", ["$v_0 = 5$ m/s is", "$v_0 = 5\\,\\mathrm{m/s}$ is", "$v_{0}=5$ m/s is"]), ("x<sup>*</sup> is the", ["$x^*$ is the", "$x^{*}$ is the", "$x^\\ast$ is the"][:2]), ("sin<sup>2</sup> θ is", ["$\\sin^2 \\theta$ is", "$\\sin^2\\theta$ is", "$\\sin^{2}\\theta$ is"]),
        ("π ≈ 3.14 is", ["$\\pi \\approx 3.14$ is", "$\\pi\\approx3.14$ is"]), ("a → b is", ["$a \\to b$ is", "$a \\rightarrow b$ is", "$a\\to b$ is"]), ("pH 7.4 at", ["pH $7.4$ at", "$\\mathrm{pH}\\ 7.4$ at", "$\\text{pH } 7.4$ at"]), ("kcat/K<sub>m</sub> is", ["$kcat/K_m$ is", "kcat/$K_m$ is"]), ("log<sub>10</sub> CFU", ["$\\log_{10}$ CFU", "$\\log_{10} CFU$", "log$_{10}$ CFU", "$\\log_{10}\\,\\mathrm{CFU}$"]),
        ("10<sup>6</sup>–10<sup>7</sup> cells", ["$10^6$–$10^7$ cells", "$10^6-10^7$ cells", "$10^6$-$10^7$ cells", "$10^{6}$ – $10^{7}$ cells"]), ("a 2 × 2 table", ["a $2 \\times 2$ table", "a $2\\times2$ table", "a 2 $\\times$ 2 table"]), ("2<sup>n</sup> − 1 is", ["$2^n - 1$ is", "$2^n-1$ is", "$2^{n} - 1$ is"]), ("NO<sub>3</sub><sup>−</sup> and", ["$NO_3^-$ and", "$\\mathrm{NO_3^-}$ and", "$NO_{3}^{-}$ and"]), ("HCO<sub>3</sub><sup>−</sup> + H<sup>+</sup> is", ["$HCO_3^- + H^+$ is", "$\\mathrm{HCO_3^-} + \\mathrm{H^+}$ is"]),
        ("Fe<sup>2+</sup> → Fe<sup>3+</sup> + e<sup>−</sup> is", ["$Fe^{2+} \\to Fe^{3+} + e^-$ is", "$\\mathrm{Fe^{2+}} \\rightarrow \\mathrm{Fe^{3+}} + e^-$ is"])]
rows("TeX of letters, figures and signs is read as the page shows it", "VERBATIM", *[(f"so {q}" if "$^{" not in q[:3] and "$\\mathrm{^" not in q else q, f"and so {h} were in it") for h, qs in WRITTEN for q in qs])
MISWRITTEN = [("Ca<sup>2+</sup> ions", ["$Ca^{3+}$ ions", "$Ca^+$ ions", "$Ca^{2-}$ ions"]), ("3.2 × 10<sup>−5</sup> M", ["$3.2 \\times 10^{5}$ M", "$3.2 \\times 10^{-6}$ M", "$3.2 \\times 10-5$ M", "$2 \\times 10^{-5}$ M"]), ("R<sup>2</sup> = 0.95 for", ["$R^2 = 0.96$ for", "$R^3 = 0.95$ for", "$R^2 > 0.95$ for"]), ("(p &lt; 0.001) in", ["($p < 0.01$) in", "($p > 0.001$) in", "($p = 0.001$) in", "($p \\leq 0.001$) in"]), ("H<sup>+</sup> + Cl<sup>−</sup> is", ["$H^+ + Cl^+$ is", "$H^- + Cl^-$ is", "$H^+ - Cl^-$ is", "$H + Cl^-$ is"]),
           ("5 ± 2 mm in", ["$5 \\pm 3$ mm in", "$5 - 2$ mm in", "$5 + 2$ mm in"]), ("2<sup>n</sup> − 1 is", ["$2^{n-1}$ is", "$2n - 1$ is", "$2^n + 1$ is"]), ("O(n<sup>2</sup>) time", ["$O(n^3)$ time", "$O(n)$ time"]), ("a 50% rise", ["a $5\\%$ rise", "a $0\\%$ rise"]), ("37 °C for", ["$7^\\circ$C for", "$37^\\circ$F for", "$370$C for"]), ("x<sup>*</sup> = 5 is", ["$x = 5$ is", "$x^* = 6$ is", "$x^+ = 5$ is"]), ("10<sup>6</sup>–10<sup>7</sup> cells", ["$10^6$ cells", "$10^7$ cells", "$106-107$ cells", "$10^6-10^8$ cells"])]
for h, qs in MISWRITTEN:
    for q in qs: c = check(f"so {q}", f"and so {h} were in it"); case(f"and changed it is not the page's: {q!r} on {h!r}", c.verdict != "VERBATIM", (c.verdict, c.text_note))
rows("a script after a function", "VERBATIM", *[(f"so ${a}$ is", f"and so {b} is in it") for a, b in (("\\log_2n", "log<sub>2</sub> n"), ("\\log_2n", "log<sub>2</sub>n"), ("\\log_2 n", "log<sub>2</sub> n"), ("\\log^2n", "log<sup>2</sup> n"), ("\\log_{10}\\mathrm{CFU}", "log<sub>10</sub> CFU"), ("\\sin^{-1}x", "sin<sup>−1</sup> x"), ("\\sin^2x", "sin<sup>2</sup>x"), ("\\sin^2x", "sin<sup>2</sup> x"), ("\\sin^2x+\\cos^2x=1", "sin<sup>2</sup>x + cos<sup>2</sup>x = 1"), ("\\sin^2x+\\cos^2x=1", "sin<sup>2</sup> x + cos<sup>2</sup> x = 1"),
     ("\\sin^2 (x)", "sin<sup>2</sup> (x)"), ("\\sin^2 (x)", "sin<sup>2</sup>(x)"), ("\\sin^2(x)", "sin<sup>2</sup>(x)"), ("\\log (x)", "log (x)"), ("\\log (x)", "log(x)"), ("\\log(x)", "log(x)"), ("\\log_a^2 |x|", "log<sub>a</sub><sup>2</sup> |x|"), ("2 \\pi \\log_2n", "2π log<sub>2</sub> n"), ("n! \\log n", "n! log n"), ("2 n^{2} \\log n", "2n<sup>2</sup> log n"), ("| \\log x|", "|log x|"))])
rows("whose space the page leaves out", "UNVERIFIABLE", ("so $\\log_2 n$ is", "and so log<sub>2</sub>n is in it"), note=JOINED)
rows("and it is no figure of what follows", "NOT_VERBATIM", *[(f"so ${a}$ is", f"and so {b} is in it") for a, b in (("\\log 2n", "log<sub>2</sub> n"), ("\\log_2 n", "log 2n"), ("\\log_2 n", "log<sub>3</sub> n"))])
rows("a raised figure with nothing before it", "VERBATIM", *[(f"so {q}", f"and so {h} was in it") for q, h in (("$^{14}$C it", "<sup>14</sup>C it"), ("$^{14}C$ it", "¹⁴C it"), ("5 $^{14}$C it", "5 <sup>14</sup>C it"), ("10$^{6}$ cells", "10<sup>6</sup> cells"), ("10 $^{6}$ cells", "10<sup>6</sup> cells"), ("km$^{2}$ of", "km<sup>2</sup> of"), ("$f'^{2}$ is", "f′<sup>2</sup> is"))])
rows("is not one with the figure after it", "NOT_VERBATIM", *[(f"so {q}", f"and so {h} were in it") for q, h in (("$^{1}$5 people", "15 people"), ("$^{1}5$ people", "15 people"), ("$^{13}$C it", "<sup>14</sup>C it"), ("$^{14}$C it", "<sup>14</sup>N it"))])
# an index, as papers, abstracts and models type it
ETA = "<math><msubsup><mi>η</mi><mi>p</mi><mn>2</mn></msubsup><mo>=</mo><mn>.2</mn></math>"
INDICES = [("CO<sub>2</sub> and N<sub>2</sub>O", ["CO$_2$ and N$_2$O", "CO$_{2}$ and N$_{2}$O", "$CO_2$ and $N_2O$", "$\\mathrm{CO_2}$ and $\\mathrm{N_2O}$", "\\(CO_2\\) and \\(N_2O\\)", "CO_{2} and N_{2}O", "CO₂ and N₂O", "CO2 and N2O"]), ("H<sub>2</sub>O", ["H$_2$O", "$H_2O$", "$\\text{H}_2\\text{O}$"]), ("NH<sub>4</sub><sup>+</sup>", ["NH$_4^+$", "NH$_{4}^{+}$", "$NH_4^+$"]), ("NO<sub>3</sub><sup>−</sup>", ["NO$_3^-$"]), ("C<sub>6</sub>H<sub>12</sub>O<sub>6</sub>", ["C$_6$H$_{12}$O$_6$", "$C_6H_{12}O_6$"]),
         ("PM<sub>2.5</sub> and PM<sub>10</sub>", ["PM$_{2.5}$ and PM$_{10}$", "$PM_{2.5}$ and $PM_{10}$", "$\\mathrm{PM}_{2.5}$ and $\\mathrm{PM}_{10}$", "PM_{2.5} and PM_{10}"]), ("PM2.5 levels", ["PM$_{2.5}$ levels", "$PM_{2.5}$ levels"]), ("Ca(OH)<sub>2</sub>", ["$Ca(OH)_2$", "$\\mathrm{Ca(OH)_2}$", "Ca(OH)$_2$", "Ca(OH)$_{2}$", "$\\ce{Ca(OH)2}$"]), ("(NH<sub>4</sub>)<sub>2</sub>SO<sub>4</sub>", ["$(NH_4)_2SO_4$", "(NH$_4$)$_2$SO$_4$", "$\\mathrm{(NH_4)_2SO_4}$"]),
         ("[Ca<sup>2+</sup>]<sub>i</sub>", ["$[Ca^{2+}]_i$", "[Ca$^{2+}$]$_i$", "$[\\mathrm{Ca}^{2+}]_\\mathrm{i}$", "$[\\mathrm{Ca}^{2+}]_{\\mathrm{i}}$"]), ("[X]<sub>0</sub>", ["$[X]_0$", "[X]$_0$"]), ("F<sub>1,28</sub> = 4.5", ["$F_{1,28} = 4.5$", "$F_{1,28}=4.5$", "F$_{1,28}$ = 4.5", "F_{1,28} = 4.5"]), ("F<sub>1, 28</sub> = 4.5", ["$F_{1, 28} = 4.5$", "F$_{1, 28}$ = 4.5"]), ("t<sub>0.05</sub>", ["$t_{0.05}$", "t$_{0.05}$"]), ("x<sub>i,j</sub>", ["$x_{i,j}$"]), ("t<sub>1/2</sub> of", ["$t_{1/2}$ of", "t$_{1/2}$ of"]), ("AUC<sub>0–24</sub>", ["$AUC_{0-24}$", "AUC$_{0-24}$", "$\\mathrm{AUC}_{0–24}$"]),
         ("x′<sub>1</sub>", ["$x'_1$"]), ("‖x‖<sub>2</sub>", ["$\\|x\\|_2$"]), ("log<sub>α</sub> x", ["$\\log_\\alpha x$", "$\\log_{\\alpha} x$", "$\\log_{\\alpha}x$"]), ("10 M<sub>⊙</sub>", ["10 $M_\\odot$", "10 $M_{\\odot}$", "10 M$_\\odot$", "10 M$_{\\odot}$", "$10~M_\\odot$", "$10\\,M_{\\odot}$"]), ("ΔH°<sub>f</sub>", ["$\\Delta H^\\circ_f$", "$\\Delta H_f^\\circ$"]), ("ΔH<sub>f</sub>°", ["$\\Delta H_f^\\circ$"]),
         ("R<sup>2</sup><sub>adj</sub> = .5", ["$R^2_{adj} = .5$", "$R^2_{\\text{adj}} = .5$", "$R_{adj}^2 = .5$", "$R^{2}_{adj}=.5$", "R$^2_{adj}$ = .5"]), ("R<sub>adj</sub><sup>2</sup> = .5", ["$R^2_{adj} = .5$", "$R_{adj}^2 = .5$", "$R^{2}_{\\mathrm{adj}} = .5$"]), ("η<sub>p</sub><sup>2</sup> = .2", ["$\\eta^2_p = .2$", "$\\eta_p^2 = .2$", "$\\eta^{2}_{p} = .2$", "$\\eta_{p}^{2} = .2$"]), (ETA, ["$\\eta^2_p = .2$", "$\\eta_p^2 = .2$"]), ("σ<sup>2</sup><sub>ε</sub>", ["$\\sigma^2_\\epsilon$", "$\\sigma_\\epsilon^2$"]), ("χ<sup>2</sup>(2) = 5.3", ["$\\chi^2_{(2)} = 5.3$", "$\\chi^2(2) = 5.3$"]), ("χ<sup>2</sup><sub>2</sub> = 5.3", ["$\\chi^2_2 = 5.3$", "$\\chi^{2}_{2} = 5.3$"]), ("k<sub>i</sub><sup>2</sup>x", ["$k_i^2 x$", "$k^2_i x$", "$k_i^2x$"]),
         ("H<sub>2</sub>O<sub>(l)</sub>", ["$H_2O_{(l)}$", "$\\mathrm{H_2O}_{(l)}$"]), ("10<sub>6</sub> it", ["$10_6$ it", "$10_{6}$ it", "10$_6$ it", "10$_{6}$ it", "10_{6} it", "10_6 it"]), ("(1010)<sub>2</sub>", ["$(1010)_2$", "$(1010)_{2}$"]), ("1010<sub>2</sub> it", ["$1010_2$ it", "$1010_{2}$ it"]), ("5 μm of", ["5 $\\mu$m of", "$5\\,\\mu$m of"]), ("ν<sub>e</sub> is", ["$\\nu_e$ is", "$\\nu_{e}$ is"]), ("W<sup>±</sup> is", ["$W^\\pm$ is", "$W^{\\pm}$ is"]), ("B<sup>0</sup><sub>s</sub> is", ["$B^0_s$ is", "$B_s^0$ is"]), ("e<sup>+</sup>e<sup>−</sup> is", ["$e^+e^-$ is", "e$^+$e$^-$ is"]), ("H<sub>0</sub> = 70 km s<sup>−1</sup> Mpc<sup>−1</sup>", ["$H_0 = 70$ km s$^{-1}$ Mpc$^{-1}$", "$H_{0}=70$ km s$^{-1}$ Mpc$^{-1}$", "H$_0$ = 70 km s$^{-1}$ Mpc$^{-1}$"]), ("O<sub>2</sub>-rich", ["O$_2$-rich"]), ("L<sub>2</sub>-norm", ["$L_2$-norm", "L$_2$-norm"]), ("T<sub>c</sub> = 90 K", ["$T_c = 90$ K", "T$_c$ = 90 K", "$T_{\\rm c} = 90$ K"])]
rows("an index in TeX is the page's", "VERBATIM", *[(f"so {q}", f"and so {h} were in it") for h, qs in INDICES for q in qs])
NOT_ITS_INDEX = [("CO<sub>2</sub> it", ["CO$_3$ it", "$CO_3$ it", "CO$_{20}$ it", "CO$_{2.5}$ it", "CO it"]), ("PM<sub>2.5</sub> it", ["PM$_{2.6}$ it", "PM$_{10}$ it", "PM$_{2}$ it", "PM$_{25}$ it"]), ("10<sub>6</sub> it", ["106 it", "$10^6$ it", "10$_7$ it", "$10_{66}$ it"]), ("10<sup>6</sup> it", ["10$_6$ it", "$10_{6}$ it", "$10_6$ it", "10_{6} it"]), ("106 it", ["10$_6$ it", "$10_{6}$ it", "10_{6} it"]), ("F<sub>1,28</sub> = 4.5", ["$F_{1,27} = 4.5$", "$F_{2,28} = 4.5$", "$F_{128} = 4.5$", "$F_{1} = 4.5$"]), ("t<sub>1/2</sub> of", ["$t_{12}$ of", "$t_{1/3}$ of", "$t_{2}$ of"]), ("R<sup>2</sup><sub>adj</sub> = .5", ["$R^2 = .5$", "$R^3_{adj} = .5$", "$R^2_{adj} = .6$"]), ("η<sub>p</sub><sup>2</sup> = .2", ["$\\eta^2 = .2$", "$\\eta^3_p = .2$", "$\\eta_q^2 = .2$"]), ("10<sup>6</sup><sub>a</sub> it", ["$106_a$ it", "$10_a$ it"]), ("x<sub>n</sub> + 1 it", ["$x_{n+1}$ it"]), ("log<sub>α</sub> x", ["$\\log_\\beta x$", "$\\log x$"]), ("‖x‖<sub>2</sub> it", ["$\\|x\\|_1$ it", "$\\|x\\|$ it"]), ("AUC<sub>0–24</sub> it", ["$AUC_{0-12}$ it", "$AUC_{024}$ it"])]
for h, qs in NOT_ITS_INDEX:
    for q in qs: c = check(f"so {q}", f"and so {h} were in it"); case(f"and another one is not: {q!r} on {h!r}", c.verdict != "VERBATIM", (c.verdict, c.text_note))
rows("and so is one after a bar, of three parts, of two scripts or with a command in braces", "VERBATIM", *[(f"so ${q}$ is", f"and so {h} is in it") for q, h in (("|x|_2", "|x|<sub>2</sub>"), ("x_{i,j,k}", "x<sub>i,j,k</sub>"), ("\\sigma^2_\\mathrm{e}", "σ<sub>e</sub><sup>2</sup>"), ("\\sigma_\\mathrm{e}^2", "σ<sup>2</sup><sub>e</sub>"), ("\\log_a^2x", "log<sub>a</sub><sup>2</sup> x"), ("\\log_{\\mathrm{e}} x", "log<sub>e</sub> x"), ("5 km \\sin\\theta", "5 km sin θ"))])
rows("but a sum below is not one above the line", "NOT_VERBATIM", ("so $x_{n+1}$ is", "and so x<sub>n</sub>+1 is in it"), ("so $x_{n-1}$ is", "and so x<sub>n</sub>-1 is in it"))
# a dollar sign before a price is no TeX's, though the next one opens an index
rows("a price and an index in one sentence", "VERBATIM", *[(f"at {a} per ton of CO{b}", "sold at $50 per ton of CO<sub>2</sub> in it") for a in ("$50", "\\$50") for b in ("$_2$", "$_{2}$", "₂", "2")], ("over $5 for x$^2$ of it", "or over $5 for x<sup>2</sup> of it"), ("over $5 for x$^2$ and $6 for y$_1$ it", "or over $5 for x<sup>2</sup> and $6 for y<sub>1</sub> it"))
rows("an index that is a command too", "VERBATIM", ("at $50 per ton of X$_\\mathrm{b}$", "sold at $50 per ton of X<sub>b</sub> in it"))
rows("and another price is not the page's", "NOT_VERBATIM", ("at $60 per ton of CO$_2$", "sold at $50 per ton of CO<sub>2</sub> in it"), ("at $50 per ton of CO$_3$", "sold at $50 per ton of CO<sub>2</sub> in it"))
# the lowered 2 of Ca(OH)₂ is no number that a raised figure is a power of
LOWERED = ("Ca(OH)₂", "Ca(OH)<sub>2</sub>", "[H]₂", "(x)₁₀", "Ca(OH)2")
flat = lambda x: D.html.unescape(D.re.sub("<[^>]*>", "", x)).replace("₂", "2").replace("₁₀", "10")
rows("a raised figure after a lowered one is a mark, or it is not", "UNVERIFIABLE", *[(f"so much {flat(x)}", f"was so much {x}<sup>{n}</sup> in all of it") for x in LOWERED for n in ("12", "2", "7")], note=DOUBT)
rows("and none that a space parts from it", "VERBATIM", *[(f"so much {flat(x)}", f"was so much {x} <sup>12</sup> in all of it") for x in LOWERED])
rows("but a number after a bracket may be raised to a power", "VERBATIM", *[(q, "so (1.5)10<sup>6</sup> of it") for q in ("so (1.5)10^6 of it", "so (1.5)10⁶ of it")], ("so (n+1)2^n of it", "so (n+1)2<sup>n</sup> of it"), ("so (n+1)2^d of it", "so (n+1)2<sup>d</sup> of it"))
rows("and is not one number with it", "NOT_VERBATIM", ("so (1.5)106 of it", "so (1.5)10<sup>6</sup> of it"), ("so (1.5)10^7 of it", "so (1.5)10<sup>6</sup> of it"), ("so (n+1)2n of it", "so (n+1)2<sup>n</sup> of it"), note=NUMBER)
# ---------------------------------------------------------------- raised or lowered, where the quotation says which
UP_OR_DOWN = {"2": ("²", "₂"), "10": ("¹⁰", "₁₀"), "i": ("ⁱ", "ᵢ"), "n": ("ⁿ", "ₙ"), "x": ("ˣ", "ₓ"), "j": ("ʲ", "ⱼ"), "−1": ("⁻¹", "₋₁"), "+1": ("⁺¹", "₊₁"), "(2)": ("⁽²⁾", "₍₂₎"), "max": ("ᵐᵃˣ", "ₘₐₓ"), "12a": ("¹²ᵃ", "₁₂ₐ")}
def on_page(base, script, up): return [f"{base}<{t}>{script}</{t}>" for t in (("sub", "sup")[up],)] + [f'{base}<span style="vertical-align: {("sub", "super")[up]}">{script}</span>', f"<b>{base}</b><i><{('sub', 'sup')[up]}>{script}</{('sub', 'sup')[up]}></i>", base + UP_OR_DOWN[script][not up]]
def as_typed(base, script, up): s, sign = script.replace("−", "-"), "_^"[up]; return [f"${base}{sign}{{{s}}}$", f"{base}${sign}{{{s}}}$", f"${base}{sign}{s}$" if len(s) == 1 else f"$\\mathrm{{{base}}}{sign}{{{s}}}$", base + UP_OR_DOWN[script][not up], f"{base}<{('sub', 'sup')[up]}>{script}</{('sub', 'sup')[up]}>"] + [f"{base}^{s}"] * (up and s[0] != "(") + [f"{base}_{{{s}}}"] * (not up and s[0] not in "-+")
UPS = [("x", "2"), ("R", "2"), ("CO", "2"), ("log", "10"), ("x", "i"), ("T", "max"), ("x", "n"), ("W", "x"), ("y", "j"), ("s", "−1"), ("p", "+1"), ("f", "(2)"), ("[X]", "2"), ("(a + b)", "2"), ("χ", "12a"), ("Ca(OH)", "2")]
for up in (0, 1):
    rows("the page has it as the quotation says", "VERBATIM", *[(f"so {q} was it", f"and so {p} was it in all") for b, s in UPS for q in as_typed(b, s, up) for p in on_page(b, s, up) if "_{-1}" not in q and "_{+1}" not in q])      # which no quotation may say yet
    rows("the page has it the other way", "UNVERIFIABLE", *[(f"so {q} was it", f"and so {p} was it in all") for b, s in UPS for q in as_typed(b, s, up) for p in on_page(b, s, 1 - up) if "_{-1}" not in q and "_{+1}" not in q], note=LEVEL)
    rows("the quotation does not say", "VERBATIM", *[(f"so {b}{s} was it", f"and so {p} was it in all") for b, s in UPS for p in on_page(b, s, up) if (b, s) not in (("CO", "2"), ("log", "10"), ("Ca(OH)", "2")) or not up])
    rows("the page does not say", "VERBATIM", *[(f"so {q} was it", f"and so {b}{s} was it in all") for b, s in UPS for q in as_typed(b, s, up) if "_{-1}" not in q and "_{+1}" not in q])
MSUB, MSUP = (lambda b, s, t=t: f"<math><m{t}><mi>{b}</mi><m{'n' if s.isdigit() else 'i'}>{s}</m{'n' if s.isdigit() else 'i'}></m{t}></math>" for t in ("sub", "sup"))
rows("and so in a formula", "VERBATIM", *[(f"so {q} was it", f"and so {way(b, s)} was it in all") for b, s in (("x", "2"), ("T", "max"), ("x", "i"), ("log", "2")) for up, way in ((0, MSUB), (1, MSUP)) for q in as_typed(b, s, up)[:3] + [b + s]])
rows("the other way in a formula", "UNVERIFIABLE", *[(f"so {q} was it", f"and so {way(b, s)} was it in all") for b, s in (("x", "2"), ("T", "max"), ("x", "i")) for up, way in ((1, MSUB), (0, MSUP)) for q in as_typed(b, s, up)], note=LEVEL)
XI2 = ["x<sub>i</sub><sup>2</sup>", "xᵢ²", "<math><msubsup><mi>x</mi><mi>i</mi><mn>2</mn></msubsup></math>", "<math><msup><msub><mi>x</mi><mi>i</mi></msub><mn>2</mn></msup></math>"]
NESTED = "<math><msup><mi>x</mi><msub><mi>n</mi><mn>1</mn></msub></msup></math>"
rows("an index in a power", "VERBATIM", ("so $x^{n_1}$ is", f"and so {NESTED} is in it"), ("so xn1 is", f"and so {NESTED} is in it"), ("so $2^{n_1}$ is", "and so " + NESTED.replace("<mi>x</mi>", "<mn>2</mn>") + " is in it"))
rows("and a power in a power is no index", "UNVERIFIABLE", ("so $x^{n^1}$ is", f"and so {NESTED} is in it"), note=LEVEL)
LOGS = "<math><mi>n</mi><mo>&#8289;</mo><msub><mi>log</mi><mn>2</mn></msub><mo>&#8289;</mo><mi>m</mi></math>"
rows("beside a function's name", "VERBATIM", ("so $n\\log_2 m$ is", f"and so {LOGS} is in it"), ("so $n \\log_{2} m$ is", f"and so {LOGS} is in it"))
rows("beside a function's name, the other way", "UNVERIFIABLE", ("so $n\\log^2 m$ is", f"and so {LOGS} is in it"), ("so $n \\log^{2} m$ is", f"and so {LOGS} is in it"), note=LEVEL)
rows("two of them, in either order", "VERBATIM", *[(f"so {q} is", f"and so {p} is in it") for p in XI2 for q in ("$x_i^2$", "$x^2_i$", "$x_{i}^{2}$", "xi2")])
rows("two of them, each the other", "UNVERIFIABLE", *[(f"so {q} is", f"and so {p} is in it") for p in XI2 for q in ("$x^i_2$", "$x_2^i$", "$x^i_{2}$")], note=LEVEL)
rows("a star, a dash or a sign beside it is no word", "VERBATIM", *[(f"so {q} is", f"and so {p} is in it") for q, p in (("$x^{*}_{i}$", "x<sub>i</sub><sup>*</sup>"), ("$x_{i}^{*}$", "x<sub>i</sub><sup>*</sup>"), ("$f'_2$", "f′<sub>2</sub>"), ("$x_i^+$", "x<sub>i</sub><sup>+</sup>"), ("$x^*$", "x*"), ("$x^*$", "x<sup>*</sup>"), ("$x^*$ and $y_2$", "x<sup>*</sup> and y<sub>2</sub>"),
     ("$[Ca^{2+}]_i$", "[Ca<sup>2+</sup>]<sub>i</sub>"), ("$SO_4^{2-}$", "SO<sub>4</sub><sup>2−</sup>"), ("$^{14}C$", "<sup>14</sup>C"), ("$90^\\circ$", "90°"), ("x^(i)", "x<sup>(i)</sup>"), ("x^(i)", "x(i)"), ("$x^{n_1}$", "x<sup>n<sub>1</sub></sup>"))])
rows("a word under a command", "UNVERIFIABLE", ("so $T_{\\mathrm{max}}$ was", "and so T<sup>max</sup> was in it"), ("so $T^{\\text{max}}$ was", "and so T<sub>max</sub> was in it"), note=LEVEL)
rows("in other capitals, with other quotation marks and dashes", "UNVERIFIABLE", ("so “$r_2$” — was high", 'and So "R<sup>2</sup>" – Was high in it'), note=LEVEL)
rows("whose minus is a dash", "UNVERIFIABLE", *[("so $s^{-1}$ was it", f"and so s<sub>{dash}1</sub> was it in all") for dash in "-‐‑‒–−"], note=LEVEL)
rows("what the page says of itself is not looked at", "UNVERIFIABLE", ("so $R_2$ was high", '<meta name="description" content="and so R2 was high">and so R<sup>2</sup> was high in it'), note=LEVEL)
rows("a power in brackets", "UNVERIFIABLE", ("so x^(i) is", "and so x<sub>(i)</sub> is in it"), ("so $x^{(i)}$ is", "and so x<sub>(i)</sub> is in it"), ("so $x_{(i)}$ is", "and so x<sup>(i)</sup> is in it"), note=LEVEL)
BOTH = "it was so that R² was high, that R₂ was low, that R2 was new, and that R² or R₂ is it"
rows("the words about it say which place is meant", "VERBATIM", *[(q, BOTH) for q in ("$R^2$ was high, that $R_2$ was low, that $R^2$ was new", "$R_2$ was new", "R₂ was low", "that $R^2$ or $R_2$ is", "R²", "R₂", "$R_2$", "$R^2$")])
rows("and so they do where it is the other", "UNVERIFIABLE", *[(q, BOTH) for q in ("$R_2$ was high", "$R^2$ was low", "R₂ was high, that R₂ was low", "$R^2$ was high, that $R^2$ was low", "that $R_2$ or $R^2$ is")], note=LEVEL)
rows("and what stands before it alone", "UNVERIFIABLE", ("what was high is $R_2$", "it is so that what was high is R², and what was low is R₂, too"), note=LEVEL)
rows("a quotation that is not there is no doubt for that", "NOT_VERBATIM", ("so $R_2$ was high and never low", "and so R² was high and more of it"), ("so $R_2$ was low", "and so R² was high and more of it"))
rows("where one of its places has it so", "VERBATIM", *[("$R^2$ was high", f"it was so that {a} was high, and {b} was high too") for a, b in (("R²", "R₂"), ("R₂", "R²"), ("R²", "R2"), ("R2", "R²"), ("R2", "R2"))])
rows("where one has it the other way and none has it so, what stands on the line settles nothing", "UNVERIFIABLE", *[("$R^2$ was high", f"it was so that {a} was high, and {b} was high too") for a, b in (("R₂", "R2"), ("R2", "R₂"), ("R₂", "R₂"))], note=LEVEL)
TWICE = "The value of {} rose sharply today and fell. Also the value of {} rose sharply today and stayed"
rows("all of the quotation says which place is meant, and not a few words of it", "VERBATIM", *[(f"value of {q} rose sharply today and {end}", TWICE.format(*(("R²", "R₂") if (q in ("$R^2$", "R²")) == (end == "fell") else ("R₂", "R²")))) for q in ("$R_2$", "$R^2$", "R₂", "R²") for end in ("fell", "stayed")])
rows("and the other place is no help", "UNVERIFIABLE", *[(f"value of {q} rose sharply today and {end}", TWICE.format(*(("R₂", "R²") if (q in ("$R^2$", "R²")) == (end == "fell") else ("R²", "R₂")))) for q in ("$R_2$", "$R^2$", "R₂", "R²") for end in ("fell", "stayed")], note=LEVEL)
rows("of two, each is right in another place", "UNVERIFIABLE", *[("so $x_1$ and $y^2$ were", f"for so {a} were, and so {b} were in it") for a, b in (("x₁ and y₂", "x¹ and y²"), ("x¹ and y²", "x₁ and y₂"), ("x₁ and y2", "x₁ and y₂"), ("x₁ and y₂", "x1 and y₂"))], note=LEVEL)
rows("of two, both are right in one", "VERBATIM", *[("so $x_1$ and $y^2$ were", f"for so {a} were, and so {b} were in it") for a, b in (("x₁ and y₂", "x₁ and y²"), ("x₁ and y²", "x¹ and y₂"), ("x1 and y²", "x₁ and y₂"), ("x¹ and y²", "x₁ and y²"))])
rows("a word is no place for the end of another", "UNVERIFIABLE", ("$x_2$ was", "the max₂ was, and x² was in it"), ("was $x_2$", "it was x₂b, and was x² in it"), ("$x_2$ was,", "the max₂ was, and x² was, and more"), ("($x_2$) was", "the max₂ was, and (x²) was in it"), note=LEVEL)
rows("where it says one and not the other, the one is asked", "VERBATIM", ("so x2 and $y_3$ are", "and so x² and y₃ are in it"), ("so x2 and $y_3$ are", "and so x² and y3 are in it")); rows("and has it the other way", "UNVERIFIABLE", ("so x2 and $y_3$ are", "and so x² and y³ are in it"), note=LEVEL)
def on(base, *scripts):
    for tag, script in scripts: base = f"<{tag}>{base}<mrow>{script}</mrow></{tag}>"
    return f"<math>{base}</math>"
X, TEN, ONE, TWO, SIX, N_ = "<mi>x</mi>", "<mn>10</mn>", "<mn>1</mn>", "<mn>2</mn>", "<mn>6</mn>", "<mi>n</mi>"
rows("an index on a power, or on an index, in MathML", "VERBATIM", ("rose x^2_1 in", f"it rose {on(X, ('msup', TWO), ('msub', ONE))} in all"), ("rose 10^6_n in", f"it rose {on(TEN, ('msup', SIX), ('msub', N_))} in all"), ("rose $x_1^2$ in", f"it rose {on(X, ('msub', ONE), ('msup', TWO))} in all"))
rows("is no figure of the one before it", "NOT_VERBATIM", *[(f"rose {q} in", f"it rose {on(X, ('msup', TWO), ('msub', ONE))} in all") for q in ("x21", "x^21", "$x^{21}$", "$x_{21}$", "x²¹")], *[(f"rose {q} in", f"it rose {on(TEN, ('msup', SIX), ('msub', N_))} in all") for q in ("10^6n", "10⁶n", "$10^{6n}$")], *[(f"rose {q} in", f"it rose {on(X, ('msub', ONE), ('msub', TWO))} in all") for q in ("x12", "x₁₂", "$x_{12}$")], note=NUMBER)
case("an empty power is nothing", D._formula(f"<msup>{X}<mrow></mrow></msup>") == "x" == D._formula(X))
IN_IT = {"x_{n_1}": f"<msub>{X}<msub>{N_}{ONE}</msub></msub>", "x_{an_1b_2}": f"<msub>{X}<mrow><mi>a</mi><msub>{N_}{ONE}</msub><msub><mi>b</mi>{TWO}</msub></mrow></msub>", "x_{n_1b}": f"<msub>{X}<mrow><msub>{N_}{ONE}</msub><mi>b</mi></mrow></msub>"}
rows("what is lowered in an index of the page's MathML is lowered there", "UNVERIFIABLE", *[(f"rose {q} in", f"it rose <math>{IN_IT[t]}</math> in all") for q, t in (("x<sub>n<sup>1</sup></sub>", "x_{n_1}"), ("x<sub>an<sub>1</sub>b<sup>2</sup></sub>", "x_{an_1b_2}"), ("x<sub>an<sup>1</sup>b<sub>2</sub></sub>", "x_{an_1b_2}"), ("x<sub>n<sup>1</sup>b</sub>", "x_{n_1b}"))], note=LEVEL)
INNER = [("x<sup>n<sub>1</sub>2</sup>", f"<math><msup>{X}<mrow><msub>{N_}{ONE}</msub>{TWO}</mrow></msup></math>", "x<sup>n</sup><sub>12</sub>"), ("x<sup>n<sub>1</sub>2</sup>", "x<sup>n<sub>1</sub>2</sup>", "$x^n_{12}$"),
         ("x<sub>n<sup>1</sup>2</sub>", "x<sub>n<sup>1</sup>2</sub>", "x<sub>n</sub><sup>12</sup>"), ("x<sup>ab<sub>1</sub></sup>", "x<sup>ab<sub>1</sub></sup>", "$x^a_{b1}$")]
rows("an index with nothing in it ends nothing", "UNVERIFIABLE", *[(f"so {q} was", "and so x<sup>n<sub></sub>12</sup> was in it") for q in ("x<sup>n</sup><sub>12</sub>", "$x^n_{12}$")], note=LEVEL)
rows("a formula that is found in one way of reading it, but in doubt, is not accused for another", "UNVERIFIABLE", ("the value $x^2_2$ in 2019", "the value x<sub>2</sub><sup>2</sup> in 2019<sup>3</sup>"), note=DOUBT)      # seat:janus
rows("and of two doubts the first is told", "UNVERIFIABLE", ("in all the people here $log n -5$ rose", "in all the people here log n -5 rose"), note=TIED)
E = "e<sup>−(x−μ)<sup>2</sup>/2σ<sup>2</sup></sup>"; LONG = {"$e^{-(x-\\mu)^{2}/2\\sigma^{2}}$": E, "$e^{-(x - \\mu)^2/2\\sigma^2}$": E, "e^(-(x-μ)^2/2σ^2)": E, "e^(-(x − μ)^2/2σ^2)": E, "$10^{x^{i}-2y_{ab}-k}$": "10<sup>x<sup>i</sup> − 2y<sub>ab</sub> − k</sup>", "$K^{t_n - a^{2} – 3y_{n} − 3x}$": "K<sup>t<sub>n</sub> − a<sup>2</sup> − 3y<sub>n</sub> − 3x</sup>",
        "e^(x^2 - y)": "e<sup>x<sup>2</sup> − y</sup>", "K^(-y^n)": "K<sup>−y<sup>n</sup></sup>", "2^(n)": "2<sup>n</sup>", "e<sup>x<sub>1</sub> - y</sup>": "e<sup>x<sub>1</sub> − y</sup>", "$e^{x_1 + 2}$": f"<math><msup><mi>e</mi><mrow><msub>{X}{ONE}</msub><mo>+</mo>{TWO}</mrow></msup></math>",
        "$e^{-x_i^2/2}$": "e<sup>−x<sub>i</sub><sup>2</sup>/2</sup>", "e^(-xᵢ²/2)": "e<sup>−xᵢ²/2</sup>", "$e^{-E_1/kT}$": "e<sup>−E₁/kT</sup>", "$x^{a_1b^2c}$": "x<sup>a₁b²c</sup>", "e<sup>2n<sub>12</sub><sup>ab</sup></sup>": "e<sup>2n₁₂<sup>ab</sup></sup>",
        "x<sup>a<sub>b<sup>c</sup></sub>d</sup>": "x<sup>a<sub>b<sup>c</sup></sub>d</sup>", "x<sub>a<sub>b<sub>c</sub></sub>d</sub>": f"<math><msub>{X}<mrow><msub><mi>a</mi><msub><mi>b</mi><mi>c</mi></msub></msub><mi>d</mi></mrow></msub></math>"}
rows("a power of several parts, some with a power or an index of their own", "VERBATIM", *[(f"so {q} was", f"and so {there} was in it") for q, there in LONG.items()])
rows("and one of them told otherwise", "UNVERIFIABLE", *[(f"so {q} was", f"and so {there} was in it") for q, there in (("$e^{-(x-\\mu)_{2}/2\\sigma^{2}}$", E), ("$e^{-(x-\\mu)^{2}/2\\sigma_{2}}$", E), ("e^(-(x-μ)^2/2σ^2)", E.replace("σ<sup>2</sup>", "σ<sub>2</sub>")), ("K^(-y^n)", "K<sup>−y<sub>n</sub></sup>"), ("$K^{t_n-a_{2}-3y_{n}}$", "K<sup>t<sub>n</sub> − a<sup>2</sup> − 3y<sub>n</sub></sup>"), ("$K^{t_n-a^{2}-3y^{n}}$", "K<sup>t<sub>n</sub> − a<sup>2</sup> − 3y<sub>n</sub></sup>"),
      ("$e^{-x_{i2}/2}$", "e<sup>−x<sub>i</sub><sup>2</sup>/2</sup>"), ("$e^{-x^{i2}/2}$", "e<sup>−xᵢ²/2</sup>"), ("$e^{-x^i_2/2}$", "e<sup>−x<sub>i</sub><sup>2</sup>/2</sup>"), ("$e^{-E^1/kT}$", "e<sup>−E₁/kT</sup>"), ("$x^{a_1b_2c}$", "x<sup>a₁b²c</sup>"), ("$K^{k_{n}-1}$", "K<sup>kⁿ−1</sup>"),
      ("x<sup>a<sub>b<sub>c</sub></sub>d</sup>", "x<sup>a<sub>b<sup>c</sup></sub>d</sup>"), ("x<sub>a<sub>b<sup>c</sup></sub>d</sub>", f"<math><msub>{X}<mrow><msub><mi>a</mi><msub><mi>b</mi><mi>c</mi></msub></msub><mi>d</mi></mrow></msub></math>"))], note=LEVEL)
rows("an index and a power typed as characters in a raised piece", "VERBATIM", *[(f"so {q} was", f"and so {there} was in it") for q, there in (("Kz₁₀²", "K<sup>z₁₀²</sup>"), ("Kz₂ⁿ", "K<sup>z₂ⁿ</sup>"), ("K^(z₂ⁿ)", "K<sup>z₂ⁿ</sup>"), ("$K^{z_{10}^2}$", "K<sup>z₁₀²</sup>"), ("Kz₁₀²", "K<sup>z<sub>10</sub><sup>2</sup></sup>"), ("Kz₂¹", "K<sub>z₂¹</sub>"), ("K<sup>z<sub>2</sub><sup>n</sup></sup>", "K<sup>z₂ⁿ</sup>"))])
rows("and two numbers of them are not one", "NOT_VERBATIM", ("so Kz102 was", "and so K<sup>z₁₀²</sup> was in it"), ("so Kz21 was", "and so K<sub>z₂¹</sub> was in it"), ("so Kz102 was", "and so K<sup>z<sub>10</sub><sup>2</sup></sup> was in it"), note=NUMBER)
rows("nor a figure and a letter", "UNVERIFIABLE", ("so Kz2n was", "and so K<sup>z₂ⁿ</sup> was in it"), ("so Kz2n was", "and so K<sup>z<sub>2</sub><sup>n</sup></sup> was in it"), note=RAISED)
KK = "2<sup>n<sup>k<sup>2</sup></sup>+3</sup>"
rows("what goes on after a power of a power is raised", "VERBATIM", *[(f"so {q} was", f"and so {KK} was in it") for q in (KK, "$2^{n^{k^2}+3}$", "2^(n^(k^2)+3)", "2^(n^(k^2) + 3)", "$2^{n^{k^{2}} + 3}$")], ("so 2^(2^(k^2)-3) was", "and so 2<sup>2<sup>k<sup>2</sup></sup>−3</sup> was in it"))
rows("and is no sum on the line, nor the reverse", "UNVERIFIABLE", *[(f"so {q} was", f"and so {KK} was in it") for q in ("2<sup>n<sup>k<sup>2</sup></sup></sup>+3", "$2^{n^{k^2}}+3$", "$2^{n^{k^2}} + 3$")], *[(f"so {q} was", "and so 2<sup>n<sup>k<sup>2</sup></sup></sup>+3 was in it") for q in (KK, "$2^{n^{k^2}+3}$")], ("so 2<sup>2<sup>k<sup>2</sup></sup></sup>+3 was", "and so 2<sup>2<sup>k<sup>2</sup></sup>+3</sup> was in it"), note=RAISED)
for lift in ('<span style="vertical-align: super">', '<b style="font-size: 70%; vertical-align:super">', '<span class="sup">'):
    back = "</" + lift[1:].split()[0] + ">"
    for inside in ("a₁b", "a<sub>1</sub>b"):
        rows(f"an index in what is raised otherwise: {lift}{inside}", "VERBATIM", (f"so $x^{{a_1b}}$ was", f"and so x{lift}{inside}{back} was in it"))
        rows(f"and told as a power: {lift}{inside}", "UNVERIFIABLE", (f"so $x^{{a^1b}}$ was", f"and so x{lift}{inside}{back} was in it"), note=LEVEL)
rows("an index in a formula that has a _ of its own ends where it ends", "UNVERIFIABLE", *[(f"so $R_2$ was {n}", f"<p>For <math><msub><mi>x</mi><mi>n_max</mi></msub></math> and all of it.</p><p>And so R<sup>2</sup> was {n} in it</p>") for n in ("so", "high")], note=LEVEL)
rows("a difference is no power", "UNVERIFIABLE", *[(f"so {q} was", f"and so {x} was in it") for q in ("x - 1", "x − 1", "$x - 1$") for x in ("x<sup>−1</sup>", "x⁻¹")], ("so (a) - n was", "and so (a)<sup>−n</sup> was"), note=LEVEL)
rows("nor one inside a power or an index", "UNVERIFIABLE", ("so x^n - 1 was", "and so x<sup>n<sup>−1</sup></sup> was in it"), ("so xₙ - 1 was", "and so x<sub>n<sup>−1</sup></sub> was in it"), ("so xₙ - 1 was", "and so x<sub>n<sub>−1</sub></sub> was in it"), note=LEVEL)
MAY_BE_ONE = {"^": "^udU", "_": "_dUD", "=": "=", "u": "^uU", "d": "^_dD", "U": "^_uU", "D": "_dD"}      # told on its line, or after it
for a in MAY_BE_ONE:
    for b in (*MAY_BE_ONE, " "):
        case(f"told as {a!r}, and {b!r} there", D._told_otherwise("x 1", "  " + a, [("so x 1 was", "     " + b + "    ")], True) is (b not in MAY_BE_ONE[a] + " "))
rows("a raised character in a power is raised there", "UNVERIFIABLE", ("so x^{n¹} was", "and so x<sup>n<sub>1</sub></sup> was"), ("so $x_{n₁}$ was", "and so x<sub>n<sup>1</sup></sub> was"), note=LEVEL)
rows("what stands beside an inner index is raised as the whole is", "UNVERIFIABLE", *[(f"rose {q} in", f"it rose {there} in all") for _, there, q in INNER], note=LEVEL)
rows("and told so it is found", "VERBATIM", *[(f"rose {q} in", f"it rose {there} in all") for q, there, _ in INNER])
rows("and told so it is found", "VERBATIM", *[(f"rose {q} in", f"it rose <math>{IN_IT[t]}</math> in all") for q, t in (("x<sub>n<sub>1</sub></sub>", "x_{n_1}"), ("x<sub>n1</sub>", "x_{n_1}"), ("x<sub>an<sub>1</sub>b<sub>2</sub></sub>", "x_{an_1b_2}"), ("x<sub>n<sub>1</sub>b</sub>", "x_{n_1b}"))])
rows("an index with a sign, a sign alone, and one after a power of several letters", "VERBATIM", *[(f"so {q} was", f"and so k<sub>{t}</sub> was in it") for t in ("+", "−", "+1", "−1", "±1", "∞", "*") for q in (f"$k_{{{t}}}$", f"k_{{{t}}}")], ("so $k_{-}$ was", "and so k<sub>−</sub> was"), ("so $k_{-1}$ was", "and so k<sub>−1</sub> was"),
     *[(f"so $x^{{{p}}}_{{max}}$ was", f"and so x<sup>{p}</sup><sub>max</sub> was in it") for p in ("2", "12", "ab")])
rows("the index of a number is an index to its end", "UNVERIFIABLE", ("so $10_{n1}$ was", f"and so {on(TEN, ('msub', N_), ('msup', ONE))} was"), note=LEVEL)
rows("and so it is", "VERBATIM", ("so $10_{12}$ was", "and so 10₁₂ was"), ("so $10_{12}$ was", "and so 10<sub>12</sub> was"))
rows("a difference of two numbers is no index, nor an index one", "UNVERIFIABLE", ("so 10₋₁ was", "and so 10 − 1 was"), ("so $10 - 1$ was", "and so 10<sub>−1</sub> was"), ("so 10 - 1 was", "and so 10<sub>−1</sub> was"), note=LEVEL)
rows("and each is what it is", "VERBATIM", ("so 10₋₁ was", "and so 10<sub>−1</sub> was"), ("so 10 - 1 was", "and so 10 − 1 was"), ("so 10 − 1 was", "and so 10 - 1 was"), ("in 2010 - 2015 it", "and in 2010 – 2015 it was"))
case("no page is read for a quotation that says neither", D._at_another_height("so x2 was - and - you", None) is False)
for formula in ("<msub><mi>x</mi><mn>2</mn></msub>", "<msup><mn>10</mn><mn>6</mn></msup>", "<msub><mi>CO</mi><mi>n</mi></msub>"):
    for mark in ("<sup>7</sup>", "<sup>a</sup>", "<sup>*</sup>", "<sup>[7]</sup>"):
        page = f"<p>so <math>{formula}</math>{mark} rose</p>"; kinds = [[kind for kind, _ in D._pieces(text)] for text in (next(D._typed(page)), D._formulas(page))]
        case(f"what is raised beside a formula is judged alike, whether or not the formula's heights are kept: {page}", kinds[0] == kinds[1], kinds)
rows("a note mark left out beside it", "UNVERIFIABLE", *[(f"so $R_2$ was high in most of the people who were there", f"and so R² was high{m} in most of the people who were there") for m in ("<sup>[3]</sup>", '<sup><a href="#fn3">3</a></sup>', "[3]", "<sup>*</sup>", " <sup>*</sup> ")], *[("so $R^2$ of men was high", f"and so R₂ of men<sup>{m}</sup> was high in most") for m in ("a", "b")], note=LEVEL)
rows("a times sign or a unit's flat power beside it", "UNVERIFIABLE", *[(f"so $N^x$ {x} $N_y$ was", "and so N<sub>x</sub> × N<sub>y</sub> was in it") for x in "x×"], ("so $σ^v$ = 185 km s-1 was", "and so σ<sub>v</sub> = 185 km s<sup>−1</sup> was in it"), ("so $σ^v$ = 185 km s⁻¹ was", "and so σ<sub>v</sub> = 185 km s<sup>−1</sup> was in it"), note=LEVEL)
SPACED = "<math><msub><mi>χ</mi><mn>2</mn></msub><mo>(</mo><mi>D</mi><mi>R</mi><mo>)</mo></math>"
rows("a formula typed with other spaces", "VERBATIM", *[(f"so $χ_2{q}$ was", f"and so {SPACED} was in it") for q in ("(D R)", " (D R)", "(DR)")])
rows("a formula typed with other spaces, the other way round", "UNVERIFIABLE", *[(f"so $χ^2{q}$ was", f"and so {SPACED} was in it") for q in ("(D R)", " (D R)", "(DR)")], ("so $f^2x$ was", "and so <math><msub><mi>f</mi><mn>2</mn></msub><mo>&#8289;</mo><mi>x</mi></math> was in it"), note=LEVEL)
X2_LOG = "<math><msub><mi>x</mi><mn>2</mn></msub><mi>log</mi><mi>n</mi></math>"
rows("the same letters with other spaces, on the line, say nothing of it", "UNVERIFIABLE", ("$x^2$", "the max 2 of them and x<sub>2</sub> of it"), ("x²", "the max 2 of them and x<sub>2</sub> of it"), ("$x^2 \\log n$", f"the max 2 log n of them and {X2_LOG} of it"), note=LEVEL)
rows("a page that types it on the line, _ and all, says it too", "VERBATIM", *[(f"so {q} was", f"and so x{t}2 was in it and so x{h} was") for q, t, h in (("$x_2$", "_", "²"), ("x₂", "_", "²"), ("$x^2$", "^", "₂"), ("x²", "^", "₂"))])
rows("a name lowered in a formula, and a figure after it", "VERBATIM", ("so $x_{max} 5$ was", "and so <math><msub><mi>x</mi><mi>max</mi></msub><mn>5</mn></math> was in it"))
rows("a sign raised in a formula is no index", "VERBATIM", *[(f"so $x^{{+}}{y}$ was", f"and so <math><msup><mi>x</mi><mo>+</mo></msup><{t}>{y}</{t}></math> was in it") for y, t in (("y", "mi"), ("5", "mn"))])
rows("in tags typed in capitals", "UNVERIFIABLE", ("so x<SUB>2</SUB> was", "and so x² was in it"), ("so x<SUP>2</SUP> was", "and so x₂ was in it"), note=LEVEL)
rows("characters with a form of their own beside it", "UNVERIFIABLE", ("at 5 ℃ the x₂ was", "and at 5 °C the x² was in it"), ("at 5 °C the $x_2$ was", "and at 5 ℃ the x² was in it"), ("the 1⁄2 x² was", "and the ½ x₂ was in it"), note=LEVEL)
rows("the hundredth of them is asked too", "UNVERIFIABLE", ("so " + "x^2 " * 99 + "y^2 was", "and so " + "x² " * 99 + "y₂ was in it"), note=LEVEL)
rows("and those after it", "UNVERIFIABLE", ("so " + "x^2 " * 300 + "y^2 was", "and so " + "x² " * 300 + "y₂ was in it"), note=LEVEL); rows("and all are right", "VERBATIM", ("so " + "x^2 " * 300 + "y^2 was", "and so " + "x² " * 300 + "y² was in it"))
def kept(n, y): return "so " + "x^2 " * n + "y^2 was high[1] in most of the people who were there", "and so " + "x² " * n + f"{y} was high[1] in most[2] of the people who were there"      # one mark is kept and one left out, so it is not all in a row
rows("however many there are, where one mark is kept and one left out", "UNVERIFIABLE", *[kept(n, "y₂") for n in (0, 1, 99, 100, 300)], note=LEVEL); rows("and are right", "VERBATIM", *[kept(n, "y²") for n in (0, 1, 99, 100, 300)], note=MARKS)
rows("another place with nearly the same words says nothing of this one", "UNVERIFIABLE", ("so $R_2$ was as high as ever[1] in most of them", "and so R² was as high as ever[1] in most[2] of them; and yet R₂ was as high as never in it"), note=LEVEL)
rows("nor does one with the same letter, where one mark is kept and another left out", "UNVERIFIABLE",
     *[("the value[1] of $R_2$ rose sharply that day", f"for the value<sup>[1]</sup> of<sup>[2]</sup> R<sup>2</sup> rose sharply that day{more} too") for more in ("", ", and another R<sub>2</sub> rose sharply that day", ", and that of R<sub>2</sub> fell")], ("$R_2$[1] rose in all", "R<sup>2</sup><sup>[2]</sup><sup>[1]</sup> rose in all of them"),
     ("all[1] of that $R_2$ rose in all", "for all<sup>[1]</sup> of<sup>[2]</sup> that R<sup>2</sup> rose in all, and what R<sub>2</sub> rolled"),
     ("it is said that $R_2$ was as high as ever[1] in most of them", "it is said that R² was as high as ever[1] in most[2] of them; and it is said that R₂ was as high as never in it"),
     *[(f"so $χ^2{q}$ was high[1] in most", f"and so {SPACED} was high<sup>[1]</sup> in<sup>[2]</sup> most of them") for q in ("(D R)", "(DR)")],
     *[(f"it[1] was said that {q} rose in all of them", f"it<sup>[1]</sup> was<sup>[2]</sup> said that {q.replace('$R_2$', 'R<sup>2</sup>')} rose in all of them{more}") for q, more in (("all of that $R_2$", "; but of that R<sub>2</sub> rose in it"), ("$R_2$", ", and that x<sub>2</sub> rose in all of them"), ("$R_2$", ", and it was said that R<sub>2</sub> fell"))], note=LEVEL)
rows("and it is right where the page has it so", "VERBATIM", ("the value[1] of $R^2$ rose sharply that day", "for the value<sup>[1]</sup> of<sup>[2]</sup> R<sup>2</sup> rose sharply that day too"),
     ("the value[1] of $R_2$ rose sharply", "for the value<sup>[1]</sup> of<sup>[2]</sup> R<sub>2</sub> rose sharply, and R<sup>2</sup> fell"), ("the value[1] of all that $R_2$ rose", "for the value<sup>[1]</sup> of<sup>[2]</sup> all that R2 rose sharply, and R<sup>2</sup> fell"), note=MARKS)
NOTE = '<sup><a href="#n{0}">{0}</a></sup>'
rows("a mark on each side of it, one kept and one left out, and the letter elsewhere at the other height", "UNVERIFIABLE",
     *[("so high[2] $H_{B}$ all of it", f"for so high<sup>[2]</sup> H<sup>B</sup>{m} all of it, and then <i>H</i><sub>B</sub> again") for m in ("<sup>[3]</sup>", NOTE.format(3), "[3]")], ("so was $y^3$[3] sharply", f"for so was{NOTE.format(2)} y<sub>3</sub>[3] sharply, and then <i>y</i><sup>3</sup> again"), note=LEVEL)
MEN = f"<p>So 2 of R<sub>2</sub> men{NOTE.format(2)} of it all. And R<sup>2</sup> is another.</p>"      # what follows the mark follows the 2 that the quotation begins with
rows("a mark that the quotation only seems to have is no part of what is asked", "UNVERIFIABLE", ("2 of R² men of it", MEN), note=LEVEL); rows("and the index is right as the page has it", "VERBATIM", ("2 of R₂ men of it", MEN), note=NOTES)
rows("a mark that is the index's own figure is no index", "VERBATIM", ("so there^1 value α<sub>2</sub> in[3] y<sub>n</sub> was", f"for so there{NOTE.format(1)} value α<sub>2</sub>{NOTE.format(2)} in[3] <math><msub><mi>y</mi><mi>n</mi></msub></math> was too"), note=NOTES)
rows("a function's name in a formula is a word of its own", "VERBATIM", ("so the log $x_2$ rose", "for so the log <i>x</i><sup>2</sup> rose, and so the <math><mi>log</mi><msub><mi>x</mi><mn>2</mn></msub></math> rose too"),
     ("so the $x_2$ log n rose", "for so the <i>x</i><sup>2</sup> log <i>n</i> rose, and so the <math><msub><mi>x</mi><mn>2</mn></msub><mi>log</mi><mi>n</mi></math> rose too"))
SAYS_SO = [("<title>The value of {} rose</title>", ("R<sup>2</sup>", "R²"), ("R<sub>2</sub>", "R₂")), ('<meta name="description" content="The value of {} rose">', ("R²", "R&sup2;"), ("R₂", "R&#8322;")), ('<meta property="og:title" content="The value of {} rose">', ("R²",), ("R₂",))]
def in_head(quote, head, words="Other words"): return check(quote, words, head)
for head, highs, lows in SAYS_SO:
    for so, other, typed in ((highs, lows, ("$R^2$", "R²", "R<sup>2</sup>")), (lows, highs, ("$R_2$", "R₂", "R<sub>2</sub>"))):
        for q in (f"value of {t} rose" for t in typed):
            for x in so: c = in_head(q, head.format(x)); case(f"a title or a description has it so: {q!r}, {head.format(x)}", c.verdict == "VERBATIM", (c.verdict, c.unreadable))
            for x in other: c = in_head(q, head.format(x)); case(f"and has it the other way: {q!r}, {head.format(x)}", c.verdict == "UNVERIFIABLE" and c.unreadable == D._SAID["level"], (c.verdict, c.unreadable))
            c = in_head(q, head.format("R2")); case(f"and does not say: {q!r}, {head}", c.verdict == "VERBATIM", (c.verdict, c.unreadable))
            for x, y, want in ((so[0], other[-1], "VERBATIM"), (other[0], so[-1], "VERBATIM"), ("R2", other[-1], "UNVERIFIABLE"), (other[0], "R2", "UNVERIFIABLE"), ("R2", so[-1], "VERBATIM")):
                c = in_head(q, head.format(x), f"The value of {y} rose in all"); case(f"and the page has {y}: {q!r}, {head.format(x)}", c.verdict == want, (c.verdict, c.unreadable))
    c = in_head("value of R2 rose", head.format(highs[0])); case(f"a quotation on the line is there: {head}", c.verdict == "VERBATIM", (c.verdict, c.unreadable))
case("a page's text has no marks of what its title raises", D.strip_markup("<title>The value of R<sup>2</sup> and x<sub>1</sub></title>").strip() == "The value of R2 and x1", D.strip_markup("<title>The value of R<sup>2</sup> and x<sub>1</sub></title>"))
text = D.strip_markup('<title>One</title><meta name="description" content="Two"><meta property="og:description" content="Three"><p>Four</p>'); case("nor a sign between its descriptions", text.split() == ["One", "Two", "Three", "Four"], text)
c = in_head("value of R2 fell in all of them", "<title>The value of R<sup>2</sup> rose in all of them</title>"); case("nor have the words beside an accusation", c.verdict == "NOT_VERBATIM" and not D._MARKS.search(repr(D.citation_json(c))) and "r2 rose" in c.near_miss, (c.verdict, c.near_miss))
rows("a mark after an index that a formula sets", "VERBATIM", *[(f"it[1] was {q} of all that", f"for it<sup>[1]</sup> was {f}{m} of all that too") for q, f in ((q, f"<math><msub><mi>{b}</mi>{i}</msub></math>") for q, b, i in (("$x_B$", "x", "<mi>B</mi>"), ("$β_2$", "β", "<mn>2</mn>"), ("$H_{10}$", "H", "<mn>10</mn>"))) for m in ("[2]",)], note=MARKS); rows("and one that is a link", "VERBATIM", ("it[1] was $β_2$ of all that", f"for it<sup>[1]</sup> was <math><msub><mi>β</mi><mn>2</mn></msub></math>{NOTE.format(2)} of all that too"), note=NOTES)
rows("and with the index raised", "UNVERIFIABLE", *[(f"it[1] was {q} of all that", f"for it<sup>[1]</sup> was {f}{m} of all that too") for q, f in ((q, f"<math><msub><mi>{b}</mi>{i}</msub></math>") for q, b, i in (("$x^B$", "x", "<mi>B</mi>"), ("$β^2$", "β", "<mn>2</mn>"), ("$H^{10}$", "H", "<mn>10</mn>"))) for m in ("[2]", NOTE.format(2))], note=LEVEL)
TWINS = [("the Δx² rose", "∆x{}"), ("the $\\sum x^2$ rose", "Σx{}"), ("the $\\prod x^2$ rose", "Πx{}"), ("the Hawaiʻi x² rose", "Hawai'i x{}"), ("the 5½ x² rose", "5 1/2 x{}"), ("the 1.5*10^6 x² rose", "1.5 × 10<sup>6</sup> x{}"), ("the 37 0C x² rose", "37 °C x{}"), ("the 37^oC x² rose", "37 °C x{}"), ("the R&sup2; x² rose", "R² x{}"), ("the Луна x² rose", "Луна́ x{}")]
rows("a sign or a letter that has two characters stands before it", "VERBATIM", *[(q, f"for so the {p.format('<sup>2</sup>')} rose in all") for q, p in TWINS]); rows("and it is the other way", "UNVERIFIABLE", *[(q, f"for so the {p.format('<sub>2</sub>')} rose in all") for q, p in TWINS], note=LEVEL)
rows("typed as HTML names it", "UNVERIFIABLE", ("the R&sup2; rose", "for so the R<sub>2</sub> rose in all"), ("the R&#8322; rose", "for so the R<sup>2</sup> rose in all"), note=LEVEL); rows("and the page has it so", "VERBATIM", ("the R&sup2; rose", "for so the R<sup>2</sup> rose in all"), ("the R&#8322; rose", "for so the R<sub>2</sub> rose in all"))
def signed(n, y): return "so at 1.5*10^6 " + " ".join(f"a{k}b^2" for k in range(n)) + " $y^2$ was", "and so at 1.5 × 10<sup>6</sup> " + " ".join(f"a{k}b²" for k in range(n)) + f" {y} was in it"      # typed with a sign of its own, it is asked word by word
rows("then its words are asked one by one, a hundred of them", "UNVERIFIABLE", signed(0, "y₂"), signed(98, "y₂"), note=LEVEL); rows("and are right", "VERBATIM", signed(0, "y²"), signed(98, "y²")); rows("and more than those are not told", "UNVERIFIABLE", signed(99, "y²"), signed(99, "y₂"), note=LEVEL)
rows("a word that the page has nowhere says nothing", "VERBATIM", ("at 37^oC it rose", "so at 37 °C it rose in all")); rows("a word is asked as a whole one", "UNVERIFIABLE", ("at 37^oC the $x_2$ rose", "so at 37 °C the x² rose, and max<sub>2</sub> fell"), note=LEVEL)

import random
R, WORDS, NAMES = random.Random(20261224), "the value of all that rose sharply on day two was said to be high in most people who were there and it fell".split(), [(b, i) for b in ("R", "x", "T", "CO", "Ca", "α") for i in ("2", "3", "i", "max", "n", "0", "a", "B")]
MADE = (("<sup>[{0}]</sup>", "[{0}]"), ('<sup><a href="#n{0}">{0}</a></sup>', "^{0}"), ('<sup><a href="#n{0}">[{0}]</a></sup>', "[{0}]"), ("[{0}]", "[{0}]"))
def index(b, i, up): tag = "sub" if not up else "sup"; return R.choice((f"{b}<{tag}>{i}</{tag}>", f"<i>{b}</i><{tag}>{i}</{tag}>", f"<math><m{tag}><mi>{b}</mi><m{'n' if i.isdigit() else 'i'}>{i}</m{'n' if i.isdigit() else 'i'}></m{tag}></math>"))
def typed(b, i, up): return R.choice((f"${b}{'_^'[up]}{{{i}}}$", f"{b}<{('sub', 'sup')[up]}>{i}</{('sub', 'sup')[up]}>"))
wrong, doubted, asked = [], [], 0
for _ in range(500):                                                           # a sentence of words, indices and note marks; a quotation of it leaves some marks out, and says one index the other way
    page, said, names = [], [], R.sample(NAMES, 3)
    for n in range(R.randint(5, 11)):
        name = names.pop() + (R.random() < .5,) if names and R.random() < .35 else None
        mark = R.choice(MADE) if R.random() < .6 else None; page.append((index(*name) if name else R.choice(WORDS)) + (mark[0].format(n + 1) if mark else "")); said.append((name or re.sub(r"<.*|\[.*", "", page[-1]), mark[1].format(n + 1) if mark and not (name and mark[1][0] == "^") and R.random() < .5 else ""))
    heights = [k for k, (w, _) in enumerate(said) if isinstance(w, tuple)]
    if not heights: continue
    other = R.choice(heights); b, i, up = said[other][0]; asked += 1
    html = f"<p>For {' '.join(page)} too.</p><p>And then {' '.join(R.sample(WORDS, 6))} {index(b, i, R.random() < .5)} again.</p>"
    q, q2 = (" ".join((typed(*w[:2], w[2] ^ (k == flip)) if isinstance(w, tuple) else w) + m for k, (w, m) in enumerate(said)) for flip in (None, other))
    if D.find_written(q2, html)[0] in D._FOUND: wrong.append((q2, html))
    if D.find_written(q, html)[0] == "level": doubted.append((q, html))
case(f"random sentences: none of {asked} passes with an index the other way", asked > 400 and not wrong, (asked, wrong[:2])); case("and none that is right is doubted for it", not doubted, doubted[:2])
# Typed with a sign of its own, 5*10^3, a quotation is on no page word for word: then each of its raised words is asked with as many of its neighbours as the page has.
LEFT, RIGHT = "ten big red old new hot dry few".split(), "sea sun sky day men cat dog fox".split()
def beside(before, after, here, there="", shared=(0, 0), told="$x^2$", typed="*10^3", set_="×10<sup>3</sup>"):
    """`told` between so many words and then two such products; the page has `here` in its place, and `there` in another, beside as many of these words as `shared` says."""
    around = lambda x, times: " ".join(["so it is", f"5{times}", *LEFT[8 - before:], x, *RIGHT[:after], f"5{times}", "too"])
    return around(told, typed), f"<p>{around(here, set_)} and all.</p>" + f"<p>But {' '.join([*LEFT[8 - shared[0]:], there, *RIGHT[:shared[1]]])} then.</p>" * bool(there)
NEIGHBOURS = {(8, 8): (3, 3), (3, 3): (3, 0), (3, 0): (1, 0), (0, 3): (0, 1), (1, 1): (1, 0), (1, 0): (0, 0), (0, 1): (0, 0), (0, 0): None}      # how many words stand between it and the products, and how many of them stand elsewhere too
for (b, a), fewer in NEIGHBOURS.items():
    there = {} if fewer is None else {"shared": fewer}
    rows(f"the other way beside {b} and {a} words", "UNVERIFIABLE", beside(b, a, "x<sub>2</sub>", "x<sup>2</sup>" if there else "", **there), note=LEVEL)
    rows(f"and as it is said beside {b} and {a} words", "VERBATIM", beside(b, a, "x<sup>2</sup>", "x<sub>2</sub>" if there else "", **there), *[beside(b, a, "x2", "x<sub>2</sub>", **there)] * bool(there))
rows("a part of a word is not the word", "UNVERIFIABLE", *[beside(0, 0, "x<sub>2</sub>", other, typed=t, set_=u) for other in ("max<sup>2</sup>", "x<sup>2n</sup>", "x<sup>2</sup>y") for t, u in (("*10^3", "×10<sup>3</sup>"), ("×10^3", "*10<sup>3</sup>"))], note=LEVEL)
rows("one of two words the other way", "UNVERIFIABLE", *[beside(3, 3, f"x<{i}>2</{i}> or y<{j}>2</{j}>", told="$x^2$ or $y^2$") for i, j in (("sup", "sub"), ("sub", "sup"))], note=LEVEL)
rows("a place that may be meant settles it", "VERBATIM", ("so $x^{n1}$ is", "so x<sup>n<sub>1</sub></sup> is, and so x<sub>n1</sub> is"))
rows("a private character in the page raises nothing", "UNVERIFIABLE", *[("so $x_2$ was", f"and so x{mark}<sup>2</sup> was in {more}") for mark in "\ufdd6\ufdd7\ufdd9" for more in ("it", "y<sup>n<sub>1</sub></sup>")], note=LEVEL)
rows("and one kept beside it", "UNVERIFIABLE", ("so $R_2$ was high[3] in most", "and so R² was high[3] in most of them"), ("so $R_2$ was high^3 in most", "and so R² was high<sup>3</sup> in most of them"), note=LEVEL)
rows("a mark raised in both", "VERBATIM", *[(f"most people{q} said so", f"and most people{m} said so to us") for q in ("^1", "$^1$", "¹", "<sup>1</sup>") for m in ("<sup>1</sup>", '<a href="#fn1">1</a>', "¹")])
rows("signs that raise and lower nothing", "VERBATIM", *[(q, f"and so {D.html.escape(p)} is in it") for q, p in (("the max_length of it is", "the max_length of it"), ("the `max_length` of it is", "the max_length of it"), ("a ^ b is", "a ^ b"), ("a_ b^ is", "a_ b^"), ("so {x} is", "{x}"))])
c = check("so $R_2$ was high", "so R<sup>2</sup> was high, and more of it"); case("it is said why, and nothing is accused", c.verdict == "UNVERIFIABLE" and c.unreadable == D._SAID["level"] and not c.near_miss, (c.verdict, c.unreadable, c.near_miss))
for text, line, under in (([("", "x² and y₂ of it")], "x2 and y2 of it", " ^      _      "), ([("", "x"), ("unclear", "2"), ("", " y"), ("low", "2"), ("", "z")], "x2 y2z", " ^  _ "), ([("", "a, b^{(-n)} (c) "), ("mark", "*"), ("", " d")], "a b-n c d", "   ^^    "), ([("", "2 × 3^k")], "2 x 3k", "     ^"), ([("", "Straße^ﬁ")], "strassefi", "       ^ "), ([], "", ""),
                          ([("", "a"), ("low", "−1"), ("", " b")], "a-1 b", " __  "), ([("", "a"), ("low", "−"), ("", " b")], "a-b", "   "), ([("", "x^* b")], "x b", "   "), ([("", "x^*"), ("low", "12")], "x 12", "  __"), ([("", "x"), ("low", "12")], "x12", " __"), ([("", "x_12 or x_{12}3 or x^{n_{1}2}3 or x₁₂3")], "x12 or x123 or xn123 or x123", " _      __      ^d^      __ "), ([("", "[x] - 1")], "x-1", " = "), ([("", "x^{nm_{12}ab}3 x_{nm^{12}ab}3 x^{a_{b^{c}d}e}f x^{a_{b^{c}}}d x^{_{1}2}3")], "xnm12ab3 xnm12ab3 xabcdef xabcd x123", " ".join((" ^^dd^^ ", " __UU__ ", " ^dUd^ ", " ^dU ", " d^ "))), ([("", "x"), ("part", "^{n_1}"), ("low", "2^3")], "xn123", " ^d_U"), ([("", "x^{a^{b}} y_{c^{d}} z_{e_{f}}")], "xab ycd zef", " ^u  _U  _D"), ([("", "x - 1, x – n, x-1, x -1, x - 12 of it, x2 - 1, 2 - 1, x - no, (x) − 1, (x)−(1) --- a — b=c")], "x-1 x-n x-1 x-1 x-12 of it x2-1 2-1 x-no x-1 x-1-a-b c", " =   =           =           =   =   =    =     = =   "), ([("part", "2"), ("", "x")], "2x", "^ "), ([("", "a "), ("low", "\ufe70"), ("", " b")], "a b", "   ")):
    case(f"the words in a row, and what is raised of them: {text}", D._heights(text) == (line, under), D._heights(text))
for sign, raised in (*[(x, True) for x in ("", "(", "[", "|", "-", "+", "\u2010", "\u2011", "\u2012", "–", "−", "±", "∓", ".", "-(", "−(", "(-", "[−", "|−", "−|", "−[", "+.", "−.", "(.", "(−(", "((")], *[(x, False) for x in ("*", ",", "'", "—", "(((", "--", " ")]):
    got = D._heights([("", f"x^{sign}ny was")])
    dash, up = any(c in "-\u2010\u2011\u2012–—−" for c in sign), "^" if raised else " "
    case(f"a sign between ^ and its letter: {sign!r}", got == ((f"x{'-' if dash else ' ' * bool(sign)}ny was", " " + (up if dash else " " * bool(sign)) + up + "     ")), got)
rows("what is copied sign by sign from a page that shows its tags has the page's heights", "VERBATIM", *[(f"so {q} was", f"and so {D.html.escape(q, quote=False)} was in it") for q in ("x<sub>2</sub>[1]_<sub>2</sub>$x^2$²", "¼\\<sup>2</sup>²⁄₂", "².$x_2$<sub>2</sub>⁻", "R<sub>2</sub>⁻$x_2$**$x^2$°²", "R<sub>2</sub>`³②′]a")])
S, H, E = D._SUNK, D._RISEN, D._ENDED      # what is lowered, what is raised, and where it ends
for text, line, under in (([("", f"x^(a{S}b){E} more c")], "xab more c", " ^d       "), ([("", f"x{S}a"), ("unclear", "1"), ("", f"b{E}c")], "xa1bc", " _U_ "), ([("", "x^(a b, x^{a b")], "x a b xa b", "  ^       "), ([("", "x^{a)b}c y^(a}b)c")], "xa bc yabc", " ^ ^   ^^ "),
                          ([("", "f(x^2) + (y)_1")], "f x2 y 1", "   ^   _"), ([("part", f"a^{{b}}c{S}d{E}e"), ("", "f")], "abcdef", "^u^d^ "), ([("", f"x{H}a^b{E}c")], "xabc", " ^u "), ([("", f"x{S}n_max{E} y")], "xnmax y", " _DDD  "), ([("", f"x^(a_6{E}b)c")], "xa6bc", " ^d^ "), ([("", f"x{H}ab - c{E} - d")], "xab-c-d", " ^^^^= "), ([("", f"x{S}_1{E}2"), ("low", "3")], "x123", " _ _"), ([("low", "^{ab}"), ("", " c")], "ab c", "__  ")):
    case(f"pieces in pieces, and what is raised of them: {ascii(text)}", D._heights(text) == (line, under), D._heights(text))
RR, SHORT, DEEP = random.Random(301), {"^": dict(zip("1234n", "¹²³⁴ⁿ")), "_": dict(zip("1234", "₁₂₃₄"))}, {"^^": "u", "^_": "d", "_^": "U", "__": "D"}
def nest(depth=0):
    """Letters, figures and signs in a row, with raised and lowered pieces, and these with pieces of their own: [text or (^ or _, row)]."""
    return [RR.choice("abcgkmnprt")] + [(RR.choice("^_"), nest(depth + 1) if RR.random() < .6 else [RR.choice("agkn1234")]) if depth < 4 and RR.random() < .5 else RR.choice(("b", "7", "+r", "/k", "(t)", "(v/2)", "−s")) for _ in range(RR.randint(1, 3))]
def heights_of(row, line, over=""): return [(c.replace("−", "-"), DEEP.get(over[-2:], over or (line if c == "−" else " "))) if isinstance(x, str) else c for x in row for c in ((c for c in x if c.isalnum() or c == "−") if isinstance(x, str) else heights_of(x[1], line, over + x[0]))]
def set_as(way, row, in_marks=False):
    out = []
    for x in row:
        if isinstance(x, str): out += [f"<mi>{c}</mi>" if c.isalpha() else f"<mn>{c}</mn>" if c.isdigit() else f"<mo>{c}</mo>" for c in x] if way == "math" else [x]; continue
        way_of, sign, short, tag, mark = RR.randrange(5), x[0], SHORT[x[0]].get("".join(map(str, x[1]))), *(("sup", H) if x[0] == "^" else ("sub", S))
        inner = set_as(way, x[1], way_of < 3)
        if way == "math": out[-1] = f"<m{tag}>{out[-1]}<mrow>{inner}</mrow></m{tag}>"
        elif way == "tags": out.append(short if short and way_of < 3 else f"<{tag}>{inner}</{tag}>")
        else: out.append(sign + inner + E if len(inner) == 1 and not in_marks and way_of != 1 else [mark + inner + E, mark + sign + inner + E, f"{H}^{{{inner}}}{E}" if sign == "^" else mark + inner + E, f"{sign}{{{inner}}}", f"{sign}({inner})"][way_of])
    return "".join(out)
rows_made, wrong = [nest() for _ in range(500)], []
for row in rows_made:
    for way in ("tags", "math", "marks"):
        text = set_as(way, row); page = D._formulas(f"so {'<math>' * (way == 'math')}{text}{'</math>' * (way == 'math')} is"); parts = [("", text)] if way == "marks" else D._pieces(page, 0, True)
        got = [(c, h) for c, h in zip(*D._heights(parts)) if c != " "][slice(None) if way == "marks" else slice(2, -2)]
        if got != heights_of(row, "=" if way == "math" else " "): wrong.append((way, ascii(text), got))
        if way != "marks" and [(k, D._MARKS.sub("", t)) for k, t in parts] != D._pieces(D._MARKS.sub("", page), 0): wrong.append(("other pieces", way, text))
LONG_ONE = "so y<sup>n<sub>h(a/5)(n/3)</sub>(t/8)(b/4)</sup><sup>4</sup>(n/7) is"; case("a mark takes no room in what is remembered of a piece", [(k, D._MARKS.sub("", t)) for k, t in D._pieces(LONG_ONE, 0, True)] == D._pieces(LONG_ONE, 0), D._pieces(LONG_ONE, 0, True))
case("in 500 made rows, up to five deep, the height of every letter and figure is known; and the marks for it change no piece", not wrong, sorted(wrong, key=lambda w: len(w[1]))[:2])
case("the same with nothing between them", D._heights([("", "a, b^{(-n)} (c) "), ("low", "2"), ("", " d")], "") == ("ab-nc2d", "  ^^ _ "), D._heights([("", "a, b^{(-n)} (c) "), ("low", "2"), ("", " d")], ""))
# ---------------------------------------------------------------- a power's sign, whichever hyphen it is; marks in a row; what stands in a tag's own words
HYPHENS_ALL = "-\u2010\u2011\u2012–—―−\ufe63\uff0d"
for h in HYPHENS_ALL:
    for page in (f"10<sup>{h}6</sup>", f"10<sup>{h} 6</sup>", f"10<sup>&#{ord(h)};6</sup>", f"<math><msup><mn>10</mn><mrow><mo>{h}</mo><mn>6</mn></mrow></msup></math>", f"<math><msup><mn>10</mn><mn>{h}6</mn></msup></math>", f"10<sup>{h}</sup>6", f"10<sup>{h}</sup> 6", f"10<sup><i>{h}</i>6</sup>"):
        rows(f"a power's minus sign typed {h!a}", "VERBATIM", *[(f"about {q} of it", f"it is about {page} of it") for q in ("10⁻⁶", "10^-6", "10^{-6}", "$10^{-6}$", f"10^{h}6", f"10<sup>{h}6</sup>")])
        rows(f"and set flat {h!a}", "NOT_VERBATIM", *[(f"about {q} of it", f"it is about {page} of it") for q in ("10-6", "10−6", "10 - 6")], note=NUMBER)
    rows(f"a lowered one typed {h!a}", "VERBATIM", *[(f"so {q} of it", f"it is so x<sub>n{h}1</sub> of it") for q in ("xₙ₋₁", "xn-1", f"xn{h}1")])
rows("a plus raised alone before a number", "NOT_VERBATIM", *[(f"about {q} of it", f"it is about {b}<sup>+</sup>{g}6 of it") for b in ("10", "2") for g in ("", " ") for q in (f"{b}+6",)], note=NUMBER)
rows("and what it is", "VERBATIM", *[(f"about {b}^+6 of it", f"it is about {b}<sup>+</sup>{g}6 of it") for b in ("10", "2") for g in ("", " ")], ("the Na+ 6 of it", "it is the Na<sup>+</sup> 6 of it"), ("a CD4- 6 of it", "it is a CD4<sup>−</sup> 6 of it"), ("about 10-6 of it", "it is about 10<sup>-</sup><sub>6</sub> of it"))
LINKED = ("10<sup><a href='#x'>{0}</a></sup>", "10<a href='#x'><sup>{0}</sup></a>", "10<sup><a href='#cite_note-1'>{0}</a></sup>")
rows("a link that begins with a sign may be no note", "UNVERIFIABLE", *[("about 10 of it", f"it is about {t.format(x)} of it") for t in LINKED for x in ("-6", "−6", "+6", "–6", "-n")], *[("a speed of 5 m/s then", f"with a speed of 5 m/s{t.format(x)[2:]} then") for t in LINKED[:2] for x in ("-1", "−1")], note=DOUBT)
rows("but one that goes on from a note is one", "VERBATIM", *[("most of the men said", f"and most of the men<sup><a href='#x'>1</a>{x}</sup> said so") for x in ("<a href='#y'>–5</a>", "–<a href='#y'>5</a>", "<a href='#y'>-5</a>")], *[("most of the men said", f"and most of the men<sup><a href='#x'>1</a></sup><sup><a href='#y'>{x}5</a></sup> said so") for x in "–-"], note=NOTES)
# several marks in a row between a number and a point
RUNS = ("<sup>1</sup>", "<sup>1</sup>,<sup>2</sup>", "<sup>1</sup><sup>,</sup><sup>2</sup>", "<sup><a href='#x'>1</a></sup>", "<sup><a href='#x'>1</a></sup><sup><a href='#y'>2</a></sup>", "<sup><a href='#x'>1</a></sup>, <sup><a href='#y'>2</a></sup>", "<sup>a</sup>,<sup>b</sup>", "<sup>*</sup><sup>†</sup>")
rows("what is raised between a number and its point", "UNVERIFIABLE", *[(f"rose by 5{x}25 in all", f"it rose by 5{r}{x}25 in all of them") for r in RUNS for x in (".", ",", ":", "/")], note=DOUBT)
rows("before a sentence's own point it is a note", "VERBATIM", *[(f"rose by 5{x} then", f"it rose by 5{r}{x} then it fell") for r in RUNS[3:6] for x in ".,"], note=NOTES)
rows("a mark in square brackets is one everywhere", "VERBATIM", *[(f"rose by 5{x}25 in all", f"it rose by 5{r}{x}25 in all of them") for r in ('<sup class="reference">[1]</sup>', '<sup class="reference">[1]</sup><sup class="reference">[2]</sup>') for x in ".,:/"], note=MARKS)
for page in ("<sup><a href='#x'>1</a></sup>.25 of the men said so, and 5", "<sup><a href='#x'>1</a></sup><sup><a href='#y'>2</a></sup>.25 of the men said so, and 5"):
    kinds = [kind for kind, _ in D._pieces(page)]; case(f"a page that begins with a mark: {page}", kinds[1] == "note" and "unclear" not in kinds, kinds)
rows("the comma between two that may be marks", "UNVERIFIABLE", *[(f"of {w} in it", f"it is made of {h}<sup>1</sup>{x}<sup>2</sup> in it") for w, h in (("H2O", "H<sub>2</sub>O"),) for x in (",", ", ", ";", "–")], note=DOUBT)
# what the page's own tags say
rows("a tag's words in capitals", "VERBATIM", *[("the men who came", f'and the men<{t} style="{x}">1</sup> who came'.replace("</sup>", f"</{t.split()[0]}>")) for t in ("sup", 'span class="sup"') for x in ("DISPLAY: NONE", "Display:None", "display:none")], ("about 10^6 of it", "it is about <MATH><msup><mn>10</mn><mn>6</mn></msup></MATH> of it"), ("about 10^6 of it", "it is about <mAtH><mSup><mN>10</mN><mn>6</mn></mSup></mAtH> of it"))
rows("a style that sets the line again", "VERBATIM", *[("about 106 of it", f'it is about 10<span class="{c}" style="vertical-align: {v}">6</span> of it') for c in ("sup", "superscript") for v in ("baseline", "BASELINE")])
rows("and one that does not", "NOT_VERBATIM", *[("about 106 of it", f'it is about 10<span class="sup" style="{v}">6</span> of it') for v in ("", "color: red", "vertical-align: super")], note=NUMBER)
KATEX = '<span class="{0}"><span class="katex-mathml"><math><msup><mn>10</mn><mn>6</mn></msup></math></span><span class="katex-html" aria-hidden="true"><span class="vlist">106</span></span></span>'
rows("a drawn formula's flat copy", "NOT_VERBATIM", *[("about 106 of it", f"it is about {before}{KATEX.format('katex')} of it") for before in ("", '<img alt="<b>">', "<i title='a > b'></i>")], note=NUMBER)
rows("a tag inside a tag's own words opens nothing", "NOT_VERBATIM", *[("about 106 of it", f'<img alt={q}{t}{q}>it is about {KATEX.format("katex")} of it{e}') for q in "\"'" for t, e in (("<script>", ""), ("<style>", ""), ("a <math> b", ""), ("<!-- ", ""), ("<noscript>", ""))], note=NUMBER)
rows("a fraction in tags of its own", "NOT_VERBATIM", *[("about 31/2 of it", f"it is about {h} of it") for h in ("3<span>1</span>/<sub>2</sub>", "3<span>1/2</span>", "3<b>1</b>/2")])
rows("and it is one", "VERBATIM", *[("about 3 1/2 of it", f"it is about {h} of it") for h in ("3<span>1</span>/<sub>2</sub>", "3<span>1/2</span>", "3<b>1</b>/2")])
rows("a date is no fraction", "VERBATIM", *[(f"since {q} it", f"and since {h} it was") for q, h in (("21/2/2020", "2<b>1</b>/2/2020"), ("21/12/2020", "2<b>1</b>/12/2020"), ("11/2/20", "1<b>1</b>/<b>2</b>/20"))])
# a character's number that no program reads: up to v0.9.0 it ended the check
for n in ("9" * 4301, "0" * 4400 + "54", "9" * 5000):
    for what, quote, page in (("a page", "so it was", f"and so it was &#{n}; of it"), ("a tag", "so it was", f'and <a href="&#{n};">so</a> it was <span title="&#{n};">of</span> it'), ("a formula", "so it was", f"and so it was <math><mn>&#{n};</mn></math> of it"), ("a quotation", f"so it &#{n}; was", "and so it was of it")):
        try: verdict = check(quote, page).verdict
        except Exception as e: verdict = repr(e)[:60]
        case(f"a character's number of {len(n)} figures in {what}", verdict == ("NOT_VERBATIM" if what == "a quotation" and int(n[:1]) else "VERBATIM" if what != "a quotation" else verdict) and verdict in ("VERBATIM", "NOT_VERBATIM", "UNVERIFIABLE"), verdict)
rows("the character that a long number names", "NOT_VERBATIM", ("it is about 10", f"it is about 10&#{'0' * 4400}54; of it"), note=INSIDE); rows("and raised", "NOT_VERBATIM", ("about 106 of it", f"it is about 10<sup>&#{'0' * 4400}54;</sup> of it"), note=NUMBER)
rows("a power in raised brackets", "VERBATIM", *[(f"about {q} of it", f"it is about {h} of it") for q, h in (("10⁽⁶⁾", "10<sup>(6)</sup>"), ("10⁽⁶⁾", "10(6)"), ("10(6)", "10<sup>(6)</sup>"), ("2⁽ⁿ⁾", "2<sup>(n)</sup>"), ("10⁽⁻⁶⁾", "10<sup>(−6)</sup>"), ("10⁽⁻⁶⁾", "10<sup>−6</sup>"), ("$10^{(-6)}$", "10<sup>−6</sup>"), ("$10^{(-6)}$", "10<sup>(−6)</sup>"), ("10^(-6)", "10<sup>−6</sup>"))])
for q, h in (("106", "10<sup>(6)</sup>"), ("10⁽⁶⁾", "106"), ("10⁽⁻⁶⁾", "10<sup>6</sup>"), ("10⁽⁻⁶⁾", "10-6"), ("$10^{(-6)}$", "10<sup>6</sup>"), ("$10^{(-6)}$", "10-6"), ("10⁽⁶⁾", "10<sup>(7)</sup>")): case(f"and it is no other number: {q} on {h}", check(f"about {q} of it", f"it is about {h} of it").verdict == "NOT_VERBATIM")
# what is raised with round brackets of its own: a signed number loses them, anything else keeps them; told on the line, as PubMed has 10(-6), it may be either
UP_THERE = str.maketrans("0123456789+-−()ni", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁻⁽⁾ⁿⁱ")
for b in ("10", "kg", "CD4", "(a + b)"):
    for x in ("-6", "+6", "-1234"):
        ways = [f"{b}<sup>({x})</sup>", f"{b}<sup>{x}</sup>", b + f"({x})".translate(UP_THERE), b + x.translate(UP_THERE), f"{b}^({x})", f"{b}^{{{x}}}"]
        rows(f"a signed number in raised brackets, or without them: {b} {x}", "VERBATIM", *[(f"about {q} of it", f"it is about {h} of it") for q in ways for h in ways])
        rows(f"and in brackets on the line: {b} {x}", "UNVERIFIABLE", *[(f"about {q} of it", f"it is about {h} of it") for w in ways for q, h in ((f"{b}({x})", w), (w, f"{b}({x})"))], note=RAISED)
        rows(f"which is no other number: {b} {x}", "NOT_VERBATIM", (f"about {b}({x}9) of it", f"it is about {ways[1]} of it"), (f"about {ways[1]} of it", f"it is about {b}({x}9) of it"))
    for x in ("6", "1234", "n", "+", "2-"):
        ways = [f"{b}<sup>({x})</sup>", b + f"({x})".translate(UP_THERE), f"{b}({x})"]
        rows(f"anything else in raised brackets has them: {b} {x}", "VERBATIM", *[(f"about {q} of it", f"it is about {h} of it") for q in ways for h in ways])
        for w in ways:
            for q, h in ((w, f"{b}<sup>{x}</sup>"), (b + x.translate(UP_THERE), w)): case(f"and is not the same without: {q} on {h}", check(f"about {q} of it", f"it is about {h} of it").verdict == "NOT_VERBATIM")
rows("a half-life with its fraction in brackets", "UNVERIFIABLE", *[(f"a {q} of 5 h", f"with a {h} of 5 h in all") for x in ("t<sub>1/2</sub>", "t1/2") for q, h in (("t(1/2)", x), (x, "t(1/2)"))], note=RAISED)
rows("a raised sum's flat copy, with its brackets", "UNVERIFIABLE", *[(f"about {q} of it", f"it is about {h} of it") for b in ("2", "x", "(a + b)") for x in ("n+1", "n-1", "n + 1", "1/2", "-1/2") for w in (f"{b}<sup>({x})</sup>", f"{b}<sup>{x}</sup>", f"{b}^({x})") for q, h in ((f"{b}({x})", w), (w, f"{b}({x})"))], note=RAISED)
rows("a letter with a minus sign in raised brackets", "VERBATIM", ("about 2(-n) of it", "it is about 2<sup>(-n)</sup> of it"), ("about 2⁽⁻ⁿ⁾ of it", "it is about 2<sup>(-n)</sup> of it")); rows("and without them", "UNVERIFIABLE", ("about 2(-n) of it", "it is about 2<sup>-n</sup> of it"), ("about 2⁻ⁿ of it", "it is about 2(-n) of it"), note=RAISED)
rows("no factor is a power", "NOT_VERBATIM", ("where fx+1 = 5 is", "and where f(x+1) = 5 is so"), ("where nn-1/2 is", "and where n(n-1)/2 is so"), ("about 2n+1 of it", "it is about 2(n+1) of it"), ("about 2(n+2) of it", "it is about 2<sup>(n+1)</sup> of it"), ("about 5(-3) of it", "it is about 5−3 of it"))
rows("a function of a sum beside a power", "UNVERIFIABLE", ("where f(x+1) = 2^n + 1 is", "and where f(x+1) = 2<sup>n+1</sup> is so"), note=RAISED); rows("and as it is", "VERBATIM", ("where f(x+1) = 2^(n+1) is", "and where f(x+1) = 2<sup>n+1</sup> is so"), ("where n(n-1)/2 is", "and where n(n−1)/2 is so"))
rows("a raised plus after a figure", "VERBATIM", *[(f"about {q} of it", f"it is about {h} of it") for a in ("10", "CD4", "Ca2") for z in ("(T)", "T", "/x", ", x", "+x") for q, h in ((f"{a}⁺{z}", f"{a}<sup>+</sup>{z}"), (f"{a}⁺{z}", f"{a}+{z}"), (f"{a}+{z}", f"{a}⁺{z}"))])
# after a bracket that opens, and after =, a sign with whatever spaces is the number's own
for o in ("(", "n = ", "[", "{", "n < ", "n > ", "n ≤ ", "n ≥ ", "n ≈ "):
    for f in ("5", ".5", "$5", "$.5", "x")[:5 if o in ("(", "n = ") else 1] + ("(x + 1)", "kT") * (o == "n = "):
        forms = [f"{o}{g}{m}{t}{f}" for m in "-‐‒–−" for g in ("", " ") for t in ("", " ")]
        rows(f"a sign after {o}before {f}", "VERBATIM", *[(f"so {q} was", f"and so {h.replace('<', '&lt;')} was it") for x in forms for q, h in ((x, f"{o}−{f}"), (f"{o}−{f}", x))])
# money, and TeX
rows("a formula with its units, or with a word", "VERBATIM", *[(f"was ${q}$ in", f"and it was {h} in all") for q, h in (("5 mg / kg", "5 mg / kg"), ("20 mm = 2 cm", "20 mm = 2 cm"), ("100 km / h", "100 km / h"), ("10 ms < 50 ms", "10 ms &lt; 50 ms"), ("1 if x > 0", "1 if x &gt; 0"), ("5 in = 12.7 cm", "5 in = 12.7 cm"), ("3 hours", "3 hours"), ("2 sin x", "2 sin x"))])
rows("money between two signs", "NOT_VERBATIM", *[(f"was ${q}$ in", f"and it was {q} in all") for q in ("50 million", "50 billion", "2 trillion", "50 over 10", "5 up to 10", "5 to 10", "5 and 10", "5 or 10", "5 per 10", "5 plus 10", "5 million more", "5 for 10", "5 by 10")])
rows("TeX raises one character alone, and goes on", "UNVERIFIABLE", *[(f"so ${q}$ was", f"and so {h} was in it") for q, h in (("e^{x^2y}", "e<sup>x<sup>2</sup></sup><sub>y</sub>"), ("e^{x^2 y_1}", "e<sup>x<sup>2</sup></sup><sub>y<sub>1</sub></sub>"), ("e^{x^{2}y}", "e<sup>x<sup>2</sup></sup><sub>y</sub>"), ("e^{x^2(y)}", "e<sup>x<sup>2</sup></sup><sub>(y)</sub>"))], note=LEVEL)
rows("and it is so", "VERBATIM", *[(f"so ${q}$ was", f"and so {h} was in it") for q, h in (("e^{x^2y}", "e<sup>x<sup>2</sup>y</sup>"), ("e^{x^2 y_1}", "e<sup>x<sup>2</sup>y<sub>1</sub></sup>"), ("x^2y", "x<sup>2</sup>y"), ("x^{10}y", "x<sup>10</sup>y"))])
# a dash with a space on either side, a minus sign, and what nobody can tell from either
BEFORE, AFTER_IT = ("growth", "in 2024", "Q3", "by 10%", "by $50", "at 37 °C", "(a)", "so x"), ("5%", ".5 mg", "$5", "x", "(x + 1)")
ITS_OWN, A_BREAK, EITHER = (" -", " −", " –", " \u2010", " \u2011"), (" - ", " – ", " — ", "—", " −  ", " ―", "— "), ("-", "−", "–", "- ", "\u2011")
for before in BEFORE:
    for after in AFTER_IT:
        told, there = (lambda x: f"was {before}{x}{after} of"), (lambda x: f"It was {before}{x}{after} of it.")
        rows(f"a dash told as a minus sign, or the reverse: {before} {after}", "UNVERIFIABLE", *[(told(x), there(y)) for a, b in ((ITS_OWN, A_BREAK), (A_BREAK, ITS_OWN)) for x in a for y in b], note=TIED)
        rows(f"each as it is, in other characters: {before} {after}", "VERBATIM", *[(told(x), there(y)) for kind in (ITS_OWN, A_BREAK, EITHER) for x in kind for y in kind])
        if after[0] not in "x(" and before[-1] not in ")": rows(f"with no space nobody can say: {before} {after}", "VERBATIM", *[(told(x), there(y)) for x, y in (("-", " -"), (" -", "-"), ("-", " — "), (" — ", "-"), ("–", " –"), ("−", " - "))][:6 * (before[-1].isalpha() and before[-1] != "C")])
rows("a minus sign after another sign", "VERBATIM", *[(f"where {q} is", f"and where {h} is so") for q, h in (("n = -5", "n = − 5"), ("n = - 5", "n = −5"), ("n = −x", "n = - x"), ("n = −kT", "n = - kT"), ("n = -(x + 1)", "n = − (x + 1)"), ("f(-x)", "f( − x )"), ("n > -5", "n &gt; − 5"), ("n ≤ -kT", "n ≤ − kT"))])
for o in ("(", "[", "{", '"', "n =", "n <", "n >", "n ≤", "n ≥", "n ≈", "a,", "a;", "a:", "a|", "a/", "a"):      # -x with the sign right against what stands before it
    for f in ("x", "(x + 1)", "kT")[:3 if o in ("(", "n =") else 1]:
        rows(f"a hyphen after {o} and before {f}", "VERBATIM", *[(f"so {q}{f} was", f"and so {h.replace('<', '&lt;')}{f} was it") for m in "-‐‒–" for e in ("", " ")[:2 if o == "a" else 1] for q, h in ((f"{o}{e}{m}", f"{o}{e}−"), (f"{o}{e}−", f"{o}{e}{m}"))])
rows("a hyphen before a word may be either", "VERBATIM", *[(f"so {q} of it", f"and so {h} of it all") for q, h in (("the -word", "the – word"), ("the – word", "the -word"), ("a -kT", "a −kT"), ("a −kT", "a -kT"), ("the -ed form", "the –ed form"))])
rows("a dash in a cell of its own row", "VERBATIM", *[(q, f"a low in 2019</td><td>{m}5 in all") for m in "-−–" for q in ("a low in 2019", "-5 in all", "−5 in all", "in 2019 −5 in")])
rows("half of a range", "UNVERIFIABLE", *[(q, f"a dose of 5{m}10 mg of it") for m in (" -", " −", " – ", "—", "-") for q in ("a dose of 5", "10 mg of it", "-10 mg of it")], note=TIED)
# the dash itself has a height: x - 1 is no x^-1, and what stands after it is asked for nothing
rows("a difference told as a power", "UNVERIFIABLE", *[(f"the {q} was small", f"so the {h} was small in it") for q, h in (("$x^{-a1}$", "x − a1"), ("$e^{-kT}$", "e − kT"), ("e^(-kT)", "e − kT"), ("x⁻¹", "x − 1"), ("x^-1", "x — 1"), ("$x^{-1}$", "x - 1"), ("s⁻¹", "s – 1"), ("$x_{-1}$", "x − 1"), ("$(a)^{-b}$", "(a) − b"))], note=LEVEL)
rows("a power told as a difference", "UNVERIFIABLE", *[(f"the {q} was small", f"so the {h} was small in it") for q, h in (("x − a1", "x<sup>−a1</sup>"), ("e − kT", "e<sup>−kT</sup>"), ("e - kT", "e<sup>−<i>kT</i></sup>"), ("x - 1", "x⁻¹"), ("x − 1", "<math><msup><mi>x</mi><mrow><mo>−</mo><mn>1</mn></mrow></msup></math>"), ("x − 1", "x<sub>−1</sub>"), ("s – 1", "s<sup>−1</sup>"))], note=LEVEL)
rows("an isotope after a dash", "VERBATIM", *[(f"measured {d} {q} {d} today", f"it was measured {e} {h} {e} today") for d in "—–-" for e in "—–-" for q, h in (("14C", "<sup>14</sup>C"), ("¹⁴C", "<sup>14</sup>C"), ("$^{14}C$", "<sup>14</sup>C"), ("3H", "<sup>3</sup>H"), ("1H NMR", "<sup>1</sup>H NMR"))])
rows("a sign raised alone and a dash", "VERBATIM", ("found CD4 - cells", "we found CD4 <sup>−</sup> cells in it"), ("found CD4 − cells", "we found CD4 <sup>−</sup> cells in it"), ("the x − 1 was", "so the x − 1 was, as x<sup>−2</sup> was"))
rows("a range has no minus sign", "UNVERIFIABLE", *[(f"rose {a} mg", f"it rose {b} mg in all") for x in ("5 ~ 10", "5 – 10", "5 — 10", "5—10") for a, b in ((x, "5 −10"), ("5 -10", x))], note=TIED)
rows("and is one however it is typed", "VERBATIM", *[(f"rose {a} mg", f"it rose {b} mg in all") for kind in (("5 ~ 10", "5 – 10", "5 - 10", "5—10", "5~10", "5-10", "5–10", "5- 10", "5~ 10", "5..10", "5…10"), ("5 -10", "5 −10", "5-10", "5- 10", "5~10")) for a in kind for b in kind])
# TeX's minus sign: with x or a bracket before it, it parts two; after a sign, or where the formula begins, it is the number's own
LEFTS, RIGHTS = {"x": "x", "(a)": "(a)", "[a]": "[a]", "x_{a}": "x<sub>a</sub>", "x'": "x'", "n!": "n!", "|a|": "|a|", r"\|a\|": "‖a‖", r"\Vert a\Vert": "‖a‖", "5": "5"}, {"5": "5", ".5": ".5", "y": "y", "(y)": "(y)", "[y]": "[y]", "{y}": "{y}", "|y|": "|y|", r"\|y\|": "‖y‖", r"\Vert y\Vert": "‖y‖", r"\mu": "μ"}
rows("TeX: a minus sign between two", "VERBATIM", *[(f"where ${a}{m}{b}$ is", f"and where {x} − {y} is so") for a, x in LEFTS.items() for b, y in RIGHTS.items() for m in (" -", "- ", " - ", " −", "− ") if a != "5" or b not in ("5", ".5")])
rows("TeX: a number's own", "VERBATIM", *[(f"where ${a}{m}{b}$ is", f"and where {x}−{b} is so") for a, x in (("n = ", "n = "), ("n=", "n = "), ("n > ", "n &gt; "), ("n + ", "n + "), ("", "")) for m in ("- ", "− ", "-", "−") for b in ("5", ".5")], ("where $CD4^- 5$ is", "and where CD4<sup>−</sup> 5 is so"))
for mark in ("2", "[2]"):                                                       # the same words stand with a flat 2 and with a mark, which the quotation leaves out
    page = f'so all the young men{mark} had it, and all the young men<sup class="reference">{mark}</sup> had R<sub>2</sub> then. Later R<sup>2</sup> then.'
    rows(f"a mark {mark} left out where its like is kept", "UNVERIFIABLE", (f"all the young men{mark} had it, and all the young men had $R^2$ then", page), note=LEVEL)
    rows(f"and told as it is {mark}", "VERBATIM", (f"all the young men{mark} had it, and all the young men had $R_2$ then", page), note=NOTES)
rows("where one of its places says otherwise", "UNVERIFIABLE", ("so it is 5*10^3 H2O $x^2$ H2O 5*10^3 too", "<p>so it is 5×10<sup>3</sup> H<b>2</b>O x<sub>2</sub> H<b>2</b>O 5×10<sup>3</sup> too.</p><p>But x<sup>2</sup> then.</p>"), note=LEVEL)
# ---------------------------------------------------------------- a number's minus sign and a dash; a power and a difference
MINUSES, DASHES = (" -5%", " −5%", " –5%", " ‐5%"), (" — 5%", " – 5%", " - 5%", "— 5%", "– 5%", " —5%", " −  5%")
rows("a dash told as a number's minus sign", "UNVERIFIABLE", *[(f"reported {w}{m} in all", f"it reported {w}{d} in all of them") for w in ("growth", "growth:", "a (net") for m in MINUSES for d in DASHES], ("the score (-5 points) was", "for the score (— 5 points) was final"), ("a low of --5 degrees", "with a low of −5 degrees"), ("a loss of -$5 in", "with a loss of – $5 in it"), ("a loss of -.5 in", "with a loss of – .5 in it"), note=TIED)
rows("and a minus sign as a dash", "UNVERIFIABLE", *[(f"reported {w}{d} in all", f"it reported {w}{m} in all of them") for w in ("growth", "growth:", "a (net") for m in MINUSES for d in DASHES], ("a loss of — $5 in", "with a loss of −$5 in it"), ("a loss of - .5 in", "with a loss of −.5 in it"), note=TIED)
rows("one of the two for another of its kind", "VERBATIM", *[(f"reported growth{x} in all", f"it reported growth{y} in all of them") for kind in (MINUSES, DASHES) for x in kind for y in kind])
rows("of a hyphen set right between a word and a number nobody can say", "VERBATIM", *[(f"reported growth{x} in all", f"it reported growth{y} in all of them") for a in ("-5%", "–5%") for b in MINUSES for x, y in ((a, b), (b, a))])
rows("a number with a minus sign is not the number without", "NOT_VERBATIM", *[(f"reported growth{x} in all", f"it reported growth{y} in all of them") for m in (*MINUSES, *DASHES) for x, y in ((m, " 5%"), (" 5%", m))])
rows("the words may be on the page in two places", "VERBATIM", ("so growth -5% in", "of so growth – 5% in the north, and so growth −5% in the south"), ("so growth – 5% in", "of so growth −5% in the north, and so growth – 5% in the south"), ("-5% in", "of growth – 5% in the north, and −5% in the south"))
rows("each of its signs is asked", "UNVERIFIABLE", *[(f"from -3% to{x} in all", f"it went from −3% to{y} in all of them") for m in MINUSES[:3] for d in DASHES[:4] for x, y in ((m, d), (d, m))], *[(f"from{x} to -3% in all", f"it went from{y} to −3% in all of them") for m in MINUSES[:3] for d in DASHES[:4] for x, y in ((m, d), (d, m))], note=TIED)
rows("and each is what it is there", "VERBATIM", *[(f"from -3% to{x} in all", f"it went from −3% to{y} in all of them") for x in MINUSES for y in MINUSES], ("(it rose -5% then)", "in 2019(it rose −5% then) and later"), ('"it rose -5% then" and', 'of 20%"it rose −5% then" and later'))
rows("a changed number is told as one, whatever a sign says", "NOT_VERBATIM", ("growth -5% in 106 cells", "it had growth — 5% in 10<sup>6</sup> cells"), ("growth — 5% in 106 cells", "it had growth −5% in 10<sup>6</sup> cells"), note=NUMBER)
rows("a letter's power is no difference", "UNVERIFIABLE", *[(f"for so {q} was", f"and for so {x} was in it") for q in ("$x^{-1}$", "x^-1", "x⁻¹", "x<sup>−1</sup>") for x in ("x − 1", "x - 1", "x – 1", "<i>x</i> − 1", "<math><mi>x</mi><mo>−</mo><mn>1</mn></math>")], ("for so $x^{-n}$ was", "and for so x − n was in it"), ("for so $(a)^{-1}$ was", "and for so (a) − 1 was in it"), ("for so $x_{-1}$ was", "and for so x − 1 was in it"), note=LEVEL)
rows("and a difference is one", "VERBATIM", *[(f"for so {q} was", f"and for so {x} was in it") for q in ("$x - 1$", "$x-1$", "$x -1$", "x - 1", "x − 1") for x in ("x − 1", "x - 1", "x – 1", "<i>x</i> − 1", "<math><mi>x</mi><mo>−</mo><mn>1</mn></math>")])
rows("a minus sign before a letter is its own, a square root's sign and a negation too", "UNVERIFIABLE", *[("x was positive", f"where {s}x was positive in it") for s in "−√¬∂∇∫"], ("$5 million in aid", "for a cost ≲$5 million in aid to them"), note=TIED)
rows("but a hyphen there may be a dash or a list's", "VERBATIM", *[("x was positive", f"where {s}x was positive in it") for s in ("- ", "– ", "-", "–")])
# ---------------------------------------------------------------- pieces of several characters, two at one letter, and one in the other
HIGHER = {"$x^a_β$": "x<sup>a</sup><sub>β</sub>", "$x^{aβ}$": "x<sup>aβ</sup>", "$x_{aβ}$": "x<sub>aβ</sub>", "$x_a^β$": "x<sub>a</sub><sup>β</sup>", "$x^{a_β}$": "x<sup>a<sub>β</sub></sup>", "$x^{a^β}$": "x<sup>a<sup>β</sup></sup>", "x<sub>a<sup>β</sup></sub>": "x<sub>a<sup>β</sup></sub>", "x<sub>a<sub>β</sub></sub>": "x<sub>a<sub>β</sub></sub>"}
SAID = {q: h for q, h in zip(HIGHER, ("^_", "^^", "__", "_^", "^d", "^u", "_U", "_D"))}; AGREE = {"^d": "^^ ^_", "^u": "^^", "_U": "__ _^", "_D": "__"}      # what is raised or lowered in a power or an index may be typed on its line, or after it
like = lambda a, b: b in AGREE.get(a, "").split() or a in AGREE.get(b, "").split()
rows("each of them told as it is", "VERBATIM", *[(f"the entry {q} was", f"for the entry {x} was in it") for own, x in HIGHER.items() for q in (own, x)])
rows("and as any other", "UNVERIFIABLE", *[(f"the entry {q} was", f"for the entry {HIGHER[own]} was in it") for own in HIGHER for q in HIGHER if q != own and not like(SAID[q], SAID[own])], note=LEVEL)
rows("what is raised or lowered in a power, typed on the power's line", "VERBATIM", *[(f"the entry {q} was", f"for the entry {HIGHER[own]} was in it") for own in HIGHER for q in HIGHER if like(SAID[q], SAID[own])])
rows("a figure's power beside it is another number", "NOT_VERBATIM", *[(f"the entry {q} was", f"for the entry {x} was in it") for q, x in (("$x_2^n$", "x²ₙ"), ("$x_2^n$", "x<sup>2n</sup>"), ("$x^{2_n}$", "x<sub>2n</sub>"), ("$x^2_n$", "x₂ⁿ"), ("$x^{2n}$", "x<sub>2<sup>n</sup></sub>"))], note=NUMBER)
rows("in a page's own formula, in characters and in tags", "UNVERIFIABLE", *[(f"the tensor {q} was", f"for the tensor {x} was in it") for q, pages in (("$T_i^j$", ("T<sub>ij</sub>", "Tᵢⱼ", "<math><msub><mi>T</mi><mi>ij</mi></msub></math>", "<math><msub><mi>T</mi><mrow><mi>i</mi><mi>j</mi></mrow></msub></math>")), ("$T^i_j$", ("T<sup>ij</sup>", "<math><msup><mi>T</mi><mi>ij</mi></msup></math>")), ("$T_{ij}$", ("T<sub>i</sub><sup>j</sup>", "<math><msubsup><mi>T</mi><mi>i</mi><mi>j</mi></msubsup></math>"))) for x in pages], note=LEVEL)
rows("a piece that begins with a sign or a bracket has a height too", "UNVERIFIABLE", *[(f"the value x<{a}>{p}</{a}> was", f"for the value x<{b}>{p}</{b}> was in it") for p in ("±2", ".5", "-(n)", "[2]", "−2", "+2", "(n)") for a, b in (("sub", "sup"), ("sup", "sub"))], note=LEVEL)
rows("a sign elsewhere in the sentence hides none", "UNVERIFIABLE", ("At 37 °C the resistance was $R^2$ in tests", "Earlier we defined R<sup>2</sup> as fit. At 37<sup>o</sup>C the resistance was R<sub>2</sub> in tests."), ("With 1.5 * 10^6 cells the value was $R^2$ overall", "Model fit R<sup>2</sup> was high. With 1.5 × 10<sup>6</sup> cells the value was R<sub>2</sub> overall."), ("In case n° 5 the value was $R^2$ overall", "Model fit R<sup>2</sup> was high. In case n<sup>o</sup> 5 the value was R<sub>2</sub> overall."), ("a $r^2$ value was high", "The car<sup>2</sup> value was high. See <b>a</b><b>R<sub>2</sub></b> value was high."), ("measured 2⁺5 and R₂ today", '<b data-q="measured 2⁺5 and R₂ today">measured 2⁺5 and R<sup>2</sup> today</b>'), note=LEVEL)
rows("the same sentences told as they are", "VERBATIM", ("At 37 °C the resistance was $R_2$ in tests", "Earlier we defined R<sup>2</sup> as fit. At 37<sup>o</sup>C the resistance was R<sub>2</sub> in tests."), ("With 1.5 * 10^6 cells the value was $R_2$ overall", "Model fit R<sup>2</sup> was high. With 1.5 × 10<sup>6</sup> cells the value was R<sub>2</sub> overall."), ("In case n° 5 the value was $R_2$ overall", "Model fit R<sup>2</sup> was high. In case n<sup>o</sup> 5 the value was R<sub>2</sub> overall."), ("a $r_2$ value was high", "The car<sup>2</sup> value was high. See <b>a</b><b>R<sub>2</sub></b> value was high."))
# ---------------------------------------------------------------- a note before a number's point; what a mixed fraction's number may be; an apostrophe that joins
rows("a figure raised in the middle of a number may be a note or a power", "UNVERIFIABLE", *[(f"total 5{r} was", f'a total 5<sup class="reference">1</sup>{r} was in it') for r in (".25", ",250", "/2", ":30", "·5")], *[(f"total 5{r} was", f"a total 5<sup>1</sup>{r} was in it") for r in (".25", ",250", "/2", ":30")], note=DOUBT)
rows("one in square brackets is a note", "VERBATIM", *[(f"total 5{r} was", f"a total 5<sup>[1]</sup>{r} was in it") for r in (".25", ",250", "/2", ":30")], note=MARKS)
case("nothing stands two before the second piece of a text", D._beside([("", "x"), ("unclear", " 2"), ("", " of H"), ("low", "2")], 0)[1] == ("unclear", " 2"))
rows("a lowered figure and its point are no number", "NOT_VERBATIM", ("rose to 32.1 today", "it rose to 3₂.<sup>1</sup> today"), note=NUMBER); rows("nor what is raised in brackets", "NOT_VERBATIM", ("a rate of 5.^2 was", 'a rate of 5.<sup class="reference">1</sup><sub>2</sub> was in it'))
rows("a number and its fraction are one, though it has a thousand's comma or none", "NOT_VERBATIM", *[(q, f"with a total of {n}½ mg given") for n in ("1000", "1,000", "12,000", "1 000") for q in (f"a total of {n}", "½ mg given", "1/2 mg given")], note=INSIDE)
rows("and is told as one", "VERBATIM", *[(f"total of {n}{h} mg", f"with a total of {n}½ mg given") for n in ("1000", "1,000", "12,000", "1 000") for h in ("½", " 1/2")]); rows("a year is none", "VERBATIM", *[(f"spring of {y}", f"in the spring of {y}{h} mg was given") for y in ("1500", "1599", "1999", "2000", "2019", "2099") for h in (" ½", " 1/2", "½")])
rows("and what is no year is one", "NOT_VERBATIM", *[(f"total of {n}", f"with a total of {n}{h} mg given") for n in ("1450", "1499", "2100", "15000", "20190", "1000", "1,000", "1 000", "1,000,000", "1 000 000", "100000000") for h in ("½", " 1/2")], note=INSIDE)
rows("a name's figure is no part of one", "VERBATIM", *[(q, f"was there {n} 1/2 of it was left") for n in ("Cas9", "PM10", "Omega3") for q in (f"was there {n}", "1/2 of it was")])
rows("an apostrophe joins what stands before it", "UNVERIFIABLE", ("est pas vrai ici", "il n'est pas vrai ici"), ("est pas vrai ici", "il n’est pas vrai ici"), ("Brien said so", "for O'Brien said so"), ("clock in the", "at nine o’clock in the evening"), note=TIED)
rows("and a closing quotation mark does not, whatever letter stands before it", "VERBATIM", ("and went home", 'he said "come soon"and went home'), ("she said it twice", "and ‘hello’she said it twice"), ("he left it there", "of the “plan”he left it there"), ("5 times in it", "marked 'n'5 times in it"), ("5 times in it", "marked ‘o’5 times in it"))
rows("and a quotation mark does not", "VERBATIM", ("est pas vrai ici", "on dit 'est pas vrai ici' la"), ("so he said", "the word 'no' so he said"), ("yes he said", "to 'yes he said' no more"))
rows("two marks and the comma between them are left out together", "VERBATIM", *[("the report it rose", f"so the report {a},{b} it rose again") for a, b in (("[4]", "[5]"), ("<sup>[4]</sup>", "<sup>[5]</sup>"))], note=MARKS); rows("and no comma of the sentence's", "NOT_VERBATIM", ("the report, it rose", "so the report [4],[5] it rose again"), *[(f"{q} it rose", f"so {p},[4] it rose again") for q, p in (("the CO2", "the CO<sub>2</sub>"), ("some 10^6", "some 10<sup>6</sup>"), ("a km2", "a km<sup>2</sup>"))], *[("in water 14C was", f"so in water {m}, <sup>14</sup>C was found") for m in ("[4]", "[4],[5]")])
rows("which stays where the marks are left out", "VERBATIM", *[(f"{q}, it rose", f"so {p},[4] it rose again") for q, p in (("the CO2", "the CO<sub>2</sub>"), ("some 10^6", "some 10<sup>6</sup>"), ("a km2", "a km<sup>2</sup>"), ("the people", "the people<sup>1</sup>"))], *[("in water, 14C was", f"so in water {m}, <sup>14</sup>C was found") for m in ("[4]", "[4],[5]")], note=MARKS)
# ---------------------------------------------------------------- more of what TeX, Markdown and HTML type
rows("signs of TeX by their other names", "VERBATIM", *[(f"where ${t}$ holds", f"and where {x} holds for it") for t, x in ((r"x \leqslant y", "x ≤ y"), (r"x \geqslant y", "x ≥ y"), (r"a \prec b", "a ≺ b"), (r"\lnot p", "¬p"), (r"A \implies B", "A ⇒ B"), (r"A \implies B", "A ⟹ B"), (r"A \impliedby B", "A ⇐ B"), (r"a \asymp b", "a ≍ b"), (r"L_{\infty}", "L<sub>∞</sub>"), (r"L_\infty", "L<sub>∞</sub>"), ("x_{-1}", "x<sub>−1</sub>"), ("x_{*}", "x<sub>*</sub>"), (r"\bm{x}", "x"), (r"\pmb{x}", "x"), (r"\boldsymbol{x}", "x"), (r"\operatorname*{argmax} f", "argmax f"))], ("takes 2⁽ⁿ⁺¹⁾ steps", "it takes 2<sup>(n+1)</sup> steps in all"))
rows("and one is not the other", "NOT_VERBATIM", (r"where $a \asymp b$ holds", "and where a ≈ b holds for it"), (r"where $x \leqslant y$ holds", "and where x ≥ y holds for it"))
rows("two sums of money are no formula", "NOT_VERBATIM", ("saved $50 over 10$ days", "so it saved 50 over 10 days in all")); rows("nor is what they enclose", "VERBATIM", ("saved $50 over 10 $ days", "so it saved $50 over 10 $ days in all"))
rows("a tag with no partner is text", "NOT_VERBATIM", ("the <em></em>fake</em> word", "for the fake word is here"), ("the </em>fake<em> word", "for the fake word is here")); rows("and signs that hold nothing", "VERBATIM", ("so 10**9 of", "and so 10**9 of them"))
rows("a function's name in a fraction that nobody can read", "UNVERIFIABLE", *[(f"a value of {f} A / 2 was", f"with a value of <math><mfrac><mrow><mi>{f}</mi><mi>A</mi></mrow><mn>2</mn></mfrac></math> was found") for f in ("det", "gcd", "sup", "inf", "dim", "Pr", "arg", "ker")], note=UNREAD)
# ---------------------------------------------------------------- a long page: folded in stretches, and read no more often than it must be
CALM = "words of an ordinary page, and some more of them that a program reads. " * 2
TURNS = ["2^(the number of words in all of the lists of them that a program reads + one)", "2^{the number of {words in all} of the lists of them that a program reads + one}", "2^(one (of the (many lists that it had) of them) and some more of the words of it + one)", "so 2^(n+1) of it",
         "e^(−the number of words in all of the lists of them that a program reads)", "10 ^ 6 of it", "10^{-6} of it", "5 x 10^6 of it", "a cup of 3 1/2 of it", "at 37 o C of it", "n ° 5 of it", "« the words »", "words — more words", "words -- more", "it is 1.5 * 10 of it", "10**6 of it", "p < .05 of it", "5 % of it",
         "ΟΔΟΣ ΤΟΥΣ", "of x⁺⁻ of it", "3 ¹⁄₂ of it", "2ⁿ⁺¹ of it", "50 – 60 of it", "$ 5 of it", "words\n\n  of it", "words \u00a0of it", "SO4^{2-} ions", "10^- 6 of it", "Foxp3 ^+ cells", "the words ,and", "( the words )", "Луна\u0301 of it", "10&amp;#54; of it", "R&amp;D of it", "the ﬁrst of it", "of it\u200b and", "of it \u200bof",
         "① x ② of it", "½ x ½ of it", "² x ³ of it", "₂ x ₃ of it", "of ᵏ of it", "mᵏ of it", "of ﹰ of it", "of ͺ of it", "of ﱞ of it"]
least, D._LONG = D._LONG, 1
def stretches(text): D._stretch.cache_clear(); return D._tied(text), sum(D._stretch.cache_info()[:2])
for turn in TURNS:
    for gap in ("", " ", ", "):
        text = f"{CALM}{gap}{turn}{gap}{CALM}"; got, n = stretches(text); case(f"cut wherever it may be, a text is folded the same: {turn!r}, {gap!r}", got == D._stretch.__wrapped__(text).strip() and n > 12, (n, got))
many = " ".join(f"{CALM}{turn}" for turn in TURNS); got, n = stretches(many); case("and so are all of these in one", got == D._stretch.__wrapped__(many).strip() and n > 200, n)
for a, b in (("", ""), ("  \n", " \t "), ("\u00a0", "\u00a0")): got = stretches(a + CALM + b)[0]; case(f"nothing stands about it: {a!r}, {b!r}", got == got.strip() == D._stretch.__wrapped__(CALM).strip() != "", got)
OTHERS = "".join(f"a list {''.join(chr(97 + i // k % 26) for k in (676, 26, 1))} of an ordinary page, and some more of the words that a program reads. " for i in range(1200))
got, n = stretches(OTHERS); case("a text has no more than five hundred stretches", got == D._stretch.__wrapped__(OTHERS).strip() and 400 < n <= 501, n)
D._tied(OTHERS + CALM); case("and those that are the same are folded once", D._stretch.cache_info().misses <= n + 4, (n, D._stretch.cache_info()))
D._LONG = least
got, n = stretches(CALM * 200); case("a stretch is as long as it needs to be", got == D._stretch.__wrapped__(CALM * 200).strip() and 10 <= n <= 16, n)
for shut in ("2^(one (of (the) lists) + one) ", "e^{one {of {the} lists} + one} "): got = [stretches((x + CALM) * 200)[1] for x in ("", shut)]; case(f"and is cut after a power whose brackets are closed: {shut}", got[1] >= got[0], got)

SIX_WAYS = "<p>We set <math><mi>q</mi><mo>=</mo><mn>7</mn><mi>log</mi><mo>&#8289;</mo><mi>w</mi></math> for it.</p>"
says = lambda x: f'<meta name="description" content="{x}">'
for want, quote, page, head in (("NOT_VERBATIM", "gave 1 x 106 cells a day", "It gave 1 × 10<sup>6</sup> cells a day", says("It gave 1 x 106 cells a day")), ("NOT_VERBATIM", "cost five pounds in all", "It cost five pounds in allowances", says("It cost five [12] pounds in all")),
                                ("UNVERIFIABLE", "cost five pounds", "It cost five pounds-weight", says("It cost five [12] pounds")), ("VERBATIM", "cost five pounds in all", "It cost five pounds in allowances", says("It cost five pounds in all")), ("VERBATIM", "cost five pounds in all", "Other words than these", says("It cost five [12] pounds in all")),
                                ("VERBATIM", "cost five pounds in all", "It cost five pounds<sup>2</sup> in all", ""), ("UNVERIFIABLE", "a dose of 10 in all", "a dose of 10<sup>a</sup> in all", ""), ("UNVERIFIABLE", "so 2^n+1 of it", "so 2<sup>n+1</sup> of it", ""), ("UNVERIFIABLE", "effective in it", "in<b>effective</b> in it", ""), ("NOT_VERBATIM", "effective in it", "ineffective in it", ""), ("NOT_VERBATIM", "words that are nowhere", "Other words than these", "")):
    got = [(c.verdict, c.text_note, c.near_miss) for f in ("", SIX_WAYS) for c in [check(quote, page + f, head)]]; case(f"a formula elsewhere on the page changes nothing: {quote!r} on {page!r}, {head!r}", got[0][0] == want and got[0][:2] == got[1][:2], got)

def counting(name, pick=lambda *a: True):
    """What a function of dissent's is asked while something runs."""
    asked, true = [], getattr(D, name)
    def ask(*a, **kw):
        if pick(*a): asked.append(a)
        return true(*a, **kw)
    setattr(D, name, ask); return asked, lambda: setattr(D, name, true)
LONG = f"<p>{'Ordinary words of a page. ' * 20}</p>{SIX_WAYS}"; a_page = lambda text, *_: len(text) > 200
for name, pick, asks in (("_pieces", a_page, (("words that are nowhere", 6), ("words *that are* nowhere", 6), ("words $x = 5$ that *are* $2 y$ <b>nowhere</b>", 6), ("rdinary words of a pag", 13), ("rdinary *words* of a pag", 13), ("Ordinary words of", 1), ("**Ordinary** words of", 6))),
                         ("_set_down", a_page, (("words that are nowhere", 0), ("rdinary words of a pag", 1), ("words that $are$ nowhere", 0))), ("in_plain", lambda a, b: len(b) > 200, (("words that are nowhere", 0), ("rdinary words of a pag", 1))), ("_over_a_formula", a_page, (("words that are nowhere", 6), ("rdinary words of a pag", 1)))):
    for quote, most in asks:
        asked, stop = counting(name, pick); D.find_written(quote, LONG); stop(); case(f"{name} is asked of a page {most} times for {quote!r}", len(asked) == most, len(asked))
MARKED = "".join(f'<p>Ordinary words<sup><a href="#c{n}">[{n}]</a></sup> of a page.</p>' for n in range(100, 150)); asked, stop = counting("_has"); D.find_written("Ordinary words[117] of a page. Extraordinary words", MARKED); stop(); case("a mark that the quotation does not have is not looked for beside its words", 0 < len(asked) < 5, len(asked))
for typed, n, kept in ((1, 2_000_000, True), (2, 1_999_999, True), (2, 2_000_000, False), (6, 2_000_000, False)): made = {}; got = [D._made(made, typed, "x" * n) for _ in range(2)]; case(f"what is read of a very long page is kept once: way {typed}, {n} characters", got[0] == got[1] and (got[0] is got[1]) == kept == bool(made), (kept, len(made)))
rows("a link to a note, however its sign is written", "VERBATIM", *[("about 15 people came", f'about 15<a href="{x}fn1">1</a> people came') for x in ("#", "&num;", "&#35;", "&#x23;", "/page#", "/page&num;")], note="found once")
rows("and a link to no place on a page is none", "NOT_VERBATIM", *[("about 15 people came", f'about 15<a href="{x}">1</a> people came') for x in ("fn1", "/fn1?a=1", "/fn1?a=1&amp;b=2")])

# ---------------------------------------------------------------- a page cannot stall the check
HOSTILE = r'''
import sys, time; sys.path.insert(0, sys.argv[1]); import dissent as D
try: import resource
except ImportError: resource = None          # then only the clock of the test above holds it
P, FEW, K = "Ordinary words of a page that can be read. ", "<title>T</title><p>few words</p>", 1000
REAL, SOME, BARE = f"<title>T</title><p>{P * 80}</p>", f"<title>T</title><p>{P * 15}</p>", f"<p>{P * 80}</p>"
Q = "the 10 cells were 106 and more in all"
for name, page, quote in [
    *[(f"open {t}", REAL + f"<{t}>" * n, Q) for t, n in (("script", 200 * K), ("style", 60 * K), ("h1", 200 * K), ("!-- a", 200 * K), ("time", 60 * K))],
    *[(f"unclosed {t}", REAL + f"<{t} " * 200 * K, Q) for t in ("a", "meta", "time", "script", "div")], *[(f"{t} in one", REAL + f"<{t} " * 200 * K + ">", Q) for t in ("meta", "time", "div")],
    ("no title, open title", BARE + "<title>" * 200 * K, Q), ("no title, unclosed title", BARE + "<title " * 200 * K, Q), ("a title of <", "<title>" + "<" * 300 * K + "</title>" + BARE, Q),
    ("few words, open script", FEW + "<script>" * 200 * K, Q), ("few words, unclosed div", FEW + "<div " * 200 * K, Q), ("some words, open script", SOME + "<script>" * 200 * K, Q),
    ("many <", REAL + "<" * 300 * K, Q), ("h1 of <", REAL + "<h1>" + "<" * 300 * K + "</h1>", Q), ("open quotes", REAL + '<a x="' * 60 * K, Q),
    ("a word in a sup", REAL + "<sup " + "a" * 300 * K + ">2</sup>", Q), ("a word in a meta", REAL + "<meta " + "a" * 300 * K + ">", Q), ("one tag of class=", REAL + "<sup " + "class=" * 60 * K + ">2</sup>", Q),
    ("open JSON", REAL + "<script type=application/ld+json>" * 100 * K, Q), ("JSON closed once", REAL + "<script type=application/ld+json>" * 100 * K + "</script>", Q),
    ("deep JSON", REAL + "<script type=application/ld+json>" + "[" * 200 * K + "</script>", Q),
    ("digits", REAL + "1" * 500 * K, Q), ("carets", REAL + "1^1" * 60 * K, Q), ("a word with a figure on it", REAL + "word1x " * 200 * K, "word"), ("spaces", REAL + "a" + " " * 500 * K + "b", Q), ("raised", REAL + "1²" * 60 * K, Q), ("figures raised one by one", REAL + "<sup>1</sup>" * 40 * K, Q), ("a long raised piece", REAL + "<sup>" + "1," * 200 * K + "</sup>", Q), ("dashes", REAL + "- " * 200 * K, Q),
    *[(name, REAL + a * 60 * K, "a sum of 2^n+1 cells") for name, a in (("sums", "2<sup>n+1</sup> "), ("sums in pieces", "2<sup>n</sup><sup>+1</sup>"), ("a sum's brackets never closed", "2^(n"), ("its braces never closed", "2^{n+"), ("raised signs", "x⁺⁻"))], ("brackets in a sum's", REAL + "2^(" + "(n)" * 60 * K, Q),
    ("an open power, and words", REAL + "2^(" + "words of it and more, " * 130 * K, Q), ("open powers, and words", REAL + "2^(words of an ordinary page and some more of them, " * 30 * K, Q),
    ("lowered where the quotation raises", REAL + "x₂ " * 100 * K, "x^2 " * 30 + "x^2"), ("lowered so, in tags", REAL + "x<sub>2</sub> " * 60 * K, "x^2 " * 30 + "x^2"), ("signs in a raised piece", REAL + "R₂ was here <sup>a" + "^" * 200 * K + "</sup>", "R² was here"), ("lowered so but at the end", REAL + "x₂ " * 100 * K + "x² " * K + "y₂", "x^2 " * 90 + "y^2"),
    ("raised here and there, and all of the quotation", REAL + "".join("x₂ " if n == 10 * K else "x² " if int(n ** .5) ** 2 == n else "x2 " for n in range(60 * K)), "x² " * 25 * K),      # it stands there 35,000 times
    ("two halves and a gap", REAL + "10<sup>-</sup>" + " " * 500 * K + "x<sup>6</sup>", Q), ("first halves", REAL + "10<sup>-</sup> " * 30 * K + "<sup>6</sup>", Q), ("10 and a gap", REAL + ("10" + " " * K) * 500 + "x", Q),
    ("figures and gaps", REAL + ("5" + " " * K + "x") * 500, Q), ("a gap after 10", REAL + "10" + " " * 500 * K + "⁶x", Q), ("doubtful pieces", REAL + "US³ " * 60 * K, Q), ("doubtful powers", REAL + "2ⁿ " * 60 * K, Q),
    *[(name, REAL + b + a * 60 * K, Q) for name, b, a in (("links to notes", "", '1<a href="#n">1</a>'), ("open links to notes", "", '<a href="#n">1'), ("a link closed again and again", '<a href="#n">of a kind', "z</a>"), ("spans raised by class", "", '<span class="superscript">1'), ("spans raised by style", "", '1<span style="vertical-align: super">1</span>'), ("open spans", "", "<span>1"), ("closing spans", "", "1</span>"))],
    *[(name, REAL + a * 60 * K + b, Q) for name, a, b in (("open formulas", "<math>", ""), ("unclosed formulas", "<math ", ""), ("empty formulas", "<math></math>", ""), ("comments in a formula", "<math><!--", "</math>"), ("powers in one another", "<math><msup><mn>1</mn>", "</math>"), ("KaTeX's copies never closed", '<span class="katex-html">', ""),
                                                         ("MathJax's copies never closed", '<nobr><span class="math">', ""), ("one formula never closed", "<math>" + "<msup><mn>1</mn><mn>6</mn></msup>", ""))],
    ("a formula of names", REAL + "<math>" + "<mo>|</mo><mi>log</mi><mo>&#8289;</mo><mi>max</mi><mn>2</mn>" * 60 * K + "</math>", Q), ("fences never closed", REAL + "<math>" + "<mo fence='true' " * 60 * K + "</math>", Q), ("one fence of fences", REAL + "<math><mo " + "fence='true' " * 60 * K + "</math>", Q), ("a power of factors", REAL + "2<sup>" + "n " * 100 * K + "</sup>", Q), ("powers of factors", REAL + "2<sup>n log n</sup> " * 60 * K, "a sum of 2^n log n and more"),
    ("a formula of comments", REAL + "<math>" + "<!-- " * 60 * K + "</math>", Q), ("KaTeX's copies in one another", REAL + '<span class="katex-html">' * 60 * K + "10" + "</span>" * 60 * K, Q), ("ninety powers in one another", REAL + ("<math>" + "<msup><mi>x</mi>" * 90 + "<mn>1</mn>" + "</msup>" * 90 + "</math>") * 300, Q), ("a word for a tag in a formula", REAL + "<math><m" + "m" * 300 * K + "</math>", Q), ("powers closed in one another", REAL + "<math>" + "<msup>" * 120 * K + "<mn>1</mn>" + "<mn>2</mn></msup>" * 120 * K + "</math>", Q),
]:
    print("at", name, flush=True)
    if resource: resource.setrlimit(resource.RLIMIT_CPU, (int(time.process_time()) + 30, resource.getrlimit(resource.RLIMIT_CPU)[1]))
    D.fetch_page = lambda url, timeout=30, retries=2: D.Fetched(200, page.encode(), "text/html", "utf-8", final_url=url)
    D._fetch_once = lambda *a: D.Fetched(None, err="no network")
    c = D.Citation("t", "https://example.test/p", quote, "claim", 1)
    c.declared_meta = {"title": "A title", "date": "2024-01-02", "author": "A. Writer", "publisher": "Someone"}
    t = time.process_time(); D.check_citation(c); print(f"{time.process_time() - t:.2f}", c.verdict, flush=True)
    assert c.verdict in ("NOT_VERBATIM", "UNVERIFIABLE"), c.verdict
print("done")
'''
try:
    r = subprocess.run([sys.executable, "-I", "-B", "-c", HOSTILE, str(root)], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=600)
    done, why = r.stdout.splitlines()[-1:] == ["done"], (r.returncode, r.stdout.splitlines()[-1:], r.stderr[-300:])      # -24: its half a minute was up. Time grows with the length, as is shown above: this is for a page that does not end
except subprocess.TimeoutExpired as e:
    done, why = False, ("still running after 600 s", (e.stdout or b"").decode().splitlines()[-1:])
case("no hostile page takes half a minute of a processor", done, why)

print(f"---\ntests_run: {run}\ntests_failed: {failed}\n---")
sys.exit(1 if failed else 0)

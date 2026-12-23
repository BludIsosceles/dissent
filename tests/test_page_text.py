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
RAISED = "the page raises a fraction or a letter after a number, and does not say whether it is a part of that number"
TIED = "a hyphen, a dash, a slash, a comma, an apostrophe or a sign (5%, $5, -5) stands right beside them"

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
Z, Y = "z " * 40, " y" * 40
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
     ("-5 degrees in all", "it was −5 degrees in all"), ("−5 degrees in all", "it was -5 degrees in all"), ("it was -5 degrees", "it was – 5 degrees"),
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
rows("cut at a comma that no space parts from the figures on its two sides", "UNVERIFIABLE",
     ("they sold 10", "they sold 10,2000 of them"), ("2000 of them", "they sold 10,2000 of them"), ("they met in 2018", "they met in 2018,2019 and 2020"),
     ("a rate of 3", "a rate of 3,1415 in all"), ("1415 in all", "a rate of 3,1415 in all"), ("about 10^2", "about 10^2,5 times"), note=TIED)
rows("a dash and then a sign: the sign is seen", "UNVERIFIABLE",
     *[("5 degrees in all", f"it fell{x}5 degrees in all") for x in ("—-", "—−", "–−", "-−", " — -", " — −", " - -", " -- -")],
     ("from -10", "from -10–−5 degrees"), ("from -10–5 °C in all", "from −10–−5 °C in all"), ("from -10--5 °C in all", "from −10–−5 °C in all"), ("from it -10--5 °C", "from it<sup>[2]</sup> −10–−5 °C in all"), note=TIED)
rows("two dashes, and a raised letter after them", "UNVERIFIABLE", ("−10–−5 at 10h", "−10–−5 at 10<sup>h</sup> sharp"), note=RAISED)
rows("a range that ends below zero is itself, however its dash is set", "VERBATIM",
     *[(f"from {a} °C in all", f"from {b} °C in all") for a in ("-10–-5", "−10–−5", "-10 – -5", "-10 - -5", "−10—−5") for b in ("−10–−5", "−10 – −5", "−10-−5")],
     ("from 10–5 °C in all", "from 10--5 °C in all"), ("from 10--5 °C in all", "from 10—5 °C in all"))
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
rows("nor is one in brackets", "NOT_VERBATIM", *[(f"about {b} of it", f"about {b}<sup>(-6)</sup> of it") for b in ("10", "2")])
rows("a figure and a star after a number may be its power and a note", "UNVERIFIABLE", *[(f"about {q} of it", f"about {q}<sup>{x}</sup> of it") for q in ("10", "2019") for x in ("6*", "6,*", "6†", "3, ‡")], note=DOUBT)
rows("a star, or (3), is a mark after one too", "VERBATIM", *[("in 2019 the", f"in 2019<sup>{x}</sup> the") for x in ("*", "†", "(3)", "*,†")], note=MARKS)
rows("a range of powers with a space on one side", "UNVERIFIABLE", *[(q, x) for q, x in (("about 10^6", "about 10<sup>6</sup>– 10<sup>8</sup> of it"), ("10^8 of it", "about 10<sup>6</sup>– 10<sup>8</sup> of it"), ("about 10^6", "about 10⁶- 10⁸ of it"))], note=TIED)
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
rows("a letter raised after a short word, a bracket or a rate may be a power", "UNVERIFIABLE", ("A = P(1 + r)", "A = P(1 + r)<sup>n</sup>"), ("in O(log n) time", "in O(log<sup>k</sup> n) time"), ("in O(log n) time", "in O(log<sup>*</sup> n) time"), ("with BuOH it", "with <sup>t</sup>BuOH it"), ("sum (x + y) it", "sum (x + y)<sup>n</sup> it"), ("sum (x + y) it", "sum (x + y)<sup>n, m</sup> it"),
     *[(f"a loss of {u} it", f"a loss of {u}<sup>{n}</sup> it") for u in ("5 mm/year", "5 mm per year", "5 gal/ day") for n in (2, 3)], ("as cosh x it", "as cosh<sup>2</sup> x it"), ("as sinh x it", "as sinh<sup>2</sup> x it"), ("as tanh x it", "as tanh<sup>2</sup> x it"), ("so kappa is", "so kappa<sup>2</sup> is"), note=DOUBT)
rows("but the same letter after a longer word, a word in capitals or the end of a sentence is a mark", "VERBATIM", *[(f"{w} it", f"{w}<sup>{x}</sup> it") for w in ("the bank", "the GDP", "the US", "so it is.", "so he said,”", "and nations") for x in ("p", "r", "a, b", "a,", "b.", "p;", "a/", ", b", "a;b")], ("the log it", "the log<sup>a</sup> it"), ("of it (then) it", "of it (then)<sup>a</sup> it"), note=MARKS)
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
SUM = "or what is raised in a sum is not told the same way (2^(n+1) and 2^n + 1)"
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
rows("and set flat it is no longer the page's", "NOT_VERBATIM", *[(f"is about {q} cells in", f"it is about {h} cells in all") for q, h in (("2(n+1)", IN(TWO, f"<mo>(</mo>{N1}<mo>)</mo>")), ("2-(n+1)", IN(TWO, f"<mo>−</mo><mo>(</mo>{N1}<mo>)</mo>")), ("2[n]", IN(TWO, "<mo>[</mo><mi>n</mi><mo>]</mo>")), ("2|S|", IN(TWO, IS)), ("2|S|", "2<sup>|S|</sup>"), ("2-|S|", "2<sup>−|S|</sup>"), ("2√n", "2<sup>√n</sup>"), ("2⌊n/2⌋", "2<sup>⌊n/2⌋</sup>"), ("2⌈n⌉", "2<sup>⌈n⌉</sup>"), ("2⌊x⌋", "2<sup>⌊x⌋</sup>"), ("2‖x‖", "2<sup>‖x‖</sup>"), ("10^(3)", "10(3)"), ("5^(a)", "5(a)"))])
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
for e, w in (("n+1", "n+1"), ("−n−1", "-n-1"), ("n+1+m", "n+1+m"), ("n+(m−1)", "n+(m-1)"), ("2<sup>n+1</sup>", "2^(n+1)"), ("2<sup>n+1+m</sup>", "2^(n+1+m)"), ("2<sup>n+(m−1)</sup>", "2^(n+(m-1))"), ("2<sup>n+1</sup>+1", "2^(n+1)+1"), ("2<sup>n+1</sup>+3<sup>m+1</sup>", "2^(n+1)+3^(m+1)"), ("−2<sup>n+1</sup>", "-2^(n+1)"), ("1+2<sup>n+1</sup>", "1+2^(n+1)"), ("2<sup>n</sup>+1", "2^n+1"), ("1+2<sup>n</sup>", "1+2^n")):
    c = check(f"we counted 5{re.sub('<[^<>]*>', '', e)} cells", f"at last we counted 5<sup>{e}</sup> cells"); case(f"the report has 5^({w})", c.verdict == "NOT_VERBATIM" and f"we counted 5^({w}) cells" in (c.near_miss or ""), c.near_miss)
c = check("we counted 52-n-1 cells", "at last we counted 5<sup>2<sup>−n−1</sup></sup> cells"); case("the report has 5^2^(-n-1)", c.verdict == "NOT_VERBATIM" and "we counted 5^2^(-n-1) cells" in (c.near_miss or ""), c.near_miss)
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
rows("what is no tag stays", "NOT_VERBATIM", ("set <bar> to it", "set to it"), ("set <table> to it", "set to it"))
rows("a dollar inside a formula", "VERBATIM", (f"a cost of ${B}$5 {B}times 10^6$ in all", "a cost of $5 × 10<sup>6</sup> in all"), ("so $a$ and $b$ of it", "so a and b of it"), (f"a cost of {B}$5 ($x$) of it", "a cost of $5 (x) of it"))
rows("other signs of TeX's", "VERBATIM", (f"the ${B}operatorname{{max}} x$ of it", "the max x of it"), (f"the ${B}mathrm {{CO}}_2$ of it", "the CO<sub>2</sub> of it"), *[(f"about $5{B}{c}10$ of it", "about 5 10 of it") for c in ",;: "], ("about $5~x$ of it", "about 5 x of it"))
rows("a sign with a backslash opens and closes nothing", "VERBATIM", *[(f"so {a} of it", f"so {b} of it") for c in "*_" for a, b in ((f"{B}{c}a{c}", f"{c}a{c}"), (f"{c}a{B}{c} b{c}", f"a{c} b"), (f"{c}a{c} and {c}b{c}", "a and b"))])
rows("a backslash before a sign", "VERBATIM", *[(f"the a{B}{c}b of it", f"the a{c}b of it") for c in "!#$%&()*+,-./:;=?@[]^_`{|}~"])
rows("a quotation with <sup> and Markdown", "VERBATIM", ("**about 10<sup>6</sup>** cells were", "about 10<sup>6</sup> cells were"), ("*about* 10<sup>6</sup> cells were", "about 10<sup>6</sup> cells were"), ("the `print the whole of the list of names` line", "the <code>print the whole of the list of names</code> line"))
rows("one sign under two characters", "VERBATIM",
     ("a change ΔG of it", "a change ∆G of it"), ("a change ∆G of it", "a change ΔG of it"), ("a sum Σ of it", "a sum ∑ of it"), ("a product Π of it", "a product ∏ of it"), ("about ~5 mg of it", "about ∼5 mg of it"), ("about ~5 mg of it", "about ˜5 mg of it"), ("in m·s of it", "in m⋅s of it"), ("in m·s of it", "in m∙s of it"), ("a ratio 1:3 of it", "a ratio 1∶3 of it"), ("and/or some of it", "and∕or some of it"), ("x * y of it", "x ∗ y of it"), ("the nations* agreed", "the nations<sup>∗</sup> agreed"),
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
RINGS = (("①", "1"), ("⑳", "20"), ("⒈", "1."), ("⒛", "20."), ("⓪", "0"), ("㉑", "21"), ("㉟", "35"), ("㊱", "36"), ("㊿", "50"))
rows("a ringed figure is not the number's own", "NOT_VERBATIM", *[(f"rose by 5{n} in all", f"rose by 5{c} in all") for c, n in RINGS], note=NUMBER)
rows("a ringed figure left out after a number", "UNVERIFIABLE", *[(f"rose by 5 in all", f"rose by 5{c} in all") for c, _ in RINGS], ("rose by 5", "rose by 5① in all"), note=DOUBT)
rows("a ringed figure left out after a word", "VERBATIM", *[("said in China that", f"said in China{x} that") for x in [c for c, _ in RINGS] + ["<sup>①</sup>", "①②"]], ("First of all", "①First of all"), note=MARKS)
rows("a ringed figure kept", "VERBATIM", *[(f"rose by 5{c} in all", f"rose by 5{c} in all") for c, _ in RINGS], ("① First of all", "① First of all"), ("First of all", "① First of all"), ("1. First of all", "⒈ First of all"))
RANGES = (("5", "~", "10"), ("5", "∼", "10"), ("5", "〜", "10"), ("5", "˜", "10"), ("5", " ~ ", "10"), ("5", "…", "10"), ("5", "..", "10"), ("5", "...", "10"), ("5%", "~", "10%"), ("$5", "~", "$10"), ("0.5", "~", ".9"), ("5°", "~", "10°"))
rows("one end of such a range", "UNVERIFIABLE", *[(q, f"a layer of {a}{dash}{b} μm") for a, dash, b in RANGES for q in (f"a layer of {a}", f"{b} μm")], note=TIED)
rows("such a range as it stands, and with another dash", "VERBATIM", *[(f"a layer of {q} μm", f"a layer of {r} μm") for r in ("5~10", "5∼10", "5〜10", "5 ~ 10", "5…10", "5–10") for q in ("5~10", "5∼10", "5-10", "5–10", "5 ~ 10", "5...10")])
rows("no such range", "VERBATIM", ("in 2019", "in 2019 ~5 million people"), ("~5 million people", "in 2019 ~5 million people"), ("in 2019", "in 2019 ... 5 people"), ("in 2019", "in 2019... 5 people"), ("5 people", "in 2019 … 5 people"), ("they wait", "they wait...10 people"), ("in 2019", "in 2019 ~<br>5 people"), ("in 2019", "in 2019<br>~ 5 people"))
rows("a bound left out", "UNVERIFIABLE", *[("10 Myr of", f"a mass of {c}10 Myr of") for c in "≃≅≪≫≲≳⪅⪆"], note=TIED)
rows("a bound kept", "VERBATIM", *[(f"a mass of {c}10 Myr of", f"a mass of {c}10 Myr of") for c in "≃≅≪≫≲≳⪅⪆"], *[(f"a mass of {c} 10 Myr of", f"a mass of {c} 10 Myr of") for c in "≃≅≪≫≲≳⪅⪆"])
rows("feet without the inches, degrees without the minutes", "UNVERIFIABLE", ("he is 5", "he is 5′10″ tall"), ("he is 5", "he is 5'10\" tall"), ("he is 5", "he is 5’10” tall"), ("10\" tall", "he is 5′10″ tall"), ("at 37°", "at 37°12′ N"), ("12′ N", "at 37°12′ N"), ("it rose by 5", 'he said "it rose by 5"3 and'), note=TIED)
rows("the whole of them, and a quotation's end", "VERBATIM", ("he is 5'10\" tall", "he is 5′10″ tall"), ("at 37°12' N", "at 37°12′ N"), ("it rose by 5", 'he said "it rose by 5" and'), ("it rose by 5", "he said “it rose by 5” and"), ("at 37°", "at 37° N"))
rows("a power of a program's", "VERBATIM", *[(q, "about 10**6 cells") for q in ("about 10**6 cells", "about 10^6 cells", "about 10⁶ cells")], ("about 10**6 cells", "about 10<sup>6</sup> cells"), *[(f"about 10**{a}6 M", f"about 10<sup>{b}6</sup> M") for a in "-−–" for b in "-−–"], ("about 10**+6 M", "about 10<sup>+6</sup> M"))
rows("and what is none", "VERBATIM", ("of 0.25", "of 0.25** and 0.31"), ("of 0.25** and 0.31", "of 0.25** and 0.31"), ("of 0.25", "of 0.25 ** 0.31 *"), ("of 0.25", "<td>of 0.25</td><td>**</td><td>0.31</td>"))
rows("it is not 106, and not 10", "NOT_VERBATIM", ("about 10 cells", "about 10**6 cells"), ("about 10", "about 10**6 cells"), ("about 10 M", "about 10**-6 M"), ("about 106 cells", "about 10**6 cells"), ("about 10**6 cells", "about 106 cells"), ("about 10**6 cells", "about 10<sup>7</sup> cells"), note=NUMBER)
rows("nor is a power's figure a number", "NOT_VERBATIM", ("6 cells", "about 10**6 cells"), note=INSIDE)
rows("and is cut nowhere, with its money, its points and its spaces", "UNVERIFIABLE", *[(q, f"a price of {r} each") for q, r in (("a price of 5€", "5€~10€"), ("a price of 5€", "5€…10€"), ("a price of $5", "$5…$10"), ("a price of $5", "$5~$10"),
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
             ("x", "[3]"), ("the firm", "[citation needed]"), ("the firm", "[" + "x" * 58 + "]"), ("X", "®"), ("X", "©"), ("X", "TM"), ("X", "sm")),
    ("part", ("some 10", "6"), ("some 10 ", "6"), ("some 10\n", "6"), ("some 2", "10"), ("1.5x10", "6"), ("1.5X10", "6"), ("1.5*10", "6"), ("1.5 x 10", "6"), ("1.5 ×10", "6"), ("(10", "6"), ("10", "-6"), ("10", "n+1"),
             *[(f"a {u}m", "2") for u in "kcdmnµμ"], ("a cm", "3"), ("9.8 m/s", "2"), ("per m", "2"), ("kg·m", "2"), ("kg⋅ m", "2"), ("4 K", "4"),
             *[(f"5 {u}", "2") for u in ("m", "ft", "in", "yd", "mi", "s", "K")],
             ("XIX", "e"), ("N", "o"), ("x", "n"), ("20", "th"), ("SO4", "2-"), ("β", "+"), ("We do", "not"), ("the firm", "[" + "x" * 60)),
    ("unclear", *[(f"5 {u}", "2") for u in ("metres", "Meters", "centimeter", "metre/second", "metres per second", "minutes", "hours", "foot", "feet", "inches", "yards", "miles", "volts", "amps", "amperes", "alpha", "Beta", "gamma", "delta", "epsilon", "theta", "lambda", "sigma", "omega")],
             ("5 metres", "3"), ("5 metres", "4"), *[(f"({x})", "4") for x in ("1 + x", "a = b", "x^2", "2×3", "1 − x")], ("in 2019", "3"), ("in 2019", "3,5"), ("in 2010", "6"), ("v1.10", "6"), ("1,10", "6"), *[(c + "10", "6") for c in "$£€¥"], ("some 10", "3,5"), ("in 2019", "a"), ("2", "n"),
             ("the EU", "2"), ("and", "2"), ("χ", "2"), ("1,200 km", "14"), ("hmm", "2"), ("at 5 pm", "2"), ("believed in", "2"), ("the 1990s", "2"),
             ("the firm", "A"), ("f", "(3)"), ("ψ", "*"), ("(1 + x)", "2"), ("[Cu]", "3"), ("∇", "2")),
    ("unclear", *[("9.8 m/s", x) for x in "abcd"], ("5 x2", "3"), ("1⁄2", "7"), ("1/2", "7"), ("1:2", "7")),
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
TEN6 += [x.replace(f'class="{c}"', f"class={c}") for x in TEN6 for c in ("katex-html", "math") if f'class="{c}"' in x]      # an attribute may stand with no quotes
ALONE = [KATEX.format("").replace('<span class="katex-mathml"></span>', ""), f'<span class="MathJax"><nobr>{JAX}</nobr></span>', CHTML.format(""), f"<m:oMath><m:sSup><m:e><m:r>10</m:r></m:e><m:sup><m:r>6</m:r></m:sup></m:sSup></m:oMath>", math(f"<mover>{mn(10)}{mn(6)}</mover>"), math(f"<mmultiscripts>{mn(10)}{mn(6)}<none/></mmultiscripts>"), math(f"<mfrac>{mn(10)}{mn(6)}</mfrac>")]
rows("a copy drawn with no MathML beside it, or a formula that is more than powers", "UNVERIFIABLE", *[(q, f"at last we gave {f} cells per dose") for f in ALONE for q in ("we gave 106 cells", "106 cells per dose", "at last we gave 106", "at last we gave 10", "we gave 10 cells", "10 cells per dose", "6 cells per dose", "10 6 cells per dose", "we gave 10^6 cells")], note=UNREAD)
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
CLOSE = [(f"{a}x{b}", mo(a) + mi("x") + mo(b)) for a, b in ("()", "[]", "{}", "||", "∣∣", "∥∥", "‖‖")] + [(f"5{c}", mn(5) + mo(c)) for c in "!%'′″‴∘°"] + [(f"x{c}y", mi("x") + mo(c) + mi("y")) for c in "/.\u2062\u2063\u2064"]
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
for q, k in (("E=mc holds", 0), ("E=mc^3 holds", 0), ("p<0.5 holds", 1), ("p>0.05 holds", 1), ("f(x) holds", 2), ("f(xy) holds", 2), ("1.00 holds", 5), ("1000 holds", 5), ("n=5 holds", 6), ("a=5 m holds", 7), ("y=sinx holds", 8), ("a+bc holds", 9)):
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
c = check("a value of x/2 was seen in all of the patients", f"a value of {math('<mfrac><mi>x</mi><mn>2</mn></mfrac>')} was found in all of the patients")
case("the report shows that a formula stands there", c.verdict == "NOT_VERBATIM" and "a value of [formula] was found" in (c.near_miss or ""), c.near_miss)
rows("an ordinary <nobr>, and a class of another name", "VERBATIM", *[("a price of $5 in all", f"a price of <{t}><span class={c}>$5</span></{t}> in all, see math and katex-html") for t in ("nobr", "span") for c in ("price", '"math-price"', '"katex"', '"price" title="math"', '"price" title="katex-html"')])
rows("no formula: a word that begins like it, or one that is never closed", "VERBATIM", *[("a price of 5 in all", f"a price of {x} in all") for x in ("<mathx>5</mathx>", "<math>5", "5</math>", "<math>5</p>", "<math><math>5</math>", '<span class="katex-html"><span>5</span>', '<span class="katex-html"><span>5')])
rows("a word that only begins like a formula's name, or is no copy of one", "VERBATIM", ("a price of 5 and 6 in all", "a price of <mathx>5 <b>and</b> 6</mathx> in all"), *[("at last the mover of it", f"at last the {h} of it") for h in ("<nobr>mover</nobr>", '<nobr><span class="math-price">mover</span></nobr>', '<span class="katex-html-price">mover</span>',
     '<nobr><span class="x" title="math">mover</span></nobr>', '<span class="x" title="katex-html">mover</span>', '<nobr><span class="x-math">mover</span></nobr>', '<span class="x-katex-html">mover</span>')])
rows("in a formula: what is close about its signs, as it is typed", "VERBATIM", ("the n = 10,000 of", "the <math><mi>n</mi><mo>=</mo><mn>10</mn><mrow><mo>,</mo></mrow><mn>000</mn></math> of it"), ("the y = x^(n+1) of", "the <math><mi>y</mi><mo>=</mo><msup><mi>x</mi><mrow><mi>n</mi><mo>+</mo><mn>1</mn></mrow></msup></math> of it"),
     ("the y = sin(x) of", "the <math><mi>y</mi><mo>=</mo><mi>sin</mi><mo>⁡</mo><mo>(</mo><mi>x</mi><mo>)</mo></math> of it"), ("the xy of", "the <math><mi>x</mi> <mi>y</mi> </math> of it"), ("the z = xy of", "the <math><mi>z</mi> <mo>=</mo> <mi>x</mi>\n<mi>y</mi></math> of it"), ("where p<c holds", "where <math><mi>p</mi><mo>&lt;</mo><mi>c</mi></math> holds in it"), ("where p < c holds", "where <math><mi>p</mi><mo>&lt;</mo><mi>c</mi></math> holds in it"),
     ("a value n = ±5 of", "a value <math><mi>n</mi><mo>=</mo><mo>±</mo><mn>5</mn></math> of it"), ("a value n = ∓5 of", "a value <math><mi>n</mi><mo>=</mo><mo>∓</mo><mn>5</mn></math> of it"), ("a value n = +5 of", "a value <math><mi>n</mi><mo>=</mo><mo>+</mo><mn>5</mn></math> of it"), ("a value (±5, ±6) of", "a value <math><mo>(</mo><mo>±</mo><mn>5</mn><mo>,</mo><mo>±</mo><mn>6</mn><mo>)</mo></math> of it"), ("a value (+5) = x of", "a value <math><mo>(</mo><mo>+</mo><mn>5</mn><mo>)</mo><mo>=</mo><mi>x</mi></math> of it"),
     ("a value 5 of", "a value <math><msup><mi></mi><mi></mi></msup><mn>5</mn></math> of it"), ("a sum 5! of", "a sum <math><mn>5</mn><mo>!</mo></math> of it"), ("a rate 5% of", "a rate <math><mn>5</mn><mo>%</mo></math> of it"), ("a turn of 90° of", "a turn of <math><mn>90</mn><mo>°</mo></math> of it"), ("a turn of 90° of", "a turn of <math><msup><mn>90</mn><mo>∘</mo></msup></math> of it"))
N5 = "<math><mi>n</mi><mo>=</mo><mn>5</mn></math>"
rows("a power with a sign of its own, and one of nothing", "VERBATIM", ("the y = 2^-n of", "the <math><mi>y</mi><mo>=</mo><msup><mn>2</mn><mrow><mo>−</mo><mi>n</mi></mrow></msup></math> of it"), ("the y = 2^(-n) of", "the <math><mi>y</mi><mo>=</mo><msup><mn>2</mn><mrow><mo>−</mo><mi>n</mi></mrow></msup></math> of it"), ("the 210Po of", "the <math><msup><mrow></mrow><mn>210</mn></msup><mi>Po</mi></math> of it"), ("the ²¹⁰Po of", "the <math><msup><mrow></mrow><mn>210</mn></msup><mi>Po</mi></math> of it"))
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
# ---------------------------------------------------------------- a PDF: no markup, and spaces that say nothing
def in_pdf(quote, text):
    D.pdf_text = lambda body: text
    served(b"%PDF-1.4 x", "application/pdf", None)
    c = D.check_citation(D.Citation("t", "https://example.test/p.pdf", quote, "claim", 1))
    return c.verdict, c.unreadable or ""
FOUND, CUT, NOTHING = ("VERBATIM", ""), "inside a longer word or number, or with a note mark set flat", "quote not found"
for quote, text, want in [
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
    ("infected with *E. coli* in", "infected with E. coli in most", FOUND), ("a dose of **10**", "a dose of 102 units", CUT), ("infected with *E. coli* in", "infected with none in most", NOTHING), ("a dose of *10* units", "a dose of *10* units", FOUND),
    ("sold in 35 countries", "sold in 35 countries1, all of them", CUT), ("a dose of 10", "a dose of 102 units", CUT), ("a dose of 10", "a dose of 10 units", FOUND),
    ("a dose of 10<sup>6</sup> units", "a dose of 10^6 units", FOUND), ("a dose of **10<sup>6</sup>** units", "a dose of 10^6 units", FOUND), ("a dose of *10<sup>6</sup>* units", "a dose of *10^6* units", FOUND), ("a dose of 10<sup>6</sup> units", "a dose of 106 units", NOTHING), ("a dose of 5<sup>th</sup> units", "a dose of 5th units", FOUND),
    *[(f"in all {q} people", f"in all {x} people", NOTHING) for q, x in (("15", "¹5"), ("25", "²5"), ("35", "³5"), ("05", "⁰5"), ("95", "⁹5"), ("15", "①5"), ("1.5", "¹.5"), ("11/2", "¹½"), ("1 250", "¹250"), ("10^5", "¹⁰5"), ("log105", "log₁₀5"), ("log10.5", "log₁₀.5"), ("log101/2", "log₁₀½"), ("x12", "x₁²"),
                                                                             ("501", "5⁰₁"), ("511", "5¹₁"), ("521", "5²₁"), ("531", "5³₁"), ("591", "5⁹₁"), ("106", "10⁶"), ("51", "5①"), ("52", "5₂"), ("31/2", "3½"), ("3^1/2", "3¹⁄₂"), ("x12", "x¹₂"), ("x22", "x²₂"), ("x32", "x³₂"), ("x02", "x⁰₂"), ("x42", "x⁴₂"), ("x92", "x⁹₂"))],
    *[(f"in all {q} people", f"in all {x} people", FOUND) for q, x in (("3 1/2", "3½"), ("3 1/2", "3¹⁄₂"), ("3 1/2", "3¹/₂"), ("log10 5", "log₁₀5"), ("10^6", "10⁶"), ("10^6", "10 ⁶"), ("10^6", "10  ⁶"), ("10^6", "10\n⁶"), ("¹5", "¹5"), ("①5", "①5"), ("10 14C", "10 ¹⁴C"))]]:
    verdict, said = in_pdf(quote, text)
    case(f"in a PDF, {quote!r} on {text!r}", (verdict, said) == want if want == FOUND else verdict == "UNVERIFIABLE" and want in said, (verdict, said))

# ---------------------------------------------------------------- archived copies are read the same way
for want, q in [("as set", "generative models of speech"), (None, "erative models of speech"), (None, "generative model of it"), (None, "no such words"), ("as set", "generative *models* of speech"), (None, "generative *model* of it")]:
    D.pdf_text = lambda body: "the generative mod els of speech, a non-generative model of it"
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
for n, (how, then) in enumerate([("tied", b"it was cost-effective in most patients"), ("joined", b"it was <em>in</em>effective in most patients")]):
    c = from_archive("effective in most patients", "nothing of the sort", b"<title>T</title><p>" + then + b"</p>", f"2020010400000{n}")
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
    ("two halves and a gap", REAL + "10<sup>-</sup>" + " " * 500 * K + "x<sup>6</sup>", Q), ("first halves", REAL + "10<sup>-</sup> " * 30 * K + "<sup>6</sup>", Q), ("10 and a gap", REAL + ("10" + " " * K) * 500 + "x", Q),
    ("figures and gaps", REAL + ("5" + " " * K + "x") * 500, Q), ("a gap after 10", REAL + "10" + " " * 500 * K + "⁶x", Q), ("doubtful pieces", REAL + "US³ " * 60 * K, Q), ("doubtful powers", REAL + "2ⁿ " * 60 * K, Q),
    *[(name, REAL + b + a * 60 * K, Q) for name, b, a in (("links to notes", "", '1<a href="#n">1</a>'), ("open links to notes", "", '<a href="#n">1'), ("a link closed again and again", '<a href="#n">of a kind', "z</a>"), ("spans raised by class", "", '<span class="superscript">1'), ("spans raised by style", "", '1<span style="vertical-align: super">1</span>'), ("open spans", "", "<span>1"), ("closing spans", "", "1</span>"))],
    *[(name, REAL + a * 60 * K + b, Q) for name, a, b in (("open formulas", "<math>", ""), ("unclosed formulas", "<math ", ""), ("empty formulas", "<math></math>", ""), ("comments in a formula", "<math><!--", "</math>"), ("powers in one another", "<math><msup><mn>1</mn>", "</math>"), ("KaTeX's copies never closed", '<span class="katex-html">', ""),
                                                         ("MathJax's copies never closed", '<nobr><span class="math">', ""), ("one formula never closed", "<math>" + "<msup><mn>1</mn><mn>6</mn></msup>", ""))],
    ("a formula of comments", REAL + "<math>" + "<!-- " * 60 * K + "</math>", Q), ("KaTeX's copies in one another", REAL + '<span class="katex-html">' * 60 * K + "10" + "</span>" * 60 * K, Q), ("ninety powers in one another", REAL + ("<math>" + "<msup><mi>x</mi>" * 90 + "<mn>1</mn>" + "</msup>" * 90 + "</math>") * 300, Q), ("a word for a tag in a formula", REAL + "<math><m" + "m" * 300 * K + "</math>", Q),
]:
    print("at", name, flush=True)
    if resource: resource.setrlimit(resource.RLIMIT_CPU, (int(time.process_time()) + 10, resource.getrlimit(resource.RLIMIT_CPU)[1]))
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
    done, why = r.stdout.splitlines()[-1:] == ["done"], (r.returncode, r.stdout.splitlines()[-1:], r.stderr[-300:])      # -24: its ten seconds were up
except subprocess.TimeoutExpired as e:
    done, why = False, ("still running after 600 s", (e.stdout or b"").decode().splitlines()[-1:])
case("no hostile page takes ten seconds of a processor", done, why)

print(f"---\ntests_run: {run}\ntests_failed: {failed}\n---")
sys.exit(1 if failed else 0)

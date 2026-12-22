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
TIED = "a hyphen, a dash, a slash or a sign (5%, $5, -5) ties them"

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
     ("about 10^1", "about 10<sup>12</sup> cells"),
     ("tiếng việ", "tiếng việt là"), note=INSIDE)
rows("whole words", "VERBATIM",
     ("effective in most patients", "ineffective in most patients, but effective in most patients over sixty"),
     ("effective in most patients", "the drug—effective in most patients—was sold"),
     ("the company", "the company's own words"),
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
     ("we saw that he can", "we saw that he can“try” it"),
     ("‘T’ is a letter", "he said ‘T’ is a letter"),
     ("they sold 10", "they sold 10, 200 more than before"),
     ("they sold 10", "they sold 10,2000 of them"), ("they met in 2018", "they met in 2018,2019 and 2020"),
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
rows("cut at a sign or a slash that no space parts from it", "UNVERIFIABLE",
     *[("5 million in all", f"a sum of {x}5 million in all") for x in "$¢£¤¥€₹₠⃏°+=<>~±∓≈≠≤≥"], *[("a rise of 5", f"a rise of 5{x} in all") for x in ("%", " %", "‰", "°", " °", "+", "#", "$", "¢", "€", "₹")],
     *[("a dose of 5 mg", f"a dose of 5 mg{x}kg a day") for x in "/·⋅&_"], *[("kg a day", f"a dose of 5 mg{x}kg a day") for x in "/·⋅&_"], ("written in C", "written in C++ by one man"), ("5 euros", "some 3€–5 euros"), ("5 euros", "some 3€ – 5 euros"), ("costs 3", "it costs 3 – ₹5 a day"), note=TIED)
rows("a sign that a space parts from it, or that only opens, closes or ends something", "VERBATIM", ("5 million in all", "a sum of $ 5 million in all"), ("a rise of 5", "a rise of 5 $ in all"), ("a rise of 5", "a rise of 5 + 3 in all"),
     *[("the company said", f"{x}the company said{y} so") for x, y in ("()", "[]", ("“", "”"), ("«", "»"), ("¿", "?"), ("…", "…"), ("—", "—"), ("*", "*"), ("#", "."), ("@", ":"), ("//", "//"), ("/", "/"), ("/ ", " /"), ("a/ ", "/"), (" & ", " & "), ("|", "|"), ("·", "·"))],
     ("5 mg/kg a day", "a dose of 5 mg/kg a day"), ("a rise of 5%", "a rise of 5 % in all"), ("$5 million in all", "a sum of $5 million in all"), ("written in C++", "written in C++ by one man"))
case("a tie is a character of its own, and normalize does not show it",
     (D._tied("cost-effective — 10–20, −5"), D.normalize("cost-effective — 10–20, −5")) == ("cost\u2010effective-10\u201020,\u20105", "cost-effective-10-20,-5"))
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
rows("a tag inside a word, or before a small letter or a figure: nobody can say", "UNVERIFIABLE",
     ("able to walk after it", "they were <em>un</em>able to walk after it"),
     ("ABLE TO WALK", "THEY WERE <em>UN</em>ABLE TO WALK"),
     ("they met in 2019", 'they met in 2019<a href="#n">5</a> and after'),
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

# ---------------------------------------------------------------- the rule for a raised piece, row by row
for want, *pairs in [
    ("mark", ("the firm", "2"), ("the firm", "3,5"), ("the firm", "3–5"), ("the firm", "1 2"), ("the firm", "3;5"), ("the firm", "3-5"), ("the firm", "12a"), ("the firm", "3."), ("the firm", "3,"),
             ("said.", "2"), ("said.” ", "2"), ("the workers'", "2"), ("the firm", "a"), ("the firm", "a,b"), ("the firm", "iv"), ("the EU", "a"),
             ("the firm", "(3)"), ("the firm", "(a)"), ("the firm", "*"), ("the firm", "1,*"), ("the firm", "†‡"), ("the firm", "§¶‖#"), ("the firm", "※1"), ("the firm", "⁎"), ("the firm", "∗"), ("the firm", "✉"), ("p = 0.05", "*"),
             ("x", "[3]"), ("the firm", "[citation needed]"), ("the firm", "[" + "x" * 58 + "]"), ("X", "®"), ("X", "©"), ("X", "TM"), ("X", "sm")),
    ("part", ("some 10", "6"), ("some 2", "10"), ("1.5x10", "6"), ("1.5X10", "6"), ("1.5*10", "6"), ("1.5 x 10", "6"), ("1.5 ×10", "6"), ("(10", "6"), ("10", "-6"), ("10", "n+1"),
             *[(f"a {u}m", "2") for u in "kcdmnµμ"], ("a cm", "3"), ("9.8 m/s", "2"), ("per m", "2"), ("kg·m", "2"), ("kg⋅ m", "2"), ("4 K", "4"),
             *[(f"5 {u}", "2") for u in ("m", "ft", "in", "yd", "mi", "s", "K")],
             ("XIX", "e"), ("N", "o"), ("x", "n"), ("20", "th"), ("SO4", "2-"), ("β", "+"), ("We do", "not"), ("the firm", "[" + "x" * 60)),
    ("unclear", ("in 2019", "3"), ("in 2019", "3,5"), ("in 2010", "6"), ("v1.10", "6"), ("1,10", "6"), *[(c + "10", "6") for c in "$£€¥"], ("some 10", "3,5"), ("in 2019", "a"), ("2", "n"),
             ("the EU", "2"), ("and", "2"), ("χ", "2"), ("1,200 km", "14"), ("hmm", "2"), ("at 5 pm", "2"), ("believed in", "2"), ("the 1990s", "2"),
             ("the firm", "A"), ("f", "(3)"), ("ψ", "*"), ("(1 + x)", "2"), ("[Cu]", "3"), ("∇", "2")),
    ("lead", ("", "14"), ("such as ", "14"), ("wept, ", "6"), ("(see above)", "14"), ("(", "14")),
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
case("an ordinal is no power", all(D._written("1", w, "sup") == w for w in "st nd rd th er re e o a os as TH".split()))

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
    ("effective in most patients", "it was cost-effective in most patients", CUT), ("effective in most patients", "it was cost-effective in mostpatients", CUT), ("a dose of 10", "a dose of 10–20 units", CUT), ("5 million in the whole of it", "a sum of $ 5 million in thewhole of it", FOUND), ("it fell to -5", "it fell to – 52 in all", CUT),
    ("a cost-effective drug", "a cost–effective drug", FOUND), ("cost-effective in most patients", "it was cost‑effective in mostpatients", FOUND),
    ("effective in most patients", "it was effective in most patients.", FOUND), ("effective in most patients", "it was ineffective in most patients.", CUT),
    ("effective in most patients", "it was ineffective in mostpatients.", CUT), ("effective in most patients", "it was effective in mostpatientssince", CUT),
    ("effective in most patients", "it was ineffective in mostpatients, but effective inmost patients over sixty", FOUND),
    ("effective in most patients", "ineffective in most patients, but effective in most patients over sixty", FOUND),
    ("effective in most patients", "ineffective in most patients, but effective inmost patients over sixty", FOUND), ("a short one", "is a short oneself", CUT),
    ("sold in 35 countries", "sold in 35 countries1, all of them", CUT), ("a dose of 10", "a dose of 102 units", CUT), ("a dose of 10", "a dose of 10 units", FOUND)]:
    verdict, said = in_pdf(quote, text)
    case(f"in a PDF, {quote!r} on {text!r}", (verdict, said) == want if want == FOUND else verdict == "UNVERIFIABLE" and want in said, (verdict, said))

# ---------------------------------------------------------------- archived copies are read the same way
for want, q in [("as set", "generative models of speech"), (None, "erative models of speech"), (None, "generative model of it"), (None, "no such words")]:
    D.pdf_text = lambda body: "the generative mod els of speech, a non-generative model of it"
    got = D._quote_in(D.Fetched(200, b"%PDF-1.4 x", "application/pdf", None), D.quoted(q))
    case(f"an archived PDF, {q!r}: {want}", got == want, got)
def archived(q, html_):
    return D._quote_in(D.Fetched(200, f"<p>{html_}</p>".encode(), "text/html", "utf-8"), D.quoted(q))
for want, q, page in [(None, "a total of about 106 cells", "a total of about 10<sup>6</sup> cells"), (None, "effective in most patients", "it was ineffective in most patients"),
                      (None, "—", "a — b"), (None, "words that are nowhere", "other words"), ("as set", "the company said so", "the company said so"),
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
    ("digits", REAL + "1" * 500 * K, Q), ("carets", REAL + "1^1" * 60 * K, Q), ("a word with a figure on it", REAL + "word1x " * 200 * K, "word"), ("spaces", REAL + "a" + " " * 500 * K + "b", Q), ("raised", REAL + "1²" * 60 * K, Q), ("a long raised piece", REAL + "<sup>" + "1," * 200 * K + "</sup>", Q), ("dashes", REAL + "- " * 200 * K, Q),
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

# How dissent compares a quotation with a page

The second layer asks one thing: are the quoted words on the page? This page says what it takes for the same, what
it refuses, when it abstains, and what it does not see. It describes v0.10; the examples are run on the code before
a release. For what dissent is and how to run it, see the [README](README.md).

- `VERBATIM`: the words are there. The last part lists the pages on which it says so and is wrong.
- `NOT_VERBATIM`: they are not. This accuses the citation.
- `UNVERIFIABLE`: it could not tell, and says why. This neither accuses nor verifies.

## 1. Figures keep their size

- **Powers.** 10⁶, `10<sup>6</sup>`, `10^6`, `10^{6}` and `10**6` are one figure, and 106 is another, which
  is accused. "10 6" is accused too, though a screen's copy reads so where the page has a space before the raised 6, and
  so is "2 3" where it has one before a raised 3.
  (After any other number a figure raised behind a space is taken for a note's, and its copy, "15 3", is found.)
  10⁽⁻⁶⁾, with raised brackets about a number and its sign, is 10⁻⁶. A figure that a style raises is raised too, as in
  the law of the EU: "greater than 1025" is not on a page that says greater than 10²⁵. The last part says which styles
  are known.
- **Fractions, sums and products.** 3½ is 3 1/2, never 31/2, and so is the 3½ that Wikipedia builds with a plus that
  no screen shows. `2<sup>n+1</sup>` is 2^(n+1), never 2^n + 1, and `2<sup>n log n</sup>` is 2^(n log n), never
  2^n log n. `10<sup>10<sup>100</sup></sup>` is 10^(10^100), never 10^10100. A power that a page writes in two tags
  or more, `2<sup>n + </sup><sup>1</sup>`, is one power all the same.
- **Note marks.** A mark before a number is no figure of it: `<sup>1</sup>5 people` are five. Nor is one after it,
  with a point, a comma or a colon between them, and a space before that sign or none: `rose to 3.<sup>2</sup>` is
  3, or 3.², and never 3.2, and `en 1850 :<sup>3</sup>` is no 1850:3.
- **Unseen characters.** A space, or a character nobody can see, between a figure and what is raised beside it,
  changes nothing.
- **The page's title or description,** which a program often makes and a search engine shows, does not decide: where
  it says "106 cells" and the text says 10⁶, the text decides. Words that only the title or the description has are
  still found there.
- **A formula** of letters, numbers and signs with their powers and indices is read from its MathML, as a person
  types it, with spaces about its signs or without: 10^6, v0, E = mc^2, p<0.05, n log n. The copy that KaTeX or
  MathJax draws of it for the eye is not read.

## 2. Whole words and whole numbers

A number is whole with its point or comma, its thousands, its fraction and its power: "a rate of 3" is not on a page
that says 3.5.

In parts 1 and 2, where the words are on the page and the quotation changes or cuts them, the verdict is
`NOT_VERBATIM`, and the report says so, with the page's own words:

```
  !! the words are on the page only inside a longer word or number: the quotation begins or stops in the middle of it
  page  : ...after a year the drug was ineffective in most patients over sixty...
```

## 3. Honest quotations are not accused for typography

- **A note mark left out** in the middle of a sentence. `VERBATIM`, with a line that says the quotation leaves it
  out, and whether the page itself calls it a note or it only looks like one. A comma that stands on the line
  between two marks may go with them or stay: "in and" and "in, and" are both on "in [27], [28] and". So are some
  marks left out where others are copied along: "it binds PKR19,29 and not RNA", where RNA has a linked mark of its
  own.
- **A sign or an allele raised on a name,** typed on the line or with a `^`: Foxp3⁺ is Foxp3+, `Foxp3^+` and
  `Foxp3^{+}`, p53⁻/⁻ is p53-/-, `Stat3<sup>f/f</sup>` is Stat3f/f, and `BRAF<sup>V600E</sup>` BRAFV600E. So are a
  charge and a unit's power after a formula: SO₄⁻² is SO4-2, and kg CO₂⁻¹ is kg CO2-1.
- **An index or a power after a letter, typed on the line:** CO₂ is CO2, kg m⁻² is kg m-2, and PM₂.₅, PM₂.5 and
  `PM<sub>2.5</sub>` are PM2.5. So are three kinds of names that have one figure right after another, for everybody
  writes them flat: the groups of crystals, P212121 for P2₁2₁2₁ and P 21/c for P 2₁/c; an isotope after a lowered
  figure, H218O for H₂¹⁸O and Na251CrO4 for Na₂⁵¹CrO₄; and the shells of an atom, 1s22s2 for 1s²2s².
- **Hyphens, dashes and quotation marks:** a non-breaking hyphen, which language models often write; a hyphen typed
  for a true minus sign; primes; a dash with or without spaces; « » and »ja«, typed as other quotation marks.
- **One sign that has two characters:** ∆ and Δ, ∼ and ~, ⋅ and ·. A degree sign set as a raised o or a raised 0:
  `37<sup>o</sup>C` is 37 °C, and n° 5 is nº 5. So is one typed as an o, or as a 0 after a space: "37 0C". Russian
  with or without its stress marks.
- **The signs that Markdown, HTML and TeX add** to a quotation, where the page does not have them: `*E. coli*`,
  `**very**`, `` `print` ``, `[the UN](https://un.org)`, `<em>E. coli</em>`, `\$5`, `$3 \times 10^6$`, `CO$_2$`,
  `$^{14}$C`, `$R^2_{adj}$`, `\(CO_2\)`. A tag goes only with its partner: `<b>` alone is a word, as a page on HTML
  has it. A pair of Markdown's signs may hold 1,000 characters, and one of TeX's 200.
- **Characters that nobody sees** inside a page's words: soft hyphens, zero-width characters, direction marks.
- **A `>` inside an attribute** of a page's tags. Wikipedia's have it, and template source used to spill into the
  middle of the sentence.

## 4. Where it cannot tell, it abstains

The verdict is `UNVERIFIABLE`, with the reason: neither an accusation nor a pass. It does not make the run exit 1,
so a gate that must not let one through has to read the verdicts and not the exit status alone.

- **A raised figure or letter that may be a note** or part of what is said: `2019<sup>3</sup>`, `χ<sup>2</sup>`,
  `US<sup>2</sup>`, `5 meters<sup>2</sup>`, `(1 + r)<sup>n</sup>`. After a number and one word a raised 2 or 3 may be
  a unit's in any language: "80 metros en" on 80 metros² en, "1,484 किमी है" on 1,484 किमी² है, and with them "35
  countries said" on 35 countries² said. Or a figure of one to three digits set flat against a word or a bracket,
  where the quotation stops right before it: "35 countries" on "35 countries1", "(1 + x)" on "(1 + x)4". (Left out in
  the middle, "35 countries of", it is accused. So it is after a word of three letters or fewer, "the USA" on "the
  USA1, and", where it is taken for a name's, as in IL6.) Or one or more raised in the middle of a number and left out:
  "5.25" on `5<sup>1</sup>.25` or `5<sup>1</sup>,<sup>2</sup>.25`.
- **A fraction or a letter raised after a number** and quoted on the line: `2<sup>1/2</sup>` as "2 1/2", which is
  right in a recipe and wrong for a square root, or `10<sup>h</sup>` as "10h". Or a single letter raised on a name
  that ends in a figure: `Cas9<sup>N</sup>` as "Cas9N"; or a sign with what follows it, raised on such a word or
  letter: `n2<sup>−n</sup>` as "n2-n", which may be a number's power.
- **Two figures raised after a price's point or an hour's colon,** which may be cents, minutes or a note:
  `$5.<sup>99</sup>` as "$5.99", `10:<sup>30</sup>` as "10:30". (With the point raised too, `$5<sup>.99</sup>`, they
  are cents.) And a note's figure told flat after a letter's power and a stop: "with R2.3 of it" on
  `with R<sup>2</sup>.<sup>3</sup> of it`.
- **A sum, a product or a fraction that is raised,** told without its brackets or with brackets that the page does
  not have: "2^n + 1" on `2<sup>n+1</sup>`, "2^(n+1)" on `2<sup>n</sup> + 1`, "2^n log n" on `2<sup>n log n</sup>`,
  "x2/3" on `x<sup>2/3</sup>`, "n2log n" on `n2<sup>log n</sup>`. Or a word with its minus sign: "10-pH" on
  `10<sup>−pH</sup>`.
- **A power told on the line in brackets of its own,** as PubMed's older abstracts have it, or the other way round:
  "10(-6) M" on 10⁻⁶ M, "kg(-1)" on kg⁻¹, "x(n+1)" on x⁽ⁿ⁺¹⁾, and 10⁻⁶ on a page that types 10(-6). One with no
  plus, minus or slash in it is still accused: "10(6)" on 10⁶.
- **An index told as a power, or a power as an index:** `$R_2$` or R₂ where the page has R² with these words and R₂
  nowhere with them, "log^2 n" where it has log₂ n, `$T_i^j$` where it has `T<sub>ij</sub>`, or `$R_+$` where it has
  R⁺. A place that sets it on the line, R2, settles nothing. Typed on the line, "R2" and "log2 n" are found on
  either.
- **A difference told as a power, or a power as a difference:** "x^-1" on x − 1, and "x − 1" on x⁻¹. On x−1, with no
  spaces, "x^-1" passes, for that may be the power copied flat.
- **A dash told as a minus sign, or a minus sign as a dash:** "growth -5%" on "growth – 5%", "in 2024 — $5" on
  "in 2024 −$5", "so −x" on "so – x", "-√2" on "— √2". A sign with a space before it and none after is read as a
  minus sign, one with a space after it as a dash, and so is an em dash wherever it stands. After an opening bracket
  or after =, < or > a sign is a minus sign, with a space after it or none: "n = - 5" is n = −5. A sign right
  between two letters or figures, "growth-5%", or between a word and a price, "growth-$5", may be either, as may a
  hyphen before a word or before letters set side by side, "the -ed form" and "-kT": these pass on both.
- **One sign between two numbers where the other side has two:** "-1.2-0.3" on −1.2–−0.3 or on "-1.2--0.3", and
  "10--5", which may be 10 to −5, on 10–5. In a range that goes up, two hyphens are a dash, as in LaTeX:
  "2--3 times" is 2–3 times.
- **A compound, a range or a unit cut at its hyphen or slash, or a number cut from its sign:** "effective" on
  "cost-effective", "$10" on "$10–$20" or "$10…$20", "5 mg" on "5 mg/kg", "a rise of 5" on "a rise of 5%",
  "5 degrees" on "−5 degrees". Any symbol right against a number counts as its sign: ≲5, √2, ▲5. So do the letters
  before a currency's sign: "$5 million" on "A$5 million", though not on "US$5 million".
  A hyphen before a letter or a price may be no minus, and a cut there passes: "x" on "-x", "growth" on "growth-$5".
- **One side of a size or a product:** "22 mm" on "22 × 22 mm", "400" on "400×", or "at 800" on "800×g", where no
  space parts the ×. But "10⁶ cells" is no part of "5 × 10⁶ cells", and "400" on "x400", with a letter x, is taken
  for a part of a name.
- **A name cut from its sign,** raised, lowered or on the line: "CD4" on CD4⁻, "SO42" on SO₄²⁻, "k" on k₋,
  "blood group O" on "O−" (with a true minus sign), "in C" on "in C♯".
- **A word cut from its 's,** or from what an apostrophe joins it to: "the company" on "the company's critics",
  "Brien said" on "O'Brien said". But "homme" passes on "l'homme", and "Anne" on "qu'Anne".
- **A number cut from what stands right against it:** at a comma between two figures, "May 5" on "May 5,2019"; at a
  word's stop with no space, "13 people" on "they left.13 people", since .13 is a number too; or a standard from its
  year, "ISO 9001" on "ISO 9001:2015". But a year cut from its page, "Smith (2004" on "Smith (2004:229)", is accused,
  as 10 is on 10:30.
- **A quotation that begins with the sign between two figures,** "– 7 mg" on "5 – 7 mg" or "~ 7 mg" on "5 ~ 7 mg",
  or that ends with a ~ or a × there; one that ends with the dash, "at 5 –", shows its cut and is found. So is one that
  begins with the hyphen behind a letter, "-19 cases" on "COVID-19 cases".
- **Words that differ only in where their spaces stand,** in a quotation of twenty letters or more: a menu copied as
  "HomeProductsPricesContact". And a word that a tag cuts in two, however short the quotation: "able" on
  `<em>un</em>able`.
- **A formula that holds more than powers and indices:** a fraction, a root, an accent. "a value of x/2 was found"
  is `UNVERIFIABLE` where the page has the fraction and the words on both sides of it. Where the fraction is the very
  last thing on the page, with not a stop or a word anywhere after it, the quotation is accused, as in every version.
- **A formula that begins inside an attribute,** a title or a description, and does not end there: if its `<math>` stands
  more than 400 characters into the attribute, the page's text from there to the next `</math>` is not read.
- **A formula that the quotation types in more TeX than is read here:** a fraction, a root, an accent, an index of
  several parts or with an index of its own, or two `$` on each side: `$\frac{1}{2}$`, `$\bar{x}$`, `$x_{n+1}$`,
  `$x_{n_1}$`, `$$n = 5$$`. The verdict then says that the words are on the page and that the formula was not
  compared. The quotation needs eight letters or figures of its own beside the formula, and the page has to have them
  all, with something short or nothing in the formula's place: with one word changed it is accused. Up to v0.9.0 every
  one was accused.
- **A stop or a comma at the end that the page does not have there:** "effective in most patients." on a page that
  goes on, "effective in most patients, but not in all". In print that stop stands inside the quotation marks,
  whosever it is, so it may be the writer's own. But it may also hide that the page's sentence has a second half. Up
  to v0.9.0 such a quotation was accused, and one with the stop inside Markdown's signs still is:
  `**effective in most patients.**`.

## What it still does not see

Each of these is known and left. Some make dissent accuse or abstain where it need not, and some let a changed
quotation pass.

### Where the page's text comes from

- **PDFs come as flat text.** 10⁶ is 106 there, and a note mark is a figure set against a word, so a quotation that
  stops right before one is `UNVERIFIABLE`. dissent never accuses on a PDF. Where the extracted text has a stray
  space inside a word or beside a hyphen, as some PDFs do throughout, a cut word or compound can still pass.
- **A formula that a script draws from TeX** once the page is open is read as the TeX in the page's source, and a
  quotation that holds it can be accused. What stands beside it is compared as usual.
- **Words that a page strikes out or hides are read like the others:** those of a `<del>`, of a `<p hidden>`, of a
  `<template>`, of a `display:none` in a tag or in a style sheet, and all that follows a comment, a script or a style
  that is never closed. A quotation of them passes. A copy off the screen is accused where hidden words stand in the
  middle of it: in the references of Swedish Wikipedia a web address is hidden so, in the Polish Wikipedia's an author's
  initials, in the Russian Wikipedia's the word (рус.) for the language, and in Springer's facts about a book a colon.
  Where they run into its first word or its last, as the number that some of German Wikipedia's tables are sorted by, it
  is undecided or accused. One that is set as a note, as English Wikipedia's hidden "[update]" is, may be left out.
- **A note's mark on a button is no note mark.** The Encyclopedia of Korean Culture sets its notes so,
  `넋<button>주1</button>이어서`, and a quotation that runs over one is accused, with the mark or without it.
- **What the browser adds of itself is no text:** the marks round a `<q>`, as round the quotations in the references of
  English Wikipedia, the numbers of a list, the words that a style sheet puts before or after. A quotation that has
  them is accused, `he said "yes" to it` on `he said <q>yes</q> to it`. Without them it passes.
- **How a word is read, set above it in small signs,** is text after the word: 漢字を書く is accused on
  `<ruby>漢字<rt>かんじ</rt></ruby>を書く`, and 漢字かんじを書く passes.
- **TeX that is right and is accused all the same.** A formula that is not read (part 4), with fewer than eight
  letters or figures of the quotation's own beside it: "in $\bar{x}$". One without its `$` signs: `CO_2`, `^{14}C`.
  One with a space inside them, `$ x^2 $`, or between `\[` and `\]`. An index that is a figure, typed after a power of
  two figures or more: `$x^{12}_1$`, or `$^{22}_{10}$Ne`, which begins with both. An index typed before a raised sign,
  where the page has the sign first: `$x_2^+$` for x<sup>+</sup><sub>2</sub>. A letter after a number's power that
  is a letter: `$2^n k$` for 2ⁿk. And one that leaves out a space which the page has: `$[0,1]$` for [0, 1], or
  `$x_\theta J$` for x<sub>θ</sub> J. A formula of signs or letters alone that ends right before a figure, for its `$`
  is then read as money's: `$<$12`, `$p<$0.05`, `12$/$3`; `$\geq$12`, with a command in it, is found. A formula that
  is closed before the power or the index, which is typed as a raised or lowered character: `$x$²`. A fraction of one
  sign right behind a power, `$10^2$½`, where 10²½ is found. A charge of one sign after two letters and a figure, right
  before a bracket, an arrow or a point in the middle: `$NO_3^-$(aq)`, and NO3^-(aq) too, where NO₃⁻(aq) and
  "NO3^- (aq)" are found. Two things in one quotation that each want another reading of it: `$x^2_i$`, for
  x<sub>i</sub><sup>2</sup>, and SO₄²⁻(aq). And a TeX space that stands outside the `$` signs: `10\,$\mu$m`.
- **A formula that is a picture** is no text, nor is what the picture's `alt` says of it. A quotation that holds the
  formula is accused, and one that leaves a gap there passes. So it does where a page leaves a formula out of its own
  description in its head, as ar5iv's do: "with speeds above km s-1" passes on one that says 800 km s⁻¹ below.
- **A page that is itself Markdown,** a README at its raw address, is read with its signs: a quotation that leaves
  out the `**` or the backticks inside it is not found there.
- **A sign drawn by a symbol font or an image** is read as another letter, or not at all.
  `5 <font face="Symbol">m</font>g` shows 5 µg, and "5 mg" passes.
- **What a page sets inside a sentence to find one's place** is text too: a printed page's number, as in Project
  Gutenberg's "His [Pg 130]treatment of heads" or a court opinion's *153, a time in a transcript, the F1 of an
  amended British law. A quotation that leaves it out is accused.

### Raised and lowered figures

- **A mark that only looks like a note is taken for one** after a word of four letters or more with no number right
  before it, or after a stop: "height²" quoted as "height" passes, with the line that says a mark was left out, and so
  does "2 million metros" on 2 million metros². And a raised sign that is no letter, no figure and
  none of the usual signs of a note (an arrow, a picture after each archived link) is text: a quotation that leaves
  it out is accused. Marks side by side, `<sup>[1]</sup><sup>[2]</sup>`, `<sup>1,2</sup>` or `<sup>4</sup><sup>*</sup>`,
  are one mark unless each has a tag of its own that says it is a note, by a link or a class: a quotation that copies
  only one of them can be accused. So can one that keeps the second alone after a number, "2017[2]" on 2017[1],[2].
  And a power that has a note's figure in its own tag, `10<sup>6<a href="#fn1">1</a></sup>`, is one power, as the screen
  shows it: "10^61" passes there, and "10^6" is accused. And a row of more than some twenty marks that each hold their
  comma, `<sup>11,</sup><sup>12,</sup>` and so on, is accused when it is copied flat. Of 831 saved pages one has a row
  of twelve or more.
- **A mark that is kept after a number and typed with a `^` reads as a power:** "10^6 people" passes on
  `10<sup class="reference">6</sup> people`, since the screen shows 10⁶, and with the line that says a mark was left out
  on `10<sup class="reference">1</sup>,<sup class="reference">6</sup> people`, two notes, where the screen shows 10¹,⁶.
- **A note's number in round brackets** that stands on the line is text, raised or not: (1), as EUR-Lex sets all of
  its notes, and some journals their references. A quotation that leaves it out is accused. [1] is known for a mark.
- **A raised figure typed between backslashes,** `10\26\` for 10²⁶ and `\3\` for a note, as the US government's plain
  text pages (govinfo.gov) have it, is read as it stands. "10^26" is accused there, and so is a quotation that leaves
  out the `\3\`, and "greater than 10" passes.
- **A figure raised by its style alone,** without `<sup>`, is known in a `<span>`, a `<font>`, a `<b>`, an `<i>` or
  the like that holds 60 characters at most, if the page says it in one of four ways: a `style` with
  `vertical-align: super`; one with `position: relative` and a `top` that lifts it by 2pt or 3px or more, as in
  company filings; the class `sup`, or one that is `super` or `superscript` or ends so (`oj-super`, in the law of the
  EU); and a rule for its class in the page's own `<style>`, as in a published Google document. Raised any other way
  (`vertical-align: top` or `0.4em`, a style sheet in a file of its own or one that stands after the text, a class of
  another name, a class whose rule holds for some widths of the window alone or inside another element alone) it is
  read flat: a note mark becomes part of the text, and a power is still 106. And a class named `oj-super` is taken at
  its name unless the page's own rule for that class says `baseline`: "1025" is accused where `vertical-align: middle`
  or another class of the same element puts the figure back on the line. A figure lowered by its place, or by a
  class that is only `sub`, is read flat too: log₁₀5 is log105 there.
- **A note's link that nothing raises** is known by its number of one to three digits, right against the text:
  `15<a href="#fn1">1</a>`. A link that holds more than one number, or a point, a colon or a bracket after it, is read
  on the line: "151,2" passes on `15<a href="#fn1">1,2</a>`, and "151." on `15<a href="#fn1">1.</a>`. After a sign that
  a figure can belong to it is text (`C#<a href="#fn1">1</a>`, `»so«<a href="#fn1">1</a>`): "C#" is accused there, and
  passes where the link stands in a `<sup>`. Linked numbers in a row are on the line where the first is, [48,66]. But
  one right after a figure and a comma, a point or a colon is taken for a mark, and those behind it too: "section 2.3"
  is accused on `section 2.<a href="#s3">3</a>`, "John 3:16" where only the 16 is a link, "refs 48,66" where the 48 is
  none, and "Tables 1,2" on `<a href="#t1">Tables 1</a>,<a href="#t2">2</a>`, whose first link holds a word too. And one
  right before a figure is a mark, and so are two with nothing between them: "15 people" is accused on
  `<a href="#t1">1</a>5 people`, where "5 people" passes, and "1,250" on `1,<a href="#t2">2</a>50`. Two whose comma has a
  tag of its own are not seen to belong together: "15 people", with both left out, is accused on
  `15<a href="#fn1">1</a><span>,</span> <a href="#fn2">2</a> people`. Two with nothing between them are one mark or none,
  whatever the page calls each, and with a space inside the second too: "Table 12 shows" passes on
  `Table <a href="#t1">1</a><a href="#fn2">2</a> shows`, and "Table 5 men", with the line that says a mark was left out, on
  `Table <a href="#t1">1</a><a href="#fn2"> 2</a>5 men`, where "Table 1 25 men", as the screen has it, is accused. So is
  "see 12,3" on `see <a href="#t1">1</a><a href="#fn2">2</a>,<a href="#t3">3</a>`. Version 0.9 finds both. And a linked number
  right before a link that holds words is on the line: "15 men" passes on `<a href="#fn1">1</a><a href="#x">5 men</a>`. None of
  831 saved pages has two such links side by side.
- **A figure raised after a number and any other sign** than a point, a comma or a colon is read on the line too:
  "2010–4" passes on `2010–<sup>4</sup>`, though that 4 may be a note, and "3/4" on `3/<sup>4</sup>`.
- **A word raised after a number,** or letters with no space between them, are read on the line: 10<sup>pH</sup> is
  10pH, 2<sup>nk</sup> is 2nk, and so is 2<sup>n</sup>k, and 10<sup>n2</sup>k is 10n2k. So is a fraction of letters
  after a word: size<sup>qV/kT</sup> is sizeqV/kT, as a gene and its alleles are. And so is a letter that a number
  may have as an ordinal's, an hour's or a note's: 10<sup>a</sup> is 10a (a, e and o after any number), and
  3<sup>m</sup> is 3m (a to h, m, o and s after a number that is not 2 or 10). And so is a power whose sign is not
  raised with it, 10-<sup>6</sup>.
- **Where a power ends is not known** if a letter, a comma or a colon stands right after it, or a figure after a power
  that ends in a letter or a sign: "10⁶k" passes on `10<sup>6k</sup>`, "x^(2y)" on x²y, "10²,3" on `10<sup>2,3</sup>`
  and "10ⁿ3" on `10<sup>n3</sup>`. So it is with an index: `$x_n$3` passes on x<sub>n3</sub>, and "x₋3" on x₋₃. A
  figure after a figure is told apart: `$10^2$3` is accused on 10²³, and `$x_2$3` on x₂₃. Nor is it asked whether a
  raised sum has brackets of its own, since 2^(n+1) is how people type `2<sup>n+1</sup>`: `$x^{(n+1)}$` passes on
  x<sup>n+1</sup>, and `$x^{n+1}$` on x<sup>(n+1)</sup>. A number or a letter in raised brackets is told apart: "x^2"
  is accused on x<sup>(2)</sup>.
- **After a letter or a bracket, what is typed on the line is found raised or lowered:** "x2" on x² and on x₂, as
  "km2" is on km²; and x⁻¹ is x-1, as s⁻¹ is s-1, and x⁽ⁱ⁾ is x(i), and 10⁽⁶⁾ is 10(6). Where the quotation says which
  (`x^2`, `x_{2}`, x₂), the page is asked, and so are its title, its descriptions and the text of a PDF. So it is for
  a sign by itself: k₊ is not on k⁺. A page that sets it only on the line, x2 or k+, cannot say, and `$x_2$` passes
  there. And a minus raised by itself passes where the page has a dash between two words, "CD4⁻ cells" on "CD4 -
  cells", and the other way round. So does one beside a raised figure or another raised or lowered sign, where the page has
  it on the line or at the other height: "x²⁻1" on x²-1, "x²−(k)" on x²⁻(k), "SO₄²⁻(aq)" on SO₄²-(aq) and "P₊₋(k)" on
  P₊⁻(k). A plus is told apart. So it is with an index inside a power, `x<sup>n<sub>1</sub></sup>`: "x^{n1}" and
  `$x^n_1$` pass on it, and `$x^{n^1}$` does not. And an index of several parts is read in a row, `x<sub>n+1</sub>` as
  xn+1: `$x_n+1$` passes on it, and `x_{n+1}`, which is right, is accused, or undecided with its `$` signs. So
  `k2_{off}` is accused for a word lowered after a figure, k2<sub>off</sub>, where k2off passes, and `$1_A$` for
  1<sub>A</sub>, where 1A does. And two minus signs side by side are read as one dash, raised ones too: "SO₄⁻" passes
  on SO₄⁻⁻, an old way to write SO₄²⁻, where "Ca⁺" is accused on Ca⁺⁺. None of 831 saved pages has two raised so.
- **A figure raised or lowered right after another figure** makes another number when it is told flat, in a name
  too: "χ21" is accused on χ²₁, "x12" on x₁², and "CO21" on `CO<sub>2</sub><sup>1</sup>`, a note's mark copied flat.
  So is a mark copied flat after the stop of a number, "in 2019.1 It", or of a name whose last figure stands on the
  line, "IL-6.1 It". Left out, or typed as the mark it is, ¹ or `^1`, each is found. Part 3 has the names that are
  written flat all the same.
- **A lowered figure behind the brace of a long set,** or of a set that holds another, typed as a character, is accused
  where the page lowers it with a tag: "{{0, 1}}₂" on `{{0, 1}}<sub>2</sub>`, and any set of more than 24 signs, where "{0, 1}₂"
  is found on `{0, 1}<sub>2</sub>`. So are "x₁ⁱⁿ(z)" on `x<sub>1</sub><sup>in</sup>(z)`, a raised word of ⁱ and ⁿ alone between a figure
  and a round bracket, where "x₁ᵒᵘᵗ(z)" and "x₁ⁱⁿ" are found; "x₁⁻x₂" on a page that raises the minus with a tag and types
  the ₂; and "SO₄²⁻−$x$", a charge right before a formula that the page itself has in TeX. Version 0.9 finds all of these. None
  of the saved pages holds one.
- **A power with a decimal point, typed in raised characters,** 10².⁵, is found on `10<sup>2.5</sup>` and accused
  where the page sets the power in MathML. So is "10^2.5" on a page that types 10².⁵: no point is raised there.
- **In a formula in MathML, a thin space written as a character before what is raised hides the power:** "10 6" passes
  on TeX's `10^{\,6}` set so, as arXiv's pages write a `\,` before a number, and "10^6" is accused there. And a lowered
  figure in a formula of its own right after a number, `1010$_2$`, is read as if it stood on the line: "10102" passes,
  and "1010₂" is accused.
- **A formula in MathML that is put together in an unusual way loses its power:** one that never closes the power,
  `<msup><mn>10</mn><mrow><mn>6</mn></math>`, or that has its own note, the `<annotation>`, inside the power and not at
  its end. "106" passes there, and "10^6" is accused. None of 17,489 formulas on 831 saved pages is set so. Nor has any
  of them a tag inside it with a `>` in an attribute, `<mn data-u="a>b">`: the power is accused there, or undecided where
  the quotation begins with it.
- **A formula in MathML is read as its bare numbers and letters,** 10⁶ as "10 6", where the text right before it looks like
  an attribute that is still open, `<img title="a='b">` or a script that ends in `'<a href="'`. So is one that stands between
  a `<!--`, `<script>` or `<style>` inside an attribute, more than 400 characters from where its tag begins, and the next
  `-->`, `</script>` or `</style>`. None of the formulas on the saved pages is lost so.
- **A raised letter that is a link to a place on the page** is taken for a table's note, after a number too: "10"
  passes, with the line that says a mark was left out, on `10<sup><a href="#n">n</a></sup>`. A figure there, or
  anything with a minus sign, is not: see part 4.
- **A charge that the page's source sets before the index beside it,** `SO<sup>2−</sup><sub>4</sub>`, as Wikipedia's
  template for formulas does, is read in that order: "SO₄²⁻" is accused there.
- **A letter's tenth power after a number and a space** is taken for a number times ten: on a page that says 3 x¹⁰,
  "3 x^10" is accused. So is "3 x^100" on 3 x¹⁰⁰. "3x^10" and "3 x^12" pass on theirs.
- **A fraction set as one line over another** without MathML, by its style or with `<sup>` and `<sub>`, is read in a
  row. (n+1)/2 is "n+1/2" there. And one that stands right after a tag that closes, `<b>3</b><span>1/2</span>`, is
  read as one number with what is in that tag, 31/2.

- **Two marks of two kinds side by side** are accused when they are copied flat: "pupils1①" on
  `pupils<sup>1</sup>①`, and behind a word of fewer than four letters "the bus12" on
  `the bus<sup>1</sup><sup><a href="#n2">2</a></sup>`. v0.9 finds both. One of 1,298 saved files has such a place.
- **A small raised letter straight behind a word in capitals made of I, V, X, L, C, D and M alone** is taken for the ending of a
  Roman number, as in XIXᵉ. MD, CI, DC, CD, ID, LLC, LDL and DVD are such words, and so is IV. A true quotation that leaves the
  letter out is accused: "by Jane Lee, MD" on `by Jane Lee, MD<sup>a</sup>`, and "the 95% CI was wide" on
  `the 95% CI<sup>b</sup> was wide`; so with `<sup>a,b</sup>`. v0.9 finds the first, where the quotation ends at the word, and
  accuses the second. With the letter copied, "MDa", it passes; and so does the quotation without it where the page sets `*` or
  `[a]`, or the word has any other letter or a small one, PhD, NASA, MDs. Expect it in lists of
  authors: of 113 open medical articles three have it there, and none in its text or its tables.
- **A power of a letter with a figure of its own,** 5<sup>n1</sup>, is told rightly behind 2 and 10 alone: behind another
  number "5^n1" is accused, as in every version, and "5n1" passes.
- **A quotation that copies one note's mark and leaves an earlier one out** is accused where its last word is how the word
  behind that earlier mark begins, and the words before the mark stand on the page once more: "policy review international
  team2 found policy review1 in" on `policy review<sup>1</sup> international team<sup>2</sup> found policy review1 in`.
  v0.10.0 finds it.

### Words, numbers and signs

- **Whole words are known in Latin, Greek and Cyrillic letters, and in figures.** In other scripts a quotation may
  still begin or stop inside a word, or stop right before a figure that is raised on it: one that ends with "1,484
  किमी" passes where the page says 1,484 किमी².
- **Words that only a tag parts** count as two before a capital letter: `Mac<b>Donald</b> said` quoted as
  "Donald said" passes.
- **Another way of writing a number,** beyond those in part 1, is another number: "10,000" is accused on a page that
  says 10 000, "0.5" on one that says .5, ">= 5" on ≥ 5, "5 ug" on 5 µg, "2.5 mg" on 2·5 mg, as The Lancet prints
  it, "1484" on १४८४, the same in another script's digits, and "$19.99" on one that sets `$19<sup>99</sup>`. So are
  raised cents after a point with no currency's sign beside them, "5,99 zł" on `5,<sup>99</sup> zł`, and raised
  minutes after one, "18.30 Uhr" on `18.<sup>30</sup> Uhr`: they may as well be a note. And so is "cost effective"
  for "cost-effective".
- **The sign of a range is one sign, whichever it is:** a dash, a hyphen, a ~, or two or three dots. "5-10 mg" passes on
  5–10 mg, 5~10 mg and 5…10 mg, and the other way round. So does "at O.D.600 - 0.6" on "at O.D.600 ~ 0.6", where the
  tilde says 'about'.
- **A year and a number are told apart by their size.** From 1500 to 2099, a number with a fraction right after it
  is taken for a year: "in 2000" passes on 2000½, and "a rate of 1000" does not on 1000½.
- **A fraction with four figures or more under its line** is not counted to the number before it: "a rate of 3" passes
  on "a rate of 3 1/1000".
- **A letter without its accent** is another letter: "Sao Paulo" is accused on São Paulo and "resume" on résumé, and
  so are "oeuvre" on œuvre and "Strasse" on Straße.
- **® is left out of page and quotation alike,** and what it parted is then one word: "AcmeCorp" passes on Acme®Corp,
  and "Acme Corp" is accused there.
- **Spaces about a sign** count, unless the sign is a dash, %, ‰ or °C, or a × between two figures with a space on
  both sides or on neither, or the quotation types a formula in TeX: "n=5" is accused on a page that says n = 5,
  "p < 0.05" on p<0.05, "5±2" on 5 ± 2 and "5 €" on 5€. In a quotation of twenty letters or more, it is UNVERIFIABLE.
  A formula in MathML is found with a space about each sign that is no bracket, bar, slash, point or prime,
  "f(x) = y + z", or with no space at all, "f(x)=y+z", but not with some of them, "f(x) = y+z". And signs that people
  type with no space, ∂, ∇, ⟨ ⟩ and ⌊ ⌋, are read as if they had one: "∂u = f" is accused there, and "∂u=f" is found.
- **What stands between two `$` is taken for a formula,** and the signs are left out, unless its words or what
  follows it say that it is money, as in `$5 to 10$`, `$50 million$` or `$10^6–$10^7`: `a $50 fee$` passes on a page
  that says "a 50 fee".
- **Letter case is not compared, nor the kind of quotation mark,** nor how many stand side by side. "10 mW" passes
  on a page that says 10 MW, 5′, or 5, on one that says 5″, and "qu'il" on "qu'« il". Nor are a dash and a double
  one, except between two numbers (part 4), or the two signs of a sum, ∑ and Σ, or of a product; nor a × and a letter
  x between two letters or figures: "nxm" passes on n×m.

### Chinese, Japanese, Korean, Thai and other scripts without spaces

v0.10.1 reads such a text as if a space stood between a letter of theirs and the number, Latin word or sign beside it.
What it does not see there, most of it found by the two readers of this version:

- **A minus typed as a hyphen right behind such a letter** is not told from a dash: "增长-5%", a loss, passes on
  增长 — 5%, a gain, and the other way round. v0.9 accuses both. And a quotation that begins behind the minus passes where a
  point, a currency's sign or a root follows it: ".5度" on 温度-.5度, "$5的" on 总价-$5的, and "√2" on 结果为－√2的数值, as in
  v0.9. Before a figure, "5度" on 最低为-5度, it is UNVERIFIABLE.
- **A part of a name tied by an underscore** passes, "北京" on 北京_上海 and "2024" on 数据_2024年, as in v0.9. In English it
  is UNVERIFIABLE.
- **A quotation that begins at the raised figure of a unit** in these scripts passes: "2的" on 有5米²的, as in v0.9.
- **Half-width kana and Tibetan** are not on its list, so a power set flat can pass beside them: "アイウ10 6エオ" on
  ｱｲｳ10 ⁶ｴｵ, and "བོད་2nདང་" on བོད་2ⁿདང་, as in v0.9.
- **A sentence behind the full-width point ．,** with which some Japanese journals end one, is UNVERIFIABLE where it
  begins with a figure: "2014年には増加した" on 減少した．2014年には増加した．. So are "×400" behind 》, "-x" behind 「, and
  "结果为-√2的" on a page that has the full-width minus －. v0.9 finds all four. Behind 。 the sentence is found.
- **A quotation that begins with a stop or a closing bracket and has no letter of these scripts** is accused:
  "，2014" on 他说，2014年的事, and "：“T”" on 他说：“T”细胞. So is a power right before 〇. v0.9 finds them. With a letter behind
  it, "，2014年的事", it is found.
- **A line of the page's source broken between two Chinese characters or kana** says nothing. But a long text is read
  in pieces of two thousand characters and more, and where the break falls between two pieces, a quotation across it is
  accused, or UNVERIFIABLE where it is long. v0.9 accuses every such break.
- **A space on one side alone,** the page's or the quotation's, counts beside ≠, ∓, ∛, ∜, ‱, ฿, 〖 and 〗, and in Korean and
  Thai behind a semicolon or a ]: "值 ≠5 个" is accused on 值≠5个, as in every version.
- **A note's number that is a link and not raised,** right behind 。, 」 or ）, is taken for the text's:
  "北京市是中国的首都。下一句" is accused on `首都。<a href="#fn1">1</a>下一句`, as in every version. A letter from i on
  that is raised there and is no link, `首都。<sup>n</sup>下一句`, makes it UNVERIFIABLE; a to h are taken for a note's.
- **A raised figure behind fewer than four such letters,** 北京市<sup>1</sup>是, may be a power: a quotation that leaves it
  out is UNVERIFIABLE. In brackets, or as a link, it is a note's.
- **Bold for a part of a word before a figure or a Latin letter** is not taken away: "`**第**5章`" is accused on 第5章, as
  in every version.

Of these v0.10.0, which must not be used for such pages, answers four better: it finds "，2014", "结果为-√2的", and "ｱｲｳ2ᵐｴｵ" on
`アイウ2<sup>m</sup>エオ`, which is UNVERIFIABLE here, and a part of a name tied by an underscore is UNVERIFIABLE there.

### The quotation itself

- **What stands around the quotation is not compared.** "effective" passes on "not effective". Quote whole
  sentences.
- **A quotation has to be the page's words and nothing else.** An ellipsis, a word in square brackets, and quotation
  marks left out inside it ("fully solved" on: fully "solved") are accused, as they always were. The ellipsis is what
  honest writers meet most. Of 167 quotations that reports of our own made of public pages, 56 are accused; 16 of
  these hold an ellipsis, and in 11 of the 16 every part stands on the page. And a quotation of dots, dashes or
  brackets alone says nothing: it is never found.
- **Bold or italics for a part of a word** are not taken away: "`**5**M` men" is accused on "5M men", and so is
  "`un*able*` to go" on "unable to go".
- **Code that shows a star at both ends,** `` `*safe*` ``, loses its stars: it passes on a page that says safe, and is
  accused on one that shows them.
- **What a space parts is not tied:** "5 mg" passes on "5 mg / kg", as "$5" does on "$5 million", and so do "pre" on
  "pre- and post-war" and "CD4" on a page that types CD4⁻ as "CD4- cells". And "Node" passes on "Node.js". A note's
  figure that a space parts from a number is copied with it, and may look like its thousands: "1 250 patients"
  passes on a footnote that begins `<sup>1</sup> 250 patients`.
- **A quotation may stop right before a bracket,** whatever the bracket holds and wherever it stands: "f" passes on f(x),
  "CD4" on CD4(+), "values of τ" on τ<sup>(3)</sup>, and "about 10" on 10<sup>(6)</sup> and on 10(-6), as
  PubMed's older abstracts have 10⁻⁶. With its sign in the raised brackets, 10<sup>(−6)</sup>, it is accused.
- **And right before a prime, a star or a dagger,** since most of these are quotation marks and the marks of notes: "f"
  passes on f′(t), "x" on x* and x<sup>∗</sup>, and "a wall of 5" on 5′. Behind a number any other symbol holds it back,
  "5" on 5∞. Behind a letter only these do: +, −, °, ×, #, ♯, ♭ and a currency's sign. So "x" passes on x∞ and on x≤2.
- **A quotation may begin or stop at a sign of its own:** "+1 of it" passes on 2ⁿ+1, "≤5 of it" on n≤5 and "about n≈" on
  n≈m, as in every version. Not at a times sign, and not at a hyphen, a point or a slash behind a figure.
- **A raised minus that a formula in MathML writes as a plain hyphen,** `<msup><mi>Cl</mi><mo>-</mo></msup>`, may be cut
  off like a hyphen: "found Cl" passes on it, as in every version, and is undecided where the formula has −. None of the
  3,002 minus signs in the formulas of 831 saved pages is written with a hyphen.
- **In a formula in MathML a name of two letters or more is a word of its own,** and so is the number beside it, as in
  4 ln 2: "about CD" passes on `<mi>CD</mi><mn>4</mn>`, and "about 5" on `<mn>5</mn><mi>mg</mi>`, as in every version,
  though a browser draws CD4 and 5mg. 13 names stand right against a number so in the formulas of 831 saved pages, and
  none of them is a gene's, a substance's or a unit's.
- **It looks at ten thousand places at most.** A quotation of a letter or two that stands inside longer words more
  often than that can be accused.

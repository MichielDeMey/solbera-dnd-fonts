# Summary

[![npm](https://img.shields.io/npm/v/dnd-gent-fonts?logo=npm)](https://www.npmjs.com/package/dnd-gent-fonts)

![Samples of all eight families in Czech, Polish, Turkish, Vietnamese, Hausa, Ewe, Latvian, Yoruba and more](https://raw.githubusercontent.com/dnd-gent/solbera-dnd-fonts/master/preview.png)

**[See and try all fonts on the website](https://dnd-gent.github.io/solbera-dnd-fonts/)**

## Download

**[Download all fonts as a zip](https://github.com/dnd-gent/solbera-dnd-fonts/releases/latest/download/dnd-fonts-extended-latin.zip)** (27 OpenType fonts in 8 families), or see [all releases](https://github.com/dnd-gent/solbera-dnd-fonts/releases).

Unzip it and install the `.otf` files. If you have the original fonts installed, remove those first: the family names are the same.

**For websites**, download [the same 27 fonts as `woff2`](https://github.com/dnd-gent/solbera-dnd-fonts/releases/latest/download/dnd-fonts-extended-latin-woff2.zip). Copy `fonts.css` and the `fonts` folder to your site and link the stylesheet. Both are also in the [npm package](https://www.npmjs.com/package/dnd-gent-fonts), next to the `.otf` files:

```bash
npm install dnd-gent-fonts
```

## Extended Latin fork

This fork extends all 23 original fonts from 56-190 characters to about 1,090, so that they can set every Latin-script language. `tools/check.py` shapes the alphabets of the 894 Latin-script languages that have one listed in Google Fonts' [language database](https://github.com/googlefonts/lang); all of them pass in every font. Upstream, the same alphabets were complete for 129 to 191 languages, depending on the font.

### What changed, per font

Before and after for each family. Dashed boxes are characters the original font did not have.

<details>
<summary><b>Bookinsanity</b>: New Semibold and Bold Italic, new characters and hinting</summary>

![Bookinsanity before and after](https://raw.githubusercontent.com/dnd-gent/solbera-dnd-fonts/master/previews/bookinsanity.png)

</details>

<details>
<summary><b>Scaly Sans</b>: New characters, full-height figures, a repaired <code>¨</code> and hinting</summary>

![Scaly Sans before and after](https://raw.githubusercontent.com/dnd-gent/solbera-dnd-fonts/master/previews/scaly-sans.png)

</details>

<details>
<summary><b>Scaly Sans Caps</b>: New characters, accents that stand clear of the letters in the Bolds, a repaired line height and hinting</summary>

![Scaly Sans Caps before and after](https://raw.githubusercontent.com/dnd-gent/solbera-dnd-fonts/master/previews/scaly-sans-caps.png)

</details>

<details>
<summary><b>Mr Eaves</b>: New Bold, new characters, repaired accents and hinting</summary>

![Mr Eaves before and after](https://raw.githubusercontent.com/dnd-gent/solbera-dnd-fonts/master/previews/mr-eaves.png)

</details>

<details>
<summary><b>Nodesto Caps Condensed</b>: New Wide, new characters, better spacing, repaired <code>È É è é</code> and hinting</summary>

![Nodesto Caps Condensed before and after](https://raw.githubusercontent.com/dnd-gent/solbera-dnd-fonts/master/previews/nodesto-caps-condensed.png)

</details>

<details>
<summary><b>Zatanna Misdirection</b>: New characters and hinting</summary>

![Zatanna Misdirection before and after](https://raw.githubusercontent.com/dnd-gent/solbera-dnd-fonts/master/previews/zatanna-misdirection.png)

</details>

<details>
<summary><b>Dungeon Drop Case</b>: New ornamented figures and capitals, repaired accents and hinting</summary>

![Dungeon Drop Case before and after](https://raw.githubusercontent.com/dnd-gent/solbera-dnd-fonts/master/previews/dungeon-drop-case.png)

</details>

<details>
<summary><b>Solbera Imitation</b>: New ornamented figures and capitals, evened-out letter sizes, and hinting</summary>

![Solbera Imitation before and after](https://raw.githubusercontent.com/dnd-gent/solbera-dnd-fonts/master/previews/solbera-imitation.png)

</details>

### All changes

**Added**

- All of Latin-1, Latin Extended-A and Latin Extended Additional (including Vietnamese), and Latin Extended-B except 13 phonetic signs no orthography uses.
- The African, Native American, Uyghur, Zhuang, Azerbaijani and historical letters from the other Latin blocks: `Ɓɓ Ɖɖ Əə Ɛɛ Ŋŋ Ɔɔ Ʉʉ Ʒʒ Ⱨⱨ Ꞌꞌ` and so on, plus `ẞ`.
- Combining marks with anchors, so letters without a precomposed form also work: `ẹ́ ɔ̃ ɛ̀ m̃ n̓ Ė́`.
- Modifier letters, quotation marks, guillemets, `¡ ¿ § № ª º ∞`, currency signs, fractions, superscripts, and the ASCII signs some fonts lacked.
- Language forms: comma-below `ș ț` in Romanian text, `i` with its dot in Turkish and Azerbaijani small caps, `l·l` in Catalan, the real cedilla in Marshallese. Where an app does not pass on the language, stylistic set 1 (`ss01`) turns on the dotted small-cap `i`.
- Figures and `% & ( ) * ;` for the two drop-cap fonts, which had none. These, and letters with no relative in the original alphabet (`Ə Ɛ Ʒ Ʃ Ɣ ẞ Þ Ŋ` and more), are drawn with the ornament of the original capitals.
- Accented letters kern like the plain letter, in the fonts that have kerning. So do `Ø Đ Ł Ŧ Ħ Œ`, as far as their bar leaves room.
- A Bold for Mr Eaves, which had none. It is drawn from the regular by a script that gives each stroke its own weight (stems gain half, hairlines a third, heights stay), with the curves that still looked wrong redrawn by hand.
- A Bold Italic for Bookinsanity, as heavy as its Bold: the Bold slanted by 12 degrees, as Homebrewery does. The original one is lighter. It is still here, as Bookinsanity Semibold Italic, the name it already had in font menus.
- A Semibold for Bookinsanity, to go with that Semibold Italic. Every outline, width and kerning pair is halfway between the Regular and the Bold, as the original Semibold Italic is between the Italic and a slanted Bold. Word and similar programs list it as a family of its own, "Bookinsanity Remake Semibold".
- Nodesto Caps Wide: the regular Nodesto stretched to 1.6 times its width, as Homebrewery does.
- Hinting for old and new characters, for sharper small text. None of the original fonts had any. In FreeType (Linux, Android), edges at 11-26 px measure up to about 20% sharper on average, depending on the font. Some fonts gain nothing, and Solbera Imitation loses about 2%. Not tried on Windows; macOS ignores hinting.

**Fixed**

- Mr Eaves: `Á Â Ä Å Ç È É Ê Ë Í Î Ï Ñ Ò Ó Ô Ö Ø Ü` had no accents, `Þ` and `þ` were swapped, `ß` was an S and `|` an l.
- Dungeon Drop Case: all accented letters were shown without their accents, and `ß` was an s.
- Nodesto: `È É è é` are redrawn. Italic and Bold had none of the accents, Bold Italic only those on the lowercase, and the accents of the regular had a spike.
- Scaly Sans: `¨` was a full stop. In the Regular, Italic and Bold Italic, `€` was as low as a small letter; it now matches the figures.
- Scaly Sans Caps: the line height was zero on macOS, `∞` was a multiplication sign, `∕` was half as high as it should be, and the two strokes of `˝` touched.
- Scaly Sans Caps Bold and Bold Italic: the accents touched the letters, and the ring of `Å å` was filled in. They now have the same room as in the regular.
- The acute stood too far to the right in some letters, and is moved to the left: `É` in Scaly Sans and its Italic, `É é` in Scaly Sans Caps and its Italic, `Ý` in Scaly Sans Bold Italic, `Ú Ý ý` in Bookinsanity Bold, and `Ý ý` in Bookinsanity Semibold Italic.
- Bookinsanity Bold: `FA`, `Wa`, `Wd` and `Wq` were pushed apart instead of together, and the kerning meant for `P,` was on `P;`.
- Bookinsanity, Scaly Sans, Scaly Sans Caps and Mr Eaves: the no-break space was wider than the normal one, 3.5 times in Bookinsanity Regular and up to twice in the others. They are now equally wide.
- Scaly Sans Italic: `‘A` was not kerned, unlike `’A` and `“A`.
- The cedilla in `Ş Ţ` and the like is the one of the font’s own `ç`, where it has one.
- Nodesto: `˜` stands at the height of an accent instead of in the middle of the line.

**Taken over from Homebrewery**

[Homebrewery](https://github.com/naturalcrit/homebrewery) improved some of these fonts for its pages. These changes are now in the fonts here too. They make text shorter or longer, so check the line breaks of existing documents.

- Nodesto: the letters and words stand closer together, most of all in the italics, and the regular is 6% narrower. Titles become about 15% shorter in the regular, 8% in the Bold and 25% in the italics.
- Nodesto, not from Homebrewery: kerning for pairs that would touch in that spacing, such as `TT`, `YV`, `T?` and three dots in a row. The `…` no longer covers the letter beside it, which it did in the original too.
- Solbera Imitation: the capitals have an even size and height. They reach a little into the margin when used as a drop cap, and keep their distance inside a word in software that applies kerning.
- Scaly Sans: figures have full height and equal widths, so columns of numbers line up. The old-style figures are still there as the OpenType feature `onum`. The italic figures have the slant of the letters.
- All small-cap fonts: `¡ ¿` stand on the line, like the capitals beside them.

**Unchanged**

File names (except that of Bookinsanity Semibold Italic, which was called Bold Italic), family names, and the shape and width of every character not listed above. Line spacing on Windows and macOS keeps its values; software that reads the OS/2 typographic metrics (some Linux and Android apps) may now use the Windows line height.

**Limits**

- In Nodesto and Zatanna the curly quotes `‘ ’ “ ”` are straight, as in the original fonts.
- The shapes are generated and were checked by eye and by script, not by native readers of each language. Corrections are welcome.

**Building**

`sources/` holds the untouched upstream files, and in `sources/Homebrewery` the files the changes above were measured from. The rest is generated from them:

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r tools/requirements.txt
python tools/build.py
python tools/check.py
```

The website is in `site/`. `tools/site.py` builds it into `_site/`, with web fonts and both zips made from the finished fonts, and GitHub Actions publishes it on every push to `master`:

```bash
pip install -r tools/requirements-site.txt
python tools/site.py
python -m http.server -d _site
```

`tools/package.py` builds the npm package into `_package/`. `tools/homebrewery.py` writes the web fonts for Homebrewery into a checkout of its repository.

Recipes for letters are in `tools/dndfonts/letters.py`, diacritics in `marks.py`, the ornamented drop-cap characters in `ornate.py`, hinting in `hint.py`, the sizes and spacing from Homebrewery in `refit.py`, the Mr Eaves Bold in `bold.py` with its hand-drawn parts in `redrawn.py`, and per-font settings in `config.py`.

## Origin

This is a copy of Solbera's CC-BY-SA-4.0 fonts taken from [his Reddit thread](https://www.reddit.com/r/UnearthedArcana/comments/3vpphx/5e_font_package_embeddable_cc_edition/), combined with Ryrok's fixes from [this Reddit thread](https://www.reddit.com/r/UnearthedArcana/comments/4loka0/fixed_versions_of_solberas_fonts/) and fixes and additions by [Ners](https://www.reddit.com/r/UnearthedArcana/comments/71wzc2/new_indesign_template_and_open_source_fonts/) ("Remake") with some minor adjustment made by [LUCASTUCIOUS](http://github.com/lucastucious). The changes [listed above](#all-changes) as taken over from Homebrewery are by the [Homebrewery contributors](https://github.com/naturalcrit/homebrewery/graphs/contributors).

The extended Latin characters, the Mr Eaves Bold, the hinting and the repairs [listed above](#all-changes) are by [Michiel De Mey](https://github.com/MichielDeMey).

The following table contains names and usage details:

| Original Font          | Solbera's/Ners' Font         | [Usage](http://taxidermicowlbear.weebly.com/dd-fonts.html) |
| ---------------------- | ---------------------------- | --------------------- |
| Bookmania              | Bookinsanity (Remake)        | Body text             |
| Scala Sans Caps        | Scaly Sans Caps              | Monster Manual quotes |
| Modesto Bold Condensed | Nodesto Caps Condensed       | Book and card titles  |
| Mrs Eaves Small Caps   | Mr Eaves Small Caps (Remake) | Headings              |
| Dai Vernon Misdirect   | Zatanna Misdirection         | Titles of tables      |
| Scala Sans             | Scaly Sans (Remake)          | Tables                |
| (unknown)              | Solbera Imitation            | Drop caps             |
| (unknown)              | Dungeon Drop Case (Ners)     | Drop caps             |

---

> Here are updated versions of every 5th Edition font.
>
> This is every font used in base 5th Edition, free of all restrictions.
>
> This contains contains 22 Fonts in 7 Families.
> 
> They Have Unique Names Based on the Original Fonts Name.
>
> I have received lots of messages regarding the fonts I have posted recently. So
> to respond to all the Questions or Remarks here is one thread.
>    
> > Q. Do you have any plans to update the other fonts to be Embeddable for Indesign
>      and other Programs?
>    
> A. Yes, this Package Contains Creative Commons Versions of Every Font used in
>    Base 5th edition.
>
> > Q. What is the Licensing on these fonts?
>
> A. I have created a clone and updated every font used in base 5th Edition.
>    All of my fonts are released as Creative Commons. In short, this means I
>    share them with the community on the condition that you share them as
>    well. You can read the licence [here](http://creativecommons.org/licenses/by-sa/4.0/). 
>    It is the standard [Creative Commons Attribution-ShareAlike 4.0 International License](http://creativecommons.org/licenses/by-sa/4.0/).
>
> > Q. Can I use these for my Program, Homebrew, or Anything
>
> A. Yes, but don't charge money for the fonts. These are free fonts!
>
> > Q. What do I do with these Fonts?
>
> A. Make Some Sweet Homebrew for the rest of us!

<a rel="license" href="http://creativecommons.org/licenses/by-sa/4.0/"><img alt="Creative Commons License" style="border-width:0" src="https://i.creativecommons.org/l/by-sa/4.0/88x31.png" /></a><br />This work is licensed under a <a rel="license" href="http://creativecommons.org/licenses/by-sa/4.0/">Creative Commons Attribution-ShareAlike 4.0 International License</a>.

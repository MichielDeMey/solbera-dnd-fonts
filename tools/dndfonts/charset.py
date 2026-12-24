"""The characters every font is extended to."""

import unicodedata


def _range(first, last):
    return [chr(c) for c in range(first, last + 1)]


# Phonetic signs in Latin Extended-B that no orthography uses
NOT_LETTERS = set("ƍƪƺƻƾȡȴȵȶȸȹȿɀ")
CLICKS = set("ǀǁǂǃ")  # built with the modifiers

LATIN = [
    c for c in (
        _range(0x41, 0x5A) + _range(0x61, 0x7A) + _range(0xC0, 0xD6) + _range(0xD8, 0xF6) + _range(0xF8, 0xFF)
        + _range(0x100, 0x24F) + _range(0x1E00, 0x1EFF)
    )
    if c not in NOT_LETTERS and c not in CLICKS
]


# Letters outside those blocks that some orthography does use
AFRICAN_AND_OTHER = list("ɐɑɓɔɖɗɘəɛɜɠɡɣɤɥɦɨɩɪɫɬɯɲɵɹɽʀʃʇʈʉʊʋʌʍʎʒʔʕʝʞ")
EXTENDED_C_D = list("ⱠⱡⱢᵽⱣⱤⱥⱦⱧⱨⱩⱪⱫⱬⱭⱯⱲⱳꞍꞐꞑꞒꞓꞠꞡꞢꞣꞤꞥꞦꞧꞨꞩꞪꞫꞬꞭꞮꞰꞱꞲꞳꭓꞴꞵꞶꞷꞸꞹꟇꟈꟋꟌꟍꟚꟛꟜ")
GREEK_IN_LATIN = list("ΘΛΧθλχ")

LETTERS = list(dict.fromkeys(LATIN + AFRICAN_AND_OTHER + EXTENDED_C_D + GREEK_IN_LATIN + ["ȷ"]))

COMBINING = (
    _range(0x300, 0x315) + [chr(0x31B)] + _range(0x316, 0x319) + _range(0x31C, 0x320)
    + _range(0x323, 0x338) + [chr(c) for c in (0x339, 0x33A, 0x33B, 0x33D, 0x340, 0x341, 0x346, 0x348)]
    + _range(0x35C, 0x361) + _range(0x1DC4, 0x1DC7)
)
COMBINING = [c for c in COMBINING if ord(c) not in (0x321, 0x322, 0x32B)]

# Raised letters used as letters or as ordinals: character -> source letter
RAISED = dict(zip("ªºʰʲʳʷʸˡˢˣⁱⁿᵃᵇᵈᵉᵊᵋᵍᵏᵐᵑᵒᵓᵖᵗᵘᵛᶜᶠᶤᶶᶻᶿˤˀˁ", "aohjrwylsxinabdeəɛgkmŋoɔptuvcfɨʉzθʕʔʕ"))

MODIFIERS = list("ʹʺʻʼʽʾʿˆˇˈˉˊˋˌːˑ˖˗˘˙˚˛˜˝ˮ˥˦˧˨˩꞉꞊Ꞌꞌǀǁǂǃʘ")

ASCII_SYMBOLS = list("!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~")
FIGURES = list("0123456789")  # only the drop-cap faces lack them
SYMBOLS = list("¡¢£¤¥¦§¨©«¬®¯°±´µ¶·¸»¿×÷–—―‖‘’‚‛“”„‟†‡•…‰′″‹›⁄−€™∞∕‐‑‧⁊⸗₣₤₦₧₫₱₺₽№ℓ◌")
PUNCTUATION = list("¡¿‘’‚“”„–—…«»‹›")  # what stands against a letter, besides the ASCII signs
SUPERIORS = dict(zip("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789"))
INFERIORS = dict(zip("₀₁₂₃₄₅₆₇₈₉", "0123456789"))
FRACTIONS = {"¼": "1/4", "½": "1/2", "¾": "3/4", "⅓": "1/3", "⅔": "2/3", "⅛": "1/8", "⅜": "3/8", "⅝": "5/8", "⅞": "7/8"}
SPACES = {0xA0: None, 0xAD: None, 0x2002: 0.5, 0x2003: 1, 0x2007: "0", 0x2008: ".", 0x2009: 0.2, 0x200A: 0.1, 0x200B: 0, 0x200C: 0, 0x200D: 0, 0x2011: None, 0x202F: 0.17, 0x2060: 0, 0x34F: 0}


# Capitals from Unicode 14 to 16, which older Python versions do not know as such
NEW_CAPITALS = set("ꟋꟌꟚꟜ")


def is_capital(char):
    return char in NEW_CAPITALS or char.isupper()


def decompose(char):
    """(base, [marks]) for a precomposed letter, or None."""
    full = unicodedata.normalize("NFD", char)
    if len(full) < 2 or not all(unicodedata.combining(c) for c in full[1:]):
        return None
    return full[0], [ord(c) for c in full[1:]]

# Letters that no accent leads back to a plain one, and the letters their left and right side kern like
KERNED_LIKE = {
    **{char: (base, base) for char, base in zip("ØǾøǿĐđŁłŦŧĦħ", "OOooDdLlTtHh")},
    "Œ": ("O", "E"), "œ": ("o", "e"),
}

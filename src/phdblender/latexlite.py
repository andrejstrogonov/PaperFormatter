"""Minimal LaTeX -> Unicode renderer for formulas found in the Markdown drafts.

Real Word Equation objects are not required for draft conversion, but the
formulas must stay readable. The source is pure ASCII: every non-ASCII
character is written as an escape sequence.
"""
import re

# LaTeX macro name (without backslash) -> Unicode string.
_MACROS = {
    "sum": "\u2211", "prod": "\u220f", "int": "\u222b",
    "ldots": "\u2026", "cdots": "\u22ef", "dots": "\u2026",
    "cdot": "\u00b7", "times": "\u00d7",
    "in": "\u2208", "notin": "\u2209", "subset": "\u2282",
    "le": "\u2264", "leq": "\u2264", "ge": "\u2265", "geq": "\u2265",
    "ne": "\u2260", "neq": "\u2260",
    "approx": "\u2248", "sim": "\u223c", "equiv": "\u2261",
    "varnothing": "\u2205", "emptyset": "\u2205", "infty": "\u221e",
    "lVert": "\u2016", "rVert": "\u2016",
    "Delta": "\u0394", "delta": "\u03b4", "Sigma": "\u03a3",
    "mu": "\u03bc", "nu": "\u03bd", "pi": "\u03c0", "lambda": "\u03bb",
    "varepsilon": "\u03b5", "epsilon": "\u03b5", "phi": "\u03c6", "psi": "\u03c8",
    "alpha": "\u03b1", "beta": "\u03b2", "gamma": "\u03b3", "omega": "\u03c9",
    "to": "\u2192", "rightarrow": "\u2192", "leftarrow": "\u2190",
    "mapsto": "\u21a6", "forall": "\u2200", "exists": "\u2203",
    "cup": "\u222a", "cap": "\u2229", "setminus": "\u2216",
    "log": "log", "ln": "ln", "exp": "exp", "max": "max", "min": "min",
    "prime": "\u2032",
    # macros that vanish together with their braces
    "operatorname": "", "mathrm": "", "text": "", "mathbf": "", "mathbb": "",
    "left": "", "right": "",
    # spacing
    ",": " ", ";": " ", ":": " ", "!": "",
}

# Sub/superscript equivalents are built from code points at import time.
_SUBSCRIPT_CP = {
    "0": 0x2080, "1": 0x2081, "2": 0x2082, "3": 0x2083, "4": 0x2084,
    "5": 0x2085, "6": 0x2086, "7": 0x2087, "8": 0x2088, "9": 0x2089,
    "+": 0x208a, "-": 0x208b, "(": 0x208d, ")": 0x208e,
    "a": 0x2090, "e": 0x2091, "h": 0x2095, "i": 0x1d62, "j": 0x2c7c,
    "k": 0x2096, "l": 0x2097, "m": 0x2098, "n": 0x2099, "o": 0x2092,
    "p": 0x209a, "r": 0x1d63, "s": 0x209b, "t": 0x209c, "u": 0x1d64,
    "v": 0x1d65, "x": 0x2093,
}
_SUPERSCRIPT_CP = {
    "0": 0x2070, "1": 0x00b9, "2": 0x00b2, "3": 0x00b3, "4": 0x2074,
    "5": 0x2075, "6": 0x2076, "7": 0x2077, "8": 0x2078, "9": 0x2079,
    "+": 0x207a, "-": 0x207b, "(": 0x207d, ")": 0x207e,
    "a": 0x1d43, "e": 0x1d49, "h": 0x02b0, "i": 0x2071, "j": 0x02b2,
    "k": 0x1d4f, "l": 0x02e1, "m": 0x1d50, "n": 0x207f, "o": 0x1d52,
    "p": 0x1d56, "r": 0x02b3, "s": 0x02e2, "t": 0x1d57, "u": 0x1d58,
    "v": 0x1d5b, "x": 0x02e3,
}
_SUBSCRIPTS = {k: chr(v) for k, v in _SUBSCRIPT_CP.items()}
_SUPERSCRIPTS = {k: chr(v) for k, v in _SUPERSCRIPT_CP.items()}


def _replace_frac(text):
    pattern = re.compile(
        r"\\[df]?frac\s*\{((?:[^{}]|\{[^{}]*\})*)\}\s*\{((?:[^{}]|\{[^{}]*\})*)\}")
    while True:
        match = pattern.search(text)
        if not match:
            return text
        repl = f"({match.group(1)})/({match.group(2)})"
        text = text[:match.start()] + repl + text[match.end():]


def _replace_sqrt(text):
    pattern = re.compile(r"\\sqrt\s*\{([^{}]*)\}")
    while True:
        match = pattern.search(text)
        if not match:
            return text
        repl = f"\u221a({match.group(1)})"
        text = text[:match.start()] + repl + text[match.end():]


def _script_run(text, table):
    """Convert `x_{ab}` or `x_ab` into script characters where possible."""
    def brace(match, table=table):
        converted = "".join(table.get(ch, ch) for ch in match.group(1))
        return converted
    text = re.sub(r"_\{([^{}]+)\}", lambda m: brace(m, table), text)
    text = re.sub(r"\^\{([^{}]+)\}", lambda m: brace(m, table), text)
    text = re.sub(r"_([0-9A-Za-z])", lambda m: table.get(m.group(1), m.group(0)), text)
    text = re.sub(r"\^([0-9A-Za-z])", lambda m: table.get(m.group(1), m.group(0)), text)
    return text


def _macro_pattern():
    names = sorted(_MACROS, key=len, reverse=True)
    # lookahead instead of \b: \mu_ and \,| must still match
    return re.compile(r"\\(" + "|".join(re.escape(n) for n in names) + r")(?![a-zA-Z])")


def _replace_macros(text):
    text = _macro_pattern().sub(lambda m: _MACROS[m.group(1)], text)
    return text


def latex_to_text(latex):
    """Convert a LaTeX fragment into readable Unicode text."""
    text = latex.strip()
    if text.startswith("\\[") and text.endswith("\\]") or text.startswith("\\(") and text.endswith("\\)"):
        text = text[2:-2]
    text = _replace_frac(text)
    text = _replace_sqrt(text)
    text = _script_run(text, _SUBSCRIPTS)
    text = _script_run(text, _SUPERSCRIPTS)
    text = _replace_macros(text)
    text = text.replace("\\{", "{").replace("\\}", "}")
    text = re.sub(r"\\([A-Za-z]+)", r"\1", text)
    text = text.replace("{", "").replace("}", "")
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def clean_inline_math(text):
    """Clean stray LaTeX artifacts inside regular Markdown text."""
    # drop the backslash but keep the delimiter itself
    text = re.sub(r"\\([\(\)\[\]])", r"\1", text)
    text = text.replace("\\{", "{").replace("\\}", "}")
    text = text.replace("\\%", "%").replace("\\,", " ")
    text = _macro_pattern().sub(lambda m: _MACROS[m.group(1)], text)
    return text

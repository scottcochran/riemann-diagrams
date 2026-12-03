"""What F11 and F12 share: the families' colours, numbers as text, and bars."""
from lib import fill

# The families in the order drawn, each with its accent. The last four are drawn as one, "other", where a
# bar has room for ten parts only.
FAMILY_ACCENT = {
    "structure": "grey", "rewriting": "blue", "simp": "teal", "order": "amber", "algebra": "violet",
    "logic": "pink", "combinators": "brown", "search": "green", "casts": "red",
    "analysis": "faint", "trust": "faint", "left-in": "faint", "unclassified": "faint",
}
MAIN = [f for f, a in FAMILY_ACCENT.items() if a != "faint"]
OTHER = [f for f, a in FAMILY_ACCENT.items() if a == "faint"]


def fmt(n):
    return f"{n:,}"


def pct(n, of):
    """n of `of` as a percentage to one decimal, rounded down; "0" for none and "under 0.1" for a trace."""
    if not n:
        return "0%"
    t = n * 1000 // of
    return f"{t // 10}.{t % 10}%" if t else "under 0.1%"


def bars(c, x, y, w, rows, labelw, size=13.5, rowh=30, mono=False, top=None, textw=330):
    """One bar per row, to scale against `top`, or the largest value. rows: (label, value, accent, text after the bar).
    Returns the height."""
    top = top or max(r[1] for r in rows) or 1
    bw = w - labelw - textw
    for i, (label, value, accent, after) in enumerate(rows):
        cy = y + i * rowh
        c.text(x, cy + rowh / 2 + size * 0.35, f"`{label}`" if mono else label, size, "ink", bold=not mono)
        c.add(f'<rect x="{x + labelw:.1f}" y="{cy + 5:.1f}" width="{bw:.1f}" height="{rowh - 10}" rx="3" '
              f'{fill("line")}/>')
        if value:
            c.add(f'<rect x="{x + labelw:.1f}" y="{cy + 5:.1f}" width="{max(bw * value / top, 2):.1f}" '
                  f'height="{rowh - 10}" rx="3" {fill(accent)}/>', cy + rowh)
        c.text(x + labelw + bw + 14, cy + rowh / 2 + size * 0.35, after, size, "muted")
    return len(rows) * rowh


def stacked(c, x, y, w, rows, labelw, size=13.5, rowh=34):
    """One bar per row, each the whole width, cut by family. rows: (label, {family: steps}, text after the bar).
    Returns the height."""
    textw = 250
    bw = w - labelw - textw
    for i, (label, fams, after) in enumerate(rows):
        cy = y + i * rowh
        c.text(x, cy + rowh / 2 + size * 0.35, label, size, "ink", bold=True)
        total = sum(fams.values())
        parts = [(f, fams.get(f, 0)) for f in MAIN] + [("other", sum(fams.get(f, 0) for f in OTHER))]
        cx = x + labelw
        for f, n in parts:
            pw = bw * n / total if total else 0
            if pw > 0:
                c.add(f'<rect x="{cx:.1f}" y="{cy + 5:.1f}" width="{pw:.1f}" height="{rowh - 10}" '
                      f'{fill(FAMILY_ACCENT.get(f, "faint"))}/>', cy + rowh)
            cx += pw
        c.text(x + labelw + bw + 14, cy + rowh / 2 + size * 0.35, after, size, "muted")
    return len(rows) * rowh


def swatches(c, x, y, size=13.5):
    """The key to a stacked bar: one swatch per part, in the order drawn. Returns the height."""
    from lib import text_width
    cx = x
    for f in MAIN + ["other"]:
        lab = f if f != "other" else "other: " + ", ".join(OTHER)
        c.add(f'<rect x="{cx:.1f}" y="{y + 1:.1f}" width="26" height="{size + 3}" rx="3" '
              f'{fill(FAMILY_ACCENT.get(f, "faint"))}/>')
        c.text(cx + 34, y + size, lab, size, "muted")
        cx += 34 + text_width(lab, size) + 30
    c.ymax = max(c.ymax, y + size + 6)
    return size + 6

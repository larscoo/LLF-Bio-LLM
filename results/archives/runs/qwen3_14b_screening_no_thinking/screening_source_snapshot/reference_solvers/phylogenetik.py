"""Gewurzelte Newick-Bäume: gewichtete Pfade und topologische Verwandtschaft."""

# ==================== AUFGABE HIER EINTRAGEN ====================
NEWICK = "((A:2,B:2):3,C:5);"  # Wurzel = äusserster Knoten
DISTANZPAARE = [("A", "B"), ("A", "C")]
VERWANDTSCHAFT = ("A", "B", "C")  # Ist A näher mit B oder C verwandt?
AUSGABEFORMAT = "text"  # "text" für lesbare Darstellung, "json" für Rohdaten
# Leere DISTANZPAARE erlauben reine Topologie ohne Astlängen.
# VERWANDTSCHAFT = None deaktiviert diesen Untertyp.
# ===============================================================


from dataclasses import dataclass, field
import math
import re

if __package__:
    from ._common import run, show
else:
    from _common import run, show


@dataclass(eq=False)
class Node:
    name: str = ""
    length: float | None = None  # Kante von diesem Knoten zum Elternknoten
    children: list = field(default_factory=list)
    parent: "Node | None" = field(default=None, repr=False)
    taxa: tuple = ()


class _Parser:
    """Bewusst begrenzter Newick-Parser; keine Kommentare oder Extended Newick."""
    def __init__(self, text):
        self.text, self.pos = text, 0

    def peek(self):
        while self.pos < len(self.text) and self.text[self.pos].isspace():
            self.pos += 1
        return self.text[self.pos:self.pos + 1]

    def label(self):
        char = self.peek()
        if char == "'":
            self.pos += 1
            value = ""
            while self.pos < len(self.text):
                char = self.text[self.pos]
                self.pos += 1
                if char == "'":
                    if self.text[self.pos:self.pos + 1] == "'":
                        value += "'"
                        self.pos += 1
                    else:
                        if not value:
                            raise ValueError("Leere zitierte Knotennamen sind nicht erlaubt.")
                        return value
                else:
                    value += char
            raise ValueError("Nicht geschlossenes einfaches Anführungszeichen.")
        start = self.pos
        while self.pos < len(self.text):
            char = self.text[self.pos]
            if char.isspace() or char in "(),:;":
                break
            if char in "[]'\"":
                raise ValueError("Kommentare und Sondernotationen werden nicht unterstützt; Namen ggf. einfach zitieren.")
            self.pos += 1
        return self.text[start:self.pos]

    def subtree(self, depth=0):
        if depth > 200:
            raise ValueError("Baum zu tief: höchstens 200 Kanten von der Wurzel erlaubt.")
        node = Node()
        if self.peek() == "(":
            self.pos += 1
            node.children.append(self.subtree(depth + 1))
            while self.peek() == ",":
                self.pos += 1
                node.children.append(self.subtree(depth + 1))
            if self.peek() != ")":
                raise ValueError(f"Schliessende Klammer an Zeichen {self.pos + 1} erwartet.")
            self.pos += 1
            if len(node.children) < 2:
                raise ValueError("Interne Knoten müssen mindestens zwei Kinder besitzen.")
            for child in node.children:
                child.parent = node
        node.name = self.label()
        if not node.children and not node.name:
            raise ValueError(f"Taxonname an Zeichen {self.pos + 1} fehlt.")
        if self.peek() == ":":
            self.pos += 1
            if self.peek() == "'":
                raise ValueError("Astlängen müssen unzitierte Zahlen sein.")
            token = self.label()
            if not re.fullmatch(r"[+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?", token):
                raise ValueError(f"Ungültige Astlänge '{token}': nichtnegative endliche Zahl erwartet.")
            node.length = float(token)
            if not math.isfinite(node.length):
                raise ValueError("Astlängen müssen endlich sein.")
        return node


def _nodes(root):
    yield root
    for child in root.children:
        yield from _nodes(child)


def parse_newick(newick):
    if not isinstance(newick, str) or not newick.strip():
        raise ValueError("Newick muss eine nichtleere Zeichenkette sein.")
    parser = _Parser(newick)
    root = parser.subtree()
    if parser.peek() != ";":
        raise ValueError("Newick muss mit einem Semikolon enden.")
    parser.pos += 1
    if parser.peek():
        raise ValueError("Nach dem Semikolon sind keine weiteren Zeichen/Bäume erlaubt.")
    nodes = list(_nodes(root))
    names = [node.name for node in nodes if node.name]
    if len(set(names)) != len(names):
        raise ValueError("Explizite Knoten- und Taxonnamen müssen eindeutig sein.")
    for node in reversed(nodes):
        node.taxa = tuple(sorted(taxon for child in node.children for taxon in child.taxa)) if node.children else (node.name,)
    # Kanonische IDs durch sortierte Nachfahrenmengen, unabhängig von Geschwisterreihenfolge.
    used = set(names)
    serial = 1
    for node in sorted((n for n in nodes if not n.name), key=lambda n: n.taxa):
        while f"__internal_{serial}" in used:
            serial += 1
        node.name = f"__internal_{serial}"
        used.add(node.name)
        serial += 1
    return root


def _leaf(root, name):
    if not isinstance(name, str) or not name:
        raise ValueError("Taxon muss ein nichtleerer Name sein.")
    for node in _nodes(root):
        if not node.children and node.name == name:
            return node
    raise ValueError(f"Unbekanntes Taxon '{name}' (nur Blätter sind Taxa).")


def _ancestors(node):
    result = []
    while node is not None:
        result.append(node)
        node = node.parent
    return result


def _lca(first, second):
    ancestors = set(_ancestors(first))
    return next(node for node in _ancestors(second) if node in ancestors)


def _describe(node):
    return {"knoten": node.name, "nachfahren_taxa": list(node.taxa)}


def distance(root, first, second):
    a, b = _leaf(root, first), _leaf(root, second)
    missing = sorted(node.name for node in _nodes(root) if node.parent is not None and node.length is None)
    if missing:
        raise ValueError(f"Gewichtete Distanz verlangt explizite Astlängen an allen Nichtwurzelknoten; fehlen bei: {missing}.")
    ancestor = _lca(a, b)
    left, right = _ancestors(a), _ancestors(b)
    path = left[:left.index(ancestor) + 1] + list(reversed(right[:right.index(ancestor)]))
    edges = []
    for start, end in zip(path, path[1:]):
        child = start if start.parent is end else end
        edges.append({"von": start.name, "nach": end.name, "laenge": child.length})
    try:
        total = math.fsum(edge["laenge"] for edge in edges)
    except OverflowError:
        raise ValueError("Distanz überschreitet den endlichen Zahlenbereich.") from None
    return {"taxa": [first, second], "distanz": total, "pfad": [n.name for n in path],
            "aeste": edges, "gemeinsamer_vorfahre": _describe(ancestor)}


def compare_relatedness(root, a, b, c):
    if any(not isinstance(name, str) or not name for name in (a, b, c)):
        raise ValueError("Taxa müssen nichtleere Namen sein.")
    if len({a, b, c}) != 3:
        raise ValueError("Der Verwandtschaftsvergleich benötigt drei verschiedene Taxa.")
    node_a, node_b, node_c = (_leaf(root, name) for name in (a, b, c))
    ab, ac = _lca(node_a, node_b), _lca(node_a, node_c)
    if ab is ac:
        closer, relation = None, "gleich_nah_oder_nicht_aufgeloest"
        explanation = "Beide Paare haben denselben jüngsten gemeinsamen Vorfahren."
    elif ac in _ancestors(ab):
        closer, relation = b, "naeher_mit_b"
        explanation = "MRCA(A,B) ist ein echter Nachfahre von MRCA(A,C)."
    else:
        closer, relation = c, "naeher_mit_c"
        explanation = "MRCA(A,C) ist ein echter Nachfahre von MRCA(A,B)."
    return {"taxa": {"a": a, "b": b, "c": c}, "naeher_mit": closer,
            "beziehung": relation, "begruendung": explanation,
            "mrca_ab": _describe(ab), "mrca_ac": _describe(ac),
            "vorfahren_a_blatt_bis_wurzel": [_describe(n) for n in _ancestors(node_a)]}


def solve(newick, distance_pairs=(), relatedness=None):
    root = parse_newick(newick)
    if not isinstance(distance_pairs, (list, tuple)) or any(
            not isinstance(pair, (list, tuple)) or len(pair) != 2 for pair in distance_pairs):
        raise ValueError("Distanzpaare müssen eine Liste von Paaren sein.")
    if relatedness is not None and (not isinstance(relatedness, (list, tuple)) or len(relatedness) != 3):
        raise ValueError("Verwandtschaft muss drei Taxa enthalten oder None sein.")
    return {"eingabe": {"newick": newick, "distanzpaare": distance_pairs, "verwandtschaft": relatedness},
            "wurzel": root.name, "wurzelast_ignoriert": root.length,
            "knoten": [{**_describe(n), "elternknoten": n.parent.name if n.parent else None,
                        "astlaenge": n.length} for n in sorted(_nodes(root), key=lambda n: n.name)],
            "distanzen": [distance(root, *pair) for pair in distance_pairs],
            "verwandtschaft": compare_relatedness(root, *relatedness) if relatedness is not None else None}


def format_report(result):
    """Lesbarer Bericht aus den strukturierten Ergebnissen, ohne Neuberechnung."""
    def number(value):
        text = str(value)
        return text[:-2] if text.endswith(".0") else text

    nodes = {node["knoten"]: node for node in result["knoten"]}
    children = {name: [] for name in nodes}
    for name, node in nodes.items():
        if node["elternknoten"] is not None:
            children[node["elternknoten"]].append(name)
    labels = {name: name for name in nodes}
    used = set(nodes)
    serial = 1
    for name in sorted(nodes, key=lambda key: nodes[key]["nachfahren_taxa"]):
        if children[name]:
            while f"V{serial}" in used:
                serial += 1
            labels[name] = f"V{serial}"
            used.add(labels[name])
            serial += 1

    lines = ["PHYLOGENETIK", "═" * 56, "",
             f"Eingabe: {result['eingabe']['newick']}", "", "BAUM", ""]

    def draw(name, prefix="", connector=""):
        node = nodes[name]
        label = labels[name]
        if children[name]:
            label += "  (" + ", ".join(node["nachfahren_taxa"]) + ")"
        if node["elternknoten"] is None:
            label += "  ← Wurzel"
        else:
            length = node["astlaenge"]
            label += "  [Ast: " + ("nicht angegeben" if length is None else number(length)) + "]"
        lines.append(prefix + connector + label)
        ordered = sorted(children[name], key=lambda key: nodes[key]["nachfahren_taxa"])
        next_prefix = prefix + ("    " if connector == "└── " else "│   " if connector else "")
        for i, child in enumerate(ordered):
            draw(child, next_prefix, "└── " if i == len(ordered) - 1 else "├── ")

    draw(result["wurzel"])
    lines += ["", "V = gemeinsamer Vorfahre; Zahlen = Distanzeinheiten.",
              "Die Darstellung ist nicht massstabsgetreu."]
    internal = [name for name in nodes if children[name]]
    if internal:
        lines.append("Knotennamen: " + "; ".join(f"{labels[name]} = {name}" for name in internal))
    if result["wurzelast_ignoriert"] is not None:
        lines.append(f"Wurzelast {number(result['wurzelast_ignoriert'])}: nicht Teil der Verbindungspfade.")

    lines += ["", "DISTANZEN", ""]
    if not result["distanzen"]:
        lines.append("Keine Distanzabfragen.")
    for item in result["distanzen"]:
        a, b = item["taxa"]
        lines += [f"{a} ↔ {b}:  {number(item['distanz'])}",
                  "  Pfad:     " + " → ".join(labels[name] for name in item["pfad"]),
                  "  Rechnung: " + (" + ".join(number(edge["laenge"]) for edge in item["aeste"]) or "0")
                  + " = " + number(item["distanz"]), ""]

    relation = result["verwandtschaft"]
    lines += ["VERWANDTSCHAFT", ""]
    if relation is None:
        lines.append("Kein Verwandtschaftsvergleich.")
    else:
        a, b, c = (relation["taxa"][key] for key in ("a", "b", "c"))
        ab, ac = labels[relation["mrca_ab"]["knoten"]], labels[relation["mrca_ac"]["knoten"]]
        if relation["naeher_mit"] is None:
            lines.append(f"{a} ist mit {b} und {c} gleich nah verwandt bzw. die Beziehung ist nicht weiter aufgelöst.")
        else:
            other = c if relation["naeher_mit"] == b else b
            lines.append(f"{a} ist näher mit {relation['naeher_mit']} verwandt als mit {other}.")
        lines += ["", f"  Jüngster gemeinsamer Vorfahre von {a} und {b}: {ab}",
                  f"  Jüngster gemeinsamer Vorfahre von {a} und {c}: {ac}"]
        if ab == ac:
            lines.append("  Beide Paare haben denselben jüngsten gemeinsamen Vorfahren.")
        else:
            younger, older = (ab, ac) if relation["naeher_mit"] == b else (ac, ab)
            lines.append(f"  {younger} ist ein Nachfahre von {older} und damit der jüngere gemeinsame Vorfahre.")
        lines += ["", "Entscheidend ist die Baumtopologie, nicht die gewichtete Distanz."]
    return "\n".join(lines)


def present(result):
    if AUSGABEFORMAT == "text":
        print(format_report(result))
    elif AUSGABEFORMAT == "json":
        show(result)
    else:
        raise ValueError("AUSGABEFORMAT muss 'text' oder 'json' sein.")


if __name__ == "__main__":
    run(lambda: solve(NEWICK, DISTANZPAARE, VERWANDTSCHAFT), presenter=present)

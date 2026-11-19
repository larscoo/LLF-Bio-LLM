"""Gemeinsame Eingabeprüfung und Text-/JSON-Ausgabe."""
import json


def sequence(value, name, alphabet="ACGT", allow_empty=True):
    if not isinstance(value, str):
        raise ValueError(f"{name} muss eine Zeichenkette sein.")
    if not allow_empty and not value:
        raise ValueError(f"{name} darf nicht leer sein.")
    invalid = sorted(set(value) - set(alphabet))
    if invalid:
        raise ValueError(f"{name}: ungültige Zeichen {invalid}; erlaubt: {alphabet} (Grossbuchstaben).")
    return value


def show(result):
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


def present_result(result, output_format, formatter):
    if output_format == "text":
        print(formatter(result))
    elif output_format == "json":
        show(result)
    else:
        raise ValueError("AUSGABEFORMAT muss 'text' oder 'json' sein.")


def table(headers, rows):
    """Kleine Konsolentabelle ohne externe Bibliotheken."""
    cells = [list(map(str, headers))] + [list(map(str, row)) for row in rows]
    widths = [max(len(row[i]) for row in cells) for i in range(len(headers))]
    lines = ["  ".join(cell.ljust(width) for cell, width in zip(row, widths)).rstrip()
             for row in cells]
    lines.insert(1, "  ".join("─" * width for width in widths))
    return "\n".join(lines)


def report_header(title):
    return [title, "═" * 56, ""]


def run(example, presenter=show):
    try:
        presenter(example())
    except ValueError as error:
        raise SystemExit(f"Ungültige Eingabe: {error}") from None

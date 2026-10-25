"""Workspace chat evidence."""
import re

from workspace.retrieval import answers


def validate_citations(text, sources):
    valid = {s['index'] for s in sources}
    # Canonical links are local and bound to this message, never provider URLs.
    for match in re.finditer(r'\[(\d+)\](?:\(([^)]+)\))?', text):
        number, target = int(match[1]), match[2]
        if number not in valid or target is not None and target != f'#source-{number}':
            return False
    # Also reject a disguised source anchor with a non-numeric label.
    for number in re.findall(r'#source-(\d+)', text):
        if int(number) not in valid:
            return False
    return True


def evidence_fallback(sources):
    if not sources:
        return 'Jag hittade inget källstöd i det valda urvalet. Det betyder inte att rapporterade problem saknas. Förtydliga vilket underlag eller sparat problem frågan gäller.'
    return 'AI-svarets källhänvisningar kunde inte verifieras. Här är källutdragen:\n\n' + '\n\n'.join(
        f"{answers.plain(s['title'])} [{s['index']}]\n\n{answers.plain(s['excerpt'])}" for s in sources)

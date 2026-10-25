"""Workspace retrieval lexical."""
import re

from workspace.models import bounds as model_bounds


def lexical_score(text, terms):
    words = re.findall(r'[\wÅÄÖåäö-]{2,}', text.lower())
    return sum(min(words.count(term), 3) for term in terms)


def property_lines(value, prefix=''):
    if isinstance(value, dict):
        for key, item in value.items():
            yield from property_lines(item, f'{prefix}.{key}' if prefix else str(key))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from property_lines(item, f'{prefix}[{index}]')
    else:
        yield f'{prefix}: {str(value)[:300]}'


def model_results(document, version, terms, limit, manifest=None, object_id=None, generation_id=None):
    manifest = manifest if manifest is not None else version.manifest or {}
    point = model_bounds.center(manifest.get('bounds'))
    objects = manifest.get('objects') or []
    levels = manifest.get('levels')
    level_names = {level['id']: level.get('name') or level['id'] for level in levels or []}
    counts = {}
    for obj in objects:
        kind = obj.get('type') or 'Okänd objekttyp'
        counts[kind] = counts.get(kind, 0) + 1
    summary = [f'Modellöversikt: {document.title}.']
    if manifest.get('demo') or manifest.get('isDemo'):
        summary.append('Syntetisk demomodell.')
    if manifest.get('provisional'):
        summary.append('Preliminär modell, inte verifierad relationshandling.')
    if levels is None:
        summary.append('Uppgift om våningsplan saknas i modellmetadata.')
    else:
        summary.append(f'Antal registrerade IFC-våningsplan (våningar) i modellen: {len(levels)}. Detta är modellens metadata, inte ett verifierat totalantal för byggnaden.')
    summary.append(f'Antal objekt med konverterad geometri: {len(objects)}.')
    summary.extend(f'Objekttyp {kind}: {count}.' for kind, count in sorted(counts.items()))
    summary.extend(f"Våningsplan: {level.get('name') or level['id']}; höjd: {level.get('elevation', 'okänd')} m." for level in levels or [])
    summary_text = '\n'.join(summary)
    base = {'kind': 'model', 'documentId': document.id, 'versionId': version.id,
            'filename': version.filename, 'title': document.title, 'revision': version.revision,
            'indexGenerationId': generation_id or version.generation_id}
    if point is not None:
        base['point'] = point
    results = []
    for obj in objects:
        if object_id is not None and obj['id'] != object_id:
            continue
        heading = f"Objekt: {obj.get('name') or obj['id']}\nIFC-typ: {obj.get('type') or 'okänd'}\nObjekt-ID: {obj['id']}\nVåningsplan: {level_names.get(obj.get('levelId'), 'okänt')}"
        score = lexical_score(heading, terms) + (1 if object_id is not None else 0)
        matched_properties = []
        for line in property_lines(obj.get('properties') or {}):
            line_score = lexical_score(line, terms)
            if line_score or object_id is not None:
                score += line_score
                matched_properties.append((line_score, line))
        if score:
            matched_properties.sort(key=lambda item: -item[0])
            excerpt = heading + '\n' + '\n'.join(line for _, line in matched_properties[:12])
            source = {**base, 'objectId': obj['id'], 'excerpt': excerpt[:1200]}
            object_point = model_bounds.center(obj.get('bounds'))
            if object_point is not None:
                source['point'] = object_point
            else:
                source.pop('point', None)
            results.append((score, source))
            results.sort(key=lambda pair: (-pair[0], pair[1]['objectId']))
            del results[limit:]
    summary_score = lexical_score(summary_text, terms)
    if summary_score and object_id is None:
        # Keep the count/level overview ahead of this model's object excerpts.
        results.append((max(summary_score, results[0][0] + 1 if results else 0), {**base, 'excerpt': summary_text[:2400]}))
    return results

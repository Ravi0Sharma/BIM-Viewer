"""Deterministic material questions over the same frozen objects as IFC counts."""
import math
import re
from copy import deepcopy
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP
from functools import lru_cache

from workspace.models.index import semantic_index
from workspace.retrieval.answers import plain

_NAMES = {
    'gips': r'\b(?:gips(?:skivor|skiva|platte|plaat)?|rigips|gyproc|plasterboard|gypsum(?: board)?|drywall)\b',
    # Strength class or a ", detail" suffix is still concrete; "Concrete Masonry Units" is not.
    'betong': r'^(?:betong|platsgjuten betong|armerad betong|concrete|reinforced concrete|ortbeton)(?:$| - |, | c\d)'
              # Dutch exporters: "f2_beton ihwg_C30/37", "DD prefabbeton"; not gas-, polyester- or Leichtbeton.
              r'|(?:^|[\s_])(?<!polyester )(?:prefab)?beton(?:$|[\s_])',
}
# Question words: gipsskiv* means the 'gips' key; quoted text is one exact IFC material name.
_MATERIAL = r'(gips(?:skivor|skiva)?|betong|["“”„][^"“”„]{1,120}["“”„])'
_NUMBER = r'\d{1,5}(?:[.,]\d{1,4})?'


def infer(text):
    """Whole-question Swedish grammar: every word must be consumed, otherwise None (no hijacking)."""
    from workspace.retrieval.structured import _LEVEL_WORD, _TYPES

    text = re.sub(r'(?:^| )(?:totalt|sammanlagt|ungefär|cirka|ca\.?|allt som allt)(?= |$)', '', text).strip()
    text = re.sub(r'^(?:kan (?:du|ni) )?(?:räkna ut|räkna fram|beräkna|ta fram) (?=hur )', '', text)
    if re.fullmatch(r'(?:visa |lista )?materialmängd(?:en|er|erna)?(?: (?:för|på|i) (?:det |den )?(?:valt|valda|'
                    r'markerat|markerade|detta|denna|det här|den här) (?:objekt|objektet|väggen))?', text):
        return {'material': {'mode': 'layers', 'local': True}}
    area, volume = 'm2|m²|kvm|kvadratmeter|kvadrat', 'm3|m³|kubikmeter|kubik'
    verb = (r'(?: (?:som |det |vi |man )?(?:behövs|krävs|åtgår|går åt|går det åt|finns|ingår|används|sitter|blir|är'
            r'|har vi|behöver vi|behöver man|behöver|har)(?: det)?)?')
    query, seen = {}, set()
    sheets = re.match(r'(?:hur många|antal)(?: st)? (?:gipsskivor|skivor (?:av )?gips)(?= |$)', text)
    total = re.match(r'(?:hur (?:mycket|mkt|mycke)|summera|hur många (' + area + '|' + volume + r')(?: av)?'
                     r'|hur stor (yta|area|volym)(?: av)?|(?:vad är|visa|hur stor är|beräkna|räkna ut) (?:den )?'
                     r'(?:totala )?(?:mängden|åtgången)(?: av)?) ' + _MATERIAL + '(?= |$)', text)
    listing = re.match(r'(?:vilka|visa|lista)(?: alla)? ([\wåäö]+)(?: (?:på|i) ' + _LEVEL_WORD + r' ([\w.-]+))?'
                       r'(?: som)? (?:innehåller|med|har|består av|är av|är gjorda av)(?: (?:ett |en )?(?:skikt|lager)'
                       r'(?: av| med)?)?(?: (' + _NUMBER + r') ?mm)? ' + _MATERIAL + '(?= |$)', text)
    if sheets:
        rest, plan = text[sheets.end():], {'mode': 'sheets', 'name': 'gips', 'unit': 'm2', 'waste': 0.0}
        waste = re.search(r' (?:(?:inklusive|inkl\.?|med|plus|och|samt) )?(' + _NUMBER + r') ?(?:%|procent) '
                          r'(?:spill|svinn)(?= |$)| (?:inklusive|inkl\.?|med) (?:spill|svinn) (?:på )?('
                          + _NUMBER + r') ?(?:%|procent)(?= |$)', rest)
        if waste:
            plan['waste'] = float((waste[1] or waste[2]).replace(',', '.'))
            if plan['waste'] > 100:  # Above 100 % is a typo, not a takeoff.
                return None
            rest = rest[:waste.start()] + rest[waste.end():]
        size = re.search(r' (?:(?:på|med måtten|med måttet|i måtten|i storlek(?:en)?|i formatet|à) )?(' + _NUMBER
                         + r') ?[x×*] ?(' + _NUMBER + r') ?(mm|cm|m)?(?= |$)', rest)
        if size:
            # Sheets are at least 100 mm per side; unitless sizes are whole millimetres, so "1,2x2,4" stays ambiguous.
            mm = [Decimal(value.replace(',', '.')) * {'mm': 1, 'cm': 10, 'm': 1000}[size[3] or 'mm']
                  for value in size.group(1, 2)]
            if (min(mm) < 100 and (not size[3] or all(mm))) or any(value != value.to_integral_value() for value in mm):
                return None
            if all(mm):
                plan['sizeMm'] = [int(value) for value in mm]
            rest = rest[:size.start()] + rest[size.end():]
    elif total:
        rest, name = text[total.end():], 'gips' if total[3].startswith('gips') else total[3]
        units = [word for word in total.group(1, 2) if word]
        phrase = re.search(r' (?:i|räknat i|uttryckt i|mätt i) (' + area + '|' + volume + ')(?= |$)', rest)
        if phrase:
            units.append(phrase[1])
            rest = rest[:phrase.start()] + rest[phrase.end():]
        units = {'m3' if re.fullmatch(volume + '|volym', word) else 'm2' for word in units}
        if len(units) > 1:
            return None
        plan = {'mode': 'sum', 'name': name, 'unit': units.pop() if units else 'm3' if name == 'betong' else 'm2'}
    elif listing and listing[1] in _TYPES:
        rest, seen = text[listing.end():], {'objectTypes'}
        query['objectTypes'] = _TYPES[listing[1]]
        if listing[2]:
            query['levelName'], seen = listing[2], {'objectTypes', 'levelName'}
        plan = {'mode': 'list', 'name': 'gips' if listing[4].startswith('gips') else listing[4]}
        if listing[3]:
            plan['thicknessMm'] = float(listing[3].replace(',', '.'))
        verb = r'(?: finns(?: det)?)?'
    else:
        return None
    # Trailing qualifiers in any order, each at most once: level, selected object, whole building, object type.
    suffixes = [
        ('levelName', r' (?:på|i) (?:' + _LEVEL_WORD + r' ([\w.-]+)|(?:' + _LEVEL_WORD
                      + r' )?["“”„]([^"“”„]{1,60})["“”„])$'),
        ('objectTypes', r' (?:i|på|för) (?:den här |den valda |den markerade |det här |det valda |det markerade '
                        r'|detta |denna |valt |markerat )?(objektet|objekt|väggen|vägg|bjälklaget)$'),
        ('scope', r' (?:i|för|till|inom) (?:hela )?(?:byggnaden|huset|projektet|modellen|modellerna'
                  r'|valda modeller|valt underlag)$'),
        ('types', r' (?:i|på|för|till) (?:alla )?(väggarna|väggar|bjälklagen|bjälklag|pelarna|balkarna|balkar)$'),
    ]
    while True:
        for key, pattern in suffixes:
            match = re.search(pattern, rest)
            if match and key not in seen and not (key == 'types' and 'objectTypes' in seen):
                break
        else:
            break
        seen.add(key)
        rest = rest[:match.start()]
        if key == 'levelName':
            query['levelName'] = match[1] or match[2]
        elif key in ('objectTypes', 'types'):
            seen.add('objectTypes')
            query['objectTypes'] = _TYPES[match[1]]
            if key == 'objectTypes':
                plan['local'] = True
    if not re.fullmatch(verb, rest):
        return None
    return {**query, 'material': plan}


def _matches(name, wanted):
    if not name:
        return False
    if wanted in _NAMES:
        return bool(re.search(_NAMES[wanted], name.strip(), re.I))
    return name.strip().casefold() == wanted[1:-1]


@lru_cache(maxsize=None)
def _building(ifc_type):
    """Only built elements can hide plasterboard or concrete; unknown types count conservatively."""
    from ifcopenshell import ifcopenshell_wrapper

    for schema in ('IFC4X3_ADD2', 'IFC4', 'IFC2X3'):
        try:
            entity, names = ifcopenshell_wrapper.schema_by_name(schema).declaration_by_name(ifc_type), set()
            while entity:
                names.add(entity.name())
                entity = entity.supertype()
        except Exception:
            continue
        return bool(names & {'IfcBuildingElement', 'IfcBuiltElement'})
    return True


def _number(value):
    """Display only: at most two decimals, Swedish comma. Calculations keep full precision."""
    if not math.isfinite(value) or abs(value) >= 1e15:  # beyond Decimal's 28-digit context
        return format(value, '.8g').replace('.', ',')
    rounded = Decimal(repr(value)).quantize(Decimal('0.01'), ROUND_HALF_UP) + 0
    return format(rounded, 'f').rstrip('0').rstrip('.').replace('.', ',')


def _line(layer):
    parts = [plain(layer['name'] or 'Okänt material')]
    if layer['thicknessM'] is not None:
        parts.append(_number(layer['thicknessM'] * 1000) + ' mm')
    for key, unit, method in [('areaM2', 'm²', 'areaMethod'), ('volumeM3', 'm³', 'volumeMethod')]:
        value = layer[key]
        source = {'ifc': 'IFC', 'common-face': 'gemensam yta', 'area-times-thickness': 'area × tjocklek'}
        parts.append('okänd ' + ('area' if key == 'areaM2' else 'volym') if value is None
                     else f"{_number(value)} {unit} ({source[layer[method]]})")
    return ' · '.join(parts)


def _bearing(item, name, unknown=False):
    """The model with only objects that hold the material, or with `unknown` also built elements that might."""
    index = (item.get('manifest') or {}).get('semanticIndex')
    if item['document'].kind != 'model' or not isinstance(index, dict) or not isinstance(index.get('objects'), list):
        return item

    def bears(obj):
        info = obj.get('materialQuantities')
        if not info:
            return False
        if not info['layers']:
            return unknown and _building(obj.get('type') or '')
        return any(name is None or _matches(row['name'], name) for row in info['layers'])

    objects = [obj for obj in index['objects'] if bears(obj)]
    return {**item, 'manifest': {**item['manifest'], 'semanticIndex': {**index, 'objects': objects}}}


def _holds(files, levels, query):
    from workspace.retrieval.structured import _matches as selected

    wanted = {(row['versionId'], row['levelId']) for row in levels}
    return any((item['version'].id, obj.get('levelId')) in wanted and selected(obj, query)
               for item in files if item['document'].kind == 'model'
               for obj in semantic_index(item.get('manifest') or {})['objects'])


def _level_hint(files, query):
    """Storeys that hold the requested material, so the user can name one exactly."""
    from workspace.retrieval.structured import _matches as selected, level_names

    names = []
    for item in files:
        if item['document'].kind != 'model':
            continue
        levels, objects = level_names(item), semantic_index(item.get('manifest') or {})['objects']
        used = {obj.get('levelId') for obj in objects if selected(obj, query)}
        names += [name for identity, name in levels.items() if identity in used and name not in names]
    if not names:
        return ''
    return (' Våningsplan med efterfrågade objekt: ' + ', '.join(names[:12]) + '. Skriv till exempel: på plan "'
            + names[0] + '".')


def execute(frozen, query, limit):
    from workspace.retrieval.structured import _source, execute as select_objects

    plan = query['material']
    mode = plan['mode']
    scope = deepcopy(frozen['scope'])
    reference = scope.get('objectRef')
    if plan.get('local'):
        reference = reference or scope.get('focusRef')
        if not reference:
            query = {**query, 'clarification': 'Markera ett objekt i modellen först.'}
    selection = {key: value for key, value in query.items() if key != 'material'}
    if 'levelName' in selection:
        # Bind the storey among objects with the requested material only: another model's
        # "Level 2" without it must neither make the name ambiguous nor yield a false zero.
        # A zero is only claimed after built elements of unknown material were checked as well.
        from workspace.retrieval.structured import resolve_level
        rest = {key: value for key, value in selection.items() if key != 'levelName'}
        bearing = [_bearing(item, plan.get('name')) for item in frozen['files']]
        resolved = resolve_level({**frozen, 'files': bearing}, selection)
        if 'modelLevels' in resolved and not _holds(bearing, resolved['modelLevels'], rest):
            loose = [_bearing(item, plan.get('name'), unknown=True) for item in frozen['files']]
            check = resolve_level({**frozen, 'files': loose}, selection)
            if check.get('clarification') or _holds(loose, check['modelLevels'], rest):
                bearing, resolved = loose, check
        if resolved.get('clarification') and not resolved['clarification'].startswith('Våningsnamnet finns i flera'):
            resolved['clarification'] += _level_hint(bearing, rest)
        selection = resolved
    candidates = []
    result = select_objects({**frozen, 'scope': {**scope, 'objectRef': reference}},
                            selection, limit=0, matches_out=candidates)
    coverage = result['coverage']
    coverage.update(queryKind='material', resultLimit=limit)
    result['scope']['structuredQuery']['material'] = plan
    if 'calculation' in result:
        return result

    values, matched, missing, unknown, estimates = [], [], 0, 0, 0
    models = [item for item in frozen['files'] if item['document'].kind == 'model'
              and (not reference or reference['versionId'] == item['version'].id)]
    old = sum(semantic_index(item.get('manifest') or {}).get('materialVersion') != 1 for item in models)
    metric = 'volumeM3' if plan.get('unit') == 'm3' else 'areaM2'
    thickness = plan.get('thicknessMm')
    for item, obj in candidates:
        info = obj.get('materialQuantities')
        # MEP, furniture, site objects etc. without layers are skipped, not unknown.
        relevant = bool(reference) or _building(obj.get('type') or '')
        if not info or not info['layers']:
            if (info and relevant) or reference:
                unknown += 1
            continue
        layers = info['layers']
        if mode != 'layers':
            if relevant and any(not row['name'] for row in layers):
                unknown += 1
            layers = [row for row in layers if _matches(row['name'], plan['name'])]
            if thickness is not None:
                if any(row['thicknessM'] is None for row in layers):
                    unknown += 1
                layers = [row for row in layers if row['thicknessM'] is not None
                          and math.isclose(1000 * row['thicknessM'], thickness, abs_tol=1e-6)]
        if not layers:
            continue
        matched.append((item, obj, info, layers))
        if mode in ('sum', 'sheets'):
            for layer in layers:
                if layer[metric] is None:
                    missing += 1
                    continue
                values.append(layer[metric])
                if metric == 'volumeM3' and layer['volumeMethod'] == 'ifc':
                    estimates += not info['volumeSource'].casefold().endswith('.netvolume')
                else:
                    estimates += not info.get('netArea', False)
    count = len(matched)
    total = None
    if mode in ('list', 'layers'):
        total = count if count else None
    elif values:
        try:
            total = math.fsum(values)
        except OverflowError:
            missing += len(values)
    complete = bool(models and count and not (old or missing or unknown or estimates)
                    and all(row.get('inventoryComplete') and not row.get('warnings')
                            for row in coverage['files'] if row['kind'] == 'model'))
    coverage.update(complete=complete, matchedCount=count, returnedCount=min(count, max(0, limit)),
                    truncated=count > max(0, limit))
    calculation = {'operation': 'material', 'value': total, 'unit': plan.get('unit', 'st'),
                   'status': 'unsupported' if total is None else 'complete' if complete else 'partial',
                   'matchedCount': count, 'includedCount': len(values) if mode in ('sum', 'sheets') else count,
                   'missingCount': missing, 'unknownObjects': unknown, 'unverifiedNetCount': estimates,
                   'legacyModels': old, 'scope': result['scope']}
    if mode == 'sheets' and total is not None:
        area = Decimal(str(total)) * (1 + Decimal(str(plan['waste'])) / 100)
        if area > Decimal('1e308'):
            calculation.update(value=None, status='unsupported')
        else:
            calculation['areaWithWasteM2'] = float(area)
            if plan.get('sizeMm'):
                sheet = Decimal(math.prod(plan['sizeMm'])) / 1_000_000
                calculation.update(value=int((area / sheet).to_integral_value(rounding=ROUND_CEILING)), unit='st')
    result['calculation'] = calculation
    for i, (item, obj, info, layers) in enumerate(matched[:max(0, limit)], 1):
        lines = [_line(row) for row in layers]
        paths = [info[key] for key in ('areaSource', 'volumeSource') if key in info]
        excerpt = '\n'.join([obj['name'], obj['id'], *paths, *lines])
        source = _source(item, obj, excerpt=excerpt)
        result['results'].append(dict(source, index=i, objectName=obj['name'],
            materialQuantities={**info, 'layers': layers}))
    return result


def answer(result):
    c = result['calculation']
    plan = result['scope']['structuredQuery']['material']
    mode, value = plan['mode'], c['value']
    lines = []
    # Nothing matched and nothing was unknown: a checked absence, not missing data.
    absent = value is None and mode != 'layers' and c['matchedCount'] == 0 and not (
        c['unknownObjects'] or c['missingCount'] or c['legacyModels'])
    if absent:
        size = f"{_number(plan['thicknessMm'])} mm " if plan.get('thicknessMm') is not None else ''
        lines.append(f"Inga skikt med {size}{plain(plan['name'])} hittades i urvalet.")
    elif value is None:
        lines.append('Ingen säker mängd eller träff i urvalet. Saknade uppgifter räknas inte som noll.')
    elif mode == 'layers':
        lines.append('**Materialmängder för valt objekt**')
    elif mode == 'list':
        lines.append(f"**{value} matchande objekt** med {plain(plan['name'])}.")
    elif mode == 'sheets':
        lines.append(f"**{_number(c['areaWithWasteM2'])} m² gips** inklusive {_number(plan['waste'])} % spill.")
        if plan.get('sizeMm'):
            width, height = plan['sizeMm']
            lines.append(f'Beräknat **{value} skivor** à {width} × {height} mm, avrundat uppåt efter summering. '
                         'Kontrollera skivtyper och kapning separat.')
        else:
            lines.append('Ange skivmått för antal, exempelvis ”Hur många gipsskivor 1200 × 2400 mm behövs med 10 % spill?”')
    else:
        unit = 'm²' if c['unit'] == 'm2' else 'm³'
        lines.append(f"**{_number(value)} {unit} {plain(plan['name'])}** från {c['includedCount']} skikt eller materialposter, utan spill.")
    if c['legacyModels']:
        lines.append(f"{c['legacyModels']} modeller behöver omindexeras för materialmängder.")
    if mode != 'layers' and c['status'] != 'complete' and not absent:
        lines.append(f"Ofullständigt underlag. {c['unknownObjects']} objekt med okänd materialuppbyggnad eller tjocklek. "
                     f"{c['missingCount']} matchande skikt utan användbart mått.")
    if c['unverifiedNetCount']:
        lines.append(f"För {c['unverifiedNetCount']} poster är netto efter öppningar obekräftat. Mängden är en uppskattning.")
    if len(result['results']) < c['matchedCount']:
        lines.append(f"Visar {len(result['results'])} av {c['matchedCount']} objekt. Alla träffar ingår i beräkningen.")
    for source in result['results']:
        info = source['materialQuantities']
        lines.append(f"**{plain(source['objectName'])}** [{source['index']}]\n" +
                     '\n'.join('- ' + _line(row) for row in info['layers']))
        if mode == 'layers':
            if info.get('areaSource') and not info['netArea']:
                lines.append('Nettoarea efter öppningar är obekräftad. Skiktmängderna är uppskattningar.')
            if info.get('volumeSource') and not info['volumeSource'].casefold().endswith('.netvolume'):
                lines.append('IFC-volymens avdrag för öppningar är obekräftat.')
    if value is not None and mode != 'list':
        lines.append('Beräknade skikt antas täcka hela ytan. Skiktvolym kan inkludera hålrum.')
    if len([f for f in result['coverage']['files'] if f['kind'] == 'model']) > 1:
        lines.append('Samma byggdel kan räknas flera gånger i olika modeller.')
    return '\n\n'.join(lines)

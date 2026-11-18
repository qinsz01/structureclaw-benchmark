"""v3.5 authoring on the hash-bound v3-v4 structures, without new geometry.

Only loads, section choices and engineering checks are authored here. Every
template and every INT geometry state is taken from its corresponding old turn.
"""
from copy import deepcopy
import itertools
import math

from .support import legacy_refs, legacy_tasks
from .mechanics import (clean, length, self_weight, add_load, volume, SELECTIONS,
                        COMBINATIONS, combine_rigid, node_envelope,
                        force_envelope, lateral_envelope)
from .analyses import load_model, roof_lines
from .floor_loads_v5 import independent_model, panel_profile, schema_load, gravity_masses
from .metrics_v5 import envelope
from .model_states_v5 import compact

CATALOG = [{'id': name, 'widthFactor': b, 'depthFactor': h}
           for name, b, h in [('A', .85, .75), ('B', .65, 1.05), ('C', 1.05, .90),
                              ('D', .85, 1.20), ('E', 1.10, 1.30)]]
GROUPS = ['G0', 'G1', 'G2', 'G3']
SECTION_POLICY = 'bounded-primary-sections-and-mild-infeasibility-v1'
DESIGNS = [dict(zip(GROUPS, options)) for options in itertools.product('ABCDE', repeat=4)]


def solutions(model, selections=SELECTIONS):
    adapted = independent_model(model)
    stations = [{'location': {'kind': 'member', 'id': e['id'], 'positionM': x, 'side': side}}
                for e in adapted['elements'] for x, side in [(0., 'right'), (length(adapted, e), 'left')]]
    return legacy_refs.solve(adapted, selections, stations)


def upper_spans(model):
    """The three original four-segment spans; never insert a checking point."""
    return [{'id': f'U{i}', 'ends': [f'S{i}', f'S{i+1}'],
             'points': [f'U{i}-{j}' for j in (1, 2, 3)],
             'members': [f'U{i}-{j}' for j in range(4)]} for i in range(3)]


def panel_sources(model, case, rules, role):
    """Add nonstructural panel boundaries only where the old model has a floor.

    A modeled edge is one side of a rectangular panel. Other edges have external
    bearings, explicitly excluded from this substructure. No new frame exists.
    Sloping roofs and axial-only/nonfloor primaries keep their old load form.
    """
    if role == 'upper':
        if case['modelFamily'] not in ('frame', 'space_frame', 'mixed', 'beam', 'grillage'):
            return []
        spans = upper_spans(model)
        ns = {n['id']: n for n in model['nodes']}
        if any(abs(ns[n]['z']-ns[span['ends'][0]]['z']) > 1e-9 for span in spans for n in [span['ends'][1], *span['points']]):
            return []  # Preserve the complete original strip loading on sloping/cambered upper systems.
        # Long-span distribution beams retain their original tributary strips;
        # do not imply an implausibly thin, large unsupported concrete panel.
        if any(math.dist([ns[s['ends'][0]][k] for k in 'xyz'], [ns[s['ends'][1]][k] for k in 'xyz']) > 6. for s in spans):
            return []
    elif case['modelFamily'] in ('frame', 'space_frame', 'mixed', 'beam', 'grillage'):
        ns = {n['id']: n for n in model['nodes']}
        roofs = {n['id'] for line in roof_lines(model) for n in line}
        eligible = {e['id']: e for e in model['elements'] if e['type'] == 'beam' and set(e['nodes']) <= roofs
                    and abs(ns[e['nodes'][0]]['z']-ns[e['nodes'][1]]['z']) < 1e-9
                    and abs(ns[e['nodes'][0]]['y']-ns[e['nodes'][1]]['y']) < 1e-9}
        incidence = {n: [e for e in model['elements'] if n in e['nodes']] for n in ns}
        spans = []
        while eligible:
            eid = min(eligible, key=lambda k: min(ns[n]['x'] for n in eligible[k]['nodes']))
            e = eligible.pop(eid); a, b = sorted(e['nodes'], key=lambda n: ns[n]['x'])
            chain, members = [a, b], [eid]
            while len(incidence[chain[-1]]) == 2 and not ns[chain[-1]]['restraints'][2]:
                next_edges = [v for v in eligible.values() if chain[-1] in v['nodes']
                              and v['section'] == e['section'] and v['material'] == e['material']]
                if len(next_edges) != 1: break
                edge = next_edges[0]; other = next(n for n in edge['nodes'] if n != chain[-1])
                if ns[other]['x'] <= ns[chain[-1]]['x']: break
                chain.append(other); members.append(edge['id']); eligible.pop(edge['id'])
            spans.append({'id': members[0], 'ends': [chain[0], chain[-1]], 'points': chain[1:-1], 'members': members})
    else:
        return []
    ns = {n['id']: n for n in model['nodes']}
    result = []
    for span in spans:
        a, b = [ns[n] for n in span['ends']]
        if a['x'] >= b['x'] or abs(a['y']-b['y']) > 1e-9 or abs(a['z']-b['z']) > 1e-9:
            continue
        # Every original intermediate joint must lie on the straight panel edge.
        if any(abs(ns[n]['z']-a['z']) > 1e-9 for n in span['points']):
            continue
        L = b['x']-a['x']
        if role != 'upper' and not 1.5 <= L <= 6.:
            continue
        result.append({'id': f'P{len(result)+1:03}', 'span': deepcopy(span),
            'bounds': [a['x'], b['x'], a['y'], a['y']+.65*L], 'levelZ': a['z'],
            'system': 'two-way-45', 'thicknessM': .10, 'unitWeightKNPerM3': 25.,
            'finishKNPerM2': 1., 'externalOtherEdges': True})
    return result


def loaded(template, source):
    """Compile original lumped strips or issued panel edges, with self weight."""
    rules = source['rules']
    if source['kind'] == 'lumped-strips':
        return load_model(template, rules)
    m = clean(template); self_weight(m)
    if source['kind'] == 'member-gravity':
        return m
    ns = {n['id']: n for n in m['nodes']}
    if source['kind'] == 'original-upper-strips':
        from .mechanics import strip_loads
        strip_loads(m, rules)
        return m
    # All panels inherit the old pressure zoning and INT changes. Thickness and
    # finishes replace only the old external D pressure, never member gravity.
    from .analyses import load_zones
    from .mechanics import strip_terms
    for panel in source['panels']:
        span = panel['span']; a, b = [ns[n] for n in span['ends']]
        L = b['x']-a['x']; B = panel['bounds'][3]-panel['bounds'][2]
        for eid in span['members']:
            e = next(e for e in m['elements'] if e['id'] == eid)
            n0, n1 = [ns[n] for n in e['nodes']]; elen = length(m, e)
            forward = n1['x'] > n0['x']
            elo, ehi = sorted([n0['x'], n1['x']])
            for case in ('D', 'Q', 'W'):
                zones = panel_zones(source, case)
                for zone in zones:
                    lo, hi = max(elo, zone['startX']), min(ehi, zone['endX'])
                    if hi-lo < 1e-10:
                        continue
                    p = panel['thicknessM']*panel['unitWeightKNPerM3']+panel['finishKNPerM2'] if case == 'D' else zone['pressure']
                    profile = panel_profile(L, B, p, panel['system'], lo-a['x'], hi-a['x'])
                    profile = [(x-(n0['x']-a['x']), q) if forward else ((n0['x']-a['x'])-x, q) for x, q in profile]
                    if not forward:
                        profile.reverse()
                    profile = [(max(0., min(elen, x)), q) for x, q in profile]
                    row = schema_load(eid, elen, profile, sign=1. if case == 'W' else -1.)
                    row.pop('reference_frame'); add_load(m, case, **row)
    if source['role'] != 'upper':
        # Panel W is vertical. Its independent horizontal resultant is issued
        # explicitly; do not retain sloping-strip surface-normal components.
        roofs = [n for line in roof_lines(template) for n in line]
        top_z = max(n['z'] for n in roofs)
        top = [n for n in roofs if abs(n['z']-top_z) < 1e-9]
        action = rules['horizontalAction']
        for n in top:
            add_load(m, 'W', type='nodal', node=n['id'], fx=action['fxKN']/len(top), fy=action['fyKN']/len(top))
        if rules.get('addedEquipment'):
            old = load_model(template, rules)
            row = deepcopy(next(c for c in old['load_cases'] if c['id'] == 'D')['loads'][-1])
            row.pop('id'); row.pop('reference_frame', None)
            add_load(m, 'D', **row)
    elif rules.get('addedEquipment'):
        add_load(m, 'D', type='nodal', node='U1-2', fz=-rules['addedEquipment']['weightKN'])
    return m


def source_for(template, case, rules, role):
    panels = panel_sources(template, case, rules, role)
    source = {'kind': 'panel-edges' if panels else 'original-upper-strips' if role == 'upper' else 'lumped-strips',
              'role': role, 'rules': deepcopy(rules), 'panels': panels}
    if panels and role != 'upper':
        source['windHorizontalModel'] = 'stated-resultant-only'
    if panels and rules.get('liveRevision'):
        source['rules']['liveRevision']['totalLiveKN'] = sum(
            max(0., min(p['bounds'][1], z['endX'])-max(p['bounds'][0], z['startX']))
            *(p['bounds'][3]-p['bounds'][2])*z['Q'] for p in panels for z in rules['zones'])
    return source


def panel_zones(source, case):
    rules = source['rules']
    if case != 'Q' or not rules.get('liveRevision'):
        return [{'startX': z['startX'], 'endX': z['endX'], 'pressure': z[case]} for z in rules['zones']]
    r = rules['liveRevision']; split = r['splitX']
    west = sum(max(0., min(p['bounds'][1], split)-p['bounds'][0])*(p['bounds'][3]-p['bounds'][2]) for p in source['panels'])
    total_area = sum((p['bounds'][1]-p['bounds'][0])*(p['bounds'][3]-p['bounds'][2]) for p in source['panels'])
    east = r['totalLiveKN']/(r['westEastPressureRatio']*west+total_area-west)
    return [{'startX': min(p['bounds'][0] for p in source['panels']), 'endX': split, 'pressure': east*r['westEastPressureRatio']},
            {'startX': split, 'endX': max(p['bounds'][1] for p in source['panels']), 'pressure': east}]


def analysis_reference(old, case):
    ref = deepcopy(old)
    if ref['kind'] == 'analysis':
        for row in ref['scenarios']:
            source = source_for(row['model'], case, row['loadRules'], 'primary')
            model = loaded(row['model'], source)
            solved = list(zip(SELECTIONS, solutions(model)))
            values = [{'selection': sel, 'uz': node_envelope(model, fn, 'uz'),
                       'lateral': lateral_envelope(model, fn), 'force': force_envelope(model, fn)} for sel, (fn, _) in solved]
            row.update(model=model, loadSource=source, loadRules=deepcopy(source['rules']), metrics={key: {**max(values, key=lambda v: abs(v[key]['value']))[key],
                'selection': max(values, key=lambda v: abs(v[key]['value']))['selection']} for key in ('uz', 'lateral', 'force')},
                referenceChecks=[check for _, (_, check) in solved])
        return ref
    source = source_for(ref['model'], case, ref['loadRules'], 'primary')
    model = loaded(ref['model'], source)
    for n in model['nodes']:
        n.pop('mass', None)
    mass = gravity_masses(model, .5)
    for n in model['nodes']:
        if mass.get(n['id'], 0) > 0:
            n['mass'] = mass[n['id']]
    model['analysis_control'].update(mass_source='nodal', mass_directions=['x'])
    turn = {k: deepcopy(ref[k]) for k in ('kind', 'engine', 'parameters', 'requireShapes', 'monitorNode') if k in ref}
    turn.update(model=model, requests=[], derived=[])
    if ref['kind'] == 'transient':
        paths = [q['path'] for q in ref['requests'] if 'nodes' in q.get('path', [])]
        monitors = {p[p.index('nodes')+1] for p in paths}
        if len(monitors) != 1: raise ValueError('The original transient reporting node is not unique')
        turn['monitorNode'] = monitors.pop()
    # Monitor sets and ground motion are original per-turn requirements.
    new = legacy_refs.reference(turn)
    new.update(loadRules=deepcopy(source['rules']), loadSource=source,
        massRule={'fractionQ': .5, 'gravityMPerS2': 9.80665, 'directions': ['x'], 'supportMassPolicy': 'omit X-fixed supports'})
    return new


def groups(upper, primary):
    return [{'id': f'G{i}', 'model': 'upper', 'members': span['members'],
             'sectionFamilies': sorted({e['section'] for e in upper['elements'] if e['id'] in span['members']})}
            for i, span in enumerate(upper_spans(upper))]+[
                {'id': 'G3', 'model': 'primary', 'members': [e['id'] for e in primary['elements']],
                 'sectionFamilies': [s['id'] for s in primary['sections']]}]


def resized(template, choice, role, design_groups, catalog=CATALOG):
    m = deepcopy(template)
    if role == 'primary':
        opt = next(o for o in catalog if o['id'] == choice['G3'])
        for section in m['sections']:
            legacy_tasks.resize(m, section['id'], opt['widthFactor'], opt['depthFactor'])
        return m
    originals = {s['id']: deepcopy(s) for s in m['sections']}
    m['sections'] = []
    for group in design_groups:
        if group['model'] != role:
            continue
        opt = next(o for o in catalog if o['id'] == choice[group['id']])
        mapping = {}
        for sid in group['sectionFamilies']:
            new = deepcopy(originals[sid]); new['id'] = sid+'-'+group['id']; mapping[sid] = new['id']
            m['sections'].append(new)
            legacy_tasks.resize(m, new['id'], opt['widthFactor'], opt['depthFactor'])
        for e in m['elements']:
            if e['id'] in group['members']:
                e['section'] = mapping[e['section']]
    return m


def specifications(primary, upper):
    ns = {n['id']: n for n in primary['nodes']}
    supports = [n for n in primary['nodes'] if n['restraints'][2]]
    a = min(supports, key=lambda n: (n['x'], n['z'], n['y']))
    b = max(supports, key=lambda n: (n['x'], -n['z'], -n['y']))
    L = max(n['x'] for n in ns.values())-min(n['x'] for n in ns.values())
    if a['id'] == b['id']:
        # Towers/cantilevers have one bearing: vertical displacement uses their
        # issued overall structural height as the serviceability reference.
        L = max(n['z'] for n in ns.values())-min(n['z'] for n in ns.values())
    vertical = {'role': 'primary', 'kind': 'reference-displacement', 'component': 'uz',
                'referenceLengthM': L, 'nodes': list(ns), 'referenceNodes': [a['id'], b['id']]}
    pairs = [{'id': e['id'], 'ends': sorted(e['nodes'], key=lambda n: ns[n]['z'])}
             for e in primary['elements'] if e['type'] == 'column'
             and abs(ns[e['nodes'][0]]['x']-ns[e['nodes'][1]]['x']) < 1e-9
             and abs(ns[e['nodes'][0]]['y']-ns[e['nodes'][1]]['y']) < 1e-9
             and abs(ns[e['nodes'][0]]['z']-ns[e['nodes'][1]]['z']) > 1e-9]
    lateral = {'role': 'primary', 'kind': 'interstory-drift', 'pairs': pairs} if pairs else {
        'role': 'primary', 'kind': 'reference-displacement', 'component': 'lateral',
        'referenceLengthM': L, 'nodes': list(ns), 'referenceNodes': [a['id'], b['id']]}
    return {'upperVertical': {'role': 'upper', 'kind': 'relative-deflection', 'spans': upper_spans(upper)},
            'primaryVertical': vertical, 'primaryLateral': lateral,
            'primaryEndAction': {'role': 'primary', 'kind': 'elastic-normal-stress', 'members': [e['id'] for e in primary['elements']]}}


def design(ref, choice):
    p = loaded(resized(ref['primaryTemplate'], choice, 'primary', ref['designGroups'], ref['catalog']),
               {'kind': 'member-gravity', 'rules': {}})
    u = loaded(resized(ref['upperTemplate'], choice, 'upper', ref['designGroups'], ref['catalog']), ref['loadSource'])
    ns = {n['id']: n for n in p['nodes']}; action = ref['loadRules']['equipmentAction']; x = action['positionX']
    targets = sorted([ns[r['primaryJoint']] for r in ref['interface']], key=lambda n: n['x'])
    a, b = next((a, b) for a, b in zip(targets, targets[1:]) if a['x'] <= x <= b['x'])
    for n, factor in [(a, (b['x']-x)/(b['x']-a['x'])), (b, (x-a['x'])/(b['x']-a['x']))]:
        add_load(p, 'W', type='nodal', node=n['id'], fx=factor*action['fxKN'],
                 **({'fy': factor*action['fyKN']} if action['fyKN'] else {}))
    transfer = []
    primitive = [{'kind': 'case', 'id': c} for c in ('D', 'Q', 'W')]
    if ref['integration'] == 'one-way':
        us = solutions(u, primitive)
        for selection, (fn, _) in zip(primitive, us):
            values = []
            for link in ref['interface']:
                fx, fz = [fn({'kind': 'node', 'id': link['upperSupport']}, c) for c in ('Fx', 'Fz')]
                values.append({**link, 'fx': fx, 'fz': fz})
                add_load(p, selection['id'], type='nodal', node=link['primaryJoint'], fx=-fx, fz=-fz)
            transfer.append({'selection': selection, 'values': values})
        ps = solutions(p)
        providers = {'primary': [(sel, fn) for sel, (fn, _) in zip(SELECTIONS, ps)], 'upper': []}
        for combo in COMBINATIONS:
            def read(loc, c, combo=combo):
                return sum(factor*fn(loc, c) for case, factor in combo['factors'].items()
                           for sel, (fn, _) in zip(primitive, us) if sel['id'] == case)
            providers['upper'].append(({'kind': 'combination', 'id': combo['id']}, read))
        models = {'primary': p, 'upper': u}
    else:
        combined, mapping = combine_rigid(p, u, ref['interface'])
        for label, original in [('P', p), ('U', u)]:
            for case in original['load_cases']:
                for load in case['loads']:
                    row = deepcopy(load); row.pop('id'); row.pop('reference_frame', None)
                    for key, field in [('node', 'nodes'), ('element', 'elements')]:
                        if key in row:
                            row[key] = mapping[label][field][row[key]]
                    add_load(combined, case['id'], **row)
        solved = solutions(combined); providers = {}
        for role, label in [('primary', 'P'), ('upper', 'U')]:
            providers[role] = []
            for sel, (fn, _) in zip(SELECTIONS, solved):
                def read(loc, c, fn=fn, label=label):
                    q = dict(loc); q['id'] = mapping[label]['nodes' if q['kind'] == 'node' else 'elements'][q['id']]
                    return fn(q, c)
                providers[role].append((sel, read))
        for sel, fn in providers['primary']:
            transfer.append({'selection': sel, 'values': [{**r, **{c: fn({'kind': 'node', 'id': r['primaryJoint']}, c)
                for c in ('ux', 'uz')}} for r in ref['interface']]})
        models = {'combined': combined}
    metrics = {name: envelope(u if spec['role'] == 'upper' else p, providers[spec['role']], spec)
               for name, spec in ref['metricSpecifications'].items()}
    util = {c['id']: abs(metrics[c['id']]['value'])/c['absoluteLimit'] for c in ref['constraints']}
    return {'id': '-'.join(choice[g] for g in GROUPS), 'choice': deepcopy(choice), 'volume': sum(volume(m) for m in models.values()),
            'models': models, 'metrics': metrics, 'transfer': transfer, 'utilizations': util, 'feasible': max(util.values()) <= 1.}


def minimum_primary_sections(model):
    """One factor per primary, retaining every original section-family ratio.

    These nominal equivalent rectangles are project dimensional lower bounds,
    not a claim to complete code design or stability verification.
    """
    sections = {s['id']: s for s in model['sections']}
    materials = {m['id']: m for m in model['materials']}
    factor = 1.
    for element in model['elements']:
        b, h = [sections[element['section']]['shape'][k] for k in ('B', 'H')]
        concrete = materials[element['material']]['type'] == 'concrete'
        if element['type'] == 'column': lo_b, lo_h = (400., 400.) if concrete else (160., 240.)
        elif element['type'] == 'beam': lo_b, lo_h = (250., 350.) if concrete else (120., 200.)
        else: lo_b, lo_h = 40., 60.
        factor = max(factor, lo_b/b, lo_h/h)
    if factor > 1:
        for section in model['sections']:
            legacy_tasks.resize(model, section['id'], factor, factor)
    return factor


def prepare(old, case, nominal=None):
    p, u = deepcopy(old['primaryTemplate']), deepcopy(old['upperTemplate'])
    if nominal:
        p['sections'], u['sections'] = deepcopy(nominal[0]), deepcopy(nominal[1])
    spec = specifications(p, u)
    ref = {k: deepcopy(old[k]) for k in ('kind', 'engine', 'integration', 'interface', 'loadRules', 'tolerance', 'requirements')}
    ref.update(primaryTemplate=p, upperTemplate=u, catalog=deepcopy(CATALOG), designGroups=groups(u, p),
        metricSpecifications=spec, loadSource=source_for(u, case, old['loadRules'], 'upper'),
        constraints=[{'id': name, 'absoluteLimit': limit, 'unit': unit} for name, limit, unit in [
            ('upperVertical', 1/400, '1'), ('primaryVertical', 1/400, '1'),
            ('primaryLateral', 1/(550 if spec['primaryLateral']['kind'] == 'interstory-drift' else 500), '1'),
            ('primaryEndAction', 160., 'MPa')]],
        difficultyEvidence={'independentDesignGroups': 4, 'catalogCombinations': 625, 'constraints': 4,
            'geometryPolicy': 'per-turn v3-v4; no node/member/support/segmentation/dimension changes',
            'sectionSizingPolicy': SECTION_POLICY})
    ref['loadRules'] = deepcopy(ref['loadSource']['rules'])
    if nominal is None:
        # Uniform mechanics-only sizing, fixed for every L4 before the pilot.
        history = []
        for _ in range(5):
            minimum_primary_sections(ref['primaryTemplate'])
            t = design(ref, dict.fromkeys(GROUPS, 'C')); history.append(t['utilizations'])
            factors = {'upper': max(.5, min(2., (t['utilizations']['upperVertical']/.72)**(1/3))),
                       'primary': max(.5, min(2., max(t['utilizations'][k] for k in ('primaryVertical', 'primaryLateral', 'primaryEndAction'))/.72)**.35)}
            for role in ('primary', 'upper'):
                for section in ref[role+'Template']['sections']:
                    legacy_tasks.resize(ref[role+'Template'], section['id'], factors[role], factors[role])
        minimum_primary_sections(ref['primaryTemplate'])
        infeasible_history = []
        if old['difficultyEvidence']['noFeasibleDesign']:
            # Retain the original infeasible proportion with moderate, linear
            # serviceability violations rather than arbitrarily tiny sections.
            for _ in range(10):
                trial = design(ref, dict.fromkeys(GROUPS, 'E'))
                utilization = trial['utilizations']['upperVertical']
                infeasible_history.append(utilization)
                if abs(utilization/1.25-1) <= .025: break
                factor = max(.65, min(1.6, (utilization/1.25)**.28))
                for section in ref['upperTemplate']['sections']:
                    legacy_tasks.resize(ref['upperTemplate'], section['id'], factor, factor)
        ref['difficultyEvidence']['infeasibleSizing'] = {'targetAllEUpperUtilization': 1.25, 'history': infeasible_history}
        ref['difficultyEvidence']['nominalSizing'] = {'fixedPasses': 5, 'targetOption': 'C', 'history': history,
            'inheritedInfeasible': old['difficultyEvidence']['noFeasibleDesign']}
    return ref


def project_reference(base):
    ref = deepcopy(base); all_rows = []; optimal = []; witnesses = []; best_volume = best_util = math.inf
    for choice in DESIGNS:
        truth = design(ref, choice); worst = max(truth['utilizations'].values())
        all_rows.append([truth['id'], truth['volume'], *[truth['metrics'][c['id']]['value'] for c in ref['constraints']]])
        if truth['feasible']:
            if truth['volume'] < best_volume and not math.isclose(truth['volume'], best_volume, rel_tol=1e-9):
                best_volume = truth['volume']; optimal = []
            if math.isclose(truth['volume'], best_volume, rel_tol=1e-9):
                optimal.append(truth)
        if worst < best_util and not math.isclose(worst, best_util, rel_tol=1e-9):
            best_util = worst; witnesses = []
        if math.isclose(worst, best_util, rel_tol=1e-9):
            witnesses.append(truth)
    unique = {t['id']: t for t in optimal+witnesses}
    ref.update(enumerationColumns=['designId', 'volume', *[c['id'] for c in ref['constraints']]], enumeration=all_rows,
        truths=list(unique.values()), optimalDesigns=[t['id'] for t in optimal], leastViolationDesigns=[t['id'] for t in witnesses],
        minimumWorstUtilization=best_util)
    ref['difficultyEvidence']['noFeasibleDesign'] = not bool(optimal)
    if ref['integration'] == 'rigid':
        ref['combinedTemplate'], ref['combinedMapping'] = combine_rigid(ref['primaryTemplate'], ref['upperTemplate'], ref['interface'])
    return compact(ref)

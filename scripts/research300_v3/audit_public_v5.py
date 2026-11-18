"""Two separate phases: seal public-only facts, then compare private references."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import subprocess


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def seal_turn(payload):
    from .public_inputs_v5 import parse
    task, dest = payload
    try:
        return {**parse(task.parent, dest), 'passed': True}
    except Exception as error:
        return {'caseId': task.parents[2].name, 'turnId': task.parent.name, 'passed': False, 'error': str(error)}


def seal(edition, output, selected=None, workers=4):
    from .public_inputs_v5 import parse, guard_public_reads
    guard_public_reads()
    output.mkdir(parents=True, exist_ok=False)
    records, jobs = [], []
    for case in sorted((edition/'cases').iterdir()):
        if selected and case.name not in selected:
            continue
        tasks = sorted((case/'public').glob('t*/task.json'))
        if not tasks or json.loads(tasks[0].read_bytes()).get('designedLevel') not in ('L3', 'L4'):
            continue
        for task in tasks:
            dest = output/case.name/task.parent.name
            jobs.append((task, dest))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for future in as_completed([pool.submit(seal_turn, job) for job in jobs]):
            row = future.result()
            records.append(row)
            print(json.dumps(row), flush=True)
    records.sort(key=lambda r: (r['caseId'], r['turnId']))
    summary = {'phase': 'public-only-sealed', 'privateFilesRead': 0, 'turns': len(records),
               'passed': all(r['passed'] for r in records), 'rows': records}
    (output/'sealed.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2)+'\n')
    return summary


def difference(a, b, path='', tolerance=1e-12):
    if isinstance(a, (int, float)) and not isinstance(a, bool) and isinstance(b, (int, float)) and not isinstance(b, bool):
        return [] if math.isclose(a, b, rel_tol=tolerance, abs_tol=tolerance) else [(path, a, b)]
    if type(a) is not type(b):
        return [(path, a, b)]
    if isinstance(a, dict):
        if set(a) != set(b):
            return [(path+'.keys', sorted(a), sorted(b))]
        return [hit for k in a for hit in difference(a[k], b[k], path+'.'+k, tolerance)]
    if isinstance(a, (list, tuple)):
        if len(a) != len(b):
            return [(path+'.length', len(a), len(b))]
        return [hit for i, (x, y) in enumerate(zip(a, b)) for hit in difference(x, y, path+f'[{i}]', tolerance)]
    return [] if a == b else [(path, a, b)]


def mechanical_fields(model):
    """Literal scheduled fields and primitive loads, ignoring labels/defaults."""
    result = {}
    for name, fields in [('nodes', ['id', 'x', 'y', 'z', 'restraints', 'mass']),
                         ('elements', ['id', 'nodes', 'type', 'material', 'section', 'rotation_angle']),
                         ('materials', ['id', 'E', 'G', 'nu', 'rho']),
                         ('sections', ['id', 'shape', 'properties'])]:
        result[name] = sorted([{k: deepcopy(row[k]) for k in fields if k in row} for row in model[name]], key=lambda r: r['id'])
        if name == 'elements':
            for row in result[name]:
                row.setdefault('rotation_angle', 0.)
        if name == 'sections':
            used = {e.get('section') for e in model['elements']}
            result[name] = [row for row in result[name] if row['id'] in used]
            for row in result[name]:
                row['shape'] = {k: row['shape'][k] for k in ('B', 'H')}
    result['load_cases'] = []
    nodes = {n['id']: n for n in model['nodes']}
    lengths = {e['id']: math.dist([nodes[e['nodes'][0]][k] for k in 'xyz'], [nodes[e['nodes'][1]][k] for k in 'xyz']) for e in model['elements']}
    for case in model['load_cases']:
        distributed, nodal = {}, {}
        for load in case['loads']:
            row = {k: deepcopy(v) for k, v in load.items() if k not in ('id', 'reference_frame')}
            if row['type'] == 'nodal':
                dest = nodal.setdefault(row['node'], dict.fromkeys(('fx', 'fy', 'fz', 'mx', 'my', 'mz'), 0.))
                for k in dest:
                    dest[k] += row.get(k, 0.)
            elif row['type'] == 'distributed':
                L = lengths[row['element']]
                profile = [(p['position']*L, tuple(p.get(k, 0.) for k in ('wx', 'wy', 'wz'))) for p in row['points']] if row.get('points') else [
                    (row.get('start', 0.), tuple(row.get(k, 0.) for k in ('wx', 'wy', 'wz'))),
                    (row.get('end', L), tuple(row.get(k, 0.) for k in ('wx', 'wy', 'wz')))]
                profile[0] = (row.get('start', 0.), profile[0][1]); profile[-1] = (row.get('end', L), profile[-1][1])
                distributed.setdefault(row['element'], []).extend(zip(profile, profile[1:]))
            else:
                raise ValueError('Unsupported public primitive action: '+row['type'])
        loads = [{'type': 'nodal', 'node': n, **v} for n, v in sorted(nodal.items()) if any(v.values())]
        for eid, pieces in sorted(distributed.items()):
            cuts = sorted({x for piece in pieces for x, _ in piece})
            combined = []
            for a, b in zip(cuts, cuts[1:]):
                if b-a < 1e-10:
                    continue
                active = [(left, right) for left, right in pieces if left[0] < (a+b)/2 < right[0]]
                def value(x):
                    return tuple(sum(qa[i]+(qb[i]-qa[i])*(x-lo)/(hi-lo) for (lo, qa), (hi, qb) in active) for i in range(3))
                qa, qb = value(a), value(b)
                if combined:
                    lo, hi, q0, q1 = combined[-1]
                    same_slope = all(math.isclose((q1[i]-q0[i])/(hi-lo), (qb[i]-qa[i])/(b-a), rel_tol=1e-12, abs_tol=1e-12)
                                     and math.isclose(q1[i], qa[i], rel_tol=1e-12, abs_tol=1e-12) for i in range(3))
                    if same_slope:
                        combined[-1] = (lo, b, q0, qb)
                        continue
                combined.append((a, b, qa, qb))
            loads.append({'type': 'distributed', 'element': eid, 'pieces': [list(p) for p in combined]})
        result['load_cases'].append({'id': case['id'], 'loads': loads})
    result['load_combinations'] = model['load_combinations']
    result['analysis_control'] = {k: model.get('analysis_control', {}).get(k, False) for k in (
        'self_weight', 'rigid_floor', 'p_delta', 'rigid_offsets', 'construction_stage')}
    return result


def reference_labels_only(model):
    """Private comparison phase only: reconcile reference namespace labels.

    This changes IDs, never a geometric/property/load value, and is separate
    from both public parsing and public mechanical reconstruction.
    """
    def label(value):
        if isinstance(value, str):
            if value.startswith('primary:'):
                return 'P-'+value[len('primary:'):]
            if value.startswith('upper:'):
                return 'U-'+value[len('upper:'):]
        return value
    def visit(value):
        if isinstance(value, dict):
            return {label(k): visit(v) for k, v in value.items()}
        if isinstance(value, list):
            return [visit(v) for v in value]
        return label(value)
    return visit(model)


def compare(edition, sealed, output):
    from .public_model_v5 import action_checks, mass_checks, label, rectangle
    from .model_states_v5 import materialize
    output.mkdir(parents=True, exist_ok=False)
    manifest = json.loads((edition/'manifest.json').read_bytes())
    record_bytes = (sealed/'sealed.json').read_bytes(); records = json.loads(record_bytes)
    if not records['passed']: raise ValueError('Public parsing failed; comparison forbidden')
    rows = []; hits = []; checks = volumes = 0
    def role_view(ref, models, role):
        if role in models: return deepcopy(models[role])
        whole = models['combined']; template = ref[role+'Template']; prefix = 'U-' if role == 'upper' else 'P-'
        mapping = ref['combinedMapping']['U' if role == 'upper' else 'P']
        reverse_nodes = {v: k for k, v in mapping['nodes'].items()}; reverse_elements = {v: k for k, v in mapping['elements'].items()}
        ns = {n['id']: n for n in whole['nodes']}; es = {e['id']: e for e in whole['elements']}
        result = {k: deepcopy(v) for k, v in template.items() if k not in ('nodes', 'elements', 'materials', 'sections', 'load_cases')}
        result['nodes'] = [{**deepcopy(ns[actual]), 'id': public} for public, actual in mapping['nodes'].items()]
        result['elements'] = [{**deepcopy(es[actual]), 'id': public, 'nodes': [reverse_nodes[n] for n in es[actual]['nodes']], 'material': es[actual]['material'][2:], 'section': es[actual]['section'][2:]} for public, actual in mapping['elements'].items()]
        result['materials'] = [{**deepcopy(m), 'id': m['id'][2:]} for m in whole['materials'] if m['id'].startswith(prefix)]
        result['sections'] = [{**deepcopy(v), 'id': v['id'][2:]} for v in whole['sections'] if v['id'].startswith(prefix)]
        result['load_cases'] = []
        for case in whole['load_cases']:
            values = []
            for load in case['loads']:
                if load.get('element') in reverse_elements:
                    values.append({**deepcopy(load), 'element': reverse_elements[load['element']]})
                elif load.get('node') in reverse_nodes and (role == 'primary' or load['node'].startswith('U-')):
                    values.append({**deepcopy(load), 'node': reverse_nodes[load['node']]})
            result['load_cases'].append({**deepcopy(case), 'loads': values})
        return result
    for case in manifest['cases']:
        selected = [r for r in records['rows'] if r['caseId'] == case['id']]
        if not selected: continue
        cumulative = None; state = {}
        for turn in case['turns']:
            record = next(r for r in selected if r['turnId'] == turn['id']); p = sealed/case['id']/turn['id']/'parsed.json'
            if sha(p) != record['parsedSha256']: raise ValueError('Sealed public facts changed')
            fresh = json.loads(p.read_bytes())
            if cumulative is None: cumulative = deepcopy(fresh)
            else:
                cumulative['clauses'].update(fresh['clauses']); cumulative['task'] = fresh['task']
                for key in ('analysisParameters', 'excitation', 'dynamicParameters'):
                    if key in fresh: cumulative[key] = fresh[key]
            c = cumulative['clauses']
            if fresh['clauses'].get('liveRevision'): state['liveRevision'] = fresh['clauses']['liveRevision']
            if fresh['clauses'].get('restoreLive'): state.pop('liveRevision', None)
            if fresh['clauses'].get('addedDeadEquipment'): state['addedDeadEquipment'] = fresh['clauses']['addedDeadEquipment']
            ref = json.loads((edition/turn['private']).read_bytes()); delta = []; local = 0; objective_checks = 0
            def compare_value(actual, public, field):
                nonlocal local
                local += 1; delta.extend(difference(actual, public, field))
            try:
                rules = ref.get('loadRules', ref.get('scenarios', [{}])[0].get('loadRules'))
                source = ref.get('loadSource', ref.get('scenarios', [{}])[0].get('loadSource'))
                compare_value(source['kind'], c['loadKind'], 'load-source-kind')
                if ref['kind'] != 'project':
                    compare_value('highest-per-XY-on-nontrivial-Y-lines', c['stripBearingScope'], 'strip-bearing-scope')
                if source['kind'] == 'panel-edges':
                    compare_value(3, c['externalPanelEdges'], 'external-panel-edges')

                    if state.get('liveRevision') or len(ref.get('scenarios', [])) == 2:
                        if not c.get('fixedTributaries') or c.get('liveTotalBasis') != 'entire-panels': raise ValueError('Panel Q conservation basis missing')
                compare_value(rules['gravityMPerS2'], c['gravity'], 'gravity')
                for public, actual in zip(cumulative['zones'], rules['zones']):
                    for key, field in [('start_X_m', 'startX'), ('end_X_m', 'endX'), ('D_kN_m2', 'D'), ('Q_kN_m2', 'Q'), ('W_kN_m2', 'W')]:
                        if key in public: compare_value(actual[field], float(public[key]), 'zone.'+key)
                    if public.get('width_m'): compare_value(actual['widthM'], float(public['width_m']), 'zone.width')
                if len(cumulative['zones']) != len(rules['zones']): raise ValueError('Public zone count differs')
                public_panels = cumulative['panels']
                if len(public_panels) != len(source['panels']): raise ValueError('Public panel count differs')
                for public, actual in zip(public_panels, source['panels']):
                    for key, value in [('panel', actual['id']), ('span', actual['span']['id']), ('i_node', actual['span']['ends'][0]), ('j_node', actual['span']['ends'][1]), ('system', actual['system'])]: compare_value(value, public[key], 'panel.'+key)
                    for key, value in zip(('x0_m', 'x1_m', 'y0_m', 'y1_m'), actual['bounds']): compare_value(value, float(public[key]), 'panel.'+key)
                    for key, value in [('z_m', actual['levelZ']), ('thickness_mm', actual['thicknessM']*1000), ('unit_weight_kN_m3', actual['unitWeightKNPerM3']), ('finish_kN_m2', actual['finishKNPerM2']), ('external_edges', 3 if actual['externalOtherEdges'] else 0)]: compare_value(value, float(public[key]), 'panel.'+key)
                    compare_value(actual['span']['points'], public['interior_nodes'].split(), 'panel.interior-joints')
                    compare_value(actual['span']['members'], public['members'].split(), 'panel.members')
                if ref['kind'] == 'project':
                    if c.get('groups') != 'upper-three-spans-and-primary' or c.get('independentOptions') != 5: raise ValueError('Public group meaning missing')
                    if any(not c.get(k) for k in ('relativeChord', 'referenceChord', 'biaxialStress')): raise ValueError('New metric definition was not parsed')
                    for flag in ('minimumFeasibleVolume', 'minimaxInfeasible', 'tiedOptimaAccepted'):
                        if c.get(flag) is not True: raise ValueError('Public optimization choice missing: '+flag)
                    if ref['integration'] == 'rigid':
                        if c.get('interfaceGroundSupport') is not False or any(c.get(flag) is not True for flag in ('detachedUpperSupports', 'upperOutOfPlanePlanarOnly', 'axialInterfaceRyFree', 'commonInterfaceYPlane')): raise ValueError('Rigid boundary definition missing')
                    compare_value(ref['integration'], c['connection'], 'connection')
                    compare_value(ref['interface'], [{'upperSupport': r['upper_support'], 'primaryJoint': r['primary_node']} for r in cumulative['interfaces']], 'interfaces')
                    public_scopes = deepcopy(cumulative['metricScopes'])
                    for name, spec in public_scopes.items():
                        if spec['kind'] == 'reference-displacement':
                            if spec.pop('scopeId') != 'primary-reference': raise ValueError('Reference metric scope identity differs')
                            if spec.pop('lengthBasis') != 'overall-X-extent-or-cantilever-height': raise ValueError('Unknown reference-length definition')
                            m = ref[spec['role']+'Template']; ns = m['nodes']
                            spec['referenceLengthM'] = (max(n['z'] for n in ns)-min(n['z'] for n in ns)) if spec['referenceNodes'][0] == spec['referenceNodes'][1] else max(n['x'] for n in ns)-min(n['x'] for n in ns)
                    compare_value(ref['metricSpecifications'], public_scopes, 'metric-scopes')
                    for name, value in [('upperVertical', c['deflectionLimit']), ('primaryVertical', c['deflectionLimit']), ('primaryLateral', c['driftLimit'] if ref['metricSpecifications']['primaryLateral']['kind'] == 'interstory-drift' else c['lateralLimit']), ('primaryEndAction', c['stressLimit'])]:
                        compare_value(next(v['absoluteLimit'] for v in ref['constraints'] if v['id'] == name), value, 'limit.'+name)
                    compare_value(ref['constraints'], cumulative['task']['constraints'], 'task-constraints')
                    for group in cumulative['designGroups']:
                        actual_group = next(g for g in ref['designGroups'] if g['id'] == group['group'])
                        compare_value(actual_group['model'], group['role'], 'group-role')
                        compare_value(sorted(actual_group['members']), sorted(group['members'].split()), 'group-members')
                    # Check every dimension in all five options; derive properties
                    # independently, without publishing area/inertia answers.
                    areas = {}
                    for public in cumulative['designOptions']:
                        group = next(g for g in ref['designGroups'] if g['id'] == public['group']); sid = label(public['section'])
                        base_id = sid[:-len(group['id'])-1] if group['model'] == 'upper' else sid
                        nominal = next(s for s in ref[group['model']+'Template']['sections'] if s['id'] == base_id)
                        option = next(o for o in ref['catalog'] if o['id'] == public['option'])
                        for field, dimension, factor in [('width_mm', 'B', 'widthFactor'), ('depth_mm', 'H', 'depthFactor')]: compare_value(round(nominal['shape'][dimension]/1000*option[factor], 6)*1000, float(public[field]), 'option.'+sid+'.'+field)
                        areas[(group['id'], public['option'], base_id)] = rectangle(float(public['width_mm']), float(public['depth_mm']))['A']
                    if any(len({r['option'] for r in cumulative['designOptions'] if r['group'] == g['id']}) != 5 for g in ref['designGroups']): raise ValueError('Five physical options per group required')
                    for row in ref['enumeration']:
                        choice = dict(zip([g['id'] for g in ref['designGroups']], row[0].split('-'))); value = 0.
                        for group in ref['designGroups']:
                            m = ref[group['model']+'Template']; ns = {n['id']: n for n in m['nodes']}
                            for e in m['elements']:
                                if e['id'] in group['members']: value += areas[(group['id'], choice[group['id']], e['section'])]*math.dist([ns[e['nodes'][0]][k] for k in 'xyz'], [ns[e['nodes'][1]][k] for k in 'xyz'])
                        compare_value(row[1], value, 'enumerated-volume.'+row[0]); objective_checks += 1
                    chosen = (ref['optimalDesigns'] or ref['leastViolationDesigns'])[0]; truth = next(t for t in ref['truths'] if t['id'] == chosen); models = materialize(ref, truth)
                    inspected = [(role, role_view(ref, models, role), truth['transfer'] if role == 'primary' and ref['integration'] == 'one-way' else None, state) for role in ('primary', 'upper')]
                elif ref['kind'] == 'analysis':
                    inspected = []
                    for scenario in ref['scenarios']:
                        current = deepcopy(state)
                        if scenario['id'] == 'relocated': current['liveRevision'] = c['liveRevision']
                        elif scenario['id'] == 'baseline': current.pop('liveRevision', None)
                        inspected.append(('primary', scenario['model'], None, current))
                else:
                    compare_value(ref['parameters'], cumulative['dynamicParameters'], 'dynamic-parameters')
                    compare_value(ref['massRule']['fractionQ'], c['massCoefficient'], 'mass-coefficient')
                    inspected = [('primary', ref['model'], None, state)]
                # Nominal dimensions are read literally from final prose. Old
                # geometry and drawings are separately byte-bound to v3-v4.
                templates = {role: ref[role+'Template'] for role in ('primary', 'upper')} if ref['kind'] == 'project' else {'primary': ref['model'] if ref['kind'] != 'analysis' else ref['scenarios'][0]['model']}
                if any(m['coordinate_system']['dimension'] == '3d' for m in templates.values()):
                    compare_value(.9, c['verticalCosineThreshold'], 'axis-default-threshold')
                    compare_value([2, 3], c['sectionAxisDimensions'], 'section-width-depth-axes')
                for role, public_sections in cumulative['nominalSections'].items():
                    for public in public_sections:
                        target = next(s for s in templates[role]['sections'] if s['id'] == label(public['section']))
                        compare_value(target['shape']['B'], public['width_mm'], 'nominal-width')
                        compare_value(target['shape']['H'], public['depth_mm'], 'nominal-depth')
                        compare_value(target['properties'], rectangle(public['width_mm'], public['depth_mm']), 'nominal-properties')
                for role, public_materials in cumulative['materials'].items():
                    for material in templates[role]['materials']:
                        if material['id'] in {e['material'] for e in templates[role]['elements']}:
                            compare_value({k: material[k] for k in ('E', 'G', 'nu', 'rho')}, public_materials[{'BRACE-STEEL': 'bracing steel' if case['language'] == 'en' else '斜杆钢材'}.get(material['id'], material['id'])], 'material-conditions')
                for role, actual, transfer, current in inspected:
                    if ref['kind'] == 'project':
                        sections = {s['id']: s for s in actual['sections']}
                        for group in cumulative['designGroups']:
                            if group['role'] != role: continue
                            for public in cumulative['designOptions']:
                                if public['group'] == group['group'] and public['option'] == truth['choice'][group['group']]:
                                    sid = label(public['section'])
                                    compare_value(sections[sid]['properties'], rectangle(float(public['width_mm']), float(public['depth_mm'])), 'selected-section-properties')
                    verified = action_checks(cumulative, actual, role, current, transfer); local += verified['checks']; delta.extend(verified['hits'])
                    if ref['kind'] in ('modal', 'transient'):
                        verified = mass_checks(cumulative, actual); local += verified['checks']; delta.extend(verified['hits'])
                result = {'caseId': case['id'], 'turnId': turn['id'], 'checks': local, 'designVolumes': objective_checks, 'hitCount': len(delta), 'differences': delta[:10]}
            except Exception as error:
                result = {'caseId': case['id'], 'turnId': turn['id'], 'checks': local, 'error': type(error).__name__+': '+str(error), 'hitCount': max(1, len(delta)), 'differences': delta[:10]}
            checks += local; volumes += objective_checks; rows.append(result)
            if result['hitCount']: hits.append(result)
            print(json.dumps({k: v for k, v in result.items() if k != 'differences'}), flush=True)
    result = {'passed': not hits, 'publicParseBeforePrivateCompare': True, 'publicParseSha256': hashlib.sha256(record_bytes).hexdigest(), 'literalTolerance': 1e-12, 'turns': len(rows), 'checks': checks, 'designVolumes': volumes, 'hitCount': len(hits), 'hits': hits, 'rows': rows,
        'scope': 'New engineering clauses, dimensions, panel fields, primitive action functions, gravity mass and design objectives. Original natural geometry/PNG/schedules use a separate unchanged-blueprint binding plus the established v3-v4 roundtrip; no new blind whole-model reconstruction is claimed.'}
    (output/'comparison.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('phase', choices=('seal', 'compare'))
    p.add_argument('--edition', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--sealed', type=Path)
    p.add_argument('--cases')
    p.add_argument('--workers', type=int, default=4, choices=range(1, 5))
    a = p.parse_args()
    result = seal(a.edition, a.output, set(a.cases.split(',')) if a.cases else None, a.workers) if a.phase == 'seal' else compare(a.edition, a.sealed, a.output)
    print(json.dumps({k: v for k, v in result.items() if k not in ('rows', 'hits')}))
    raise SystemExit(not result['passed'])

"""Compare sealed public conditions with actual private input fields.

Parsing is already complete. Actual geometry is used here only to locate and
measure actual actions; no private model is a parsing template. These equations
do not import an authoring load converter, selection rule or solver.
"""
from copy import deepcopy
import math


def label(value):
    return value.replace('边跨', 'OUTER').replace('中跨', 'MIDDLE').replace('outer span', 'OUTER').replace('middle span', 'MIDDLE').strip('“”" ')


def rectangle(b_mm, h_mm):
    b, h = b_mm/1000, h_mm/1000; a, t = max(b, h), min(b, h)
    return {'A': b*h, 'Iy': b*h**3/12, 'Iz': h*b**3/12,
            'J': a*t**3*(1/3-.21*t/a*(1-t**4/(12*a**4)))}


def pressure_zones(facts, state, case, lines=None, widths=None):
    zones = facts['zones']; kind = facts['clauses']['loadKind']
    original = [(float(z['start_X_m']), float(z['end_X_m']), float(z.get(case+'_kN_m2', 0.))) for z in zones]
    if case != 'Q' or not state.get('liveRevision'): return original
    revision = state['liveRevision']; split, ratio, total = [revision[k] for k in ('splitX', 'ratio', 'total')]
    lo, hi = min(z[0] for z in original), max(z[1] for z in original)
    def area(a, b):
        if kind == 'panel-edges': return sum(max(0., min(float(p['x1_m']), b)-max(float(p['x0_m']), a))*(float(p['y1_m'])-float(p['y0_m'])) for p in facts['panels'])
        if kind == 'original-upper-strips': return sum(max(0., min(float(z['end_X_m']), b)-max(float(z['start_X_m']), a))*float(z['width_m']) for z in zones)
        return sum(max(0., min(line[-1]['x'], b)-max(line[0]['x'], a))*width for line, width in zip(lines, widths))
    expected_total = sum(area(a, b)*p for a, b, p in original)
    if not math.isclose(total, expected_total, rel_tol=1e-12, abs_tol=1e-12): raise ValueError('Public Q total contradicts its stated original loaded area')
    east = total/(ratio*area(lo, split)+area(split, hi))
    return [(lo, split, east*ratio), (split, hi, east)]


def panel_value(panel, x, pressure):
    a, b, y0, y1 = [float(panel[k]) for k in ('x0_m', 'x1_m', 'y0_m', 'y1_m')]
    L, B = b-a, y1-y0
    if not L > 0 or not B > 0 or max(L, B)/min(L, B) >= 2: raise ValueError('Public panel is outside the unambiguous two-way range')
    if panel['system'] != 'two-way-45' or int(panel['external_edges']) != 3: raise ValueError('Public panel bearing/action choice differs')
    return pressure*min(max(0., x-a), max(0., b-x), B/2)


def action_checks(facts, actual, role, state=None, transfers=None):
    """Check every primitive force and line-load interval against public givens."""
    state = state or {}; c = facts['clauses']; project = facts['task']['kind'] == 'project'
    for key in ('linearElastic', 'globalZUp', 'noPanelStiffness', 'externalGravity'):
        if not c.get(key): raise ValueError('Unparsed public engineering choice: '+key)
    if c.get('memberGravity') != 'D': raise ValueError('Member self-weight case was not parsed')
    required_axes = ['referenceCrossMember', 'positiveRotation'] if actual['coordinate_system']['dimension'] == '3d' else ['planarAxis2Y']
    if any(not c.get(key) for key in required_axes): raise ValueError('Applicable local-axis direction was not parsed')
    if actual['load_combinations'] != c['combinations']: raise ValueError('Actual combinations differ from the public coefficients')
    if any(actual.get('analysis_control', {}).get(k, False) for k in ('self_weight', 'p_delta', 'rigid_offsets', 'construction_stage', 'rigid_floor')): raise ValueError('Actual automatic/structural control contradicts the issued idealization')
    ns = {n['id']: n for n in actual['nodes']}; es = {e['id']: e for e in actual['elements']}
    secs = {s['id']: s for s in actual['sections']}; mats = {m['id']: m for m in actual['materials']}
    g = c['gravity']; lengths = {eid: math.dist([ns[e['nodes'][0]][k] for k in 'xyz'], [ns[e['nodes'][1]][k] for k in 'xyz']) for eid, e in es.items()}
    nodal = {name: {n: dict.fromkeys(('fx', 'fy', 'fz', 'mx', 'my', 'mz'), 0.) for n in ns} for name in ('D', 'Q', 'W')}
    expected = deepcopy(nodal); distributed = {name: {e: [] for e in es} for name in nodal}; hits = []; checks = 0
    def check(a, b, where):
        nonlocal checks
        checks += 1
        if not math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-12): hits.append({'field': where, 'actual': a, 'publicExpected': b})
    def add(case, nid, **values):
        for k, v in values.items(): expected[case][nid][k] += v
    for case in actual['load_cases']:
        for load in case['loads']:
            if load['type'] == 'nodal':
                for k in nodal[case['id']][load['node']]: nodal[case['id']][load['node']][k] += load.get(k, 0.)
            elif load['type'] == 'distributed':
                L = lengths[load['element']]
                points = [(p['position']*L, [p.get(k, 0.) for k in ('wx', 'wy', 'wz')]) for p in load['points']] if load.get('points') else [(load.get('start', 0.), [load.get(k, 0.) for k in ('wx', 'wy', 'wz')]), (load.get('end', L), [load.get(k, 0.) for k in ('wx', 'wy', 'wz')])]
                points[0] = (load.get('start', 0.), points[0][1]); points[-1] = (load.get('end', L), points[-1][1])
                distributed[case['id']][load['element']].extend(zip(points, points[1:]))
            else: raise ValueError('Unsupported issued action: '+load['type'])
    gravity = {}
    for eid, e in es.items():
        q = mats[e['material']]['rho']*secs[e['section']]['properties']['A']*g/1000
        gravity[eid] = q
        if e['type'] in ('truss', 'brace'):
            for nid in e['nodes']: add('D', nid, fz=-q*lengths[eid]/2)
    highest = {}
    for n in ns.values():
        key = (round(n['x'], 8), round(n['y'], 8))
        if key not in highest or n['z'] > highest[key]['z']: highest[key] = n
    lines = [sorted([n for key, n in highest.items() if key[1] == y], key=lambda n: n['x']) for y in sorted({key[1] for key in highest})]
    lines = [line for line in lines if len(line) > 1]
    if len(lines) == 1: widths = [c.get('stripWidth', 0.)]
    elif lines:
        ys = [line[0]['y'] for line in lines]; edges = [c.get('planEdgesY', [0, 0])[0], *[(a+b)/2 for a, b in zip(ys, ys[1:])], c.get('planEdgesY', [0, 0])[1]]
        widths = [b-a for a, b in zip(edges, edges[1:])]
    else: widths = []
    has_external = not project or role == 'upper'; kind = c['loadKind']
    if has_external and kind == 'lumped-strips':
        for line, width in zip(lines, widths):
            for a, b in zip(line, line[1:]):
                dx, dz = b['x']-a['x'], b['z']-a['z']
                for case in ('D', 'Q', 'W'):
                    for z0, z1, p in pressure_zones(facts, state, case, lines, widths):
                        lo, hi = max(a['x'], z0), min(b['x'], z1)
                        if hi-lo <= 1e-10: continue
                        share = ((hi-a['x'])**2-(lo-a['x'])**2)/(2*dx)
                        for n, weight in [(a, hi-lo-share), (b, share)]:
                            q = p*width*weight
                            add(case, n['id'], **({'fx': -q*dz/dx, 'fz': q} if case == 'W' else {'fz': -q}))
    if not project:
        roofs = [n for line in lines for n in line]; top_z = max(n['z'] for n in roofs)
        top = {n['id'] for n in roofs if abs(n['z']-top_z) < 1e-9}; action = c['horizontal']
        for nid in top: add('W', nid, fx=action['Fx']/len(top), fy=action['Fy']/len(top))
    elif role == 'primary':
        action = c['equipment']; targets = sorted([ns[r['primary_node']] for r in facts['interfaces']], key=lambda n: n['x']); x = action['x']
        a, b = next((a, b) for a, b in zip(targets, targets[1:]) if a['x'] <= x <= b['x'])
        for n, factor in [(a, (b['x']-x)/(b['x']-a['x'])), (b, (x-a['x'])/(b['x']-a['x']))]: add('W', n['id'], fx=factor*action['Fx'], fy=factor*action['Fy'])
        for block in transfers or []:
            for r in block['values']: add(block['selection']['id'], r['primaryJoint'], fx=-r['fx'], fz=-r['fz'])
    if state.get('addedDeadEquipment', {}).get('role') == role:
        row = state['addedDeadEquipment']; add('D', row['node'], fz=-row['weightKN'])
    for case in nodal:
        for nid in ns:
            for component in nodal[case][nid]: check(nodal[case][nid][component], expected[case][nid][component], case+'.'+nid+'.'+component)
    panels_by_member = {}
    for p in facts['panels'] if has_external and kind == 'panel-edges' else []:
        a, b = [ns[p[k]] for k in ('i_node', 'j_node')]
        for key, actual_value in [('x0_m', a['x']), ('x1_m', b['x']), ('y0_m', a['y']), ('z_m', a['z'])]: check(actual_value, float(p[key]), 'panel-boundary.'+p['panel']+'.'+key)
        for eid in p['members'].split(): panels_by_member.setdefault(eid, []).append(p)
    for eid, e in es.items():
        a, b = [ns[n] for n in e['nodes']]; L = lengths[eid]
        for case in distributed:
            pieces = distributed[case][eid]; cuts = {0., L, *[x for piece in pieces for x, _ in piece]}
            if has_external and kind in ('panel-edges', 'original-upper-strips'):
                for z0, z1, _ in pressure_zones(facts, state, case, lines, widths):
                    if b['x'] != a['x']:
                        cuts.update((x-a['x'])/(b['x']-a['x'])*L for x in (z0, z1) if min(a['x'], b['x']) < x < max(a['x'], b['x']))
                for p in panels_by_member.get(eid, []):
                    x0, x1, y0, y1 = [float(p[k]) for k in ('x0_m', 'x1_m', 'y0_m', 'y1_m')]
                    for x in (x0+(y1-y0)/2, x1-(y1-y0)/2):
                        if min(a['x'], b['x']) < x < max(a['x'], b['x']): cuts.add((x-a['x'])/(b['x']-a['x'])*L)
            cuts = sorted(cuts)
            for lo, hi in zip(cuts, cuts[1:]):
                if hi-lo < 1e-10: continue
                # Two interior stations certify each linear interval, including
                # jump sides. No authoring partition or load order is assumed.
                for t in (1/3, 2/3):
                    s = lo+t*(hi-lo); x = a['x']+(b['x']-a['x'])*s/L
                    actual_q = [sum(qa[i]+(qb[i]-qa[i])*(s-u)/(v-u) for (u, qa), (v, qb) in pieces if u < s < v) for i in range(3)]
                    expect_q = [0., 0., -gravity[eid] if case == 'D' and e['type'] not in ('truss', 'brace') else 0.]
                    if has_external and kind == 'panel-edges':
                        for p in panels_by_member.get(eid, []):
                            pressure = next((p0 for z0, z1, p0 in pressure_zones(facts, state, case, lines, widths) if z0 < x < z1), 0.)
                            if case == 'D': pressure = float(p['thickness_mm'])/1000*float(p['unit_weight_kN_m3'])+float(p['finish_kN_m2'])
                            expect_q[2] += (1 if case == 'W' else -1)*panel_value(p, x, pressure)
                    elif has_external and kind == 'original-upper-strips':
                        width = next((float(z['width_m']) for z in facts['zones'] if float(z['start_X_m']) < x < float(z['end_X_m'])), 0.)
                        p = next((p for z0, z1, p in pressure_zones(facts, state, case, lines, widths) if z0 < x < z1), 0.)
                        if case == 'W': expect_q[0] -= p*width*(b['z']-a['z'])/L; expect_q[2] += p*width*(b['x']-a['x'])/L
                        else: expect_q[2] -= p*width*(b['x']-a['x'])/L
                    for i, component in enumerate(('wx', 'wy', 'wz')): check(actual_q[i], expect_q[i], case+'.'+eid+'.'+component+'@'+str(s))
    return {'checks': checks, 'hits': hits}


def mass_checks(facts, actual):
    c = facts['clauses']
    if c.get('massLumping') != 'force-first-moment' or c.get('massDirections') != ['x']: raise ValueError('Public mass choice was not parsed')
    if actual.get('analysis_control', {}).get('mass_source') != 'nodal' or actual.get('analysis_control', {}).get('mass_directions') != ['x']: raise ValueError('Actual mass control contradicts the public nodal X-only choice')
    ns = {n['id']: n for n in actual['nodes']}; es = {e['id']: e for e in actual['elements']}; masses = dict.fromkeys(ns, 0.)
    for case in actual['load_cases']:
        if case['id'] not in ('D', 'Q'): continue
        factor = 1. if case['id'] == 'D' else c['massCoefficient']
        for load in case['loads']:
            if load['type'] == 'nodal': masses[load['node']] -= factor*load.get('fz', 0.)/c['gravity']; continue
            e = es[load['element']]; L = math.dist([ns[e['nodes'][0]][k] for k in 'xyz'], [ns[e['nodes'][1]][k] for k in 'xyz'])
            profile = [(p['position']*L, -p.get('wz', 0)) for p in load['points']] if load.get('points') else [(load.get('start', 0.), -load.get('wz', 0)), (load.get('end', L), -load.get('wz', 0))]
            force = first = 0.
            for (a, qa), (b, qb) in zip(profile, profile[1:]): force += (b-a)*(qa+qb)/2; first += (b-a)*(qa*(2*a+b)+qb*(a+2*b))/6
            masses[e['nodes'][0]] += factor*(force-first/L)/c['gravity']; masses[e['nodes'][1]] += factor*first/L/c['gravity']
    hits = []
    for nid, n in ns.items():
        expected = masses[nid] if not n['restraints'][0] else 0.
        if not math.isclose(n.get('mass', 0.), expected, rel_tol=1e-12, abs_tol=1e-12): hits.append({'node': nid, 'actual': n.get('mass', 0.), 'publicExpected': expected})
    return {'checks': len(ns), 'hits': hits}

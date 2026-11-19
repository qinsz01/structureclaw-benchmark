"""v3.6 project metrics retain both section bending axes after member roll."""
"""Serviceability definitions shared by authoring, never by public parsing.

Each checking point names its span and its two chord endpoints. This is a
discrete, issued checking-point specification, independent of solver mesh IDs.
"""
import math


def response(model, read, specification):
    """Return all signed checking values for one selection."""
    nodes = {n['id']: n for n in model['nodes']}
    elements = {e['id']: e for e in model['elements']}
    sections = {s['id']: s for s in model['sections']}
    rows = []
    if specification['kind'] == 'relative-deflection':
        for span in specification['spans']:
            a, b = [nodes[n] for n in span['ends']]
            length = math.dist([a[k] for k in 'xyz'], [b[k] for k in 'xyz'])
            if length <= 0:
                raise ValueError('Positive chord length required')
            ua, ub = [read({'kind': 'node', 'id': n}, 'uz') for n in span['ends']]
            direction = [(b[k]-a[k])/length for k in 'xyz']
            for nid in span['points']:
                n = nodes[nid]
                t = sum((n[k]-a[k])*d for k, d in zip('xyz', direction))/length
                value = (read({'kind': 'node', 'id': nid}, 'uz')-(1-t)*ua-t*ub)/length
                rows.append({'value': value, 'unit': '1', 'scopeId': span['id'],
                             'governingJoint': nid})
    elif specification['kind'] == 'interstory-drift':
        for pair in specification['pairs']:
            a, b = [nodes[n] for n in pair['ends']]
            height = b['z']-a['z']
            if height <= 0 or abs(b['x']-a['x']) > 1e-8 or abs(b['y']-a['y']) > 1e-8:
                raise ValueError('Drift pairs must be vertically aligned, bottom first')
            delta = [read({'kind': 'node', 'id': b['id']}, c)-
                     read({'kind': 'node', 'id': a['id']}, c)
                     for c in (['ux', 'uy'] if model['coordinate_system']['dimension'] == '3d' else ['ux'])]
            rows.append({'value': math.hypot(*delta)/height, 'unit': '1',
                         'scopeId': pair['id'], 'governingJoint': b['id']})
    elif specification['kind'] == 'reference-displacement':
        L = specification['referenceLengthM']
        if not L > 0:
            raise ValueError('Positive reference length required')
        a, b = [nodes[n] for n in specification['referenceNodes']]
        for nid in specification['nodes']:
            n = nodes[nid]
            t = (n['x']-a['x'])/(b['x']-a['x']) if b['x'] != a['x'] else 0.
            components = (['ux', 'uy'] if model['coordinate_system']['dimension'] == '3d' else ['ux']) if specification['component'] == 'lateral' else ['uz']
            delta = [read({'kind': 'node', 'id': nid}, c)-(1-t)*read({'kind': 'node', 'id': a['id']}, c)
                     -t*read({'kind': 'node', 'id': b['id']}, c) for c in components]
            value = math.hypot(*delta) if specification['component'] == 'lateral' else delta[0]
            rows.append({'value': value/L, 'unit': '1', 'scopeId': 'primary-reference', 'governingJoint': nid})
    elif specification['kind'] == 'elastic-normal-stress':
        for eid in specification['members']:
            e = elements[eid]
            p = sections[e['section']]['properties']
            shape = sections[e['section']]['shape']
            width, depth = shape['B']/1000, shape['H']/1000
            a, b = [nodes[n] for n in e['nodes']]
            length = math.dist([a[k] for k in 'xyz'], [b[k] for k in 'xyz'])
            for x, side in [(0., 'right'), (length, 'left')]:
                loc = {'kind': 'member', 'id': eid, 'positionM': x, 'side': side}
                axial = abs(read(loc, 'N'))/p['A']
                bending = 0.
                if e['type'] not in ('truss', 'brace'):
                    bending = abs(read(loc, 'M2'))*depth/(2*p['Iy'])
                    bending += abs(read(loc, 'M3'))*width/(2*p['Iz'])
                rows.append({'value': (axial+bending)/1000, 'unit': 'MPa',
                             'governingMember': eid, 'positionM': x, 'side': side,
                             'component': 'elastic-normal-stress'})
    else:
        raise ValueError('Unknown engineering metric: '+specification['kind'])
    if not rows or any(not math.isfinite(r['value']) for r in rows):
        raise ValueError('Complete finite engineering checks required')
    return rows


def envelope(model, providers, specification):
    rows = [{**row, 'selection': selection} for selection, read in providers
            for row in response(model, read, specification)]
    return max(rows, key=lambda r: abs(r['value']))

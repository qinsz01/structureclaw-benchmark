"""Floor tributary polygons and exact load integrals, independent of native code.

Schema piecewise_linear positions are fractions of the *whole* member. The
independent stiffness solver instead takes metres; convert only in its copy.
"""
from copy import deepcopy
import math

G = 9.80665


def polygon_width(x, length, width, system):
    """Width carried by an edge of a rectangular panel."""
    if not (length > 0 and width > 0 and 0 <= x <= length):
        raise ValueError('Invalid panel geometry or station')
    if system == 'one-way':
        return width / 2
    if system != 'two-way-45':
        raise ValueError('Unsupported floor system')
    if not max(length, width)/min(length, width) < 2:
        raise ValueError('Two-way panels require aspect ratio below 2')
    return min(x, length-x, width/2)


def panel_profile(length, width, pressure, system, start=0., end=None):
    """(metres, kN/m), including changes in the 45-degree tributary width."""
    end = length if end is None else end
    if not (0 <= start < end <= length and math.isfinite(pressure)):
        raise ValueError('Invalid load interval or pressure')
    corners = (width/2, length-width/2) if width < length else (length/2,)
    cuts = sorted({start, end, *([x for x in corners
                                if start < x < end] if system == 'two-way-45' else [])})
    return [(x, pressure*polygon_width(x, length, width, system)) for x in cuts]


def integrals(profile):
    """Exact resultant and first moment about member i end."""
    force = moment = 0.
    for (a, qa), (b, qb) in zip(profile, profile[1:]):
        if not b > a:
            raise ValueError('Increasing profile stations required')
        force += (b-a)*(qa+qb)/2
        moment += (b-a)*(qa*(2*a+b)+qb*(a+2*b))/6
    return force, moment


def schema_load(element, length, profile, component='wz', sign=-1.):
    if component not in ('wx', 'wy', 'wz'):
        raise ValueError('Invalid global component')
    if not profile or any(not (0 <= x <= length and math.isfinite(q)) for x, q in profile):
        raise ValueError('Invalid load profile')
    integrals(profile)
    return {'type': 'distributed', 'element': element, 'reference_frame': 'global',
            'distribution': 'piecewise_linear', 'start': profile[0][0], 'end': profile[-1][0],
            'points': [{'position': x/length, component: sign*q} for x, q in profile]}


def independent_model(model):
    """Adapt units, not physics; never mutate a schema/native model."""
    result = deepcopy(model)
    ns = {n['id']: n for n in result['nodes']}
    lengths = {e['id']: math.dist([ns[e['nodes'][0]][k] for k in 'xyz'],
                                [ns[e['nodes'][1]][k] for k in 'xyz'])
               for e in result['elements']}
    for n in result['nodes']:
        n.pop('story', None)
    for case in result['load_cases']:
        for load in case['loads']:
            if load.get('distribution') == 'piecewise_linear':
                for point in load['points']:
                    point['position'] *= lengths[load['element']]
                # Schema endpoints are metres; fraction multiplication can
                # differ by one ULP. Preserve the declared endpoint exactly in
                # the independent kernel's metre-only carrier.
                for index, key, default in [(0, 'start', 0.), (-1, 'end', lengths[load['element']])]:
                    endpoint = load.get(key, default)
                    if abs(load['points'][index]['position']-endpoint) > 1e-10*max(1., lengths[load['element']]):
                        raise ValueError('Piecewise endpoint conflicts with its declared interval')
                    load['points'][index]['position'] = endpoint
    return result


def gravity_masses(model, live_factor=.5):
    """Lumped mass using force/first-moment tributaries; tonnes, X only.

The author must state this lumping choice publicly. Fixed-X nodes retain their
load tributary but do not participate in base-excitation inertia.
"""
    if not 0 <= live_factor <= 1:
        raise ValueError('Invalid live-load combination value coefficient')
    ns = {n['id']: n for n in model['nodes']}
    es = {e['id']: e for e in model['elements']}
    mass = dict.fromkeys(ns, 0.)
    for case in model['load_cases']:
        if case['id'] not in ('D', 'Q'):
            continue
        factor = 1. if case['id'] == 'D' else live_factor
        for load in case['loads']:
            if load['type'] == 'nodal':
                mass[load['node']] -= factor*load.get('fz', 0)/G
            elif load['type'] == 'distributed':
                e = es[load['element']]
                length = math.dist([ns[e['nodes'][0]][k] for k in 'xyz'],
                                   [ns[e['nodes'][1]][k] for k in 'xyz'])
                if load.get('reference_frame', 'global') != 'global':
                    raise ValueError('Mass source requires global gravity components')
                if load.get('distribution') == 'piecewise_linear':
                    profile = [(p['position']*length, -p.get('wz', 0)) for p in load['points']]
                else:
                    profile = [(load.get('start', 0), -load.get('wz', 0)),
                               (load.get('end', length), -load.get('wz', 0))]
                force, moment = integrals(profile)
                mass[e['nodes'][0]] += factor*(force-moment/length)/G
                mass[e['nodes'][1]] += factor*moment/length/G
            else:
                raise ValueError('Unsupported gravity load type')
    if any(v < -1e-10 for v in mass.values()):
        raise ValueError('Negative gravity tributary mass')
    return {nid: max(0., value) for nid, value in mass.items() if not ns[nid]['restraints'][0]}

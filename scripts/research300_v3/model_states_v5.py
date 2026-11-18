"""Lossless, transparent JSON model-state differences for private references."""
from copy import deepcopy
import json
import math


def differences(base, target, path=()):
    if isinstance(base, dict) and isinstance(target, dict) and list(base) == list(target):
        return [change for key in base for change in differences(base[key], target[key], (*path, key))]
    if isinstance(base, list) and isinstance(target, list) and len(base) == len(target):
        return [change for i, (a, b) in enumerate(zip(base, target)) for change in differences(a, b, (*path, i))]
    same = type(base) is type(target) and base == target
    if same and isinstance(base, float) and base == 0:
        same = math.copysign(1., base) == math.copysign(1., target)
    return [] if same else [[list(path), deepcopy(target)]]


def apply(base, changes):
    result = deepcopy(base)
    for path, value in changes:
        if not path:
            result = deepcopy(value)
            continue
        parent = result
        for key in path[:-1]:
            parent = parent[key]
        parent[path[-1]] = deepcopy(value)
    return result


def compact(ref):
    if 'modelBases' in ref:
        return ref
    ref['modelBases'] = deepcopy(ref['truths'][0]['models'])
    for truth in ref['truths']:
        models = truth.pop('models')
        truth['modelChanges'] = {role: differences(ref['modelBases'][role], model) for role, model in models.items()}
        restored = materialize(ref, truth)
        # Include signed zero, int/float spelling, ordering and every field.
        if json.dumps(restored, ensure_ascii=False, allow_nan=False) != json.dumps(models, ensure_ascii=False, allow_nan=False):
            raise ValueError('Model-state encoding is not lossless')
    return ref


def materialize(ref, truth):
    if 'models' in truth:
        return deepcopy(truth['models'])
    return {role: apply(ref['modelBases'][role], changes) for role, changes in truth['modelChanges'].items()}

"""Explicit new hypothetical segment; never bridge the missing November 27 signal."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path

import strategy_forward_evidence as frozen
from live_signal_snapshot import atomic_write_json

START='2026-11-30'


def publish(directory,events,now=None):
    now=now or datetime.now(timezone.utc)
    root=Path(directory);out=root/'strategy_shadow_segments'/START
    out.mkdir(parents=True,exist_ok=True)
    # Isolated module namespace: no changes to the original calculator or policy.
    spec=importlib.util.spec_from_file_location('_separate_shadow_segment',frozen.__file__)
    calculator=importlib.util.module_from_spec(spec);spec.loader.exec_module(calculator)
    calculator.BASE_POLICY=deepcopy(frozen.BASE_POLICY)
    calculator.BASE_POLICY.update(anchor_session=START,
        seed='new normalized segment: anchor canonical target fractions at 100; no anchor entry cost; not actual holdings')
    selected=deepcopy({d:e for d,e in events.items() if d>=START})
    if START not in selected:raise ValueError('New segment anchor missing')
    selected[START][0]['record']['actual_after']=selected[START][1]['target']['weights']
    manifest={'schema':'separate-shadow-segment/v1','start_date':START,
        'old_segment':'../../strategy_shadow.jsonl','missing_session':'2026-11-27',
        'no_return_calculated_across_gap':True,'not_linked_to_old_index':True,
        'anchor_assumption':calculator.BASE_POLICY['seed'],
        'calculator_sha256':hashlib.sha256(Path(frozen.__file__).read_bytes()).hexdigest(),
        'adapter_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    path=out/'segment.json'
    if path.exists() and json.loads(path.read_text())!=manifest:raise ValueError('Segment methodology changed')
    result=calculator.publish_shadow(out,events=selected,now=now)
    atomic_write_json(path,manifest)
    method=out/'methodology';method.mkdir(exist_ok=True)
    for name,source in [('strategy_forward_evidence_v1.py',Path(frozen.__file__)),
                        ('strategy_shadow_segment_v1.py',Path(__file__))]:
        dest=method/name
        if dest.exists() and dest.read_bytes()!=source.read_bytes():raise ValueError('Segment source changed')
        if not dest.exists():dest.write_bytes(source.read_bytes())
    return result

"""Enforce the owner's finite-fixture limits without rewriting historical evidence."""
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import evaluate_force_v7


def check():
    evaluate_force_v7.verify()
    result=json.loads((HERE/'force_comparison_v7.json').read_text())
    assert result['unique_cases']==16
    for row in result['cases']:
        assert row['requested_exact'] and row['landing_exact'] and row['branch_exact']
        assert all(row['expression_field_exact'].values())
        assert row['xz_residual']<=.000031 and row['movement_position_residual']<=.000031
        assert row['y_residual']<=.000002 and not row['trans_errors']
    prior=json.loads((HERE/'comparison_v1.json').read_text())
    edges=[row for row in prior['cases'] if row['raw_path']=='private/session2/phase7k0-b-edge-v2.json']
    assert len(edges)==12
    for row in edges:
        assert row['expression_max_xz_residual']<=.000031
        assert row['event_max_xz_residual']<=.000031
        assert not row['event_mismatch_frames']
    return dict(accepted_v7_cases=16,accepted_edge_cases=12,passed=True,approval='OWNER_ACCEPTANCE_v7.md',
                live_geometry_generalization_approved=False,
                edge_evidence_file='comparison_v1.json')


if __name__=='__main__':
    print(json.dumps(check(),indent=2))

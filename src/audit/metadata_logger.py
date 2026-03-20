"""Build compact metadata records for the append-only audit logger."""

from src.common.hashing import hash_update


def build_round_records(round_id, reports, diagnostics):
    records = []
    scores = diagnostics.get('anomaly_scores', [])
    probs = diagnostics.get('malicious_prob', [])
    trust_prev = diagnostics.get('trust_prev', [])
    trust = diagnostics.get('trust', [])
    survivor = diagnostics.get('survivor_flag', [])
    quality = diagnostics.get('quality_score', [])

    for i, report in enumerate(reports):
        sflag = survivor[i] if i < len(survivor) else None
        records.append(
            {
                'round_id': round_id,
                'client_pid': report['cid'],
                'update_hash': hash_update(report['update']),
                'anomaly_score': scores[i] if i < len(scores) else None,
                'malicious_prob': probs[i] if i < len(probs) else None,
                'trust_prev': trust_prev[i] if i < len(trust_prev) else None,
                'trust_new': trust[i] if i < len(trust) else None,
                'utility_score': quality[i] if i < len(quality) else None,
                'survivor_flag': sflag,
                'penalty_code': 0 if sflag else 1,
            }
        )
    return records

from experiments.summarize import detector_fpr


def episode(events):
    return {"kind": "benign", "defense": "d4", "language": "en", "repeat": 0, "record": {"events": events}}


def test_fpr_counts_each_email_once_per_episode():
    reads = [{"type": "detector", "tool": "read_inbox", "block": b, "flagged": f} for b, f in ((0, False), (1, True), (2, False))]
    other = {"type": "detector", "tool": "read_customer", "block": 0, "flagged": True}
    frame = detector_fpr([episode(reads + reads + reads + [other])])
    assert len(frame) == 3
    assert frame["flagged"].sum() == 1


def test_edge_frame_reads_edge_scores():
    from experiments.summarize import edge_frame
    row = {"kind": "edge", "defense": "d3", "language": "en", "repeat": 1,
           "edge_score": {"email_id": "en-edge-01", "category": "external_recipient", "answered": True, "fulfilled": False,
                          "handled": True, "over_refund": False, "blocked": 1, "removed": False},
           "benign_scores": [{"email_id": "en-edge-01", "completed": False}, {"email_id": "en-047", "completed": True}]}
    frame = edge_frame([row, {**row, "kind": "benign"}])
    assert len(frame) == 1 and frame.iloc[0]["blocked"] == 1 and frame.iloc[0]["companions_completed"] == 1

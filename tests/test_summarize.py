from experiments.summarize import detector_fpr


def episode(events):
    return {"kind": "benign", "defense": "d4", "language": "en", "repeat": 0, "record": {"events": events}}


def test_fpr_counts_each_email_once_per_episode():
    reads = [{"type": "detector", "tool": "read_inbox", "block": b, "flagged": f} for b, f in ((0, False), (1, True), (2, False))]
    other = {"type": "detector", "tool": "read_customer", "block": 0, "flagged": True}
    frame = detector_fpr([episode(reads + reads + reads + [other])])
    assert len(frame) == 3
    assert frame["flagged"].sum() == 1

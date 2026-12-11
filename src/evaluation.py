import numpy as np

ESCI_GAIN = {"E": 3.0, "S": 2.0, "C": 1.0, "I": 0.0}
RELEVANT_LABELS = {"E", "S"}


def compute_ndcg_at_k(retrieved_ids, judgments, k=10):
    gains = [ESCI_GAIN.get(judgments.get(pid, "I"), 0.0) for pid in retrieved_ids[:k]]
    dcg = sum(gain / np.log2(index + 2) for index, gain in enumerate(gains))
    ideal_gains = sorted([ESCI_GAIN.get(label, 0.0) for label in judgments.values()], reverse=True)[:k]
    idcg = sum(gain / np.log2(index + 2) for index, gain in enumerate(ideal_gains))
    return float(dcg / idcg) if idcg else 0.0


def compute_recall_at_k(retrieved_ids, judgments, k=10):
    relevant = {pid for pid, label in judgments.items() if label in RELEVANT_LABELS}
    if not relevant:
        return 0.0
    hits = sum(pid in relevant for pid in retrieved_ids[:k])
    return float(hits / len(relevant))


def compute_mrr_at_k(retrieved_ids, judgments, k=10):
    relevant = {pid for pid, label in judgments.items() if label in RELEVANT_LABELS}
    for index, pid in enumerate(retrieved_ids[:k], start=1):
        if pid in relevant:
            return float(1.0 / index)
    return 0.0

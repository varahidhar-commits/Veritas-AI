import re
import numpy as np


class EvidenceVerifier:

    def __init__(self, model):

        self.model = model

    def verify(self, answer, sources):

        if (
            not sources
            or "insufficient evidence" in answer.lower()
            or "invalid citation" in answer.lower()
        ):
            return {
                "status": "Insufficient Evidence",
                "score": None,
                "citations": []
            }

        citations = sorted(
            set(re.findall(r"\[(S\d+)\]", answer))
        )

        if not citations:
            return {
                "status": "Missing Citations",
                "score": None,
                "citations": []
            }

        if any(c not in sources for c in citations):
            return {
                "status": "Invalid Citation",
                "score": None,
                "citations": citations
            }

        # Keep numbers tied to their own cited sentence. A high embedding
        # similarity alone cannot distinguish 15 days from 50 days.
        pattern = r"(?<!\w)[+-]?\d+(?:[.,]\d+)*%?(?!\w)"
        normalized = re.sub(r"([.!?])\s+((?:\[S\d+\][ \t]*)+)", r" \2\1 ", answer)
        for claim in re.split(r"(?<=[.!?])\s+|\n+", normalized):
            refs = re.findall(r"\[(S\d+)\]", claim)
            plain = re.sub(r"\[S\d+\]", "", claim)
            numbers = set(re.findall(pattern, plain))
            if not numbers:
                continue
            support = " ".join(sources[key]["text"] for key in refs)
            if not numbers.issubset(set(re.findall(pattern, support))):
                return {
                    "status": "Unverified number or missing local citation",
                    "score": None,
                    "citations": citations
                }

        clean_answer = re.sub(
            r"\[S\d+\]", "", answer
        ).strip()

        evidence = [
            sources[c]["text"]
            for c in citations
        ]

        vectors = list(
            self.model.embed(
                [clean_answer] + evidence,
                batch_size=8
            )
        )

        answer_vector = vectors[0]

        scores = []

        for vector in vectors[1:]:

            denominator = (
                np.linalg.norm(answer_vector)
                * np.linalg.norm(vector)
            )

            similarity = (
                np.dot(answer_vector, vector)
                / denominator
                if denominator else 0.0
            )

            scores.append(float(similarity))

        support_score = max(scores)

        if support_score >= 0.75:
            status = "High Semantic Similarity"

        elif support_score >= 0.50:
            status = "Manual Review Recommended"

        else:
            status = "Low Semantic Similarity"

        return {
            "status": status,
            "score": round(support_score, 4),
            "citations": citations
        }
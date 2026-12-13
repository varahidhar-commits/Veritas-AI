import numpy as np


def cosine_similarity(vector_a, vector_b):

    dot_product = np.dot(vector_a, vector_b)

    magnitude_a = np.linalg.norm(vector_a)

    magnitude_b = np.linalg.norm(vector_b)

    if magnitude_a == 0 or magnitude_b == 0:
        return 0.0

    similarity = dot_product / (magnitude_a * magnitude_b)

    return float(similarity)


if __name__ == "__main__":

    vector_a = np.array([1, 2, 3])

    vector_b = np.array([2, 4, 6])

    vector_c = np.array([3, 2, 1])

    print("A vs B:", cosine_similarity(vector_a, vector_b))

    print("A vs C:", cosine_similarity(vector_a, vector_c))
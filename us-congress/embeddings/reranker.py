from threading import Lock

RERANK_MODEL_NAME = "cross-encoder/ms-marco-MiniLM-L-6-v2"


class Reranker:
    _model = None
    _model_lock = Lock()

    @classmethod
    def _get_model(cls):
        if cls._model is None:
            with cls._model_lock:
                if cls._model is None:
                    from sentence_transformers import CrossEncoder

                    cls._model = CrossEncoder(RERANK_MODEL_NAME)
        return cls._model

    @classmethod
    def rank(cls, query, rows):
        if not rows:
            return []

        model = cls._get_model()
        pairs = [(query, row.content) for row in rows]
        scores = model.predict(pairs, batch_size=32, show_progress_bar=False)
        return sorted(zip(rows, scores), key=lambda item: item[1], reverse=True)
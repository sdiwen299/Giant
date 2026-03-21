#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""
# @Time : 2024/5/29 19:13
# @Author : one_jay
# @Description: RAG Embedding Model
"""

from typing import List
import numpy as np


class BaseEmbeddings:
    """Base class for embeddings"""

    def __init__(self, model_path: str, is_local: bool):
        self.model_path = model_path
        self.is_local = is_local

    def get_text_embedding(self, text: str) -> List[float]:
        raise NotImplementedError

    @classmethod
    def cosine_similarity(cls, vector1: List[float], vector2: List[float]) -> float:
        """calculate cosine similarity between two vectors"""
        dot_product = np.dot(vector1, vector2)
        magnitude = np.linalg.norm(vector1) * np.linalg.norm(vector2)
        if not magnitude:
            return 0
        return float(dot_product / magnitude)


class JinaEmbedding(BaseEmbeddings):
    """class for Jina embeddings"""

    def __init__(self, model_path: str = '/root/data/onejay/model/jina/jina-embeddings-v2-base-zh', is_local: bool = True):
        super().__init__(model_path, is_local)
        self._model = self.load_model()

    def get_text_embedding(self, text: str) -> List[float]:
        """embedding text to vector"""
        return self._model.encode([text])[0].tolist()

    def load_model(self):
        from transformers import AutoModel
        model = AutoModel.from_pretrained(self.model_path, trust_remote_code=True,
                                          device_map='auto')
        return model

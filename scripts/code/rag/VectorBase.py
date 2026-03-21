#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""
# @Time : 2024/5/29 19:13
# @Author : one_jay
# @Description: embedding vector database for retrieval of bug report
"""

import os
from typing import List
import json
from Embeddings import BaseEmbeddings
import numpy as np


class VectorStore:
    """document chunks and vector util"""

    def __init__(self, embedding_model: BaseEmbeddings,
                 vector_store_path: str = '/root/data/onejay/Defects4J/vector_store'):
        self.embedding_model = embedding_model
        self.vector_store_path = vector_store_path
        self.chunks = dict()
        self.vectors = dict()

    def embedding_and_save_vector_store(self, chunks: dict, use_comments: bool):
        """save embedded document vectors to database"""
        # embedding documents chunks to vectors
        self.chunks = chunks
        for project, chunk in chunks.items():
            self.vectors[project] = [self.embedding_model.get_text_embedding(chunk_item) for chunk_item in chunk]

        # save document chunks and document vectors
        if not os.path.exists(self.vector_store_path):
            os.makedirs(self.vector_store_path)
        with open(f"{self.vector_store_path}/chunks_use_comments_{use_comments}.json", 'w', encoding='utf-8') as f:
            json.dump(self.chunks, f, ensure_ascii=False, indent=4)
        with open(f"{self.vector_store_path}/vectors_use_comments_{use_comments}.json", 'w', encoding='utf-8') as f:
            json.dump(self.vectors, f, ensure_ascii=False, indent=4)

    def load_vector_store(self, use_comments: bool):
        """load document vectors from database"""
        with open(f"{self.vector_store_path}/vectors_use_comments_{use_comments}.json", 'r', encoding='utf-8') as f:
            self.vectors = json.load(f)
        with open(f"{self.vector_store_path}/chunks_use_comments_{use_comments}.json", 'r', encoding='utf-8') as f:
            self.chunks = json.load(f)

    def query_relative_chunks_use_rag(self, query_text: str, project: str, top_k: int = 1) -> List[str]:
        """query most relevant documents using base rage mode"""
        query_vector = self.embedding_model.get_text_embedding(query_text)
        if self.vectors.__len__() != 0:
            top_k_chunks = []
            relative_chunks = [self.embedding_model.cosine_similarity(query_vector, vector)
                               for vector in self.vectors[project]]

            # 筛选出相似度大于0.5的索引
            filtered_indices = [i for i, score in enumerate(relative_chunks) if score > 0.5]
            if len(filtered_indices) < 2:
                return top_k_chunks

            # 根据相似度对筛选后的索引排序
            sorted_filtered_indices = sorted(filtered_indices, key=lambda i: relative_chunks[i], reverse=True)
            if len(sorted_filtered_indices) > top_k:
                top_k_indices = sorted_filtered_indices[1:top_k+1]
            else:
                top_k_indices = sorted_filtered_indices[1:]
            top_k_chunks = [self.chunks[project][i] for i in top_k_indices]

            return top_k_chunks

            # # array.argsort() 输出排序后的数组中每个元素在原始数组中的索引下标
            # return np.array(self.chunks[project])[relative_chunks.argsort()[-top_k - 1:-1][::-1]].tolist()
        else:
            raise RuntimeError("not load chunks and vector database")

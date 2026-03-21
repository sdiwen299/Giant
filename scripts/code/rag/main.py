#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""
# @Time : 2024/5/29 19:13
# @Author : one_jay
# @Description: Example to how to use rag
"""

import argparse
import copy
import json
import os
import re
from typing import List

import torch.cuda.memory
from tqdm import tqdm

from VectorBase import VectorStore
from utils import File2Chunks
from LLMs import ChatModel
from prompt import PROMPT_TEMPLATE, SYSTEM_TEMPLATE, OPTIMAL_PROMPT_TEMPLATE, ADVANCED_TEMPLATE, MANUAL_TEXT
from Embeddings import JinaEmbedding


def parse_arguments():
    """解析参数"""
    parser = argparse.ArgumentParser()
    parser.add_argument('--chat_model_path', default='/Se-jiwangjie/prompt/models/llama3-8b-instruct')
    parser.add_argument('--embedding_model_path', default='/Se-jiwangjie/chatglm/jina/jina-embeddings-v2-base-zh')
    parser.add_argument('--documents_path', default='/Se-jiwangjie/rag_report/data/defects4j/bug_report')
    parser.add_argument('--reports_path', default='/Se-jiwangjie/rag_report/data/defects4j/bug_report')
    parser.add_argument('--generate_result_path', default='/Se-jiwangjie/rag_report/data/defects4j/gen_test')
    parser.add_argument('--vector_store_path', default='/Se-jiwangjie/rag_report/results/defects4j/vector_store')
    parser.add_argument('--chat_type', default=True, help="True为chat模式，False为QA模式")
    parser.add_argument('--use_comments', default=False)
    parser.add_argument('--use_history', default=False)
    parser.add_argument('--max_length', default=512, help="chat model generate response text max length")
    parser.add_argument('--rag_mode', default=1)
    parser.add_argument('--execute_round', default=5)
    parser.add_argument('--top_k', default=1)
    parser.add_argument('--device', default='cuda')

    arguments = parser.parse_args()

    return arguments


def build_or_load_vector_store(args):
    """build vector database if not exist else load exist vector database"""
    embedding = JinaEmbedding(args.embedding_model_path)
    vector_store = VectorStore(embedding_model=embedding, vector_store_path=args.vector_store_path)
    # check vector database path whether exist
    if (not os.path.exists(args.vector_store_path) or not
    os.path.exists(os.path.join(args.vector_store_path, f'chunks_use_comments_{args.use_comments}.json'))):

        # build vector database form document relative with bug
        args.logger.warning("**** build vector database ****")
        file2chunk = File2Chunks(data_path=args.documents_path, use_comments=args.use_comments)
        vector_store.embedding_and_save_vector_store(chunks=file2chunk.chunk_list, use_comments=args.use_comments)
    else:
        # load vector database to retrieval relative document
        args.logger.warning("**** load vector database ****")
        vector_store.load_vector_store(use_comments=args.use_comments)

    return vector_store


def optimize_query_before_retrieval(query_text: str, args) -> str:
    """optimize query before retrieval relative chunks"""
    # system_prompt = SYSTEM_TEMPLATE['BEFORE_RAG_TEMPLATE'].strip()
    # # get reformulated query from llm
    # prompt_template = copy.deepcopy(OPTIMAL_PROMPT_TEMPLATE)
    # prompt_template[0]['content'] = prompt_template[0]['content'].replace("{{system_prompt}}", system_prompt)
    # prompt_template[1]['content'] = prompt_template[1]['content'].replace("{{question}}", query_text.strip())
    # prompt_text, _ = args.chat_model.chat(prompt_template, history=[], use_history=args.use_history)
    #
    # try:
    #     prompt_text = prompt_text.split("condense bug report")[1].strip()
    # except IndexError:
    #     pass

    return query_text


def optimize_query_after_retrieval(query_text: str, relative_chunks: List[str], args) -> str:
    """optimize query after retrieval relative chunks"""
    # most similarity chunks should place into prompt text began or end
    relative_chunks.reverse()
    # build prompt for llm to reformulate query
    prompt_template = copy.deepcopy(OPTIMAL_PROMPT_TEMPLATE)
    system_prompt = SYSTEM_TEMPLATE['AFTER_RAG_TEMPLATE'].strip()
    query_text = merge_query_and_chunks(query_text, relative_chunks, args).strip()
    prompt_template[0]['content'] = prompt_template[0]['content'].replace("{{system_prompt}}", system_prompt)
    prompt_template[1]['content'] = prompt_template[1]['content'].replace("{{question}}", query_text)
    # # get reformulated query from llm
    prompt_text, _ = args.chat_model.chat(prompt_template, history=[], use_history=args.use_history)

    return prompt_text.strip()


def load_bug_reports(report_path: str) -> List[dict]:
    """load bug report from report path"""
    with open('./invalid_bug_reports.json', 'r', encoding='utf-8') as f:
        invalid_bug_report_list = json.load(f)
    report_list = []
    for file in os.listdir(report_path):
        if file.endswith('.json') and file.split('.')[0].replace('-', '_') in invalid_bug_report_list:
            with open(os.path.join(report_path, file), 'r', encoding='utf-8') as f:
                report_list.append(json.load(f))
    return report_list


def merge_query_and_chunks(query_text: str, relative_chunks: List, args) -> str:
    """merge query and relative chunks"""
    prompt = "# Context:\n"
    for idx, chunk in enumerate(relative_chunks):
        # convert report to json format
        chunk = eval(chunk)
        if args.use_comments:
            prompt += (
                f"## Similar bug report {idx + 1}\n### title\n{chunk['title']}\n### description\n{chunk['description']}"
                f"\n### comments\n{chunk['comments']}"
            )
        else:
            prompt += f"## Similar bug report {idx + 1}\n### title\n{chunk['title']}\n### description\n{chunk['description']}\n"
    prompt += "\n# user provided bug report:\n{}\n".format(query_text)
    return prompt

    # prompt_text = "# bug report:\n{}\n\n# Context:\n".format(query_text)
    # for idx, chunk in enumerate(relative_chunks):
    #     # convert report to json format
    #     matches = re.compile(r'##\s*(.+?):\n(.*?)(?=(?:\n##)|\Z)', re.DOTALL).finditer(chunk)
    #     data = {}
    #     for match in matches:
    #         data[match.group(1).strip()] = match.group(2).strip()
    #     if data.get('comments', None) is not None and data.get('comments').strip() != "":
    #         prompt_text += (
    #             f"## bug report {idx + 1}\n### title\n{data['title']}\n### description\n{data['description']}"
    #             f"\n### comments\n{data['comments']}")
    #     else:
    #         prompt_text += f"## bug report {idx}\n### title\n{data['title']}\n###description\n{data['description']}\n"
    #
    # return prompt_text.strip()


def build_prompt(query: str, bug_report: dict, rag_mode: int) -> List:
    """build base prompt for llm"""
    if rag_mode == 0 or rag_mode == -1:
        system_prompt = SYSTEM_TEMPLATE['BASE_TEMPLATE']
    elif rag_mode == 1:
        system_prompt = SYSTEM_TEMPLATE['NAIVE_RAG_TEMPLATE']
    elif rag_mode == 2:
        system_prompt = SYSTEM_TEMPLATE['ADVANCED_RAG_TEMPLATE']
    else:
        raise ValueError('rag_mode must be int [0, 1, 2]')

    prompt_template = copy.deepcopy(ADVANCED_TEMPLATE)
    prompt_template[0]['content'] = prompt_template[0]['content'].replace("{{system_prompt}}", system_prompt.strip())
    prompt_template[1]['content'] = prompt_template[1]['content'].replace(
        "{{question}}", MANUAL_TEXT+query.strip()).replace("{{title}}", bug_report['title'].strip()).replace(
        "{{bugId}}", bug_report['bug_id'].replace("-", "").strip()
    )

    return prompt_template


def extract_test_code(text):
    # 计算反引号的数量
    backticks_count = text.count('```')
    # 如果含有1个反引号，提取```之前的所有内容
    if backticks_count == 1:
        return text.split('```')[0].strip()
    # 如果含有超过1个反引号，提取第一个和第二个之间的所有文本内容
    elif backticks_count > 1:
        first_backtick = text.find('```java')
        second_backtick = text.find('```', first_backtick + 7)
        if second_backtick != -1:
            return text[first_backtick + 7:second_backtick].strip()
    # 如果不含反引号或者不符合条件，则返回空字符串
    return ""


def post_process_and_save(response: str, bug_id: str, args) -> None:
    """post process and save response"""
    prompt_base_result_path = os.path.join(args.base_response_path, '{}_rag_mode_{}_top_{}_round_{}.txt'.format(
        bug_id, args.rag_mode, args.top_k, args.round_index))
    with open(prompt_base_result_path, 'w', encoding='utf-8') as f:
        f.write(response)

    # pick up test method code
    response = extract_test_code(response)
    if response == "":
        args.logger.warning("response not contain test method ...")
    # save result to file
    prompt_result_path = os.path.join(args.generate_result_path, '{}_rag_mode_{}_top_{}_round_{}.txt'.format(
        bug_id, args.rag_mode, args.top_k, args.round_index))
    with open(prompt_result_path, 'w', encoding='utf-8') as f:
        f.write(response)


def process_bug_report(report: dict, args) -> str:
    """process raw query bug report"""
    report = eval(File2Chunks.get_json_chunk_and_process(report, args.use_comments))
    if args.use_comments:
        return "# {}\n## description\n{}\n## comments\n{}".format(report['title'], report['description'],
                                                                          report['comments'])
    else:
        return "# {}\n## description\n{}".format(report['title'], report['description'])


def run_to_gen():
    """run to generate"""
    args = parse_arguments()
    # build vector database if not exist else load exist vector database
    vector_store = build_or_load_vector_store(args)

    # load chat model from model path
    args.chat_model = ChatModel(args.chat_model_path, args.device, args.max_length)

    # build generated test save path
    args.generate_result_path = os.path.join(args.generate_result_path, 'rag_mode_{}'.format(args.rag_mode))
    if not os.path.exists(args.generate_result_path):
        os.makedirs(args.generate_result_path)

    # set top k based on rag mode
    if args.rag_mode == 0:
        args.top_k = 0

    # load all bug report and place report id and report content into a list
    report_list = load_bug_reports(args.reports_path)
    # # execute different round
    for current_round_index in range(args.execute_round):
        args.round_index = current_round_index
        # travel all report
        for idx, report_text in enumerate(tqdm(report_list, desc='Generating')):
            # process bug report, like remove url and format code delete report's comments if not use comments
            project = report_text['bug_id'].split('-')[0]
            processed_text = process_bug_report(report_text, args)

            # not use rag, only use report as prompt
            if args.rag_mode == 0:
                pass

            # use naive rag, use report and history similarity report as prompt
            elif args.rag_mode == 1:
                # retrieval top k chunks relative with report text
                relative_chunks = vector_store.query_relative_chunks_use_rag(processed_text, project, top_k=args.top_k)
                processed_text = merge_query_and_chunks(processed_text, relative_chunks, args)

            # use advanced rag, use report and similarity report as prompt and optimize prompt in retrieval around
            elif args.rag_mode == 2:
                # optimize query before retrieval like query reformulate, rewrite, expand ...
                processed_text = optimize_query_before_retrieval(query_text=processed_text, args=args)
                # retrieval top k chunks relative with report text
                relative_chunks = vector_store.query_relative_chunks_use_rag(processed_text, project, top_k=args.top_k)
                # optimize query after retrieval like query rerank, rewrite, expand ...
                processed_text = optimize_query_after_retrieval(processed_text, relative_chunks, args)
            else:
                raise ValueError('rag_mode must be int [0, 1, 2]')

            # build prompt for llm to generate
            prompt_text = build_prompt(processed_text, bug_report=report_text, rag_mode=args.rag_mode)
            response, _ = args.chat_model.chat(prompt=prompt_text, history=[], use_history=args.use_history)
            # post process response and save to path
            post_process_and_save(response=response, bug_id=report_text['bug_id'], args=args)
            torch.cuda.empty_cache()


if __name__ == '__main__':
    run_to_gen()

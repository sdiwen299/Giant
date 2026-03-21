#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""
# @Time : 2024/6/25 18:30
# @Author : one_jay
# @Description: 
"""
import argparse
import os
import warnings
from typing import List

import openai
import requests
from tqdm import tqdm

from main import load_bug_reports, process_bug_report, merge_query_and_chunks, \
    optimize_query_before_retrieval, optimize_query_after_retrieval, build_prompt, \
    build_or_load_vector_store, post_process_and_save
from scripts.utils.log_util import get_logger

warnings.filterwarnings('ignore')

openai.api_key = "sk-9Jnj5t2oWc3qlfmlDO4UxcnAf43ZzOxZ9I6EhrrqOqh4R0QB"
openai.base_url = 'https://chatapi.onechats.top/v1/'


def parse_arguments():
    """解析参数"""
    parser = argparse.ArgumentParser()
    parser.add_argument('--chat_model_path', default='')
    parser.add_argument('--embedding_model_path', default='jinaai/jina-embeddings-v2-base-en')
    parser.add_argument('--documents_path', default='../../../data/Defects4J/bug_report')
    parser.add_argument('--reports_path', default='../../../data/Defects4J/bug_report')
    parser.add_argument('--generate_result_path', default='../../../data/Defects4J/gen_tests')
    parser.add_argument('--base_response_path', default='../../../data/Defects4J/base_response')
    parser.add_argument('--vector_store_path', default='../../../results/Defects4J/vector_store')
    parser.add_argument('--chat_type', default=True, help="True为chat模式，False为QA模式")
    parser.add_argument('--use_comments', default=False)
    parser.add_argument('--use_history', default=False)
    parser.add_argument('--max_length', default=512, help="chat model generate response text max length")
    parser.add_argument('--rag_mode', default=-1)
    parser.add_argument('--execute_round', default=5)
    parser.add_argument('--top_k', default=1)
    parser.add_argument('--device', default='cuda')

    arguments = parser.parse_args()

    return arguments


# def query_online_llm(prompt: List, history: List, use_history: bool, model_name: str) -> str:
#     """query online model"""
#     url = "https://api.siliconflow.cn/v1/chat/completions"
#
#     payload = {
#         "model": model_name,
#         "messages": prompt
#     }
#     headers = {
#         "accept": "application/json",
#         "content-type": "application/json",
#         "authorization": "Bearer sk-ppetzhllxrewvavvgiyvryccpifrjumrfcqtuzvhrwykcnul"
#     }
#
#     response = requests.post(url, json=payload, headers=headers)
#     model_gen_test = ""
#     if response.status_code == 200:
#         response_content = eval(response.text)
#         if response_content['choices'][0]['finish_reason'] == 'stop':
#             model_gen_test = response_content['choices'][0]['message']['content'].strip()
#     return model_gen_test


def query_online_llm(prompt: List, history: List, use_history: bool, model_name: str) -> str:
    response = openai.chat.completions.create(
        # model="gpt-3.5-turbo",
        model=model_name,
        messages=prompt,
    )

    text = response.choices[0].message.content
    return text


def run_with_online(model_name: str):
    """run to generate"""
    args = parse_arguments()
    args.logger = get_logger()
    # build generated test save path
    args.generate_result_path = os.path.join(args.generate_result_path,
                                             model_name.split('/')[-1].lower(), f'rag_mode_{args.rag_mode}')
    args.base_response_path = os.path.join(args.base_response_path,
                                           model_name.split('/')[-1].lower(), f'rag_mode_{args.rag_mode}')
    args.generate_result_path = args.generate_result_path.replace('\\', '/')
    args.base_response_path = args.base_response_path.replace('\\', '/')
    if not os.path.exists(args.generate_result_path):
        os.makedirs(args.generate_result_path)
    if not os.path.exists(args.base_response_path):
        os.makedirs(args.base_response_path)

    # set top k based on rag mode
    if args.rag_mode == 0:
        args.logger.warning("not use rag mode...")
        args.top_k = 0
    elif args.rag_mode == 1:
        args.logger.warning("use rag mode...")
        # build vector database if not exist else load exist vector database
        vector_store = build_or_load_vector_store(args)
    elif args.rag_mode == -1:
        args.logger.warning("not use rag mode using two example...")
        args.top_k = 0

    # load all bug report and place report id and report content into a list
    report_list = load_bug_reports(args.reports_path)

    # execute different round
    args.logger.warning("=====model: {}=====".format(model_name))
    for current_round_index in range(1, 11):
        args.round_index = current_round_index
        # travel all report
        with tqdm(total=len(report_list), desc='Generating') as pbar:
            for idx, report_text in enumerate(report_list):
                # process bug report, like remove url and format code delete report's comments if not use comments
                project = report_text['bug_id'].split('-')[0]
                processed_bug_report_text = process_bug_report(report_text, args)

                # not use rag, only use report as prompt
                if args.rag_mode == 0 or args.rag_mode == -1:
                    pass

                # use naive rag, use report and history similarity report as prompt
                elif args.rag_mode == 1:
                    # retrieval top k chunks relative with report text
                    relative_chunks = vector_store.query_relative_chunks_use_rag(processed_bug_report_text, project,
                                                                                 top_k=args.top_k)
                    processed_bug_report_text = merge_query_and_chunks(processed_bug_report_text, relative_chunks, args)

                # use advanced rag, use report and similarity report as prompt and optimize prompt in retrieval around
                elif args.rag_mode == 2:
                    # optimize query before retrieval like query reformulate, rewrite, expand ...
                    processed_bug_report_text = optimize_query_before_retrieval(query_text=processed_bug_report_text,
                                                                                args=args)
                    # retrieval top k chunks relative with report text
                    relative_chunks = vector_store.query_relative_chunks_use_rag(processed_bug_report_text, project,
                                                                                 top_k=args.top_k)
                    # optimize query after retrieval like query rerank, rewrite, expand ...
                    processed_bug_report_text = optimize_query_after_retrieval(processed_bug_report_text,
                                                                               relative_chunks, args)
                else:
                    raise ValueError('rag_mode must be int [0, 1, 2]')

                # build prompt for llm to generate
                prompt_text = build_prompt(processed_bug_report_text, bug_report=report_text, rag_mode=args.rag_mode)

                response = query_online_llm(prompt_text, history=[], use_history=args.use_history,
                                            model_name=model_name)
                # post process response and save to path
                post_process_and_save(response=response, bug_id=report_text['bug_id'], args=args)

                # update p_bar
                pbar.update(1)


if __name__ == '__main__':
    # model_list = ['Qwen/Qwen2-7B-Instruct', 'THUDM/glm-4-9b-chat', 'meta-llama/Meta-Llama-3-8B-Instruct',
    # 'gpt-3.5-turbo']
    model_list = ['gpt-3.5-turbo']
    for model_item in model_list:
        run_with_online(model_item)

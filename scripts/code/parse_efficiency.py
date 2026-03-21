#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""
# @Time : 2024/12/31 10:40
# @Author : one_jay
# @Description: 
"""
import json
import os

import pandas as pd

success_info = []

BASE_PATH = r'D:\projects\pythonProjects\libro'

with open(os.path.join(BASE_PATH, 'data/Defects4J/invalid_bug_reports.txt')) as f:
    invalid_bugs = [e.strip().replace('-', '_') for e in f.readlines()]


def evaluate(raw_result):
    rows = []
    for bug_id, test_exec_results in raw_result.items():
        if bug_id in invalid_bugs:
            continue

        for i, (fname, res) in enumerate(test_exec_results.items()):
            javalang_parse_error = False
            is_compile_error = False
            is_runtime_error = False
            buggy_version_failing = False
            fixed_version_failing = False
            success = False

            if isinstance(res, str):
                javalang_parse_error = True
            elif res['buggy']['compile_error'] or res['fixed']['compile_error']:
                is_compile_error = True
            elif res['buggy']['runtime_error'] or res['fixed']['runtime_error']:
                is_runtime_error = True
            else:
                if res['buggy']['autogen_failed']:
                    buggy_version_failing = True
                if res['fixed']['autogen_failed']:
                    fixed_version_failing = True
                if buggy_version_failing and (not fixed_version_failing):
                    success = True

            rows.append({
                'project': bug_id.split('_')[0],
                'bug_id': bug_id,
                'test_no': i + 1,
                'javalang_parse_error': javalang_parse_error,
                'is_compile_error': is_compile_error,
                'is_runtime_error': is_runtime_error,
                'buggy_version_failing': buggy_version_failing,
                'fixed_version_failing': fixed_version_failing,
                'fname': fname,
                'success': success,
            })

    return pd.DataFrame(rows)


def process_group(pair_file):
    # 读取文件并处理数据
    with open(pair_file[0]) as f:
        reproduction_df_1 = evaluate(json.load(f))
    with open(pair_file[1]) as f:
        reproduction_df_2 = evaluate(json.load(f))

    # 筛选第一个 success 为 True 的行
    df1_filtered = reproduction_df_1.groupby('bug_id').apply(lambda group: group[group['success']].head(1)).reset_index(drop=True)
    df2_filtered = reproduction_df_2.groupby('bug_id').apply(lambda group: group[group['success']].head(1)).reset_index(drop=True)

    df1_filtered = df1_filtered[['bug_id', 'test_no']]
    df2_filtered = df2_filtered[['bug_id', 'test_no']]
    # 2. 合并两个 DataFrame
    df_combined = pd.concat([df1_filtered, df2_filtered])

    # 3. 对合并后的 DataFrame 按照 'bug_id' 分组，筛选 'test_no' 最小的行
    # 按 bug_id 去重，保留 test_no 最小的行
    df_final = df_combined.sort_values(by=['bug_id', 'test_no']).drop_duplicates('bug_id', keep='first').reset_index(drop=True)
    # print(df_final)

    print(df_final['test_no'].value_counts())


RESULT_FILE_NAMES = {
    'results/gpt-3.5-turbo-rag_mode_0/Time-9.json': 'No Example (n=10)',
    'results/gpt-3.5-turbo-rag_mode_0_False/Time-9.json': 'No Example (n=10)',
    'results/gpt-3.5-turbo-rag_mode_1/Time-9.json': 'No Example (n=10)',
    'results/gpt-3.5-turbo-rag_mode_1_False/Time-9.json': 'No Example (n=10)',
    # 'results/chatglm-9b-rag-mode-1/Time-9.json': 'No Example (n=10, chatglm-9b-rag-mode-1)',
    # 'results/chatglm-9b-rag-mode-0/Time-9.json': 'No Example (n=10, chatglm-9b-rag-mode-1)',
    # 'results/meta-llama-3-8b-instruct-rag_mode_1/Time-9.json': 'No Example (n=10, meta-llama-3-8b-instruct-rag_mode-1)',
    # 'results/meta-llama-3-8b-instruct-rag_mode_0/Time-9.json': 'No Example (n=10, meta-llama-3-8b-instruct-rag_mode-1)',
    # 'results/qwen2-7b-instruct-rag_mode_1/Time-9.json': 'No Example (n=10, qwen2-7b-instruct-rag_mode-1)',
    # 'results/qwen2-7b-instruct-rag_mode_0/Time-9.json': 'No Example (n=10, qwen2-7b-instruct-rag_mode-1)',
}

items = list(RESULT_FILE_NAMES.items())
for pair1, pair2 in zip(items[::2], items[1::2]):
    fname1 = os.path.join(BASE_PATH, pair1[0])
    fname2 = os.path.join(BASE_PATH, pair2[0])
    process_group([fname1, fname2])

#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""
# @Time : 2024/12/29 12:07
# @Author : one_jay
# @Description: 
"""
import json
import os

import pandas
# import json
#
# file_path_1 = r'D:/projects/pythonProjects/libro/results/gpt-3.5-turbo-rag_mode_0/Time-9.json'
# file_path_2 = r'D:/projects/pythonProjects/libro/results/gpt-3.5-turbo-rag_mode_0_False/Time-9.json'
#
# with open(file_path_1, 'r') as f:
#     json_data_1 = json.load(f)
# with open(file_path_2, 'r') as f:
#     json_data_2 = json.load(f)
#
# result_dict = dict()
#
# for k, v in json_data_1.items():
#     for k_item, v_item in v.items():
#         if isinstance(v_item, dict):
#             if v_item.get('success') is True:
#                 try:
#                     result_dict['success'] = result_dict['success'] + 1
#                 except:
#                     result_dict['success'] = 1
#                 finally:
#                     break
#             else:
#                 if v_item.get('fixed').get('compile_error') is True:
#                     try:
#                         result_dict['compile_error'] = result_dict['compile_error'] + 1
#                     except:
#                         result_dict['compile_error'] = 1
#         elif isinstance(v_item, str):
#             result_key = v_item.split('(')[0].split(']')[-1].strip()
#             if result_key in result_dict:
#                 result_dict[result_key] = result_dict[result_key] + 1
#             else:
#                 result_dict[result_key] = 1
# print(result_dict)




import pandas as pd

from scripts.code.parse_result import evaluate, RESULT_FILE_NAMES, show_tab_results, BASE_PATH

# 假设你已经有一个 DataFrame df
# 示例 DataFrame 列：['project', 'bug_id', 'test_no', 'javalang_parse_error', 'is_compile_error',
# 'is_runtime_error', 'buggy_version_failing', 'fixed_version_failing', 'fname', 'success']

# 统计成功的分组数量
success_count = 0

# 统计错误类型的计数
error_count = {'javalang_parse_error': 0, 'is_compile_error': 0, 'is_runtime_error': 0}


# 对每个 bug_id 进行分组
def process_group(group):
    global success_count, error_count

    # 检查该分组是否有 success 为 True 的行
    if group['success'].any():
        success_count += 1
        return None  # 如果有 success 为 True 的行，直接跳过错误统计

    # 如果没有 success 为 True 的行，则统计错误类型
    for error_col in ['javalang_parse_error', 'is_compile_error', 'is_runtime_error']:
        error_count[error_col] += group[error_col].sum()  # 统计每列为 True 的行数


upper_results = []
success_bug_list = []
for fname, label in RESULT_FILE_NAMES.items():
    with open(os.path.join(BASE_PATH, fname)) as f:
        reproduction_df = evaluate(json.load(f), only_crash=False)
    # 按 'bug_id' 分组，并使用 apply 处理每个分组
    reproduction_df.groupby('bug_id').apply(process_group)

    # 输出统计结果
    print(f"Success为True的分组数量: {success_count}")
    print(f"Success为False的错误类型统计: {error_count}")


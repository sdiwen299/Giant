#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""
# @Time : 2024/12/31 10:41
# @Author : one_jay
# @Description: 
"""
# import json
#
#
# def load_data():
#     with open(r"D:\projects\pythonProjects\libro\results\gpt-3.5-turbo-rag_mode_0\Time-9.json", 'r') as f:
#         result = json.load(f)
#     return result
#
#
# def replicate_bugs(result):
#     success_rep_bug_set = []
#     for key, value in result.items():
#         for k, v in value.items():
#             if isinstance(v, dict):
#                 success_flag = v.get('success', False)
#                 if success_flag:
#                     success_rep_bug_set.append(key)
#                     break
#
#     list_result = [x.split('-')[0] for x in list(success_rep_bug_set)]
#
#     final_result = dict(map(lambda x: [x, list_result.count(x)], list_result))
#
#     print(final_result)
#
#
# def fib_bugs(result):
#     fib_bug_set = []
#     for key, value in result.items():
#         for k, v in value.items():
#             if isinstance(v, dict):
#                 buggy_info = v.get('buggy', '')
#                 if isinstance(buggy_info, dict):
#                     compile_error_flag = buggy_info.get('compile_error', False)
#                     if compile_error_flag:
#                         fib_bug_set.append(key)
#                         break
#
#     list_result = [x.split('-')[0] for x in list(fib_bug_set)]
#
#     final_result = dict(map(lambda x: [x, list_result.count(x)], list_result))
#
#     print(final_result)
#
#
# def analysis_bugs():
#     with open(r'D:\projects\pythonProjects\libro\results\gpt3.5.json', 'r') as f:
#         data = json.load(f)
#     print(data)
#
#
# if __name__ == '__main__':
#     analysis_bugs()
#     # fib_bugs(load_data())
import json
import os.path

import pandas

BASE_PATH = r'D:\projects\pythonProjects\libro'

with open(os.path.join(BASE_PATH, 'data/Defects4J/all_d4j_crashes.txt')) as f:
    jcrashpack_bugs = [e.strip().replace('-', '_') for e in f.readlines()]

with open(os.path.join(BASE_PATH, 'data/Defects4J/invalid_bug_reports.txt')) as f:
    invalid_bugs = [e.strip().replace('-', '_') for e in f.readlines()]


def evaluate(raw_result, only_crash=False):
    rows = []

    for bug_id, test_exec_results in raw_result.items():
        if bug_id in invalid_bugs:
            continue
        if only_crash and bug_id not in jcrashpack_bugs:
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

    return pandas.DataFrame(rows)


def show_tab_results(fname, only_crash=False):
    with open(fname) as f:
        reproduction_df = evaluate(json.load(f), only_crash)

    aggr_eval_df = reproduction_df.groupby('bug_id').sum().reset_index()
    aggr_eval_df['project'] = aggr_eval_df.bug_id.apply(lambda x: x.split('_')[0])

    succeeded_bugs = aggr_eval_df[aggr_eval_df.success > 0].shape[0]
    fib_bugs = aggr_eval_df[aggr_eval_df.buggy_version_failing > 0].shape[0]
    return succeeded_bugs, fib_bugs


RESULT_FILE_NAMES = {
    'results/example0_n10.json': 'No Example (n=10)',
    'results/example1_n10.json': 'One Example (n=10)',
    'results/example2_n50.json': 'Two Examples (n=50)',
    'results/wp_example1_n10.json': 'One Example from Source Project (n=10)',
    'results/constructor_example1_n10.json': 'One Example with Constructor Info (n=10)',
    'results/gpt3.5.json': 'ChatGPT Two Examples (n=10)',
    'results/gpt-3.5-turbo-rag_mode_0/Time-9.json': 'No Example (n=10)',
    'results/gpt-3.5-turbo-rag_mode_0_False/Time-9.json': 'No Example (n=10)',
    'results/gpt-3.5-turbo-rag_mode_1/Time-9.json': 'No Example (n=10)',
    'results/gpt-3.5-turbo-rag_mode_1_False/Time-9.json': 'No Example (n=10)',
    'results/chatglm-9b-rag-mode-1/Time-9.json': 'No Example (n=10, chatglm-9b-rag-mode-1)',
    'results/chatglm-9b-rag-mode-0/Time-9.json': 'No Example (n=10, chatglm-9b-rag-mode-1)',
    'results/meta-llama-3-8b-instruct-rag_mode_1/Time-9.json': 'No Example (n=10, meta-llama-3-8b-instruct-rag_mode-1)',
    'results/meta-llama-3-8b-instruct-rag_mode_0/Time-9.json': 'No Example (n=10, meta-llama-3-8b-instruct-rag_mode-1)',
    'results/qwen2-7b-instruct-rag_mode_1/Time-9.json': 'No Example (n=10, qwen2-7b-instruct-rag_mode-1)',
    'results/qwen2-7b-instruct-rag_mode_0/Time-9.json': 'No Example (n=10, qwen2-7b-instruct-rag_mode-1)',
}

CRASH_RESULT_FILE_NAMES = {
    'results/example1_n10.json': 'One Example, Crash Bugs (n=10)',
    'results/stack_example1_n10.json': 'One Example with Stack, Crash Bugs (n=10)',
}

upper_results = []
for fname, label in RESULT_FILE_NAMES.items():
    reproduced, fibed = show_tab_results(os.path.join(BASE_PATH, fname))
    upper_results.append({'Label': label, 'reproduced': reproduced, 'FIB': fibed})
upper_df = pandas.DataFrame(upper_results)

print(upper_df)

# lower_results = []
# for fname, label in CRASH_RESULT_FILE_NAMES.items():
#     reproduced, fibed = show_tab_results(os.path.join(BASE_PATH, fname), only_crash=True)
#     lower_results.append({'Label': label, 'reproduced': reproduced, 'FIB': fibed})
# lower_df = pandas.DataFrame(lower_results)
# print(lower_df)

# with open(os.path.join(BASE_PATH, 'results/example0_n10.json'), 'r') as f:
#     data = json.load(f)

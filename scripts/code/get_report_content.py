#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""
# @Time : 2024/5/28 21:24
# @Author : one_jay
# @Description: 获取defects4j项目的bug reports
"""
import json
import os
import subprocess
import time

import requests
from bs4 import BeautifulSoup

from scripts.utils import log_util

# 添加环境变量
os.environ['PATH'] = os.environ['PATH'] + ':/usr/lib/jvm/default-jvm/bin/:/root/defects4j/framework/bin'
# 获取Defects4J的安装路径
defects4j_path = os.path.dirname(subprocess.check_output(["which", "defects4j"]).decode('utf-8').strip()) + "/../../"
# 保存bug report数据的路径
report_save_path = '/root/data/onejay/Defects4j/bug_report'
if not os.path.exists(report_save_path):
    os.makedirs(report_save_path)
# 获取日志工具
logger = log_util.get_logger()


def get_report_content_from_sourceforge(bug_id: str, bug_url: str) -> dict:
    """获取每一个bug的report content"""
    response = requests.get(bug_url)
    # 使用BeautifulSoup解析HTML
    soup = BeautifulSoup(response.content, 'html.parser')

    # 初始化一个字典来保存我们提取的数据
    bug_data = {
        'bug_id': bug_id,
        'issue_id': bug_url.split('/')[-1],
        'title': soup.find('h1').get_text(strip=True),
        'description': None,
        'comments': []
    }

    try:
        bug_data['description'] = str(soup.find('div', id='ticket_content').find('div', class_='markdown_content'))
        # 查找所有的用户评论,遍历所有评论，提取信息
        comments = soup.find_all('div', class_='discussion-post')
        for comment in comments:
            comment_data = str(comment.find('div', class_='markdown_content'))
            bug_data['comments'].append(comment_data)
    except AttributeError:
        logger.warning("Warning: bug report has no description or comments...")

    return bug_data


def get_report_content_from_apache(bug_id: str, bug_url: str) -> dict:
    """获取每一个bug的report content"""
    response = requests.get(bug_url)
    # 使用BeautifulSoup解析HTML
    soup = BeautifulSoup(response.content, 'html.parser')

    # 初始化一个字典来保存我们提取的数据
    bug_data = {
        'bug_id': bug_id,
        'issue_id': bug_url.split('/')[-1],
        'title': soup.find('h1', id='summary-val').get_text(strip=True),
        'description': None,
        'comments': []
    }
    try:
        bug_data['description'] = str(soup.find('div', id='description-val').find('div', class_='user-content-block'))
        # 查找所有的用户评论，假设用户评论位于id以"comment-"开头的div中
        comments = soup.find_all('div', id=lambda x: x and x.startswith('comment-'))
        for comment in comments:
            bug_data['comments'].append(str(comment.find('div', class_=['action-body', 'flooded'])))
    except AttributeError:
        logger.warning("Warning: bug report has no description or comments...")

    return bug_data


def get_report_content_from_github(bug_id: str, bug_url: str) -> dict:
    response = requests.get(bug_url)
    # 使用BeautifulSoup解析HTML
    soup = BeautifulSoup(response.content, 'html.parser')

    # 初始化一个字典来存储提取的数据
    bug_data = {
        'bug_id': bug_id,
        'issue_id': bug_url.split('/')[-1],
        'title': None,
        'description': None,
        'comments': []
    }
    # 获取title
    try:
        bug_data['title'] = soup.find('bdi', class_=['js-issue-title', 'markdown-title']).get_text(strip=True)
    except AttributeError:
        logger.warning("Error: bug report has not found")
        return {}
    # 判断bug url是pull还是issue
    if bug_url.split('/')[-2] == 'issues':
        bug_data['description'] = str(soup.find('td', class_=['d-block', 'comment-body', 'markdown-body']))

        # 提取用户评论和讨论
        try:
            comments = soup.find_all('td', class_=['d-block', 'comment-body', 'markdown-body'])[1:]
            for comment in comments:
                bug_data['comments'].append(str(comment))
        except AttributeError:
            logger.warning("Warning: bug report has no comments ...")

    elif bug_url.split('/')[-2] == 'pull':
        bug_data['description'] = str(soup.find('div', class_=['comment-body', 'markdown-body']))
        # 提取用户评论和讨论
        try:
            comments = soup.find_all(class_='js-comment-container')[1:]
            for comment in comments:
                if comment.name == 'div':
                    content = comment.find('td', class_=['comment-body', 'markdown-body', 'd-block'])
                else:
                    # 创建一个新节点
                    content = soup.new_tag('td', class_=['d-block', 'comment-body', 'markdown-body', 'js-comment-body'])
                    content.append(comment.find('span', class_=['flex-auto', 'mr-3', 'd-flex']))
                    content.append(comment.find('table', class_=['diff-table', 'tab-size', 'js-diff-table']))
                    content.append(comment.find('div', class_=['comment-body', 'markdown-body']))
                bug_data['comments'].append(str(content))
        except AttributeError:
            logger.warning("Warning: bug report has no comments ...")

    return bug_data


def get_report_content_from_google_apis(bug_id: str, bug_url: str) -> dict:
    response = requests.get(bug_url)
    json_data = json.loads(response.text)
    # 初始化一个字典来存储提取的数据
    bug_data = {
        'bug_id': bug_id,
        'issue_id': json_data['id'],
        'title': json_data['summary'],
        'description': None,
        'comments': [comment['content'] for comment in json_data['comments'] if comment['content'] != ""]
    }

    return bug_data


def find_project_parser(bug_id: str, bug_url: str) -> dict:
    if bug_url.find('sourceforge') != -1:
        return get_report_content_from_sourceforge(bug_id, bug_url)
    elif bug_url.find('apache') != -1:
        return get_report_content_from_apache(bug_id, bug_url)
    elif bug_url.find('github') != -1:
        return get_report_content_from_github(bug_id, bug_url)
    elif bug_url.find('googleapis') != -1:
        return get_report_content_from_google_apis(bug_id, bug_url)
    else:
        raise RuntimeError("找不到合适的项目解析器！")


def traversal_report() -> None:
    # 遍历所有项目
    pids_output = subprocess.check_output(["defects4j", "pids"]).decode('utf-8').strip().split('\n')
    projects = [pid.strip() for pid in pids_output if pid.strip()]

    # 遍历每个项目和bug
    for idx, project in enumerate(projects):
        # 获取bug列表
        commit_db_path = os.path.join(defects4j_path, "framework", "projects", project, "commit-db")
        with open(commit_db_path, 'r') as commit_db_file:
            commit_db_lines = commit_db_file.readlines()

        total_bugs_of_project = len(commit_db_lines)
        for line in commit_db_lines:
            bug_info = line.strip().split(',')
            bug_id, bug_url = '{}-{}'.format(project, bug_info[0].strip()), bug_info[-1].strip()

            if bug_url != "":
                logger.info("parsing {} ... url {}, total: {}".format(bug_id, bug_url, total_bugs_of_project))
                # 解析bug report
                try:
                    report_content = find_project_parser(bug_id=bug_id, bug_url=bug_url)
                except requests.exceptions.SSLError:
                    logger.warning("Warning: requests.exceptions.SSLError ... retry again ...")
                    report_content = find_project_parser(bug_id=bug_id, bug_url=bug_url)

                # 将提取的数据保存到JSON文件
                if report_content.__len__() != 0:
                    current_report_save_path = os.path.join(report_save_path, '{}.json'.format(bug_id))
                    with open(current_report_save_path, 'w', encoding='utf-8') as f:
                        json.dump(report_content, f, ensure_ascii=False, indent=4)
                else:
                    with open(os.path.join(report_save_path, '{}.txt'.format(bug_id)), 'w') as f:
                        f.write("\n")

                time.sleep(3)

                # print("{}: {}".format(bug_id, bug_url))


if __name__ == '__main__':
    traversal_report()
    # bug_report = get_report_content_from_google_apis("Jackson-4", 'https://storage.googleapis.com/google-code-archive/v2/code.google.com/closure-compiler/issues/issue-253.json')
    # print(bug_report)

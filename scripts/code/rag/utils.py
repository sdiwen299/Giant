#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""
# @Time : 2024/5/29 19:13
# @Author : one_jay
# @Description: file utils module
"""

import os
from typing import List

# import PyPDF2
# import markdown
import json

from markdownify import markdownify
from tqdm import tqdm


class File2Chunks:
    """read all relative files and split it to chunks"""

    def __init__(self, data_path: str, max_token_len: int = 600, cover_content: int = 150, use_comments: bool = False):
        self.data_path = data_path
        self.max_token_len = max_token_len
        self.cover_content = cover_content
        self.use_comments = use_comments
        self.project_list = self.get_project_list()
        self.chunk_list = self.get_documents_chunks()

    def get_project_list(self):
        # get all project
        return set([file.split('-')[0] for file in os.listdir(self.data_path)])

    def get_documents_chunks(self) -> dict:
        """get all files relative with all bug"""
        all_chunk_list, allow_type = {project: [] for project in self.project_list}, ['.md', '.txt', '.pdf', '.json']
        # for filepath, _, files in os.walk(self.data_path):  # os.walk 函数将递归遍历指定文件夹
        for file in tqdm(os.listdir(self.data_path), desc='Reading file'):
            filename, extension = os.path.splitext(file)
            project = filename.split('-')[0]
            if extension in allow_type:
                # load each file content
                file_content = self.read_file_content(os.path.join(self.data_path, file))
                # split file content to chunks
                if extension == '.json':
                    chunk_content = self.get_json_chunk_and_process(file_content, self.use_comments)
                else:
                    chunk_content = self.get_file_chunk_and_process(file_content, self.max_token_len,
                                                                    self.cover_content)
                all_chunk_list[project].append(chunk_content)

        return all_chunk_list

    @classmethod
    def get_json_chunk_and_process(cls, data: dict, use_comments: bool) -> str:
        """covert json format to text chunk for history bug report"""
        report_title = markdownify(data['title'].strip())
        if data['description'] is not None and data['description'].strip() != "":
            description = '\n'.join(
                [line for line in markdownify(data['description']).split('\n') if line.strip() != ""]
            )
        else:
            description = ""
        if use_comments:
            cnt, comments = 0, ""
            for comment in data['comments']:
                if comment is not None and comment.strip() != "":
                    cnt += 1
                    comment = '\n'.join([line for line in markdownify(comment).split('\n') if line.strip() != ""])
                    comments += "comment {}:\n{}\n".format(cnt, comment)
            return str({'title': report_title, 'description': description, 'comments': comments})
        else:
            return str({'title': report_title, 'description': description})
        # chunk_content = "## title:\n{}\n".format(markdownify(data['title'].strip()))
        # if data['description'] is not None and data['description'].strip() != "":
        #     chunk_content += "## description:\n{}\n".format(
        #         '\n'.join([line for line in markdownify(data['description']).split('\n') if line.strip() != ""])
        #     )
        # else:
        #     chunk_content += "## description:\nNull\n"
        # if use_comments:
        #     chunk_content += "## comments:\n"
        #     cnt = 0
        #     for comment in data['comments']:
        #         if comment is not None and comment.strip() != "":
        #             cnt += 1
        #             comment = '\n'.join([line for line in markdownify(comment).split('\n') if line.strip() != ""])
        #             chunk_content += "### comment {}:\n{}\n".format(cnt, comment)
        # return chunk_content.strip()

    @classmethod
    def get_file_chunk_and_process(cls, text: str, max_token_len: int, cover_content: int) -> List:
        """split text into chunks"""
        file_chunk_list, curr_chunk_len, curr_chunk_text = [], 0, ''

        for line in text.split('\n'):
            line = line.replace(' ', '')
            line_len = len(line)
            if line_len > max_token_len:
                print('warning line_len = ', line_len)
            if curr_chunk_len + line_len <= max_token_len:
                curr_chunk_text += line + '\n'
                curr_chunk_len += line_len + 1
            else:
                file_chunk_list.append(curr_chunk_text)
                curr_chunk_text = curr_chunk_text[-cover_content:] + line
                curr_chunk_len = line_len + cover_content

        if curr_chunk_text:
            file_chunk_list.append(curr_chunk_text)

        return file_chunk_list

    @classmethod
    def read_file_content(cls, file_path: str):
        """read file content according to file type"""
        if file_path.endswith('.pdf'):
            return cls.read_pdf_file(file_path)
        elif file_path.endswith('.md'):
            return cls.read_markdown_file(file_path)
        elif file_path.endswith('.txt'):
            return cls.read_text_file(file_path)
        elif file_path.endswith('.json'):
            return cls.read_json_file(file_path)
        else:
            raise ValueError("Unsupported file type")

    @classmethod
    def read_pdf_file(cls, file_path: str):
        """read pdf file content"""
        # with open(file_path, 'rb') as file:
        #     reader = PyPDF2.PdfReader(file)
        #     text = " ".join([reader.pages[page_num].extract_text() for page_num in range(len(reader.pages))])
        # return text
        return ""

    @classmethod
    def read_markdown_file(cls, file_path: str):
        """read markdown file content"""
        # with open(file_path, 'r', encoding='utf-8') as file:
        #     html_text = markdown.markdown(file.read())
        #     soup = BeautifulSoup(html_text, 'html.parser')
        #     text = re.sub(r'http\S+', '', soup.get_text())
        #     return text
        return ""

    @classmethod
    def read_text_file(cls, file_path: str):
        """read text file content"""
        with open(file_path, 'r', encoding='utf-8') as file:
            return file.read()

    @classmethod
    def read_json_file(cls, file_path: str):
        """read json file content"""
        with open(file_path, 'r', encoding='utf-8') as file:
            return json.load(file)

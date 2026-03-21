#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""
# @Time : 2024/5/29 19:13
# @Author : one_jay
# @Description: chat model and prompt template
"""

from typing import List

import torch


class ChatModel:
    def __init__(self, model_path: str = '', device: str = 'cuda', max_length: int = 512) -> None:
        self.model_path = model_path
        self.device = device
        self.max_length = max_length
        self.model, self.tokenizer = None, None
        self.load_model()

    def chat_qa(self, prompt: List[dict], history: List[dict], use_history: bool = False):
        """chat with model using chat format"""
        if use_history:
            # [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]
            history.extend(prompt[1:])
            history = [message for message in history if message['role'] != 'system' or
                       (message['role'] == 'system' and (not any(m['role'] == 'system' for m in history[1:])))]
            input_ids = self.tokenizer.apply_chat_template(
                history, add_generation_prompt=True, return_tensors="pt").to(self.device)
        else:
            input_ids = self.tokenizer.apply_chat_template(
                prompt, add_generation_prompt=True, return_tensors="pt").to(self.device)
        # print(self.tokenizer.decode(input_ids[0]))
        self.tokenizer.pad_token = self.tokenizer.pad_token if self.tokenizer.pad_token else self.tokenizer.eos_token
        # attention_mask = input_ids.ne(self.tokenizer.pad_token_id).int().to(self.device)
        terminators = [self.tokenizer.eos_token_id, self.tokenizer.convert_tokens_to_ids("<|eot_id|>")]

        outputs = self.model.generate(
            input_ids,
            # attention_mask=attention_mask,
            max_new_tokens=self.max_length,
            eos_token_id=terminators,
            pad_token_id=self.tokenizer.pad_token_id,
            do_sample=True,
            temperature=0.7,
            top_p=0.9,
        )
        response = outputs[0][input_ids.shape[-1]:]
        response = self.tokenizer.decode(response, skip_special_tokens=True)
        # 将用户输入添加到对话历史中
        history.append({"role": "assistant", "content": response})

        return response, history

    def chat(self, prompt: List[dict], history: List[dict], use_history: bool = False):
        """chat with model using Q-A format"""
        if use_history:
            history.extend(prompt[-1])
            history = [message for message in history if message['role'] != 'system' or
                       (message['role'] == 'system' and (not any(m['role'] == 'system' for m in history[1:])))]
        # 初始化一个空字符串用于存储转换后的格式
        # prompt = "".join(
        #     [f"<|start_header_id|>{item['role']}<|end_header_id|>\n{item['content']}<|eot_id|>\n" for item in prompt]
        # )

        # 对输入进行编码
        # 将pad_token_id设置为eos_token_id，如果tokenizer定义了pad_token
        self.tokenizer.pad_token = self.tokenizer.pad_token if self.tokenizer.pad_token else self.tokenizer.eos_token
        input_ids = self.tokenizer.apply_chat_template(prompt, add_generation_prompt=True,
                                                       return_tensors="pt").to(self.device)
        # print((len(input_ids[0])))
        attention_mask = input_ids.ne(self.tokenizer.pad_token_id).int().to(self.device)
        # terminators = [self.tokenizer.eos_token_id, self.tokenizer.convert_tokens_to_ids("<|eot_id|>")]

        # 生成回复
        response = self.model.generate(
            input_ids,
            attention_mask=attention_mask,
            max_new_tokens=self.max_length,
            eos_token_id=self.tokenizer.eos_token_id,
            pad_token_id=self.tokenizer.pad_token_id,
            do_sample=True,
            temperature=0.7,
        )
        # 解码生成的回复
        response = self.tokenizer.decode(response[0], skip_special_tokens=True)
        # 将用户输入添加到对话历史中
        # history.append({"role": "assistant", "content": response})

        return response, history

    def load_model(self):
        """load model from local or remote path"""
        from transformers import AutoTokenizer, AutoModelForCausalLM
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_path, trust_remote_code=True, device_map='auto',
                                                       local_files_only=True)
        self.model = AutoModelForCausalLM.from_pretrained(self.model_path, trust_remote_code=True, device_map="auto",
                                                          torch_dtype=torch.bfloat16, local_files_only=True).eval()

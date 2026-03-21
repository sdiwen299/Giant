import json

import openai
import re

import pandas as pd
from tqdm import tqdm

openai.api_key = "sk-9Jnj5t2oWc3qlfmlDO4UxcnAf43ZzOxZ9I6EhrrqOqh4R0QB"
openai.base_url = 'https://chatapi.onechats.top/v1/'


# f3 = open("./gpt3.5.response.txt", "w+", encoding="utf-8", errors="ignore")
def get_response(question):
    response = openai.chat.completions.create(
        # model="gpt-3.5-turbo",
        model="gpt-4o-2024-08-06",
        messages=[
            {"role": "system", "content": "You are now playing the role of a software engineering expert. You have in-depth research in the field of software testing and are a well-known scholar, you are very familiar with the papers and work in the field of software testing."},
            {"role": "user", "content": question},
        ],
    )
    
    text = response.choices[0].message.content
    print(text)


if __name__ == '__main__':
    question = """优化这段文字，使得优化后的逻辑更为清晰，连贯，可以添加必要的文字，语句，以及相关的论文引用。
    
    Bug reports play an important role in bug fixing \cite{zimmermann2010makes}. Developers use the information provided in bug reports to understand the root causes and manifestations of bugs \cite{zhang2015survey, soltani2020significance}. Bug reproduction/trigger testing in bug reports refers to the ability to reproduce bugs reported in bug reports by executing a test suite in a specific software version \cite{just2018comparing}. Bug reproduction tests can help developers reproduce the situation in which the bug occurred and verify that the bug has been successfully fixed in the repaired software version \cite{kang2024evaluating, wang2024systematic}.
    
Due to the importance of bug reproduction to bug fixing, many automatic bug reproduction techniques have been proposed, which take a bug report as input and return a bug reproduction test as output. According to Kang et al., \cite{kang2023large, kang2024evaluating}, most techniques are targeted at crash bugs, where testing oracle is explicit \cite{zhao2019recdroid}; In contrast, there has been little research on reproducing functional bugs. This may be due to the difficulty of accurately and reliably translating functional specifications in bug reports into executable test cases. In addition, there are many bug reproduction tools for mobile applications, which work by recording a series of user behaviors that cause the Bug as a bug reproduction test \cite{feng2024prompting, feng2022gifdroid, johnson2022empirical}.

Derakhshanfar et al. [7] studied the generation of tests using search-based crash reproduction, i.e., replicating crashes from stack traces."""
    get_response(question)

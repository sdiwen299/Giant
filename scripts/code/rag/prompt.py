#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""
# @Time : 2024/5/30 22:23
# @Author : one_jay
# @Description: 
"""
SYSTEM_TEMPLATE = dict(
    BASE_TEMPLATE="""You are a senior software test engineer, Your must to provide a JUnit test method that can reproduce the failure behavior of the last bug report.""",
    NAIVE_RAG_TEMPLATE="""You are a senior software test engineer. Your must to write a JUnit test method that can trigger the bug described in the **main bug report**. **Context** section may help you to get more information for main bug report.""",
    BEFORE_RAG_TEMPLATE="""You are a senior software test engineer. Your must reduce the user-provided bug report content by removing unnecessary information while retaining key details.""",
    AFTER_RAG_TEMPLATE="""You are a senior software engineer. Your must rewrite content provided by user to fit the task of generating test cases to reproduce bugs. you""",
    ADVANCED_RAG_TEMPLATE="""You are a senior software engineer. Your must reproduce the bug by generating a self-contained test method based on the bug report provided by the user. You can refer to the most similar bug report provided in the Context section for additional information. Note that you should not output any user-provided content."""

)

PROMPT_TEMPLATE = [
    {
        "role": "system",
        "content": """{{system_prompt}}"""
    }, {
        "role": "user",
        "content": """{{question}}\n# Test method of trigger bug\nCheck your code again to make sure it triggers **{{title}}** bug.\n```java\npublic void test{{bugId}}(){\n""",
    }
]

ADVANCED_TEMPLATE = [
    {
        "role": "system",
        "content": """{{system_prompt}}"""
    }, {
        "role": "user",
        "content": """{{question}}\n## Reproduction\n> Generate a self-contained reproducing test case.\n>Check test code again to make sure it reproduce **{{title}}**.\n```java\npublic void test{{bugId}}(){\n""",
    }
]


OPTIMAL_PROMPT_TEMPLATE = [
    {
        "role": "system",
        "content": """{{system_prompt}}"""
    }, {
        "role": "user",
        "content": """{{question}}\n# written bug report\n""",
    }
]

MANUAL_TEXT = """# NumberUtils does not handle Long Hex numbers
## Description
NumberUtils.createLong() does not handle hex numbers, but createInteger() handles hex and octal.
This seems odd.
NumberUtils.createNumber() assumes that hex numbers can only be Integer.
Again, why not handle bigger Hex numbers?
==
It is trivial to fix createLong() - just use Long.decode() instead of valueOf().
It's not clear why this was not done originally - the decode() method was added to both Integer and Long in Java 1.2.
Fixing createNumber() is also fairly easy - if the hex string has more than 8 digits, use Long.
Should we allow for leading zeros in an Integer?
If not, the length check is trivial.
## Reproduction
>Provide a self-contained example that reproduces this issue.
```
public void testNumberUtils () {
    assertEquals(Long.valueOf(0x80000000L),    NumberUtils.createNumber("0x80000000"));
}
```

# 107 Incorrect date parsed when week and month used together
## Description
I have following code snippet :
```
    DateTimeFormatter dtf = DateTimeFormat.forPattern("xxxxMM'w'ww");
DateTime dt = dtf.parseDateTime("201101w01");
System.out.println(dt);
```
It should print 2011-01-03 but it is printing 2010-01-04.
Please let me know if I am doing something wrong here
## Reproduction
>Provide a self-contained example that reproduces this issue.
```
public void testIssue107() {
    DateTimeFormatter dtf = DateTimeFormat.forPattern("xxxxMM'w'ww");
    DateTime dt = dtf.parseDateTime("201101w01");
    assertEquals(2011, dt.getYear());
    assertEquals(1, dt.getMonthOfYear());
    assertEquals(3, dt.getDayOfMonth());
}
```\n
"""

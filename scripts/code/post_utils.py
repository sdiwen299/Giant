#!/usr/bin/python3


"""
# @Time : 2024/6/19 22:06
# @Author : one_jay
# @Description: post process test to run utils
"""
import codecs
import os
import re
from collections import Counter, defaultdict
from typing import List

import javalang
import subprocess as sp

ROOT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '/root/data/Defects4J/repos/')
TEST_CLASS_NAME = 'TestAutoGen'
SP_OUTPUT_SUPPRESS = True


def get_repository_path(project, bug_id):
    return os.path.join(ROOT_DIR, f'{project}_{bug_id}/')


def parse_method_to_syntax_tree(code_content):
    tokens = javalang.tokenizer.tokenize(code_content)
    parser = javalang.parser.Parser(tokens)
    syntax_tree = parser.parse_member_declaration()
    return syntax_tree


def get_most_common_item(iterator):
    """找到给定迭代器中出现次数最多的元素"""
    counts = Counter(iterator)
    return max(counts.keys(), key=counts.__getitem__)


def run_command(command_list: List, cwd: str) -> str:
    """运行命令并捕获输出"""
    try:
        result = sp.run(command_list, capture_output=True, text=True, cwd=cwd)
        result.check_returncode()  # 检查命令是否成功执行
        return result.stdout.strip()
    except sp.CalledProcessError as e:
        print(f"Command failed with error: {e}")
        return ""


# 获取类路径
def get_classpath(repository_path, src_path, class_name):
    # 根据类名查找对应的.java文件
    find_cmd = ['find', src_path, '-name', f'{class_name}.java']
    grep_cmd = ['grep', '-rh', f'import.*\.{class_name};', '.']
    find_result = run_command(find_cmd, repository_path)
    lines = find_result.split('\n')
    if len(lines) == 2:
        # 如果只找到一个文件，直接返回类路径
        return lines[0].removeprefix(src_path).removesuffix('.java').replace('/', '.')
    else:
        # 如果找到多个文件或找不到文件，使用grep搜索导入语句
        grep_result = run_command(grep_cmd, repository_path)
        grep_result = grep_result.split('\n')
        example_paths = [p.removeprefix('import ').rstrip('\r').rstrip(';') for p in grep_result]
        if len([e for e in example_paths if len(e) > 0]) == 0:
            if len(lines) != 1:
                return lines[0].removeprefix(src_path).removesuffix('.java').replace('/', '.')
            else:
                return None
        else:
            return get_most_common_item(example_paths)  # 返回最常见的类路径


def get_needed_imports(project: str, bug_id: str, test_item: str):
    """获取需要导入的包"""
    # 获取项目仓库路径和测试源代码目录路径
    repository_path = get_repository_path(project, bug_id)
    test_path_prefix = get_test_path_prefix(project, bug_id)

    # 解析测试代码为语法树
    syntax_tree = parse_method_to_syntax_tree(test_item)

    # 定义需要关注的节点类型
    relevant_node_types = (
        javalang.tree.VariableDeclaration,
        javalang.tree.MemberReference,
        javalang.tree.MethodInvocation,
        javalang.tree.ReferenceType,
        javalang.tree.ClassCreator
    )
    exception_node_types = (
        javalang.tree.CatchClauseParameter,
        javalang.tree.MethodDeclaration
    )

    # 初始化需要的类和断言的集合
    needed_classes, needed_asserts = set(), set()

    # 遍历语法树，收集需要的类和断言
    for path, node in syntax_tree:
        if isinstance(node, exception_node_types):
            if isinstance(node, javalang.tree.CatchClauseParameter) and node.types is not None:
                needed_classes.update(node.types)
            elif isinstance(node, javalang.tree.MethodDeclaration) and node.throws is not None:
                needed_classes.update(node.throws)
        if isinstance(node, relevant_node_types):
            if isinstance(node, javalang.tree.VariableDeclaration):
                needed_classes.add(node.type.name)
            elif isinstance(node, javalang.tree.ClassCreator):
                needed_classes.add(node.type.name)
            elif isinstance(node, javalang.tree.ReferenceType):
                needed_classes.add(node.name)
            elif isinstance(node, javalang.tree.MethodInvocation) and (
                    'assert' in node.member or 'fail' == node.member):
                needed_asserts.add(node.member)
            else:
                if node.qualifier is not None and len(node.qualifier) > 0 and node.qualifier[0].isupper():
                    needed_classes.add(node.qualifier.split('.')[0])

    # 获取所有类路径
    needed_classpath_list = []
    for class_name in needed_classes:
        classpath = get_classpath(repository_path, test_path_prefix, class_name)
        if classpath:
            needed_classpath_list.append(classpath)

    return needed_classpath_list, needed_asserts


def get_code_path_prefix(project, bug_id):
    path_prefixes = {
        'Chart': 'source/',
        'Closure': 'src/',
        'Lang': lambda bug: 'src/main/java/' if bug <= 35 else 'src/java/',
        'Math': lambda bug: 'src/main/java/' if bug <= 84 else 'src/java/',
        'Mockito': 'src/',
        'Time': 'src/main/java/',
        'Cli': lambda bug: 'src/java/' if bug <= 29 else 'src/main/java/',
        'Codec': lambda bug: 'src/java/' if bug <= 10 else 'src/main/java/',
        'Collections': 'src/main/java/',
        'Compress': 'src/main/java/',
        'Csv': 'src/main/java/',
        'Gson': 'gson/src/main/java/',
        'JacksonCore': 'src/main/java/',
        'JacksonDatabind': 'src/main/java/',
        'JacksonXml': 'src/main/java/',
        'Jsoup': 'src/main/java/',
        'JxPath': 'src/java/'
    }

    prefix = path_prefixes.get(project, None)
    if prefix is None:
        raise ValueError(f'Unrecognized project {project}')
    return prefix(int(bug_id)) if callable(prefix) else prefix


def get_test_path_prefix(project: str, bug_id: str):
    path_prefixes = {
        'Chart': 'tests/',
        'Closure': 'test/',
        'Lang': lambda bug: 'src/test/java/' if bug <= 35 else 'src/test/',
        'Math': lambda bug: 'src/test/java/' if bug <= 84 else 'src/test/',
        'Mockito': 'test/',
        'Time': 'src/test/java/',
        'Cli': lambda bug: 'src/test/' if bug <= 29 else 'src/test/java/',
        'Codec': lambda bug: 'src/test/' if bug <= 10 else 'src/test/java/',
        'Collections': 'src/test/java/',
        'Compress': 'src/test/java/',
        'Csv': 'src/test/java/',
        'Gson': 'gson/src/test/java/',
        'JacksonCore': 'src/test/java/',
        'JacksonDatabind': 'src/test/java/',
        'JacksonXml': 'src/test/java/',
        'Jsoup': 'src/test/java/',
        'JxPath': 'src/test/'
    }
    prefix = path_prefixes.get(project, None)
    if prefix is None:
        raise ValueError(f'Unrecognized project {project}')
    return prefix(int(bug_id)) if callable(prefix) else prefix


def project_identifying_class(project):
    if project == 'Closure':
        return 'google'
    elif 'Jackson' in project:
        return 'jackson'
    elif 'sslcontext' in project:
        return 'altindag.ssl'
    else:
        return project.lower()


def create_new_test_class(project: str, bug_id: str, test_content: str, needed_classpath_list: List) -> str:
    """create a new class to execute test method"""
    repository_path, test_path_prefix = get_repository_path(project, bug_id), get_test_path_prefix(project, bug_id)

    # created new class content
    file_content = '/* Added by an automated tool. */\n'
    package_list = map(lambda x: '.'.join(x.split('.')[:-1]), needed_classpath_list)
    package_list = [p for p in package_list if project_identifying_class(project) in p]
    package_list = [p for p in package_list if
                    os.path.isdir(os.path.join(repository_path, test_path_prefix, p.replace('.', '/')))]
    if len(package_list) > 0:
        test_package = get_most_common_item(package_list)
        file_content += f'package {test_package};\n\n'
    else:
        test_package = ''
    file_content += 'import junit.framework.TestCase;\n\n'
    for needed_classpath in needed_classpath_list:
        needed_classpath_package = '.'.join(needed_classpath.split('.')[:-1])
        if needed_classpath_package == test_package:
            continue  # already "imported"
        file_content += f'import {needed_classpath};\n'
    file_content += '\n'

    # class instantiation
    file_content += 'public class TestAutoGen extends TestCase {\n'
    file_content += test_content + '\n'
    file_content += '}'

    # File content is complete, now write test file
    test_code_path = os.path.join(repository_path, test_path_prefix, test_package.replace('.', '/'))
    with open(f'{test_code_path}/TestAutoGen.java', 'w') as f:
        f.write(file_content)

    if len(test_package) > 0:
        test_name = test_package + '.TestAutoGen::' + parse_method_to_syntax_tree(test_content).name
    else:
        test_name = 'TestAutoGen::' + parse_method_to_syntax_tree(test_content).name
    return test_name


def is_injectable_test_class(file_content, filepath, test_class_name):
    syntax_tree = javalang.parse.parse(file_content)
    class_def = None
    for path, node in syntax_tree.filter(javalang.tree.ClassDeclaration):
        if node.name == test_class_name:
            class_def = node
            break

    assert class_def is not None, f'Could not find titular class {test_class_name} in {filepath}'
    if 'abstract' in class_def.modifiers:
        return False

    for annotation in class_def.annotations:
        if hasattr(annotation, 'element'):
            anno = annotation.element
            if hasattr(anno, 'type') and anno.type.name == 'Parameterized':
                return False
    return True


def get_best_test_class_for_injection(repository_path: str, test_path: str, test_content: str):
    """get best test class for injection"""
    file_scores = defaultdict(float)
    test_tokens = set([e.value for e in javalang.tokenizer.tokenize(test_content)])
    for path, dirs, files in os.walk(str(os.path.join(repository_path, test_path)), topdown=False):
        for java_file in [f for f in files if f.endswith('.java')]:
            filepath = os.path.join(path, java_file)
            with codecs.open(str(filepath), 'r', encoding='utf-8', errors='ignore') as f:
                file_content = f.read()
            if 'abstract' in file_content or '@RunWith(Parameterized.class)' in file_content:
                if not is_injectable_test_class(filepath, file_content, java_file.removesuffix('.java')):
                    continue
            if '@Ignore' in file_content:
                continue  # these files are ignored when testing
            file_tokens = set([e.value for e in javalang.tokenizer.tokenize(file_content)])
            sim_score = len(test_tokens & file_tokens) / len(test_tokens)
            file_scores[filepath.removeprefix(repository_path)] += sim_score

    # Identifying best file
    best_test_file = sorted(file_scores.keys(), key=lambda x: (file_scores[x], x), reverse=True)[0]
    if best_test_file.startswith('/'):
        best_test_file = best_test_file[1:]
    best_file_path = os.path.join(repository_path, best_test_file)

    return best_file_path, best_test_file


def derive_unhandled_class_imports(test_file_content, needed_classpath_list):
    existing_class_imports = re.findall(r'import (.*);', test_file_content)
    needed_class_list = [e.split('.')[-1] for e in needed_classpath_list]

    already_imported_class_list = []
    for needed_class in needed_class_list:
        for existing_class in existing_class_imports:
            if existing_class.endswith(needed_class):
                already_imported_class_list.append(needed_class)
                break

    unhandled_classpath_list = []
    for needed_classpath in needed_classpath_list:
        import_needed = True
        for already_imported_class in already_imported_class_list:
            if needed_classpath.endswith(already_imported_class):
                import_needed = False
                break
        if import_needed:
            unhandled_classpath_list.append(needed_classpath)

    unhandled_class_imports = []
    # deriving needed imports
    for unhandled_classpath in unhandled_classpath_list:
        ncp_package = '.'.join(unhandled_classpath.split('.')[:-1])
        search_terms = [f'package {ncp_package};', f'import {unhandled_classpath};',
                        f'import static {unhandled_classpath};', f'import {ncp_package}.*;',
                        f'import static {ncp_package}.*;']
        append = True
        for search_term in search_terms:
            if search_term in test_file_content:
                append = False
                break
        if append:
            unhandled_class_imports.append(unhandled_classpath)

    return unhandled_class_imports


def derive_unhandled_assert_imports(test_file_content, needed_assert_list):
    unhandled_assert_imports = []

    # deriving needed asserts
    for needed_assert in needed_assert_list:
        ncp_form = f'static org.junit.Assert.{needed_assert}'
        search_term = f'import {ncp_form};'
        if search_term in test_file_content:
            continue
        unhandled_assert_imports.append(ncp_form)

    return unhandled_assert_imports


def inject_with_imports(best_classpath, best_file_lines, test_content, unhandled_import_list):
    new_test_lines = best_file_lines[:]

    # Adding necessary imports
    import_loc = -1
    for idx, line in enumerate(best_file_lines):
        if 'package' in line:
            import_loc = idx + 1
        if 'import' in line:
            import_loc = idx
            break
    assert import_loc != -1, best_classpath
    new_test_lines = (new_test_lines[:import_loc] + [f'import {ncp};\n' for ncp in unhandled_import_list] +
                      new_test_lines[import_loc:])

    # Adding test to the last line of the titular class
    # change test name to avoid collision
    org_test_name = parse_method_to_syntax_tree(test_content).name
    test_content = test_content.replace('void ' + org_test_name, 'void ' + org_test_name + 'AutoGen')
    # add @Test decorator if necessary
    if '@Test' in ''.join(best_file_lines):
        test_content = '@Test\n' + test_content.strip()

    # find last line of titular class
    syntax_tree = javalang.parse.parse(''.join(new_test_lines))
    is_titular_class = [(e.name == best_classpath.split('.')[-1]) for e in syntax_tree.types]
    assert sum(is_titular_class) == 1, f'Class with same name as classpath {best_classpath} not found.'
    titular_class_idx = is_titular_class.index(True)
    if titular_class_idx + 1 == len(syntax_tree.types):
        start_loc = len(new_test_lines) - 1
    else:
        start_loc = syntax_tree.types[titular_class_idx + 1]._position.line - 1

    final_paren_loc = 0
    for idx in range(start_loc, 0, -1):
        if '}' in new_test_lines[idx]:
            final_paren_loc = idx
            break
    assert final_paren_loc != 0
    new_test_lines = (new_test_lines[:final_paren_loc] + [e + '\n' for e in test_content.split('\n')] +
                      new_test_lines[final_paren_loc:])
    new_file_content = ''.join(new_test_lines)

    return new_file_content, test_content


def inject_test_to_class(project, bug_id, test_content, needed_elements, dry=False):
    """inject test code to exits test class"""
    repository_path, test_path = get_repository_path(project, bug_id), get_test_path_prefix(project, bug_id)
    needed_classpath_list, needed_assert_list = needed_elements

    best_file_path, best_test_file = get_best_test_class_for_injection(repository_path, test_path, test_content)

    with codecs.open(best_file_path, 'r', encoding='utf-8', errors='ignore') as f:
        best_file_lines = f.readlines()
        best_file_content = ''.join(best_file_lines)

    unhandled_import_list = derive_unhandled_class_imports(best_file_content, needed_classpath_list)

    if '@Test' in best_file_content:
        unhandled_import_list.extend(derive_unhandled_assert_imports(best_file_content, needed_assert_list))

    best_classpath = best_test_file.removeprefix(test_path).removesuffix('.java').replace('/', '.').strip('.')
    new_file_content, new_gen_test = inject_with_imports(best_classpath, best_file_lines, test_content,
                                                         unhandled_import_list)

    with open(best_file_path, 'w') as f:
        f.write(new_file_content)

    return f'{best_classpath}::' + parse_method_to_syntax_tree(new_gen_test).name

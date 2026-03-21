import argparse
import glob

from tqdm import tqdm

from post_utils import *

os.environ['PATH'] = os.environ['PATH'] + ':/usr/lib/jvm/default-jvm/bin/:/root/defects4j/framework/bin'


def enforce_static_assertions(test_content):
    """修改生成的测试代码，以确保它使用了静态断言（static assertions）。"""
    if 'Assert.' in test_content:
        test_content = test_content.replace('Assert.fail', 'fail').replace('Assert.assert', 'assert')
    return test_content


def git_reset_and_clean(repository_path):
    sp.run(['git', 'reset', '--hard', 'HEAD'], cwd=repository_path, stdout=sp.DEVNULL, stderr=sp.DEVNULL)
    sp.run(['git', 'clean', '-df'], cwd=repository_path, stdout=sp.DEVNULL, stderr=sp.DEVNULL)


def compile_repository(repository_path: str):
    """尝试编译项目"""
    compile_command = sp.run(['defects4j', 'compile'], stdout=sp.PIPE, stderr=sp.PIPE, cwd=repository_path)
    # 编译失败，处理错误输出
    compile_error_lines = compile_command.stderr.decode('utf-8').split('\n')[2:]
    # 使用正则表达式过滤错误信息
    error_pattern = re.compile(r'^.*\[javac\].*$')
    filtered_errors = filter(
        lambda line: error_pattern.match(line) and 'warning:' not in line and '[javac] [' not in line and
                     '[javac] Note:' not in line and 'compiler be upgraded.' not in line, compile_error_lines
    )
    compile_error_msg = '\n'.join(filtered_errors)
    return compile_command.returncode, compile_error_msg


def running_repository_test(repository_path: str, test_name: str):
    """running automated generate test"""
    command_result = sp.run(['timeout', '1m', 'defects4j', 'test', '-t', test_name], capture_output=True,
                            cwd=repository_path)
    captured_stdout = command_result.stdout.decode()
    if len(captured_stdout) == 0:  # 检查是否有输出，如果没有输出，可能是编译错误导致所有测试失败
        return -1, [test_name]
    else:
        stdout_lines = captured_stdout.split('\n')
        failed_test_num = int(stdout_lines[0].removeprefix('Failing tests:').strip())  # 第一行通常包含失败的测试数量
        failed_tests = [e.strip(' - ') for e in stdout_lines[1:] if len(e) > 1]  # 剩余的行包含失败的测试名称
        assert len(failed_tests) == failed_test_num  # 验证报告的失败测试数量与实际收集到的失败测试数量是否一致
        return 0, failed_tests


def individual_run_test(project: str, bug_id: str, test_content: str, injection: bool) -> dict:
    """"""
    repository_path = get_repository_path(project, bug_id)
    needed_classpath_list, _ = get_needed_imports(project, bug_id, test_content)

    if injection:
        test_name = inject_test_to_class(project, bug_id, test_content, needed_classpath_list)
    else:
        test_name = create_new_test_class(project, bug_id, test_content, needed_classpath_list)

    fib_error_msg = None
    compile_status, compile_message = compile_repository(repository_path)
    if compile_status != 0:
        status = -2
        failed_tests = [test_name]
    else:
        status, failed_tests = running_repository_test(repository_path, test_name)
        if len(failed_tests) > 0:
            with open(os.path.join(repository_path, 'failing_tests'), 'r') as f:
                fib_error_msg = ''.join(f.readlines()[:5])

    if fib_error_msg is not None and 'not found' in fib_error_msg:
        print(f'Warning; test not found for {project}-{bug_id}: {test_name}.')

    return {
        'compile_error': status == -2,
        'runtime_error': status == -1,
        'failed_tests': failed_tests,
        'autogen_failed': len(failed_tests) > 0,
        'fib_error_msg': fib_error_msg,
        'compile_msg': compile_message if status == -2 else None
    }


def format_and_individual_run_test(project: str, bug_id: str, test_content: str, injection: bool) -> dict:
    """run specific version of test"""
    # repository_path = get_repository_path(project, bug_id)
    # git_reset_and_clean(repository_path)  # reset and clean repository
    # execute_info = None
    # if version == 'BUGGY_VERSION' or version == 'PRE_FIX_REVISION':
    #     result = sp.run(['defects4j', 'export', '-p', 'dir.bin.tests'], capture_output=True, cwd=repository_path)
    #     print('Tests path: {}'.format(result.stdout.decode()))
    try:
        test_content = enforce_static_assertions(test_content)
        execute_info = individual_run_test(project, bug_id, test_content, injection)
    except Exception as e:
        execute_info = f'[error] {repr(e)}'
    return execute_info


def checkout_to_specific_version(project, bug_id, version, repository_path) -> bool:
    cp = sp.run(['git', 'checkout', f'D4J_{project}_{bug_id}_{version}'], cwd=repository_path, capture_output=True)
    if cp.returncode != 0:
        return False
    else:
        return True


def execute_test_in_buggy_and_fixed_version(project: str, bug_id: str, test_list: List, injection: bool) -> List:
    """returns results in order of example_tests."""
    print(f'Running experiment for {project}-{bug_id} (injection={injection})')

    buggy_results, fixed_results = [], []

    # reset and clean the repository
    repository_path = get_repository_path(project, bug_id)
    git_reset_and_clean(repository_path=repository_path)

    # export the tests of repository
    result = sp.run(['defects4j', 'export', '-p', 'dir.bin.tests'], capture_output=True, cwd=repository_path)
    print('Tests path: {}'.format(result.stdout.decode()))

    # buggy version
    buggy_version_tag = 'PRE_FIX_REVISION' if injection else 'BUGGY_VERSION'
    if not checkout_to_specific_version(project, bug_id, buggy_version_tag, repository_path):
        return []
    for test_content in test_list:
        git_reset_and_clean(repository_path=repository_path)
        buggy_info = format_and_individual_run_test(project, bug_id, test_content, injection)
        buggy_results.append(buggy_info)

    # fixed version
    git_reset_and_clean(repository_path=repository_path)
    fixed_version_tag = 'POST_FIX_REVISION' if injection else 'FIXED_VERSION'
    if not checkout_to_specific_version(project, bug_id, fixed_version_tag, repository_path):
        return []
    for test_content in test_list:
        sp.run(['git', 'reset', '--hard', 'HEAD'], cwd=repository_path, stdout=sp.DEVNULL, stderr=sp.DEVNULL)
        if injection:
            sp.run(['git', 'clean', '-df'], cwd=repository_path, stdout=sp.DEVNULL, stderr=sp.DEVNULL)
        fixed_info = format_and_individual_run_test(project, bug_id, test_content, injection)
        fixed_results.append(fixed_info)

    # Matching results together
    final_results = []
    for buggy_info, fixed_info in zip(buggy_results, fixed_results):
        if isinstance(buggy_info, str):  # Test is syntactically incorrect (JavaSyntaxError)
            final_results.append(buggy_info)
            continue

        fails_in_buggy_version = any(map(lambda x: 'AutoGen' in x, buggy_info['failed_tests']))
        fails_in_fixed_version = any(map(lambda x: 'AutoGen' in x, fixed_info['failed_tests']))

        final_results.append({
            'buggy': buggy_info,
            'fixed': fixed_info,
            'success': (fails_in_buggy_version and not fails_in_fixed_version),
        })
    return final_results


def parse_arguments():
    parser = argparse.ArgumentParser()
    parser.add_argument('--project', default='Time')
    parser.add_argument('--bug_id', type=int, default=18)
    parser.add_argument('--test_no', type=int, default=None)
    # parser.add_argument('--gen_test_path', default='/root/data/Defects4J/gen_tests/gen_tests')
    parser.add_argument('--gen_test_path', default='../../data/Defects4J/gen_tests/qwen2-7b-instruct/rag_mode_0')
    parser.add_argument('--all', default=True)
    parser.add_argument('--injection', default=False)
    args = parser.parse_args()

    return args


def run_bug_test():
    """run code"""
    # 解析参数
    args = parse_arguments()
    # if args.all:
    #     bug_test_dict = dict()
    #     # get all test of llm generate
    #     bug2tests = defaultdict(list)
    #     for gen_test_file in glob.glob(os.path.join(args.gen_test_path, '*.txt')):
    #         bug_id = '_'.join(os.path.basename(gen_test_file).split('_')[:2])
    #         bug2tests[bug_id].append(gen_test_file)
    #     gen_test_list = glob.glob(os.path.join(args.gen_test_path, '*.txt'))
    #
    #     for gen_test in tqdm(gen_test_list):
    #         project, bug_id = os.path.basename(gen_test).split('_')[:2]
    #
    #         with open(gen_test, 'r') as f:
    #             test_content = f.read().strip()
    #         if test_content.startswith('```') or test_content.endswith('```'):
    #             test_content = test_content.removeprefix('```')
    #             test_content = test_content.removesuffix('```')
    #         project_and_bug_id = project + '-' + bug_id
    #         bug_test_dict[project_and_bug_id] = execute_test_in_buggy_and_fixed_version(project, bug_id, test_content,
    #                                                                                     args.injection)

    if args.all:
        # get all test of llm generate
        bug2tests = defaultdict(list)
        for gen_test_file in glob.glob(os.path.join(args.gen_test_path, '*.txt')):
            bug_id = '_'.join(os.path.basename(gen_test_file).split('_')[:2])
            bug2tests[bug_id].append(gen_test_file)

        exec_results = {}
        for bug_key, tests in tqdm(bug2tests.items()):
            project, bug_id = bug_key.split('_')

            example_tests = []
            for test_file in tests:
                with open(test_file) as f:
                    test_content = f.read().strip()
                if test_content.startswith('```') or test_content.endswith('```'):
                    test_content = test_content.removeprefix('```')
                    test_content = test_content.removesuffix('```')

                example_tests.append(test_content)
            exec_results[bug_key] = execute_test_in_buggy_and_fixed_version(project, bug_id, example_tests,
                                                                            args.injection)


if __name__ == '__main__':
    run_bug_test()

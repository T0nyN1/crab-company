# -*- coding: utf-8 -*-
"""把每个测试类放到自己的进程里同时跑。python3 tests/run.py"""
import os
import subprocess
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_co  # noqa: E402

NAMES = [k for k, v in vars(test_co).items() if isinstance(v, type) and issubclass(v, unittest.TestCase) and unittest.defaultTestLoader.getTestCaseNames(v)]


def one(k):
    return k, subprocess.run([sys.executable, str(HERE / "test_co.py"), k], capture_output=True, text=True)


with ThreadPoolExecutor(6) as ex:
    done = list(ex.map(one, NAMES))
bad = [(k, r) for k, r in done if r.returncode]
for k, r in bad:
    print(f"== {k}\n{r.stderr}")
    if os.environ.get("GITHUB_ACTIONS"):  # GitHub 的日志要登录才能看，写成标注就人人能看
        print(f"::error title={k}::" + r.stderr[-3000:].replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A"))
print(f"{len(done)} 组，{sum(int(r.stderr.split('Ran ')[1].split()[0]) for _, r in done if 'Ran ' in r.stderr)} 项，" + (f"{len(bad)} 组没过" if bad else "全过"))
sys.exit(bool(bad))

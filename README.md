# CodeFix Agent · Python 代码修复与验证

一个用于研究代码修复的 Python Agent。生成器给出候选函数，执行器编译并运行测试。若测试失败且仍有重试机会，分析器提供反馈，生成器据此重试。通过测试后，Ruff 检查代码质量，控制器决定是否接受改写。

## 两分钟跑通一次修复

使用 Python 3.10，在仓库根目录的虚拟环境中执行以下命令。安装依赖后，示例可离线运行，无需 API Key 或模型权重。

```shell
python -m pip install -r requirements.txt
python demo.py
python -m pytest -q
```

示例用固定回复模拟生成和分析两个模型角色，真实执行解析、编译、用例验证、反馈重试和 Ruff 检查。执行日志写入临时目录，退出后自动清理。观察终端最后几行即可看到失败原因和第二轮结果。

```text
Attempt 1: False Test failed for add([2, 3]): expected 5, got -1
Attempt 2: True
def add(a, b):
    return a + b
```

该示例用于验证控制流程，无法衡量模型修复率或延迟收益。

## 设计与取舍

```text
缺陷描述 + 原函数 + 用例
       ↓
生成候选 → 解析 → 编译与测试 ──失败且有剩余轮次──→ 分析反馈 → 重新生成
                    │
                   通过
                    ↓
               Ruff 静态检查
             ┌──────┴──────┐
      无告警或工具不可用    有告警
             │              ↓
             │         尝试改写一次
             │              ↓
             │       复测并重新检查 Ruff
             │         ↙           ↘
             └→ 保留原候选        两项通过才替换
```

- **功能验证**　用例比较实际返回值和预期值。覆盖范围取决于用例，空用例不能证明功能正确。
- **质量检查**　独立解析 Ruff 的 JSON 输出。区分检查通过、有诊断和工具不可用。工具异常时记录警告，保留已通过测试的候选。
- **失败分析**　生成与分析分别由可注入的函数实现。接入模型时，生成端返回带 `<fixed_code>` 的文本，分析端返回含 `status` 和 `hint` 的 JSON 字符串。
- **安全边界**　主循环的 CodeExecutor 在当前 Python 进程中执行代码，只适合可信样例。线程等待超时无法强制终止代码。请勿直接接收外部代码或执行未经审查的模型输出。

## 源码导读

| 入口 | 关注点 |
|---|---|
| [demo.py](demo.py) | 生成与分析函数的注入、三组测试输入 |
| [CoTReActAgent.fix_bug](src/core/cot_react_agent.py) | 迭代控制、错误反馈、反思记忆与技能、会话事件 |
| [check_ruff](src/core/quality.py) | 子进程退出码、超时、结构化诊断 |
| [修复回放测试](tests/test_replay.py) | 功能回退、质量回退、工具异常 |
| [失败样本测试](tests/test_registry.py) | 重复登记去重，人工确认后导出 |

## 独立模块

本仓库选取修复引擎和相关工程模块。以下模块可单独阅读，离线示例没有调用这些路径。

- [多角色编排](src/core/multi_agent_orchestrator.py) 与 [状态管理](src/core/state_manager.py) 包含任务轮次、角色交互和循环检测。部分可选集成未随示例分发。
- [混合检索](src/rag/enterprise_rag_pipeline.py) 与 [双池记忆](src/memory/dual_pool_memory.py) 提供经验检索组件。仓库不附带知识库或向量索引。
- [ShellSandbox](src/sandbox/shell_sandbox.py) 提供子进程执行与资源限制，具体能力依赖操作系统。它不能替代运行不可信代码所需的安全隔离。
- [BadcaseRegistry](src/eval/badcase_registry.py) 管理失败记录与审核状态。导出后还需补充输入和预期输出，才能形成可运行的回归题。[NightlyEvalHarness](src/eval/nightly_harness.py) 需要调用方提供评测函数和数据。

此版本不包含原服务部署、模型训练、历史日志或生产数据。会话记录用于追踪，示例每次从第一轮开始。

## License

[MIT](LICENSE)

# 插件化执行系统

一个使用 Python 标准库实现的插件化执行系统。主程序只负责加载、管理和调度插件，不依赖任何具体业务插件。

## 项目结构

```text
.
├── main.py                 # 命令行入口
├── plugin_system/          # 插件系统核心代码
├── plugins/                # 示例插件目录
├── config/plugins.json     # 插件开关、超时、并发配置
├── examples/input.json     # 示例输入
└── tests/                  # 单元测试
```

## 快速运行

```bash
python main.py list
python main.py run --input-file examples/input.json
python main.py disable word-count
python main.py enable word-count
python -m unittest discover -s tests
```

直接运行 `python main.py` 会使用内置示例输入执行所有已启用插件。

## 插件规范

每个插件是 `plugins/` 目录下的一个 Python 文件，需要暴露名为 `plugin` 的对象：

```python
class MyPlugin:
    name = "my-plugin"
    version = "1.0.0"

    def run(self, data: dict) -> dict:
        return {"message": data.get("message")}

plugin = MyPlugin()
```

要求：

- `name`：插件唯一名称。
- `version`：插件版本。
- `run(data)`：接收 `dict`，返回 `dict`。

## 核心设计

系统分为四层：

- `PluginLoader`：扫描插件目录，导入插件并校验协议。
- `PluginManager`：维护插件启用、禁用、异常状态，并汇总执行结果。
- `SubprocessPluginRunner`：每个插件通过独立子进程执行，支持超时控制和失败隔离。
- `worker`：子进程入口，负责真正调用插件的 `run(data)`。

执行流程：

1. 主程序读取输入数据。
2. 扫描 `plugins/` 目录并加载插件元信息。
3. 跳过禁用或加载异常的插件。
4. 并发执行已启用插件。
5. 汇总每个插件的成功结果或失败原因。

## 已实现能力

- 从指定目录加载插件。
- 插件启用、禁用。
- 插件元信息查询：名称、版本、状态、错误原因。
- 插件执行异常不会导致主程序崩溃。
- 每个插件独立子进程执行，具备失败隔离。
- 捕获插件 stdout，避免插件日志破坏主进程的结构化输出。
- 单插件超时控制。
- 多插件并发执行。
- 每次执行前重新扫描插件目录，可支持轻量级热加载。

## 关键取舍

- 未使用第三方插件框架，核心逻辑全部基于 Python 标准库实现。
- 插件执行使用子进程隔离，比线程更安全，可以处理死循环、长时间阻塞等情况，但进程创建成本更高。
- 当前示例以单文件 Python 插件为主；如果后续需要支持 JS、Go 等插件，可以保留 `PluginManager` 不变，只扩展不同类型的 Runner。

## 未完成但可扩展的方向

- 插件依赖关系和版本约束：可以在插件中增加 `requires` 元信息，并在加载阶段做拓扑排序。
- 更强资源隔离：可以把子进程放入容器或受限用户环境中运行。
- 长驻服务热加载：当前是每次执行前重新扫描，服务化后可以用文件变更事件触发 reload。
- 多语言插件：可以定义统一 JSON 输入输出协议，再为不同语言实现独立 Runner。

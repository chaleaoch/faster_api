# Mission: 读懂 fasterapi 的组合根

## Why

你在维护这个 FastAPI 演示项目。对象组装不在 FastAPI 里，而在 dishka 容器。若把胶水代码当成框架固定写法，改测试、加非 HTTP 入口、或换依赖时都会改错地方。目标是：看到 `create_app` 里的组装代码时，能说出每一段属于谁、为什么在这里。

## Success looks like

- 能把 FastAPI 的 `Depends` 和 dishka 的 Provider / Container 分开
- 能解释 `make_container`、`FastapiProvider`、`extra_providers`、`setup_dishka` 各自的职责
- 能判断一段代码该改 `app/ioc.py`、测试覆盖，还是 FastAPI 路由

## Constraints

- 以本仓库代码为课堂，不另起空项目
- 用中文授课
- 先纠正误判，再展开 dishka 作用域等进阶内容

## Out of scope

- FastAPI 路由、OpenAPI、Pydantic 校验细节（除非组装用到）
- 自己实现一套 DI 容器

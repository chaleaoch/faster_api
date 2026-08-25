# 把 dishka 胶水当成 FastAPI 固定写法

用户点名 `create_app` 里 `make_container(..., extra_providers=(FastapiProvider(), *extra_providers))`，并表示只能把它理解成 FastAPI 的固定写法。这说明：能认出这是「启动时组装」，但还不能按 import 来源划分框架 / 第三方 DI / 本项目函数。后续课要从 import 和职责拆开这三层，而不是先讲 Scope 或 `FromDishka` 细节。

# Dishka × FastAPI 组装 Resources

## Knowledge

- [Dishka: FastAPI integration](https://dishka.readthedocs.io/en/stable/integrations/fastapi.html)
  官方说明：`FastapiProvider()`、`setup_dishka`、`FromDishka`、`DishkaRoute`。明确写了 `FastapiProvider()` 是 optional，仅在 Provider 里要用 `fastapi.Request` / `WebSocket` 时才需要。本课主源。
- [Dishka: Quickstart](https://dishka.readthedocs.io/en/stable/quickstart.html)
  `make_async_container` 接收多个 Provider；框架集成是可选第四步，不是 FastAPI 语法。
- [FastAPI: Dependencies](https://fastapi.tiangolo.com/tutorial/dependencies/)
  FastAPI 自己的 DI：`Depends(callable)`。没有 `Provider`、没有 `make_container`。用来对照「框架固定写法」实际长什么样。
- [本仓库 `app/ioc.py` 与 README「对象组装」](README.md)
  项目自己的组合根：`make_container` 包一层 `make_async_container`；非 HTTP 入口可复用，不必经过 FastAPI。
- 已安装包源码 `dishka.integrations.fastapi.FastapiProvider`
  实现只有两行 `from_context(Request)` / `from_context(WebSocket)`。用来核对文档，而不是猜。

## Wisdom (Communities)

- [Dishka Telegram: reagento_ru](https://t.me/reagento_ru)
  库作者维护的讨论。Use for: 集成边界、作用域、测试覆盖是否合理。
- [FastAPI GitHub Discussions](https://github.com/fastapi/fastapi/discussions)
  Use for: 「这件事该不该用 Depends」这类框架侧判断。

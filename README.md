<div align="center">

[![License](https://img.shields.io/badge/License-MIT-green.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![AstrBot](https://img.shields.io/badge/AstrBot-3.4%2B-orange.svg)](https://github.com/Soulter/AstrBot)
[![GitHub](https://img.shields.io/badge/作者-Shell-blue)](https://github.com/1592363624)

</div>

## 简介

让机器人不需要唤醒词即可触发指令。**对本机所有已启用插件生效**，包括其他作者编写的插件。

## 实现原理

插件注册一个最高优先级的 `CustomFilter`，在 `WakingCheckStage` 遍历 handler 过滤器时，把当前事件的 `is_wake` 与 `is_at_or_wake_command` 置为真。AstrBot 的 `CommandFilter` 依赖这两个公开事件标志，因此后续所有插件的指令都会像带了唤醒前缀一样被命中。

- 不修改、不写入 AstrBot 核心源码（包括 `astrbot/core/pipeline/waking_check/stage.py`）
- 不修改全局 `wake_prefix` 配置，也不保存任何主配置
- 不读取 Dashboard 凭据、不签发 JWT、不调用重启接口
- 已被 `@`、唤醒前缀或私聊自然唤醒时，过滤器直接跳过，不改变原有行为
- 普通聊天且没有指令命中时，抑制默认 LLM 请求，避免把闲聊当成唤醒

## 指令列表

- `免唤醒 status`：查看状态
- `免唤醒 on`：开启功能
- `免唤醒 off`：关闭功能
- `免唤醒 private`：仅在私聊中生效
- `免唤醒 group`：仅在群聊中生效
- `免唤醒 all`：在所有场景中生效

别名：`nowake`、`nowakeword`

## 配置

插件配置保存在自身的 `*_config.json` 中，卸载插件时由 AstrBot 一并清理：

- `enabled`：是否启用，默认 `true`
- `private_only`：仅私聊生效，默认 `false`
- `group_only`：仅群聊生效，默认 `false`

## 兼容说明

旧版本会向主配置的 `wake_prefix` 写入 `*` 并改写核心 `stage.py`。升级到本版本前请手动移除主配置中的 `*`，并把 `stage.py` 恢复为 AstrBot 官方版本；否则残留的旧补丁仍会影响行为。

## 联系作者

- 反馈：[GitHub Issues](https://github.com/1592363624/astrbot_plugin_no_wake/issues)
- QQ群：91219736
- Telegram：[巅峰阁](https://t.me/ShellDFG)

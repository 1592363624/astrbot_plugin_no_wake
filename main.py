"""
免唤醒词插件

通过插件自身的 CustomFilter 在唤醒检查阶段设置事件标志，
使所有插件的指令在没有 wake_prefix 的情况下也能被触发。

不修改 AstrBot 核心文件，不修改全局配置，不重启框架。
"""

from astrbot.api import logger
from astrbot.api.event import filter, AstrMessageEvent
from astrbot.api.event.filter import CustomFilter
from astrbot.api.star import Context, Star
from astrbot.core.config.astrbot_config import AstrBotConfig

# 过滤器与插件实例共享的运行状态。
# 只保存在内存中，配置变更由插件实例落盘到插件自己的配置文件。
_STATE = {
    "enabled": True,
    "private_only": False,
    "group_only": False,
}

_ARTIFICIAL_WAKE_KEY = "no_wake_artificial"


class NoWakeFilter(CustomFilter):
    """在 WakingCheckStage 遍历 handler 时提供一次全局唤醒。

    WakingCheckStage 对任一通过的 handler filter 都会设置 event.is_wake，
    但 CommandFilter 另外要求 event.is_at_or_wake_command 为真。
    本过滤器把两个标志一并置真，因此后续所有插件的指令过滤器都能命中。
    """

    def filter(self, event: AstrMessageEvent, cfg) -> bool:
        if not _STATE["enabled"]:
            return False

        is_private = event.is_private_chat()
        if _STATE["private_only"] and not is_private:
            return False
        if _STATE["group_only"] and is_private:
            return False

        # 已经被 @、唤醒前缀或私聊自然唤醒，不需要也不应干扰。
        if event.is_at_or_wake_command:
            return False

        event.is_wake = True
        event.is_at_or_wake_command = True
        event.set_extra(_ARTIFICIAL_WAKE_KEY, True)
        return True


class NoWakePlugin(Star):
    """免唤醒词插件，支持动态开关。"""

    def __init__(self, context: Context, config: AstrBotConfig):
        super().__init__(context)
        self.config = config
        self._sync_state()

        logger.info(
            "免唤醒词插件已加载 - 启用: %s, 仅私聊: %s, 仅群聊: %s",
            _STATE["enabled"],
            _STATE["private_only"],
            _STATE["group_only"],
        )

    def _sync_state(self) -> None:
        _STATE["enabled"] = bool(self.config.get("enabled", True))
        _STATE["private_only"] = bool(self.config.get("private_only", False))
        _STATE["group_only"] = bool(self.config.get("group_only", False))

    def _save_config(self) -> None:
        try:
            self.config.save_config()
        except Exception as e:
            logger.error(f"保存插件配置失败: {e}")

    @filter.custom_filter(NoWakeFilter, priority=2147483647)
    async def _wake_hook(self, event: AstrMessageEvent):
        """不产生回复的唤醒钩子。

        优先级设为最高，保证本过滤器先于其他插件的 CommandFilter 执行。
        当本次唤醒由插件伪造且没有任何指令命中时，抑制默认 LLM 请求，
        避免群里的普通聊天被当作唤醒消息处理。
        """
        if not event.get_extra(_ARTIFICIAL_WAKE_KEY, False):
            return

        activated_handlers = event.get_extra("activated_handlers", [])
        if len(activated_handlers) == 1:
            event.call_llm = True

    @filter.command("免唤醒", alias={"nowake", "nowakeword"})
    async def toggle_nowake(self, event: AstrMessageEvent, action: str = "status"):
        """
        控制免唤醒词功能
        :param action: 操作类型，可选值：
            - status: 查看当前状态
            - on: 开启功能
            - off: 关闭功能
            - private: 仅私聊启用
            - group: 仅群聊启用
            - all: 所有场景启用
        """
        action = action.lower().strip()

        if action == "status":
            yield event.plain_result(self._get_status_message())
            return

        if action == "on":
            self.config["enabled"] = True
            self._sync_state()
            self._save_config()
            yield event.plain_result("✅ 免唤醒词功能已开启")
            return

        if action == "off":
            self.config["enabled"] = False
            self._sync_state()
            self._save_config()
            yield event.plain_result("❌ 免唤醒词功能已关闭")
            return

        if action == "private":
            self.config["enabled"] = True
            self.config["private_only"] = True
            self.config["group_only"] = False
            self._sync_state()
            self._save_config()
            yield event.plain_result("🔒 免唤醒词功能已开启，仅在私聊中生效")
            return

        if action == "group":
            self.config["enabled"] = True
            self.config["private_only"] = False
            self.config["group_only"] = True
            self._sync_state()
            self._save_config()
            yield event.plain_result("👥 免唤醒词功能已开启，仅在群聊中生效")
            return

        if action == "all":
            self.config["enabled"] = True
            self.config["private_only"] = False
            self.config["group_only"] = False
            self._sync_state()
            self._save_config()
            yield event.plain_result("🌐 免唤醒词功能已开启，在所有场景中生效")
            return

        yield event.plain_result(
            "❓ 未知操作，可用指令：\n"
            "• 免唤醒 status - 查看状态\n"
            "• 免唤醒 on - 开启功能\n"
            "• 免唤醒 off - 关闭功能\n"
            "• 免唤醒 private - 仅私聊启用\n"
            "• 免唤醒 group - 仅群聊启用\n"
            "• 免唤醒 all - 所有场景启用"
        )

    def _get_status_message(self) -> str:
        status = "✅ 已开启" if _STATE["enabled"] else "❌ 已关闭"

        if _STATE["private_only"]:
            scope = "🔒 仅私聊"
        elif _STATE["group_only"]:
            scope = "👥 仅群聊"
        else:
            scope = "🌐 所有场景"

        return (
            "【免唤醒词插件状态】\n"
            f"功能状态：{status}\n"
            f"生效范围：{scope}\n"
            "生效对象：所有已启用插件\n"
            "实现方式：插件自定义过滤器（不修改框架文件）"
        )

    async def terminate(self):
        """插件卸载时关闭免唤醒，避免残留状态。"""
        _STATE["enabled"] = False
        _STATE["private_only"] = False
        _STATE["group_only"] = False

"""Skill 加载工具。

渐进式披露：平时模型只从系统提示词中知道各 skill 的名称与简介，
当某个 skill 的完整工作流对当前任务有帮助时，调用本工具按需加载其全文。
"""

from langchain_core.tools import tool

from skill_loader import get_skill_content, list_skills


@tool
def load_skill(skill_id: str) -> str:
    """加载指定 Skill（技能包）的完整内容。

    平时只知道 skill 的名称与简介（渐进式披露），当需要按某个 skill 的
    完整流程/规范执行任务时，调用本工具加载其全文，再遵循其中的步骤。

    Args:
        skill_id: skill 的唯一标识（取自可用 skill 列表中的 id）。

    Returns:
        该 skill 的完整 Markdown 内容；若不存在则返回可用 skill 提示。
    """
    content = get_skill_content(skill_id)
    if content is None:
        available = ", ".join(s["id"] for s in list_skills())
        return f"未找到 skill「{skill_id}」。当前可用 skill：{available or '（无）'}"
    return content

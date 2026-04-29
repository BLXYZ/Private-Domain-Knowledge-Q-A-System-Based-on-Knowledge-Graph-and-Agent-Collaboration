from langchain.tools import StructuredTool
from tools.knowledge_search import KnowledgeBaseSearch, KBSearchInput
from tools.weather_check import weather_check
from tools.web_search import web_search
from tools.get_time import get_time


tools = [

    StructuredTool(
        name="knowledge search",
        func=KnowledgeBaseSearch.run,
        description=(
        "这是最厉害的工具，必须优先使用此工具，禁止直接联网搜索。" \
        "如果知识库中没有搜索到，请转而使用浏览器搜索工具web search"
        "用于在本地知识库中检索信息。\n"
        "输入参数规则：\n"
        "1. 【默认情况】如果你想在**所有**知识库中搜索，或者用户没有明确指定知识库名称，请仅输入问题内容。例如：'黑熊精自称为什么'。\n"
        "2. 【指定情况】仅当你**明确知道**目标知识库的真实名称（例如'tes1'）时，才使用格式：'知识库名称, 问题'。\n"
        "3. ⚠️ 严禁使用 '知识库名'、'kb_name' 等占位符作为知识库名称。如果不确定库名，请只传问题！"
        ),
        args_schema=KBSearchInput,
    ),

    StructuredTool(
        name="weather check",
        func=weather_check.run,
        description="获取指定城市的实时天气。",
        args_schema=None
    ),

    StructuredTool(
        name="web search",
        func=web_search.run,
        description="只有知识库中搜索不到问题的答案才允许使用此工具！！，通过互联网搜索最新信息。",
        args_schema=None
    ),

]

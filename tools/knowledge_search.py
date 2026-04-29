# knowledge_search.py

from pydantic import BaseModel
import requests
from configs.setting import TIME_OUT


# =======================
# 1. 定义 StructuredTool 输入 Schema
# =======================
class KBSearchInput(BaseModel):
    input_text: str  # 用户输入（可以是“知识库名, 问题” 或 “问题”）


# =======================
# 2. 知识库检索工具主体
# =======================
class KnowledgeBaseSearch:

    # 新增辅助方法：获取当前所有知识库名称
    @staticmethod
    def _get_kb_names():
        list_url = "http://127.0.0.1:8000/knowledgebase/list_kbs"
        try:
            resp = requests.get(list_url, timeout=TIME_OUT)
            if resp.status_code == 200:
                data = resp.json().get("knowledgebases", [])
                # 提取 knowledgebases 列表中的 kb_name
                # 根据原有 search_all_kb 的逻辑，data 是一个字典列表
                return [item.get("kb_name") for item in data if isinstance(item, dict)]
        except Exception:
            pass
        return []

    # 工具主入口
    @staticmethod
    def run(input_text: str):
        """
        自动判断用户输入：
        1) 如果格式是 "kb_name, query" → 优先搜索指定知识库；若不存在，自动转为全库搜索。
        2) 如果格式只有 "query" → 搜索所有知识库
        """

        # 清理 Agent 自动加的奇怪引号
        text = input_text.strip().strip("'").strip('"')

        # ========== 情况 A：用户指定了知识库 ==========
        if "," in text:
            kb_name, query = text.split(",", 1)
            kb_name = kb_name.strip()
            query = query.strip()

            # --- 修改开始：检查知识库是否存在 ---
            existing_kbs = KnowledgeBaseSearch._get_kb_names()
            
            if kb_name in existing_kbs:
                # 知识库存在，正常按指定库搜索
                return KnowledgeBaseSearch.search_one_kb(kb_name, query)
            else:
                # 知识库不存在，执行降级策略：全库搜索
                fallback_result = KnowledgeBaseSearch.search_all_kb(query)
                prefix_msg = f"⚠️ **注意**：系统中不存在名为 `{kb_name}` 的知识库，已自动为您在所有知识库中搜索：\n\n"
                return prefix_msg + fallback_result
            # --- 修改结束 ---

        # ========== 情况 B：用户没有指定知识库 ==========
        return KnowledgeBaseSearch.search_all_kb(text)


    # =======================
    # 搜索指定知识库
    # =======================
    @staticmethod
    def search_one_kb(kb_name: str, query: str):
        """只搜索一个知识库"""
        url = "http://127.0.0.1:8000/knowledgebase/search_kb"
        payload = {"kb_name": kb_name, "query": query}

        try:
            r = requests.post(url, json=payload, timeout=TIME_OUT)
        except Exception as e:
            return f"❌ 网络错误：无法连接后端接口: {e}"

        if r.status_code != 200:
            return f"❌ 知识库 '{kb_name}' 搜索失败：{r.text}"

        results = r.json().get("results", [])
        if not results:
            return f"⚠️ 在知识库 '{kb_name}' 中未找到：{query}"

        # 格式化输出
        answer = f"🎯 在知识库 **{kb_name}** 中搜索：{query}\n\n"
        for r in results:
            answer += (
                f"source: {r.get('source', '')}\n"
                f"content: {r.get('page_content','')}\n"
                "-----------------------------\n"
            )
        return answer


    # =======================
    # 搜索所有知识库
    # =======================
    @staticmethod
    def search_all_kb(query: str):
        """从所有知识库中搜索"""
        list_url = "http://127.0.0.1:8000/knowledgebase/list_kbs"

        # 获取所有知识库
        try:
            resp = requests.get(list_url, timeout=TIME_OUT)
            kb_list = resp.json().get("knowledgebases", [])
        except:
            return "❌ 无法获取知识库列表（/list_kbs 请求失败）"

        if not kb_list:
            return "⚠️ 当前没有任何知识库"

        search_url = "http://127.0.0.1:8000/knowledgebase/search_kb"
        results = []

        # 遍历所有知识库逐一搜索
        for kb in kb_list:
            kb_name = kb["kb_name"]
            payload = {"kb_name": kb_name, "query": query}

            try:
                r = requests.post(search_url, json=payload, timeout=TIME_OUT)
                if r.status_code == 200:
                    for item in r.json().get("results", []):
                        item["kb_name"] = kb_name
                        results.append(item)
            except:
                continue

        if not results:
            return f"⚠️ 所有知识库中均未找到：{query}"

        # 格式化输出
        answer = f"🌍 在所有知识库中搜索：{query}\n\n"
        for r in results:
            answer += (
                f"📚 KB：{r['kb_name']}\n"
                f"source: {r.get('source', '')}\n"
                f"content: {r.get('page_content', '')}\n"
                "---------------------------\n"
            )
        return answer
import json
import os
import jieba
from fastapi import APIRouter, Body
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain.embeddings.base import Embeddings
from langchain.prompts import PromptTemplate
from langchain_community.vectorstores import FAISS
from langchain_community.retrievers import BM25Retriever
from langchain.retrievers import EnsembleRetriever
from configs.setting import chat_model_name, api_key, base_url, KB_DIR
from knowledgebase_server.graph_handler import GraphHandler  # 导入图谱处理器

# 初始化路由
eval_router = APIRouter(prefix="/eval", tags=["Evaluation (可信度评估)"])

# ==========================================
# 🔧 1. 本地初始化 Embedding 模型
# ==========================================
class CustomEmbeddingModel(Embeddings):
    def __init__(self, model, model_name):
        self.model = model
        self.model_name = model_name

    def embed_documents(self, texts):
        return [self.model.client.create(model=self.model_name, input=text).data[0].embedding for text in texts]
    
    def embed_query(self, text):
        return self.model.client.create(model=self.model_name, input=text).data[0].embedding

embedding = OpenAIEmbeddings(api_key=api_key, base_url=base_url)
embedding_model = CustomEmbeddingModel(embedding, "BAAI/bge-large-zh-v1.5")

# ==========================================
# 🔧 2. 初始化 LLM
# ==========================================
llm = ChatOpenAI(
    model=chat_model_name,
    api_key=api_key,
    base_url=base_url,
    temperature=0  # 评估需要客观
)

# 定义裁判 Prompt
JUDGE_PROMPT = PromptTemplate(
    template="""
    你是一个专业的RAG系统评估专家。请根据以下信息对 AI 的回答进行打分（0-1分）。
    
    【用户问题】：{query}
    【检索到的参考文档】：{contexts}
    【AI 生成的回答】：{answer}
    
    请从以下两个维度进行评估：
    1. **忠实度 (Faithfulness)**: AI 的回答是否完全基于参考文档？有没有编造（幻觉）？(1分表示完全忠实，0分表示完全瞎编)
    2. **相关性 (Relevance)**: AI 的回答是否直接、准确地回答了用户的问题？(1分表示完美切题，0分表示答非所问)
    
    请严格按照以下 JSON 格式输出，不要输出其他废话：
    {{
        "faithfulness_score": 0.9,
        "faithfulness_reason": "理由...",
        "relevance_score": 0.8,
        "relevance_reason": "理由..."
    }}
    """,
    input_variables=["query", "contexts", "answer"]
)

# --------------------------------------------------------------------------
# 接口 1: 纯评估接口
# --------------------------------------------------------------------------
@eval_router.post("/analyze_trustworthiness")
async def analyze_trustworthiness(
    query: str = Body(..., description="用户问题"),
    contexts: list = Body(..., description="参考上下文列表"),
    answer: str = Body(..., description="AI生成的答案")
):
    try:
        context_text = "\n\n".join([f"[{i+1}] {str(c)}" for i, c in enumerate(contexts)])
        prompt = JUDGE_PROMPT.format(query=query, contexts=context_text, answer=answer)
        response = llm.invoke(prompt)
        
        content = response.content.strip()
        if content.startswith("```json"): content = content[7:-3]
        elif content.startswith("```"): content = content[3:-3]
            
        return json.loads(content)
    except Exception as e:
        return {
            "faithfulness_score": 0, 
            "faithfulness_reason": f"评估失败: {e}",
            "relevance_score": 0,
            "relevance_reason": "无法执行评估"
        }

# --------------------------------------------------------------------------
# 接口 2: 一条龙测试接口 (升级为：图谱 + 混合检索)
# --------------------------------------------------------------------------
@eval_router.post("/test_and_analyze")
async def test_and_analyze(
    kb_name: str = Body(..., description="知识库名称"),
    query: str = Body(..., description="测试问题")
):
    """
    聚合接口：自动执行 RAG 检索 -> LLM 生成 -> 评估打分
    已升级：检索逻辑与主搜索接口完全一致 (Graph + BM25 + Vector)
    """
    kb_path = os.path.join(KB_DIR, f'{kb_name}.faiss')
    final_contexts = []
    
    if os.path.exists(kb_path):
        try:
            # ----------------------------------------------
            # 1. 混合检索 (Vector + BM25)
            # ----------------------------------------------
            # 加载向量库
            vector_store = FAISS.load_local(kb_path, embedding_model, allow_dangerous_deserialization=True)
            faiss_retriever = vector_store.as_retriever(search_kwargs={"k": 2})
            
            # 构建 BM25
            docs = list(vector_store.docstore._dict.values())
            bm25_retriever = BM25Retriever.from_documents(docs, preprocess_func=jieba.lcut_for_search)
            bm25_retriever.k = 2
            
            # 组合
            ensemble_retriever = EnsembleRetriever(retrievers=[bm25_retriever, faiss_retriever], weights=[0.5, 0.5])
            contexts = ensemble_retriever.invoke(query)
            
            # ----------------------------------------------
            # 2. 知识图谱检索 (GraphRAG)
            # ----------------------------------------------
            graph_results = []
            try:
                graph_handler = GraphHandler(kb_name)
                graph_content = graph_handler.search_graph(query)
                if graph_content:
                    graph_results.append(f"【图谱关联信息】:\n{graph_content}")
            except Exception as e:
                print(f"图谱检索跳过: {e}")
            
            # ----------------------------------------------
            # 3. 合并结果
            # ----------------------------------------------
            # 提取文本内容
            normal_contents = [c.page_content for c in contexts]
            # 图谱结果放最前面
            final_contexts = graph_results + normal_contents

        except Exception as e:
            return {"error": f"知识库检索失败: {str(e)}", "scores": {}}
    else:
        return {"error": "知识库不存在", "scores": {}}
    
    # ==========================
    # 步骤 2: 执行生成 (Generation)
    # ==========================
    if not final_contexts:
        answer_text = "抱歉，在知识库中未找到相关信息。"
        context_block = "（无检索结果）"
    else:
        context_block = "\n\n".join([f"材料{i+1}: {c}" for i, c in enumerate(final_contexts)])
        
        rag_prompt = f"""
        请根据以下参考资料回答问题。如果资料中没有答案，请说不知道。
        
        【参考资料】：
        {context_block}
        
        【问题】：{query}
        """
        try:
            answer_resp = llm.invoke(rag_prompt)
            answer_text = answer_resp.content
        except Exception as e:
            answer_text = f"生成回答时出错: {str(e)}"

    # ==========================
    # 步骤 3: 执行评估 (Evaluation)
    # ==========================
    eval_prompt = JUDGE_PROMPT.format(query=query, contexts=context_block, answer=answer_text)
    
    scores = {}
    try:
        eval_resp = llm.invoke(eval_prompt)
        content = eval_resp.content.strip()
        
        if content.startswith("```json"): content = content[7:-3]
        elif content.startswith("```"): content = content[3:-3]
            
        scores = json.loads(content)
    except Exception as e:
        scores = {
            "faithfulness_score": 0, 
            "relevance_score": 0, 
            "faithfulness_reason": "评估解析失败",
            "relevance_reason": str(e)
        }

    return {
        "kb_name": kb_name,
        "query": query,
        "contexts": final_contexts,
        "answer": answer_text,
        "scores": scores
    }
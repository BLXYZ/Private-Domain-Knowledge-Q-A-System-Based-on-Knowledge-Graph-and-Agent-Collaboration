import os
import networkx as nx
import pickle
import matplotlib

# 【关键配置】必须在导入 pyplot 之前设置后端
matplotlib.use('Agg') 
import matplotlib.pyplot as plt
from matplotlib import font_manager

from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain.prompts import PromptTemplate
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain.embeddings.base import Embeddings

from configs.setting import KB_DIR, chat_model_name, api_key, base_url

# ==========================================
# 🔧 字体加载逻辑 (防乱码)
# ==========================================
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_PATH = os.path.join(BASE_DIR, "fonts", "SimHei.ttf")
custom_font_name = None

if os.path.exists(FONT_PATH):
    try:
        from matplotlib.font_manager import FontProperties, fontManager
        font = FontProperties(fname=FONT_PATH)
        custom_font_name = font.get_name()
        fontManager.addfont(FONT_PATH)
        plt.rcParams['font.family'] = custom_font_name
        plt.rcParams['font.sans-serif'] = [custom_font_name]
        plt.rcParams['axes.unicode_minus'] = False
        print(f"[Font] 成功加载中文字体: {custom_font_name}")
    except Exception as e:
        print(f"[Font] 字体加载失败: {e}")
        import traceback
        traceback.print_exc()
else:
    print(f"[Font] 字体文件不存在: {FONT_PATH}")

# 初始化 LLM
llm = ChatOpenAI(
    model=chat_model_name,
    api_key=api_key,
    base_url=base_url,
    temperature=0.1 # 低温度以保证事实性
)

# ==========================================
# 🧠 Embedding 模型封装 (用于节点向量化)
# ==========================================
class CustomEmbeddingModel(Embeddings):
    def __init__(self, model, model_name):
        self.model = model
        self.model_name = model_name

    def embed_documents(self, texts):
        # 简单实现，生产环境可考虑 batch 处理
        return [self.model.client.create(model=self.model_name, input=text).data[0].embedding for text in texts]
    
    def embed_query(self, text):
        return self.model.client.create(model=self.model_name, input=text).data[0].embedding

# 🚀 优化后的提取 Prompt 
TRIPLET_PROMPT = PromptTemplate(
    template="""
    你是一个精通文本分析的知识图谱专家。请从以下文本中提取【明确的】实体关系三元组。
    
    【提取规则】：
    1. 格式严格为：实体1|关系|实体2
    2. 关系必须精准：
       - 如果是“自称”、“即”、“就是”，关系请用“是”或“别名”。
       - 不要把“自称”提取为“碰到”或“看见”。
    3. ❌ 严禁提取代词（他、她、它、二人、这和尚）。请根据上下文替换为具体人名（如“黑熊精”、“金池长老”）。
    4. ❌ 过滤掉无意义的通用词（如“一个人”、“这时候”）。
    5. 实体名称尽量精简（如“黑熊精”而不是“山上的黑熊精”）。
    6. 如果文本中没有明确的实体关系，请不要输出任何内容。
    
    文本：{text}
    
    输出（每行一个）：
    """,
    input_variables=["text"]
)

class GraphHandler:
    def __init__(self, kb_name):
        self.kb_name = kb_name
        self.graph_path = os.path.join(KB_DIR, f"{kb_name}_graph.pkl")
        self.node_kb_path = os.path.join(KB_DIR, f"{kb_name}_nodes.faiss") # 🚀 节点向量库路径
        self.graph = self.load_graph()
        
        # 🚀 初始化 Embedding 模型
        self._init_embedding()

    def _init_embedding(self):
        try:
            base_embedding = OpenAIEmbeddings(api_key=api_key, base_url=base_url)
            self.embedding_model = CustomEmbeddingModel(base_embedding, "BAAI/bge-large-zh-v1.5")
        except Exception as e:
            print(f"Embedding模型初始化失败: {e}")
            self.embedding_model = None

    def load_graph(self):
        if os.path.exists(self.graph_path):
            with open(self.graph_path, 'rb') as f:
                try:
                    return pickle.load(f)
                except:
                    return nx.Graph()
        return nx.Graph()

    def save_graph(self):
        with open(self.graph_path, 'wb') as f:
            pickle.dump(self.graph, f)

    # 🚀【新增】更新节点向量索引
    def update_node_index(self):
        """将图谱中所有节点建立向量索引，用于模糊检索"""
        nodes = list(self.graph.nodes())
        if not nodes or not self.embedding_model:
            return

        print(f"正在更新图谱节点索引，当前节点数: {len(nodes)}...")
        try:
            # 将节点名封装为 Document
            docs = [Document(page_content=node, metadata={"node": node}) for node in nodes]
            
            # 创建/覆盖 FAISS 索引
            vector_store = FAISS.from_documents(docs, self.embedding_model)
            vector_store.save_local(self.node_kb_path)
            print("图谱节点向量索引更新完成。")
        except Exception as e:
            print(f"更新节点索引失败: {e}")

    # 🚀【修改】增加 source_file 参数，记录关系来源
    def build_graph_from_chunks(self, chunks, source_file=None):
        print(f"正在为知识库 {self.kb_name} 构建图谱 (来源: {source_file})...")
        count = 0
        for chunk in chunks:
            text = chunk.page_content
            try:
                if len(text) > 1000:
                    text = text[:1000]
                
                response = llm.invoke(TRIPLET_PROMPT.format(text=text))
                content = response.content.strip()
                
                if "```" in content:
                    content = content.replace("```", "").strip()

                triplets = content.split('\n')
                for triplet in triplets:
                    parts = triplet.split('|')
                    if len(parts) == 3:
                        sub = parts[0].strip()
                        rel = parts[1].strip()
                        obj = parts[2].strip()
                        
                        if len(sub) > 15 or len(obj) > 15 or len(sub) < 1 or len(obj) < 1:
                            continue
                        if sub == obj: 
                            continue
                            
                        # 核心：将 source_file 存入边的属性中
                        self.graph.add_edge(sub, obj, relation=rel, source=source_file)
                        count += 1
            except Exception as e:
                print(f"图谱提取微小错误: {e}")
        
        self.save_graph()
        # 🚀 构建完成后更新节点索引
        self.update_node_index()
        print(f"图谱构建完成，新增边数: {count}，总节点: {self.graph.number_of_nodes()}")

    # 🚀【新增】根据来源文件删除节点和边
    def delete_by_source(self, source_file):
        """删除指定来源文件的所有关系边"""
        if not source_file:
            return 0
            
        print(f"正在从图谱中移除文件关联: {source_file}")
        
        # 找出所有属性中 source 等于目标文件的边
        edges_to_remove = []
        for u, v, data in self.graph.edges(data=True):
            if data.get('source') == source_file:
                edges_to_remove.append((u, v))
        
        # 执行删除
        for u, v in edges_to_remove:
            self.graph.remove_edge(u, v)
            
        # 清理孤立节点 (没有任何边的节点)
        self.graph.remove_nodes_from(list(nx.isolates(self.graph)))
        
        self.save_graph()
        # 🚀 删除完成后更新节点索引
        self.update_node_index()
        
        print(f"已移除 {len(edges_to_remove)} 条关联边")
        return len(edges_to_remove)

    # 🚀【核心修改】基于语义相似度检索节点，再查找邻居
    def search_graph(self, query, depth=1):
        related_info = set()
        found_nodes = []

        # 1. 尝试使用向量检索模糊匹配节点
        if os.path.exists(self.node_kb_path) and self.embedding_model:
            try:
                vector_store = FAISS.load_local(
                    self.node_kb_path, 
                    self.embedding_model, 
                    allow_dangerous_deserialization=True
                )
                # 检索 Top 5 相似节点
                retriever = vector_store.as_retriever(search_kwargs={"k": 5})
                docs = retriever.invoke(query)
                found_nodes = [doc.page_content for doc in docs]
                print(f"[Graph Search] 向量检索匹配到的节点: {found_nodes}")
            except Exception as e:
                print(f"[Graph Search] 向量检索失败，回退到关键词匹配: {e}")
                found_nodes = [node for node in self.graph.nodes if node in query]
        else:
            # 回退：如果没有索引，使用简单的字符串包含匹配
            found_nodes = [node for node in self.graph.nodes if node in query]
        
        # 2. 遍历找到的节点，获取其邻居信息
        for node in found_nodes:
            # 确保节点确实还在图中（防止索引未同步）
            if not self.graph.has_node(node):
                continue

            neighbors = list(self.graph.neighbors(node))
            for neighbor in neighbors[:8]: # 限制每个节点的邻居数量，防止上下文爆炸
                edge_data = self.graph.get_edge_data(node, neighbor)
                relation = edge_data.get('relation', '关联')
                related_info.add(f"{node} {relation} {neighbor}")
        
        return "\n".join(list(related_info))

    def visualize(self):
        plt.figure(figsize=(12, 10))
        if self.graph.number_of_nodes() == 0:
            plt.text(0.5, 0.5, "No Graph Data", ha='center', fontsize=20)
            img_path = os.path.join(KB_DIR, f"{self.kb_name}_graph.png")
            plt.savefig(img_path)
            plt.close()
            return img_path
            
        pos = nx.spring_layout(self.graph, k=0.8, iterations=50)
        nx.draw_networkx_nodes(self.graph, pos, node_color='#87CEFA', node_size=2500, alpha=0.9)
        nx.draw_networkx_edges(self.graph, pos, edge_color='#D3D3D3')
        
        nx.draw_networkx_labels(self.graph, pos, font_size=10, font_family=custom_font_name)
        
        edge_labels = nx.get_edge_attributes(self.graph, 'relation')
        nx.draw_networkx_edge_labels(self.graph, pos, edge_labels=edge_labels, font_size=8, font_color='red', font_family=custom_font_name)
        
        plt.title(f"Knowledge Graph: {self.kb_name}", fontsize=15, fontfamily=custom_font_name)
        
        img_path = os.path.join(KB_DIR, f"{self.kb_name}_graph.png")
        plt.savefig(img_path, format='png', bbox_inches='tight', dpi=100)
        plt.close()
        return img_path
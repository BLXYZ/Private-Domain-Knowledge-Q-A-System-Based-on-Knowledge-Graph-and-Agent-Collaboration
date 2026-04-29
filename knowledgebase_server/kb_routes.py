import os
import shutil
import jieba
import docx
import fitz  # PyMuPDF for PDF 预览
from typing import List
from fastapi import HTTPException, APIRouter, Body, UploadFile, File, Form, Query
from fastapi.responses import FileResponse
from langchain_community.vectorstores import FAISS
from langchain_community.retrievers import BM25Retriever
from langchain.retrievers import EnsembleRetriever
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain.embeddings.base import Embeddings

from configs.setting import KB_DIR, api_key, base_url, FILE_STORAGE_DIR, embedding_model_path
from db_server.base import session, Session, KBFiles
from db_server.knowledge_base_repository import add_kb_to_db, del_kb_from_db, list_kb_from_db
from knowledgebase_server.loader.loader import data_loader
from knowledgebase_server.graph_handler import GraphHandler
from utils.states_utils import get_kb_stats

# ---------------------------------------------------------
# 初始化 Router
# ---------------------------------------------------------
kb_router = APIRouter(prefix="/knowledgebase", tags=["Knowledge Bases Management"])
os.makedirs(KB_DIR, exist_ok=True)


# ---------------------------------------------------------
# 系统监控 - 获取知识库统计信息
# ---------------------------------------------------------
@kb_router.get("/stats")
def get_stats():
    """获取知识库统计信息"""
    try:
        stats = get_kb_stats()
        return {
            "success": True,
            "stats": stats
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ---------------------------------------------------------
# 嵌入模型封装
# ---------------------------------------------------------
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


# ---------------------------------------------------------
# 1️⃣ 创建知识库
# ---------------------------------------------------------
@kb_router.post("/create_kb")
async def create_kb(
    kb_name: str = Body(..., description="知识库名称"),  
    kb_info: str = Body("", description="知识库简介"), 
):
    kb_path = os.path.join(KB_DIR, f"{kb_name}.faiss")
    if os.path.exists(kb_path):
        raise HTTPException(status_code=400, detail="知识库已经存在")
    
    doc = Document(page_content="init", metadata={})
    vector_store = FAISS.from_documents([doc], embedding_model, normalize_L2=True)
    ids = list(vector_store.docstore._dict.keys())
    vector_store.delete(ids)
    vector_store.save_local(kb_path)
    add_kb_to_db(session, kb_name, kb_info)
    return {"message": f"知识库 {kb_name} 创建成功"}


# ---------------------------------------------------------
# 2️⃣ 删除知识库
# ---------------------------------------------------------
@kb_router.delete("/delete_kb")
async def delete_kb(kb_name: str):
    kb_path = os.path.join(KB_DIR, f"{kb_name}.faiss")
    kb_files_path = os.path.join(FILE_STORAGE_DIR, kb_name)
    if not os.path.exists(kb_path):
        raise HTTPException(status_code=404, detail="知识库不存在")

    shutil.rmtree(kb_path)
    if os.path.exists(kb_files_path):
        shutil.rmtree(kb_files_path)

    del_kb_from_db(session, kb_name)
    return {"message": f"知识库 {kb_name} 删除成功"}


# ---------------------------------------------------------
# 3️⃣ 列出知识库
# ---------------------------------------------------------
@kb_router.get("/list_kbs")
async def list_kbs():
    return {"knowledgebases": list_kb_from_db(session)}


# ---------------------------------------------------------
# 4️⃣ 上传文件 + 向量化 + 构建图谱 (带来源标记)
# ---------------------------------------------------------
@kb_router.post("/upload_docs")
async def upload_docs(
    files: List[UploadFile] = File(...),
    kb_name: str = Form(..., description='知识库名称'),
    chunk_size: int = Form(128),
    chunk_overlap: int = Form(20),
):
    kb_path = os.path.join(KB_DIR, f'{kb_name}.faiss')
    kb_file_storage_path = os.path.join(FILE_STORAGE_DIR, kb_name)
    if not os.path.exists(kb_path):
        raise HTTPException(status_code=404, detail="知识库不存在")
    
    os.makedirs(kb_file_storage_path, exist_ok=True)

    updated_file = []
    for file in files:
        file_path = os.path.join(kb_file_storage_path, file.filename)
        content = file.file.read()
        with open(file_path, 'wb') as f:
            f.write(content)

        # 加载器处理
        loader = data_loader().get_loader(file_path)
        docs = loader.load()

        # 分割文本
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", " ", ".", ",", "，", "。", ""]
        )
        chunks = text_splitter.split_documents(docs)
        
        # 写入向量数据库
        vectorstore = FAISS.load_local(kb_path, embedding_model, allow_dangerous_deserialization=True)
        vectorstore.add_documents(chunks)
        vectorstore.save_local(kb_path)
        
        # -----------------------------------------------
        # 🚀【核心】构建/更新知识图谱 (传入来源文件名)
        # -----------------------------------------------
        try:
            print(f"正在为文件 {file.filename} 构建图谱...")
            graph_handler = GraphHandler(kb_name)
            # 传入 source_file 参数
            graph_handler.build_graph_from_chunks(chunks, source_file=file.filename)
        except Exception as e:
            print(f"⚠️ 图谱构建失败: {e}")

        updated_file.append(file.filename)

        # 写入数据库
        db = Session()
        kb_file = KBFiles(
            kb_name=kb_name,
            file_name=file.filename,
            file_path=file_path,
            file_size=os.path.getsize(file_path),
        )
        db.add(kb_file)
        db.commit()
        db.close()

    return {"message": f"文件 {updated_file} 成功添加到 {kb_name}"}


# ---------------------------------------------------------
# 5️⃣ 知识库检索 (混合检索 + 图谱检索)
# ---------------------------------------------------------
@kb_router.post("/search_kb")
async def search_kb(kb_name: str = Body(...), query: str = Body(...)):
    kb_path = os.path.join(KB_DIR, f'{kb_name}.faiss')
    if not os.path.exists(kb_path):
        raise HTTPException(status_code=404, detail="知识库不存在")

    # 1. 混合检索
    vector_store = FAISS.load_local(kb_path, embedding_model, allow_dangerous_deserialization=True)
    faiss_retriever = vector_store.as_retriever(search_kwargs={"k": 2})
    
    docs = list(vector_store.docstore._dict.values())
    bm25_retriever = BM25Retriever.from_documents(docs, preprocess_func=jieba.lcut_for_search)
    bm25_retriever.k = 2
    
    ensemble_retriever = EnsembleRetriever(retrievers=[bm25_retriever, faiss_retriever], weights=[0.5, 0.5])
    contexts = ensemble_retriever.invoke(query)

    # 2. 知识图谱检索
    graph_results = []
    try:
        graph_handler = GraphHandler(kb_name)
        graph_content = graph_handler.search_graph(query)
        if graph_content:
            graph_results.append({
                "source": "Knowledge Graph",
                "page_content": f"【图谱关联信息】:\n{graph_content}"
            })
            print(f"[GraphRAG] 成功检索到图谱信息: {len(graph_content)} 字符")
    except Exception as e:
        print(f"[GraphRAG] 图谱检索跳过: {e}")

    # 3. 结果合并
    normal_results = [
        {"source": c.metadata.get("source", ""), "page_content": c.page_content}
        for c in contexts
    ]
    final_results = graph_results + normal_results

    return {"results": final_results}


# ---------------------------------------------------------
# 6️⃣ 列出知识库文件
# ---------------------------------------------------------
@kb_router.get("/list_files/{kb_name}")
def list_files(kb_name: str):
    db = Session()
    files = db.query(KBFiles).filter(KBFiles.kb_name == kb_name).all()
    db.close()
    return [
        {"file_name": f.file_name, "file_size": f.file_size, "upload_time": f.upload_time}
        for f in files
    ]


# ---------------------------------------------------------
# 7️⃣ 文件预览接口
# ---------------------------------------------------------
@kb_router.get("/preview_file/")
def preview_file(kb_name: str, file_name: str):
    kb_file_storage_path = os.path.join(FILE_STORAGE_DIR, kb_name)
    path = os.path.join(kb_file_storage_path, file_name)

    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="文件不存在")

    ext = os.path.splitext(path)[-1].lower()
    preview_text = ""

    try:
        if ext == ".txt":
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                preview_text = f.read(1000)
        elif ext in [".docx", ".doc"]:
            doc = docx.Document(path)
            paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
            preview_text = "\n".join(paragraphs[:30])
        elif ext == ".pdf":
            pdf = fitz.open(path)
            text_list = []
            for page in pdf:
                text = page.get_text("text")
                if text:
                    text_list.append(text)
                if len(text_list) > 5:
                    break
            preview_text = "\n".join(text_list)
            pdf.close()
        else:
            preview_text = "⚠️ 暂不支持该文件类型预览。"

        preview_text = preview_text[:2000] + ("..." if len(preview_text) > 2000 else "")
        return {"preview": preview_text}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"预览文件出错: {e}")


# ---------------------------------------------------------
# 8️⃣ 删除知识库文件 (自动同步 FAISS 和 图谱)
# ---------------------------------------------------------
@kb_router.delete("/delete_file")
async def delete_file(
    kb_name: str = Query(..., description="知识库名称"),
    file_name: str = Query(..., description="要删除的文件名"),
):
    try:
        kb_file_storage_path = os.path.join(FILE_STORAGE_DIR, kb_name)
        target_file = os.path.join(kb_file_storage_path, file_name)
        kb_path = os.path.join(KB_DIR, f"{kb_name}.faiss")

        if not os.path.exists(target_file):
            raise HTTPException(status_code=404, detail="文件不存在")

        # 1. 删除本地文件
        os.remove(target_file)

        # 2. 删除数据库记录
        db = Session()
        deleted_rows = db.query(KBFiles).filter(
            KBFiles.kb_name == kb_name,
            KBFiles.file_name == file_name
        ).delete()
        db.commit()
        db.close()

        # 3. 自动同步 FAISS 向量库
        if os.path.exists(kb_path):
            try:
                vectorstore = FAISS.load_local(
                    kb_path, embedding_model, allow_dangerous_deserialization=True
                )
                all_docs = list(vectorstore.docstore._dict.items())
                to_delete_ids = [
                    doc_id for doc_id, doc in all_docs
                    if file_name in doc.metadata.get("source", "")
                ]

                if to_delete_ids:
                    vectorstore.delete(to_delete_ids)
                    vectorstore.save_local(kb_path)
                    msg_vec = f"🧠 已从向量库中移除 {len(to_delete_ids)} 条关联向量。"
                else:
                    msg_vec = "ℹ️ 向量库中未找到与该文件关联的向量记录。"
            except Exception as e:
                msg_vec = f"⚠️ 更新向量库时出错：{e}"
        else:
            msg_vec = "⚠️ 向量库不存在，跳过同步。"

        # 4. 🚀【新增】自动同步知识图谱 (删除对应的边)
        msg_graph = ""
        try:
            graph_handler = GraphHandler(kb_name)
            deleted_count = graph_handler.delete_by_source(file_name)
            
            if deleted_count > 0:
                msg_graph = f"🕸️ 已从图谱中移除 {deleted_count} 条关联关系。"
            else:
                msg_graph = "🕸️ 图谱中未找到该文件的关联数据（可能是旧数据或未提取到关系）。"
        except Exception as e:
            msg_graph = f"⚠️ 图谱同步失败: {e}"

        return {
            "success": True,
            "message": f"✅ 文件 **{file_name}** 删除成功。\n\n{msg_vec}\n{msg_graph}",
            "deleted_rows": deleted_rows
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除文件出错: {e}")


# ---------------------------------------------------------
# 9️⃣ 获取/生成知识图谱图片接口
# ---------------------------------------------------------
@kb_router.get("/get_graph_image")
def get_graph_image(kb_name: str = Query(..., description="知识库名称")):
    try:
        kb_file_storage_path = os.path.join(FILE_STORAGE_DIR, kb_name)
        if not os.path.exists(kb_file_storage_path):
             raise HTTPException(status_code=404, detail="知识库不存在")
             
        handler = GraphHandler(kb_name)
        
        if handler.graph.number_of_nodes() == 0:
            raise HTTPException(status_code=400, detail="该知识库暂无图谱数据（请先上传文档并等待解析）")
            
        img_path = handler.visualize()
        
        if not os.path.exists(img_path) or os.path.getsize(img_path) == 0:
             raise HTTPException(status_code=500, detail="图片生成失败（文件为空）")

        return FileResponse(img_path)
            
    except HTTPException as he:
        raise he
    except Exception as e:
        print(f"获取图谱失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取图谱出错: {str(e)}")
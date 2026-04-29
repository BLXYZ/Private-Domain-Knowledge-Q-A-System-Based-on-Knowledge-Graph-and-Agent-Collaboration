import sqlite3, os, glob

DB_PATH = "db_server/data/info.db"
KB_DIR = "knowledgebases"     # 向量库存放路径
DATA_DIR = "data"             # 文件数据存放路径


def get_kb_stats():
    """统计知识库数量、简介字数、文件数量、向量库条目数"""
    if not os.path.exists(DB_PATH):
        return {"知识库总数": 0, "简介总字数": 0, "文件总数": 0, "向量库条目数": 0}

    # === 1️⃣ 从数据库读取知识库总数、简介字数 ===
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*), SUM(LENGTH(kb_info)) FROM knowledge_bases")
    kb_count, info_size = cur.fetchone() or (0, 0)

    # === 2️⃣ 计算知识库数量（文件夹数） ===
    kb_folders = []
    if os.path.exists(DATA_DIR):
        for folder in os.listdir(DATA_DIR):
            kb_path = os.path.join(DATA_DIR, folder)
            if os.path.isdir(kb_path):
                kb_folders.append(folder)

    # === 3️⃣ 统计所有知识库中的文件总数 ===
    total_files = 0
    for folder in kb_folders:
        kb_data_path = os.path.join(DATA_DIR, folder)
        if os.path.exists(kb_data_path):
            files = [
                f for f in os.listdir(kb_data_path)
                if os.path.isfile(os.path.join(kb_data_path, f))
            ]
            total_files += len(files)

    # === 4️⃣ 统计所有向量条目数量 ===
    vector_count = 0
    if os.path.exists(KB_DIR):
        for folder in os.listdir(KB_DIR):
            kb_path = os.path.join(KB_DIR, folder)
            if os.path.isdir(kb_path):  # knowledgebases/qweqwe.faiss
                pkl_path = os.path.join(kb_path, "index.pkl")
                if os.path.exists(pkl_path):
                    size = os.path.getsize(pkl_path)
                    vector_count += size // 2048  # 粗略估算条目数量

    conn.close()

    # === 5️⃣ 汇总结果 ===
    stats = {
        "知识库总数": max(kb_count, len(kb_folders)),  # 实际文件夹数 vs 数据库记录取较大值
        "简介总字数": info_size or 0,
        "文件总数": total_files,
        "向量库条目数": vector_count
    }

    return stats
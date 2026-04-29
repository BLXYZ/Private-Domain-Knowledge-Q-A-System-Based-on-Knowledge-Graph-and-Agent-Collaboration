import os
from fastapi import HTTPException
from langchain_community.document_loaders import PyPDFLoader
from langchain_community.document_loaders import TextLoader, PyPDFLoader, UnstructuredWordDocumentLoader, CSVLoader


class data_loader:
    """
    文件加载器：根据文件类型返回合适的 loader
    支持 txt / pdf / doc / docx
    """
    def __init__(self):
        pass

    def get_loader(self, file_path):
        ext = os.path.splitext(file_path)[-1].lower()
        
        # TXT 文件
        if ext == ".txt":
            return TextLoader(file_path, encoding="utf-8")

        # PDF 文件
        elif ext == ".pdf":
            return PyPDFLoader(file_path)

        # Word 文件 (.doc/.docx)
        elif ext in [".doc", ".docx"]:
            return UnstructuredWordDocumentLoader(file_path)
        
        elif ext == ".csv":
            return CSVLoader(file_path)

        # 其它类型暂不支持
        else:
            raise ValueError(f"暂不支持此文件类型: {ext}")
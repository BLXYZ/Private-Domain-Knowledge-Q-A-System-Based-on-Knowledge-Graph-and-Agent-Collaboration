
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from db_server.base import KnowledgeBases


def add_kb_to_db(session: Session, kb_name: str, kb_info: str):
    try:
        # 查询是否存在相同名称的知识库，ilike代表不区分大小写的模糊匹配
        knowledge_bases = session.query(KnowledgeBases).filter(KnowledgeBases.kb_name.ilike(kb_name)).first()

        if not knowledge_bases:
            # 如果不存在，创建新的知识库实例
            knowledge_bases = KnowledgeBases(kb_name=kb_name, kb_info=kb_info)
            session.add(knowledge_bases)
            session.commit()
            result = f"KnowledgeBases '{kb_name}' created successfully."
        else:
            result = f"KnowledgeBases '{kb_name}' already exist."
    except IntegrityError as e:
        session.rollback()
        result = f"IntegrityError: {e}"
    except Exception as e:
        session.rollback()
        result = f"An error occurred: {e}"
    return result


def del_kb_from_db(session: Session, kb_name: str):
    try:
        # 查询是否存在指定名称的知识库
        KnowledgeBases_to_delete = session.query(KnowledgeBases).filter_by(kb_name=kb_name).first()

        if KnowledgeBases_to_delete:
            # 如果存在，删除知识库
            session.delete(KnowledgeBases_to_delete)
            session.commit()
            result = f"KnowledgeBases '{kb_name}' deleted successfully."
        else:
            result = f"KnowledgeBases '{kb_name}' does not exist."
    except IntegrityError as e:
        session.rollback()
        result = f"IntegrityError: {e}"
    except Exception as e:
        session.rollback()
        result = f"An error occurred: {e}"
    return result


def list_kb_from_db(session: Session):
    all_knowledgeBases = session.query(KnowledgeBases).all()
    # 将结果转换为列表
    KnowledgeBases_list = [
        {
            "id": knowledge_bases.id,
            "kb_name": knowledge_bases.kb_name,
            "kb_info": knowledge_bases.kb_info
        }
        for knowledge_bases in all_knowledgeBases
    ]
    return KnowledgeBases_list
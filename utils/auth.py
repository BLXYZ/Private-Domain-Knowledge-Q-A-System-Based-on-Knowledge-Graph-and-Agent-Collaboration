import hashlib
import uuid
from datetime import datetime, timedelta
from typing import Optional
from db_server.base import session, User, UserSession, UserRole
from fastapi import Cookie, Header

SECRET_KEY = "your-secret-key-change-this-in-production"
SESSION_EXPIRE_HOURS = 24

def hash_password(password: str) -> str:
    salt = uuid.uuid4().hex
    return hashlib.sha256((password + salt).encode()).hexdigest() + ":" + salt

def verify_password(password: str, password_hash: str) -> bool:
    try:
        hash_str, salt = password_hash.split(":")
        return hashlib.sha256((password + salt).encode()).hexdigest() == hash_str
    except:
        return False

def create_session(user: User) -> str:
    session_id = uuid.uuid4().hex
    expires_at = (datetime.now() + timedelta(hours=SESSION_EXPIRE_HOURS)).strftime("%Y-%m-%d %H:%M:%S")
    
    db_session = UserSession(
        session_id=session_id,
        user_id=user.id,
        username=user.username,
        role=user.role.value,
        created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        expires_at=expires_at
    )
    session.add(db_session)
    session.commit()
    return session_id

def get_user_by_session(session_id: str) -> Optional[User]:
    db_session = session.query(UserSession).filter_by(session_id=session_id).first()
    if not db_session:
        return None
    
    expires_at = datetime.strptime(db_session.expires_at, "%Y-%m-%d %H:%M:%S")
    if datetime.now() > expires_at:
        session.delete(db_session)
        session.commit()
        return None
    
    user = session.query(User).filter_by(id=db_session.user_id).first()
    return user

def delete_session(session_id: str) -> bool:
    db_session = session.query(UserSession).filter_by(session_id=session_id).first()
    if db_session:
        session.delete(db_session)
        session.commit()
        return True
    return False

def is_admin(user: User) -> bool:
    return user.role == UserRole.ADMIN

def create_user(username: str, password: str, role: UserRole = UserRole.USER) -> Optional[User]:
    existing_user = session.query(User).filter_by(username=username).first()
    if existing_user:
        return None
    
    user = User(
        username=username,
        password_hash=hash_password(password),
        password_plain=password,
        role=role,
        is_active=True
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user

def authenticate_user(username: str, password: str) -> Optional[User]:
    user = session.query(User).filter_by(username=username).first()
    if user and user.is_active and verify_password(password, user.password_hash):
        return user
    return None

def get_all_users():
    return session.query(User).all()

def update_user_role(user_id: int, new_role: UserRole) -> bool:
    user = session.query(User).filter_by(id=user_id).first()
    if user:
        user.role = new_role
        session.commit()
        return True
    return False

def delete_user(user_id: int) -> bool:
    user = session.query(User).filter_by(id=user_id).first()
    if user:
        username = user.username
        
        session.query(UserSession).filter_by(user_id=user_id).delete()
        
        from db_server.base import ChatHistory, LongTermMemory
        session.query(ChatHistory).filter_by(username=username).delete()
        session.query(LongTermMemory).filter_by(username=username).delete()
        
        session.delete(user)
        session.commit()
        return True
    return False

def delete_user_sessions(user_id: int) -> int:
    sessions = session.query(UserSession).filter_by(user_id=user_id).all()
    count = len(sessions)
    for s in sessions:
        session.delete(s)
    session.commit()
    return count

def get_current_user(
    session_id: Optional[str] = Cookie(None),
    session_id_header: Optional[str] = Header(None, alias="session-id")
) -> Optional[User]:
    """
    从session_id获取当前用户
    支持从Cookie或Header中读取session_id
    """
    effective_session_id = session_id or session_id_header
    if not effective_session_id:
        return None
    
    user = get_user_by_session(effective_session_id)
    return user

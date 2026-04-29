from fastapi import APIRouter, HTTPException, Depends, Cookie, Header
from pydantic import BaseModel
from typing import Optional, List
from utils.auth import (
    create_user, authenticate_user, create_session, get_user_by_session,
    delete_session, get_all_users, update_user_role, delete_user,
    is_admin, UserRole, delete_user_sessions
)
from db_server.base import User, UserSession, session

user_router = APIRouter(prefix="/user", tags=["用户管理"])

class UserRegister(BaseModel):
    username: str
    password: str
    role: Optional[str] = "user"

class UserLogin(BaseModel):
    username: str
    password: str

class UserResponse(BaseModel):
    id: int
    username: str
    role: str
    is_active: bool
    created_at: str

class UpdateRoleRequest(BaseModel):
    user_id: int
    new_role: str

def get_current_user(
    session_id: Optional[str] = Cookie(None),
    session_id_header: Optional[str] = Header(None, alias="session-id")
) -> User:
    effective_session_id = session_id or session_id_header
    if not effective_session_id:
        raise HTTPException(status_code=401, detail="未登录")
    
    user = get_user_by_session(effective_session_id)
    if not user:
        raise HTTPException(status_code=401, detail="会话已过期或无效")
    
    return user

def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if not is_admin(current_user):
        raise HTTPException(status_code=403, detail="需要管理员权限")
    return current_user

@user_router.post("/register_public")
def register_public(user_data: UserRegister):
    try:
        user = create_user(user_data.username, user_data.password, UserRole.USER)
        if not user:
            raise HTTPException(status_code=400, detail="用户名已存在")
        
        return {
            "message": "用户创建成功",
            "user": {
                "id": user.id,
                "username": user.username,
                "role": user.role.value
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@user_router.post("/register")
def register(user_data: UserRegister, current_user: User = Depends(get_current_user)):
    if not is_admin(current_user):
        raise HTTPException(status_code=403, detail="只有管理员可以创建用户")
    
    try:
        role = UserRole.ADMIN if user_data.role == "admin" else UserRole.USER
        user = create_user(user_data.username, user_data.password, role)
        if not user:
            raise HTTPException(status_code=400, detail="用户名已存在")
        
        return {
            "message": "用户创建成功",
            "user": {
                "id": user.id,
                "username": user.username,
                "role": user.role.value
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@user_router.post("/login")
def login(user_data: UserLogin):
    user = authenticate_user(user_data.username, user_data.password)
    if not user:
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    
    session_id = create_session(user)
    
    return {
        "message": "登录成功",
        "session_id": session_id,
        "user": {
            "id": user.id,
            "username": user.username,
            "role": user.role.value
        }
    }

def get_current_user_optional(
    session_id: Optional[str] = Cookie(None),
    session_id_header: Optional[str] = Header(None, alias="session-id")
) -> Optional[User]:
    effective_session_id = session_id or session_id_header
    if not effective_session_id:
        return None
    
    user = get_user_by_session(effective_session_id)
    return user

@user_router.post("/logout")
def logout(
    current_user: User = Depends(get_current_user_optional),
    session_id: Optional[str] = Cookie(None),
    session_id_header: Optional[str] = Header(None, alias="session-id")
):
    effective_session_id = session_id or session_id_header
    if effective_session_id:
        delete_session(effective_session_id)
    return {"message": "登出成功"}

@user_router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "username": current_user.username,
        "role": current_user.role.value,
        "is_active": current_user.is_active,
        "created_at": current_user.created_at
    }

@user_router.get("/list")
def list_users(current_user: User = Depends(require_admin)):
    users = get_all_users()
    return {
        "users": [
            {
                "id": user.id,
                "username": user.username,
                "password": user.password_plain,
                "role": user.role.value,
                "is_active": user.is_active,
                "created_at": user.created_at
            }
            for user in users
        ]
    }

@user_router.post("/update_role")
def update_role(request: UpdateRoleRequest, current_user: User = Depends(require_admin)):
    try:
        new_role = UserRole.ADMIN if request.new_role == "admin" else UserRole.USER
        success = update_user_role(request.user_id, new_role)
        if not success:
            raise HTTPException(status_code=404, detail="用户不存在")
        return {"message": "角色更新成功"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@user_router.delete("/delete/{user_id}")
def delete_user_endpoint(user_id: int, current_user: User = Depends(require_admin)):
    if current_user.id == user_id:
        raise HTTPException(status_code=400, detail="不能删除自己")
    
    success = delete_user(user_id)
    if not success:
        raise HTTPException(status_code=404, detail="用户不存在")
    return {"message": "用户删除成功"}

@user_router.get("/sessions")
def list_sessions(current_user: User = Depends(require_admin)):
    sessions = session.query(UserSession).all()
    return {
        "sessions": [
            {
                "session_id": s.session_id,
                "user_id": s.user_id,
                "username": s.username,
                "role": s.role,
                "created_at": s.created_at,
                "expires_at": s.expires_at
            }
            for s in sessions
        ]
    }

@user_router.post("/force_logout_user/{user_id}")
def force_logout_user(user_id: int, current_user: User = Depends(require_admin)):
    target_user = session.query(User).filter_by(id=user_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    if target_user.role == UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="不能强制登出管理员")
    
    count = delete_user_sessions(user_id)
    return {"message": f"已强制登出用户 {target_user.username} 的 {count} 个会话"}

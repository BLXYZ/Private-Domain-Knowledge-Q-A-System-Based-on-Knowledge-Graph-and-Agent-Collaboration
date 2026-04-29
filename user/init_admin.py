from db_server.base import session, User, UserRole
from utils.auth import hash_password, create_user

def init_admin():
    admin = session.query(User).filter_by(username="admin").first()
    if not admin:
        admin = create_user("admin", "admin123", UserRole.ADMIN)
        if admin:
            print("✅ 默认管理员账户创建成功")
            print("   用户名: admin")
            print("   密码: admin123")
            print("   请及时修改默认密码！")
        else:
            print("❌ 创建管理员账户失败")
    else:
        print("ℹ️  管理员账户已存在")

if __name__ == "__main__":
    init_admin()

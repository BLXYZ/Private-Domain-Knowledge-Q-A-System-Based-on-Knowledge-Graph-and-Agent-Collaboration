# from fastapi import FastAPI
# from chat.chat_routes import chatbot_app 
# from knowledgebase_server.kb_routes import kb_app


# app = FastAPI()

# app.include_router(chatbot_app)
# app.include_router(kb_app)



# if __name__ == "__main__":
#     # 导入unicorn服务器的包
#     import uvicorn

#     # 运行服务器
#     uvicorn.run("app_server:app", host="0.0.0.0", port=8000, log_level="info", reload=True)
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from chat.chat_routes import chat_router
from knowledgebase_server.kb_routes import kb_router
from knowledgebase_server.eval_routes import eval_router
from user.user_routes import user_router
from user.init_admin import init_admin
from configs.config_routes import config_router
from finetune.finetune_routes import finetune_router
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router)
app.include_router(kb_router)
app.include_router(eval_router)
app.include_router(user_router)
app.include_router(config_router, prefix="/api")
app.include_router(finetune_router)

@app.on_event("startup")
def startup_event():
    from db_server.base import engine, Base
    # 创建数据库表结构
    Base.metadata.create_all(bind=engine)
    print("✅ 数据库表结构创建成功")
    init_admin()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")

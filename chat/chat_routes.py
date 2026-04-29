import json
import asyncio
import os
from ast import literal_eval
from datetime import datetime
from re import T
from typing import List, AsyncIterable, Optional
from db_server.base import session, Base, engine, ChatHistory, LongTermMemory, User, LoraModel, FinetuneStatus
from fastapi import APIRouter, Body, UploadFile, Form, Depends, Cookie, Header
from fastapi.responses import StreamingResponse
from langchain_openai import ChatOpenAI
from langchain_community.chat_models import ChatHuggingFace
from langchain.schema import HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain.prompts import SystemMessagePromptTemplate, HumanMessagePromptTemplate
from langchain.agents import create_react_agent, AgentExecutor
from configs.prompt import PROMPT_TEMPLATES
from configs.setting import chat_model_name, api_key, base_url, TIME_OUT, TEMP_FILE_STORAGE_DIR, AVAILABLE_MODELS
from utils.callback import CustomAsyncIteratorCallbackHandler
from db_server.knowledge_base_repository import list_kb_from_db
from utils.load_docs import get_file_content
from openai import AsyncOpenAI
from utils.auth import get_current_user
from utils.model_loader import load_model_for_inference
from tools_registry import load_plugins

chat_router = APIRouter(prefix="/chat", tags=["Chat 对话"])
aclient = AsyncOpenAI(api_key=api_key, base_url=base_url)

tools = load_plugins()

def files_rag(files, uuid: str):
    kb_file_storage_path = os.path.join(TEMP_FILE_STORAGE_DIR, uuid)
    result = []
    os.makedirs(kb_file_storage_path, exist_ok=True)

    if files:
        print(f"[DEBUG] 收到 {len(files)} 个文件")
        for file in files:
            print(f"[DEBUG] 保存文件: {file.filename}")
            file_path = os.path.join(kb_file_storage_path, file.filename)
            with open(file_path, 'wb') as f:
                f.write(file.file.read())

        print(f"[DEBUG] 读取目录: {kb_file_storage_path}")
        files_in_dir = os.listdir(kb_file_storage_path)
        print(f"[DEBUG] 目录中的文件: {files_in_dir}")

        for filename in files_in_dir:
            file_path = os.path.join(kb_file_storage_path, filename)
            if os.path.isfile(file_path):
                print(f"[DEBUG] 读取文件: {filename}")
                file_content = get_file_content(file_path)
                result.append(f'document:.{file_path}\ncontent:{file_content}\n')
    else:
        print(f"[DEBUG] 没有收到文件，不读取旧文件")

    documents = "".join(result)
    print(f"[DEBUG] 生成的documents长度: {len(documents)}")
    return documents

def create_memory_tool():
    """创建记忆生成工具"""
    from langchain.tools import StructuredTool
    from pydantic import BaseModel, Field

    class MemoryInput(BaseModel):
        username: str = Field(description="用户名")
        summary: str = Field(description="要保存的记忆内容")

    def save_memory(username: str, summary: str) -> str:
        """保存用户记忆"""
        try:
            mem = LongTermMemory(username=username, memory=summary)
            session.add(mem)
            session.commit()
            return f"记忆保存成功: {summary}"
        except Exception as e:
            session.rollback()
            return f"记忆保存失败: {str(e)}"

    return StructuredTool(
        name="save_memory",
        func=lambda x: save_memory(**json.loads(x) if isinstance(x, str) else x),
        description="当用户透露重要个人信息（如身份、专业、兴趣、习惯等）时，使用此工具保存记忆。输入JSON格式：{\"username\": \"用户名\", \"summary\": \"要保存的记忆内容\"}",
        args_schema=MemoryInput
    )

memory_tool = create_memory_tool()
tools.append(memory_tool)

async def summarize_long_term_memory(username: str):
    """从对话历史中提取长期记忆（由Agent主动调用）"""
    try:
        records = (
            session.query(ChatHistory)
            .filter(ChatHistory.username == username)
            .order_by(ChatHistory.id.asc())
            .all()
        )
        if not records:
            return None
        conversation_text = "\n".join(f"{r.role}: {r.content}" for r in records)
        system_prompt = """你是一名"长期记忆提取器"。
请从以下对话中，提取【稳定的、长期有用的信息】，
例如：用户的身份，专业、习惯、偏好、长期目标、固定设定等。

注意：
- 不要复述每一次对话内容。
- 只总结"长期稳定的信息"，例如"Ta 是计算机专业大四学生，正在做毕业设计"等。
- 请使用简明的中文分条输出。"""
        resp = await aclient.chat.completions.create(
            model=chat_model_name,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": conversation_text}
            ],
            max_tokens=512,
            temperature=0.3,
        )
        memory_text = resp.choices[0].message.content
        if memory_text and memory_text.strip() not in ["-", "无", "没有", "暂无"]:
            mem = LongTermMemory(username=username, memory=memory_text)
            session.add(mem)
            session.commit()
            return memory_text
        else:
            print(f"[LongTermMemory] 没有提取到有价值的记忆: {memory_text}")
            return None
    except Exception as e:
        session.rollback()
        print(f"[LongTermMemory] summarize error: {e}")
        return None

@chat_router.delete("/delete_memory/{memory_id}")
def delete_memory(memory_id: int, current_user: User = Depends(get_current_user)):
    if not current_user:
        return {"error": "未登录"}
    try:
        memory = session.query(LongTermMemory).filter(LongTermMemory.id == memory_id).first()
        if not memory:
            return {"error": "记忆不存在"}
        if memory.username != current_user.username:
            return {"error": "无权删除其他用户的记忆"}
        session.delete(memory)
        session.commit()
        return {"message": "记忆删除成功"}
    except Exception as e:
        session.rollback()
        return {"error": str(e)}

@chat_router.get("/list_memories")
def list_memories(current_user: User = Depends(get_current_user)):
    if not current_user:
        return {"error": "未登录"}
    try:
        memories = (
            session.query(LongTermMemory)
            .filter(LongTermMemory.username == current_user.username)
            .order_by(LongTermMemory.id.desc())
            .all()
        )
        return {
            "success": True,
            "memories": [{"id": m.id, "memory": m.memory, "timestamp": m.timestamp} for m in memories]
        }
    except Exception as e:
        return {"error": str(e)}

@chat_router.get("/list_all_memories")
def list_all_memories(current_user: User = Depends(get_current_user)):
    if not current_user:
        return {"error": "未登录"}
    if current_user.role.value != "admin":
        return {"error": "需要管理员权限"}
    try:
        memories = session.query(LongTermMemory).order_by(LongTermMemory.id.desc()).all()
        return {
            "success": True,
            "memories": [{"id": m.id, "username": m.username, "memory": m.memory, "timestamp": m.timestamp} for m in memories]
        }
    except Exception as e:
        return {"error": str(e)}

@chat_router.delete("/delete_memory_admin/{memory_id}")
def delete_memory_admin(memory_id: int, current_user: User = Depends(get_current_user)):
    if not current_user:
        return {"error": "未登录"}
    if current_user.role.value != "admin":
        return {"error": "需要管理员权限"}
    try:
        memory = session.query(LongTermMemory).filter(LongTermMemory.id == memory_id).first()
        if not memory:
            return {"error": "记忆不存在"}
        session.delete(memory)
        session.commit()
        return {"message": "记忆删除成功"}
    except Exception as e:
        session.rollback()
        return {"error": str(e)}


@chat_router.post("/agent_chat")
async def chat(
    files: List[UploadFile] = None,
    query: str = Form(..., description="用户输入"),
    sys_prompt: str = Form("你是一个有帮助的AI助手。", description="系统提示"),
    history_len: int = Form(10, description="保留历史消息数量"),
    temperature: float = Form(0.5),
    max_tokens: int = Form(2048),
    session_id: str = Form(None),
    model_name: str = Form(None),
    current_username: str = Form(None)
):
    if not current_username:
        return {"error": "缺少用户名"}
    if not session_id:
        session_id = "default_session"

    selected_lora = session.query(LoraModel).filter(
        LoraModel.model_name == model_name,
        LoraModel.status == FinetuneStatus.READY
    ).first()
    is_lora_model = False

    if selected_lora:
        is_lora_model = True
        model_config = {
            "model_type": "lora",
            "model_name": selected_lora.model_name,
            "base_model": selected_lora.base_model,
            "lora_path": selected_lora.lora_path,
            "kb_name": selected_lora.kb_name,
            "version": selected_lora.version
        }
    else:
        model_name = model_name if model_name in AVAILABLE_MODELS else chat_model_name
        model_config = {
            "model_type": "online",
            "model_name": model_name
        }

    documents = files_rag(files, session_id)

    history_len = max(history_len, 2)
    db_history = (
        session.query(ChatHistory)
        .filter(ChatHistory.username == current_username)
        .order_by(ChatHistory.id.desc())
        .limit(history_len * 2)
        .all()
    )
    histories = ""
    for h in reversed(db_history):
        histories += f"{h.role}: {h.content}\n"

    long_memory_text = ""
    try:
        long_mems = (
            session.query(LongTermMemory)
            .filter(LongTermMemory.username == current_username)
            .order_by(LongTermMemory.id.desc())
            .limit(3)
            .all()
        )
        if long_mems:
            long_memory_text = "\n".join([m.memory for m in long_mems])
    except:
        session.rollback()

    if long_memory_text:
        if is_lora_model:
            sys_prompt = (
                f"{sys_prompt}\n\n用户长期记忆：\n{long_memory_text}\n\n"
                f"你是 LoRA 微调模型，知识库：{model_config['kb_name']}，请直接使用专业知识回答。"
            )
        else:
            sys_prompt = f"{sys_prompt}\n\n用户长期记忆：\n{long_memory_text}"

    try:
        session.add(ChatHistory(
            username=current_username, session_id=session_id,
            role="user", content=query
        ))
        session.commit()
    except:
        session.rollback()

    async def stream_iterator() -> AsyncIterable[str]:
        full_answer = ""

        if is_lora_model:
            try:
                os.environ["TRANSFORMERS_OFFLINE"] = "1"
                os.environ["HF_HUB_OFFLINE"] = "1"
                BASE_MODEL_PATH = "/home/ysl/tessssss/finetune/models/cache/Qwen/Qwen2___5-0___5B-Instruct"
                from transformers import AutoModelForCausalLM, AutoTokenizer, TextIteratorStreamer
                from peft import PeftModel
                from threading import Thread
                import torch

                base_model = AutoModelForCausalLM.from_pretrained(
                    BASE_MODEL_PATH, torch_dtype=torch.float16,
                    device_map="auto", trust_remote_code=True, local_files_only=True
                )
                model = PeftModel.from_pretrained(base_model, model_config["lora_path"], local_files_only=True)
                tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL_PATH, trust_remote_code=True, local_files_only=True)

                messages = [
                    {"role": "system", "content": sys_prompt},
                    {"role": "user", "content": f"历史对话：\n{histories}\n文档：{documents}\n问题：{query}"}
                ]
                streamer = TextIteratorStreamer(tokenizer, skip_prompt=True, skip_special_tokens=True)
                inputs = tokenizer.apply_chat_template(
                    messages, add_generation_prompt=True, return_tensors="pt"
                ).to("cuda")
                generate_kwargs = {
                    "input_ids": inputs, "streamer": streamer,
                    "max_new_tokens": max_tokens, "temperature": temperature, "do_sample": True,
                }
                thread = Thread(target=model.generate, kwargs=generate_kwargs)
                thread.start()
                for new_text in streamer:
                    full_answer += new_text
                    yield json.dumps({"type": "answer", "content": new_text}, ensure_ascii=False) + "\n"
            except Exception as e:
                print(f"本地模型错误：{str(e)}")
                yield json.dumps({"type": "answer", "content": f"本地模型加载失败：{str(e)}"}) + "\n"
            return

        else:
            callback = CustomAsyncIteratorCallbackHandler()

            chat_model = ChatOpenAI(
                model=model_name,
                api_key=api_key,
                base_url=base_url,
                temperature=temperature,
                max_tokens=max_tokens,
                streaming=True,
                callbacks=[callback]
            )

            from langchain_core.prompts import PromptTemplate
            prompt = PromptTemplate.from_template(PROMPT_TEMPLATES["agent"])

            agent = create_react_agent(
                llm=chat_model,
                tools=tools,
                prompt=prompt
            )
            agent_executor = AgentExecutor(
                agent=agent,
                tools=tools,
                verbose=True,
                handle_parsing_errors=True,
                max_iterations=3
            )

            knowledgebases = list_kb_from_db(session)
            kbs = "".join([f"{kb['kb_name']} - {kb['kb_info']} \n" for kb in knowledgebases])

            try:
                task = asyncio.create_task(
                    agent_executor.ainvoke({
                        "input": query,
                        "history": histories,
                        "knowledgebases": kbs,
                        "documents": documents,
                        "username": current_username,
                        "agent_scratchpad": ""
                    })
                )

                async for token in callback.aiter_thinking():
                    yield json.dumps({"type": "thinking", "content": token}, ensure_ascii=False) + "\n"

                async for token in callback.aiter():
                    full_answer += token
                    yield json.dumps({"type": "answer", "content": token}, ensure_ascii=False) + "\n"

                await asyncio.wait_for(task, timeout=TIME_OUT)

            except Exception as e:
                print(f"Agent 执行错误: {e}")
                yield json.dumps({"type": "answer", "content": "思考过程出错，已为你直接回答~"}) + "\n"



        if full_answer.strip():
            try:
                session.add(ChatHistory(
                    username=current_username, session_id=session_id,
                    role="assistant", content=full_answer
                ))
                session.commit()
            except:
                session.rollback()

        try:
            total = session.query(ChatHistory).filter(ChatHistory.username == current_username).count()
            if total >= 4:
                await summarize_long_term_memory(current_username)
        except:
            pass

    return StreamingResponse(stream_iterator(), media_type="application/json")


@chat_router.delete("/clear_memory")
async def clear_memory(username: str = Form(...)):
    try:
        del_mem = session.query(LongTermMemory).filter(LongTermMemory.username == username).delete()
        del_hist = session.query(ChatHistory).filter(ChatHistory.username == username).delete()
        session.commit()
        return {"success": True, "message": f"删除记忆{del_mem}条，对话{del_hist}条"}
    except Exception as e:
        session.rollback()
        return {"success": False, "message": str(e)}

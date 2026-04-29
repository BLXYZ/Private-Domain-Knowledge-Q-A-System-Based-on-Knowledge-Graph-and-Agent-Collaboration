from fastapi import APIRouter, HTTPException, BackgroundTasks, Form, Depends
from sqlalchemy.orm import Session
from db_server.base import session, LoraModel, FinetuneStatus, KnowledgeBases, KBFiles, get_db
from finetune.lora_training import run_lora_training
import os
from datetime import datetime

finetune_router = APIRouter(prefix="/finetune", tags=["LoRA微调"])


@finetune_router.post("/lora/start")
async def start_lora_finetune(
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    kbName: str = Form(...),
    modelName: str = Form(...),
    epochs: int = Form(3),
    learningRate: float = Form(2e-4),
    loraR: int = Form(8),
    loraAlpha: int = Form(16),
    loraDropout: float = Form(0.05)
):
    """
    开始LoRA微调任务
    """
    kb = db.query(KnowledgeBases).filter_by(kb_name=kbName).first()
    if not kb:
        raise HTTPException(status_code=404, detail="知识库不存在")
    
    lora_model_name = f"lora-{kbName}-{modelName}"
    
    existing = db.query(LoraModel).filter_by(model_name=lora_model_name).first()
    if existing:
        raise HTTPException(status_code=400, detail="模型名称已存在")
    
    # 从知识库获取文件路径
    kb_files = db.query(KBFiles).filter(KBFiles.kb_name == kbName).all()
    if not kb_files:
        raise HTTPException(status_code=400, detail="知识库中没有文件，请先上传文件到知识库")
    
    file_paths = [file.file_path for file in kb_files]
    
    lora_model = LoraModel(
        model_name=lora_model_name,
        display_name=f"{kbName} LoRA微调版",
        base_model="Qwen/Qwen2.5-7B-Instruct",
        lora_path=f"./models/lora/{lora_model_name}",
        kb_name=kbName,
        version="v1.0",
        status=FinetuneStatus.TRAINING,
        lora_r=loraR,
        lora_alpha=loraAlpha,
        lora_dropout=loraDropout,
        target_modules="q_proj,v_proj,k_proj,o_proj",
        created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        training_progress="准备开始训练..."
    )
    db.add(lora_model)
    db.commit()
    
    print(f"🚀 开始LoRA微调任务: {lora_model_name}")
    print(f"📁 知识库: {kbName}")
    print(f"📊 文件数量: {len(file_paths)}")
    
    background_tasks.add_task(
        run_lora_training,
        lora_model_name,
        kbName,
        file_paths,
        epochs,
        learningRate,
        loraR,
        loraAlpha,
        loraDropout,
        lora_model.id
    )
    
    return {
        "message": "LoRA微调任务已开始",
        "model_id": lora_model.id,
        "estimated_time": "约30-60分钟"
    }


@finetune_router.get("/lora/list")
async def list_lora_models(db: Session = Depends(get_db)):
    """
    获取所有LoRA模型
    """
    lora_models = db.query(LoraModel).order_by(LoraModel.created_at.desc()).all()
    
    return {
        "models": [
            {
                "id": m.id,
                "model_name": m.model_name,
                "display_name": m.display_name,
                "base_model": m.base_model,
                "kb_name": m.kb_name,
                "version": m.version,
                "status": m.status.value,
                "lora_r": m.lora_r,
                "lora_alpha": m.lora_alpha,
                "lora_dropout": m.lora_dropout,
                "target_modules": m.target_modules,
                "created_at": m.created_at,
                "is_active": m.is_active
            }
            for m in lora_models
        ]
    }


@finetune_router.get("/lora/progress/{model_id}")
async def get_lora_progress(
    model_id: int,
    db: Session = Depends(get_db)
):
    """
    获取LoRA模型训练进度
    """
    model = db.query(LoraModel).filter_by(id=model_id).first()
    if not model:
        raise HTTPException(status_code=404, detail="模型不存在")
    
    return {
        "model_name": model.model_name,
        "status": model.status.value,
        "progress": model.training_progress,
        "created_at": model.created_at
    }


@finetune_router.post("/lora/set_active")
async def set_active_lora_model(
    model_id: int = Form(...),
    db: Session = Depends(get_db)
):
    """
    设置当前激活的LoRA模型
    """
    db.query(LoraModel).update({"is_active": False})
    
    model = db.query(LoraModel).filter_by(id=model_id).first()
    if not model:
        raise HTTPException(status_code=404, detail="模型不存在")
    
    if model.status != FinetuneStatus.READY:
        raise HTTPException(status_code=400, detail="模型未就绪")
    
    model.is_active = True
    db.commit()
    
    return {
        "message": f"已切换到LoRA模型：{model.display_name}",
        "model_name": model.model_name,
        "base_model": model.base_model,
        "lora_path": model.lora_path
    }


@finetune_router.get("/lora/active")
async def get_active_lora_model(db: Session = Depends(get_db)):
    """
    获取当前激活的LoRA模型
    """
    active_lora = db.query(LoraModel).filter_by(is_active=True).first()
    
    if active_lora:
        return {
            "model_name": active_lora.model_name,
            "model_type": "lora",
            "display_name": active_lora.display_name,
            "base_model": active_lora.base_model,
            "lora_path": active_lora.lora_path,
            "kb_name": active_lora.kb_name,
            "version": active_lora.version,
            "is_active": True
        }
    else:
        return {
            "model_name": "Qwen/Qwen2.5-7B-Instruct",
            "model_type": "online",
            "display_name": "Qwen2.5-7B (默认)",
            "base_model": "Qwen/Qwen2.5-7B-Instruct",
            "lora_path": None,
            "kb_name": None,
            "version": None,
            "is_active": False
        }


@finetune_router.delete("/lora/delete/{model_id}")
async def delete_lora_model(
    model_id: int,
    db: Session = Depends(get_db)
):
    """
    删除LoRA模型
    """
    model = db.query(LoraModel).filter_by(id=model_id).first()
    if not model:
        raise HTTPException(status_code=404, detail="模型不存在")
    
    if os.path.exists(model.lora_path):
        import shutil
        shutil.rmtree(model.lora_path)
    
    db.delete(model)
    db.commit()
    
    return {"message": "LoRA模型删除成功"}
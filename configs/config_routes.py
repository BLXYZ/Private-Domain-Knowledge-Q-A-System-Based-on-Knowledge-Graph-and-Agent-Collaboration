from fastapi import APIRouter
from db_server.base import session, LoraModel, FinetuneStatus
import os
import re

config_router = APIRouter()

def get_setting_path():
    return os.path.join(os.path.dirname(__file__), 'setting.py')

def update_setting_file(models_list):
    setting_path = get_setting_path()
    with open(setting_path, 'r', encoding='utf-8') as f:
        content = f.read()

    pattern = r'AVAILABLE_MODELS\s*=\s*\[[^\]]*\]'
    models_str = 'AVAILABLE_MODELS = ' + str(models_list)
    new_content = re.sub(pattern, models_str, content)

    with open(setting_path, 'w', encoding='utf-8') as f:
        f.write(new_content)

@config_router.get("/config/models")
def get_models():
    from configs.setting import AVAILABLE_MODELS

    online_models = [
        {
            "model_type": "online",
            "model_name": model_name,
            "display_name": model_name,
            "base_model": model_name,
            "lora_path": None,
            "kb_name": None,
            "version": None
        }
        for model_name in AVAILABLE_MODELS
    ]

    lora_models = session.query(LoraModel).filter(
        LoraModel.status == FinetuneStatus.READY
    ).all()

    finetuned_models = [
        {
            "model_type": "lora",
            "model_name": model.model_name,
            "display_name": model.display_name,
            "base_model": model.base_model,
            "lora_path": model.lora_path,
            "kb_name": model.kb_name,
            "version": model.version,
            "is_active": model.is_active
        }
        for model in lora_models
    ]

    all_models = online_models + finetuned_models

    return {"models": all_models}

@config_router.post("/config/models")
def add_model(model_name: str = ""):
    from configs.setting import AVAILABLE_MODELS

    if not model_name or not model_name.strip():
        return {"success": False, "message": "模型名称不能为空"}

    model_name = model_name.strip()

    if model_name in AVAILABLE_MODELS:
        return {"success": False, "message": "模型已存在"}

    AVAILABLE_MODELS.append(model_name)
    update_setting_file(AVAILABLE_MODELS)

    return {"success": True, "message": f"模型 {model_name} 添加成功"}

@config_router.delete("/config/models")
def delete_model(model_name: str = ""):
    from configs.setting import AVAILABLE_MODELS

    if not model_name:
        return {"success": False, "message": "模型名称不能为空"}

    if model_name not in AVAILABLE_MODELS:
        return {"success": False, "message": "模型不存在"}

    AVAILABLE_MODELS.remove(model_name)
    update_setting_file(AVAILABLE_MODELS)

    return {"success": True, "message": f"模型 {model_name} 删除成功"}

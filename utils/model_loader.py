from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel
import torch


def load_lora_model(
    base_model_name: str,
    lora_path: str,
    device: str = "auto"
):
    """
    加载基础模型+LoRA适配器
    """
    tokenizer = AutoTokenizer.from_pretrained(base_model_name)
    base_model = AutoModelForCausalLM.from_pretrained(
        base_model_name,
        torch_dtype=torch.float16,
        device_map=device
    )
    
    model = PeftModel.from_pretrained(
        base_model,
        lora_path,
        is_trainable=False
    )
    
    return model, tokenizer


def load_online_model(
    model_name: str,
    device: str = "auto"
):
    """
    加载在线模型
    """
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForCausalLM.from_pretrained(
        model_name,
        torch_dtype=torch.float16,
        device_map=device
    )
    
    return model, tokenizer


def load_model_for_inference(model_config: dict):
    """
    根据模型配置加载模型
    """
    if model_config["model_type"] == "lora":
        model, tokenizer = load_lora_model(
            base_model_name=model_config["base_model"],
            lora_path=model_config["lora_path"]
        )
    else:
        model, tokenizer = load_online_model(
            model_name=model_config["model_name"]
        )
    
    return model, tokenizer
import os
import json
from datetime import datetime
from transformers import AutoModelForCausalLM, AutoTokenizer, Trainer, TrainingArguments
from peft import LoraConfig, get_peft_model, TaskType
from datasets import Dataset
import torch
from langchain_openai import ChatOpenAI
from db_server.base import session, LoraModel, FinetuneStatus, KnowledgeBases
from configs.setting import chat_model_name, api_key, base_url
from modelscope import snapshot_download


def generate_questions_from_content(content: str) -> list:
    """
    从文档内容生成训练问题
    """
    llm_model = "Qwen/Qwen2.5-7B-Instruct"
    
    print(f"DEBUG: 初始化LLM (使用 {llm_model} 生成问题)...")
    llm = ChatOpenAI(
        model=llm_model,
        api_key=api_key,
        base_url=base_url,
        temperature=0.7
    )
    
    prompt = f"""
    请基于以下文档内容生成10个训练问题，问题应该覆盖文档的主要知识点。

    文档内容：
    {content[:2000]}

    请以JSON数组格式返回，每个问题包含"question"字段。
    """
    
    try:
        print(f"DEBUG: 调用LLM生成问题...")
        response = llm.invoke(prompt)
        print(f"DEBUG: LLM响应: {response.content[:200]}...")
        
        content = response.content.strip()
        if content.startswith("```json"):
            content = content[7:]
        if content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
        content = content.strip()
        
        print(f"DEBUG: 清理后内容: {content[:200]}...")
        questions = json.loads(content)
        return [q["question"] for q in questions]
    except Exception as e:
        print(f"❌ 生成问题失败: {e}")
        import traceback
        traceback.print_exc()
        return []


def extract_answer_from_content(content: str, question: str) -> str:
    """
    从文档内容中提取问题的答案
    """
    llm_model = "Qwen/Qwen2.5-7B-Instruct"
    
    llm = ChatOpenAI(
        model=llm_model,
        api_key=api_key,
        base_url=base_url,
        temperature=0.3
    )
    
    prompt = f"""
    请基于以下文档内容回答问题，答案要准确、完整。

    文档内容：
    {content}

    问题：{question}

    请直接返回答案，不要添加额外解释。
    """
    
    try:
        response = llm.invoke(prompt)
        return response.content.strip()
    except:
        return ""


def generate_training_data_from_files(file_paths: list) -> list:
    """
    从上传的文件生成训练数据
    """
    training_pairs = []
    for file_path in file_paths:
        try:
            print(f"DEBUG: 读取文件: {file_path}")
            
            import os
            if not os.path.isabs(file_path):
                project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                full_path = os.path.join(project_root, file_path)
            else:
                full_path = file_path
            
            print(f"DEBUG: 完整路径: {full_path}, 存在: {os.path.exists(full_path)}")
            
            if not os.path.exists(full_path):
                print(f"❌ 文件不存在: {full_path}")
                continue
            
            with open(full_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            print(f"DEBUG: 文件内容长度: {len(content)}")
            
            if len(content) < 100:
                print(f"❌ 文件内容太短: {len(content)}")
                continue
            
            print(f"DEBUG: 开始生成问题...")
            questions = generate_questions_from_content(content)
            print(f"DEBUG: 生成问题数量: {len(questions)}")
            
            for question in questions:
                answer = extract_answer_from_content(content, question)
                if answer:
                    training_pairs.append({
                        "input": question,
                        "output": answer
                    })
            print(f"DEBUG: 训练对数量: {len(training_pairs)}")
        except Exception as e:
            print(f"处理文件失败 {file_path}: {e}")
            import traceback
            traceback.print_exc()
            continue
    
    return training_pairs


def run_lora_training(
    model_name: str,
    kbName: str,
    file_paths: list,
    epochs: int = 3,
    learning_rate: float = 2e-4,
    lora_r: int = 8,
    lora_alpha: int = 16,
    lora_dropout: float = 0.05,
    model_id: int = None
):
    """
    执行LoRA微调训练
    """
    model_record = None
    try:
        if model_id:
            model_record = session.query(LoraModel).filter_by(id=model_id).first()
            if model_record:
                model_record.status = FinetuneStatus.TRAINING
                model_record.training_progress = "加载基础模型..."
                session.commit()
        
        base_model_name = chat_model_name
        
        import os
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        cache_dir = os.path.join(project_root, "models", "cache")
        os.makedirs(cache_dir, exist_ok=True)
        
        model_name_converted = base_model_name.replace("/", "___").replace(".", "_")
        finetune_cache_dir = os.path.join(project_root, "finetune", "models", "cache")
        
        possible_paths = [
            os.path.join(finetune_cache_dir, "Qwen", "Qwen2___5-0___5B-Instruct"),
            os.path.join(finetune_cache_dir, "Qwen", "Qwen2___5-7B-Instruct"),
            os.path.join(cache_dir, "Qwen", "Qwen2___5-0___5B-Instruct"),
        ]
        
        found_path = None
        for path in possible_paths:
            if os.path.exists(path) and os.path.exists(os.path.join(path, "config.json")):
                found_path = path
                break
        
        if found_path:
            print(f"📂 使用本地模型: {found_path}")
            model_dir = found_path
        else:
            print(f"📥 开始下载模型: {base_model_name}")
            model_dir = snapshot_download(base_model_name, cache_dir=cache_dir)
        
        # ====================== 加载 tokenizer ======================
        tokenizer = AutoTokenizer.from_pretrained(model_dir, trust_remote_code=True)
        tokenizer.pad_token = tokenizer.eos_token
        tokenizer.padding_side = "right"

        # ====================== 加载模型 + 开启训练模式 ======================
        base_model = AutoModelForCausalLM.from_pretrained(
            model_dir,
            dtype=torch.float16,
            device_map="auto",
            trust_remote_code=True
        )
        base_model.train()  # 关键：开启训练模式

        # ====================== LoRA配置 ======================
        lora_config = LoraConfig(
            r=lora_r,
            lora_alpha=lora_alpha,
            lora_dropout=lora_dropout,
            target_modules=["q_proj", "v_proj", "k_proj", "o_proj"],
            bias="none",
            task_type=TaskType.CAUSAL_LM,
        )

        model = get_peft_model(base_model, lora_config)
        model.print_trainable_parameters()

        # ====================== 生成训练数据 ======================
        training_data = generate_training_data_from_files(file_paths)
        if len(training_data) == 0:
            raise Exception("无法生成训练数据，请检查文件内容")

        # ====================== 数据格式化（标准、安全、无梯度问题） ======================
        def format_function(examples):
            prompt = [f"问题：{q}\n答案：" for q in examples["input"]]
            answer = examples["output"]
            full_text = [p + a + tokenizer.eos_token for p, a in zip(prompt, answer)]

            tokenized = tokenizer(
                full_text,
                truncation=True,
                max_length=256,
                padding="max_length",
            )

            tokenized["labels"] = tokenized["input_ids"].copy()
            return tokenized

        dataset = Dataset.from_list(training_data).map(format_function, batched=True)
        dataset = dataset.remove_columns([c for c in dataset.column_names if c not in ["input_ids", "attention_mask", "labels"]])

        # ====================== 训练参数（最终稳定版） ======================
        output_dir = f"./models/lora/{model_name}"
        os.makedirs(output_dir, exist_ok=True)

        training_args = TrainingArguments(
            output_dir=output_dir,
            num_train_epochs=epochs,
            per_device_train_batch_size=1,
            gradient_accumulation_steps=1,
            learning_rate=learning_rate,
            warmup_steps=5,
            logging_steps=1,
            weight_decay=0.0,
            fp16=True,
            gradient_checkpointing=False,  # 关闭，避免梯度消失
            eval_strategy="no",
            save_strategy="no",
            load_best_model_at_end=False,
            report_to="none",
            remove_unused_columns=True,
        )

        # ====================== 启动训练 ======================
        trainer = Trainer(
            model=model,
            args=training_args,
            train_dataset=dataset,
        )

        trainer.train()

        # ====================== 保存模型 ======================
        model.save_pretrained(output_dir)
        tokenizer.save_pretrained(output_dir)

        if model_record:
            model_record.status = FinetuneStatus.READY
            model_record.training_progress = "训练完成"
            model_record.lora_path = output_dir
            model_record.is_active = True
            session.commit()

        print(f"✅ LoRA微调完成：{model_name}")
        print(f"🎯 训练成功！")

    except Exception as e:
        if model_record:
            model_record.status = FinetuneStatus.FAILED
            model_record.training_progress = f"训练失败：{str(e)}"
            session.commit()
        print(f"❌ LoRA微调失败：{str(e)}")
from langchain.tools import StructuredTool
from datetime import datetime
import pytz
from pydantic import BaseModel, Field

# 1. 定义输入模型，强行规范 Agent 的参数提取习惯
class DateInput(BaseModel):
    timezone_str: str = Field(
        default="Asia/Shanghai", 
        description="IANA 时区字符串。必须是纯净的 ID（如 Europe/London），严禁包含引号或 'timezone_str=' 等前缀。"
    )

def get_date(timezone_str: str = "Asia/Shanghai"):
    """
    获取指定时区的时间，包含强大的参数清洗逻辑。
    """
    # 【核心优化】清洗 Agent 传来的“脏”字符串
    # 转换为字符串并移除常见的干扰项：参数名、引号、前后空格
    clean_tz = (
        str(timezone_str)
        .replace("timezone_str=", "")
        .strip("'")
        .strip('"')
        .strip()
    )
    
    # 针对 Agent 误传空值或 "None" 字符串的保底处理
    if not clean_tz or clean_tz.lower() == "none":
        clean_tz = "Asia/Shanghai"

    try:
        # 获取对应时区对象
        tz = pytz.timezone(clean_tz)
        # 获取该时区的当前时间
        current_time = datetime.now(tz).strftime('%Y-%m-%d %H:%M:%S')
        return f"{clean_tz} 的当前时间是：{current_time}"
    except Exception as e:
        # 如果清洗后依然无法识别，返回本地时间并给出格式指引
        local_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        return (
            f"无法识别时区 '{clean_tz}'。请确保输入的是标准 IANA 格式（如 America/New_York）。"
            f"系统当前本地时间为：{local_time}"
        )

# 2. 使用 StructuredTool 替换原有的 Tool 类
# 这样 Agent 在 ReAct 思考链中会更倾向于生成标准的 JSON 参数，而不是乱传字符串
tool = StructuredTool.from_function(
    func=get_date,
    name="Date_Tool",
    description=(
        "专门用于获取全球各地的当前日期和时间。"
        "当用户询问特定国家、城市或外国时间时，必须优先使用此工具。"
        "参数必须是纯净的时区 ID（如 Asia/Tokyo），禁止带引号。"
    ),
    args_schema=DateInput
)
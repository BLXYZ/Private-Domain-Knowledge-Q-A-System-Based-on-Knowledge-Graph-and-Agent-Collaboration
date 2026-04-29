import os
import importlib
from tools.tools_select import tools as base_tools

def load_plugins():
    """动态加载 plugins/ 下的所有工具，并与基础工具合并"""
    loaded_tools = list(base_tools)  # 复制一份基础工具列表

    plugin_dir = "plugins"
    if not os.path.exists(plugin_dir):
        print(f"[INFO] 插件目录 {plugin_dir} 不存在，跳过动态加载。")
        return loaded_tools

    for f in os.listdir(plugin_dir):
        if f.endswith(".py") and not f.startswith("__"):
            try:
                mod = importlib.import_module(f"plugins.{f[:-3]}")
                if hasattr(mod, "tool"):
                    loaded_tools.append(mod.tool)
                    print(f"[PLUGIN] 成功加载插件: {f}")
                else:
                    print(f"[WARN] 插件 {f} 未定义 'tool' 对象，已跳过。")
            except Exception as e:
                print(f"[ERROR] 加载插件 {f} 失败: {e}")

    print(f"[INFO] 共加载 {len(loaded_tools)} 个工具。")
    return loaded_tools

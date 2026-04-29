import requests
from pydantic import Field
from configs.setting import TIME_OUT

class WebSearch:
    query: str = Field(description="需要查找的内容")

    def __init__(self, api_key):
        self.api_key = api_key

    def run(self, query):
        base_url = "https://serpapi.com/search"

        params = {
            "q": query,
            "api_key": self.api_key,
            "engine": "baidu",
            "rn": 5,
            "proxy": "http://api.Wlai.vip"
        }
        response = requests.get(base_url,params=params, timeout=TIME_OUT)
        # 如果请求成功，解析返回数据
        if response.status_code == 200:
            data = response.json()
            if 'organic_results' in data:
                organic_results = data['organic_results']
                results = "".join(f"titles:\n{result.get('title', '')}\nlinks:\n{result.get('link', '')}\nsnippets:\n{result.get('snippet', '')}\n" for result in organic_results[:3])
                return results
            else:
                return f"搜索结果格式错误: {data}"
        else:
            return f"无法获取{query}的信息，状态码: {response.status_code}"

web_search = WebSearch("0c38eac10d9b5c03b6007ece56f6c84372cdf86358e5c780fc4b87ae471ff582")

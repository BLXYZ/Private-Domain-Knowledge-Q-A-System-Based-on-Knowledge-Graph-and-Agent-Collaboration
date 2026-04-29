from __future__ import annotations

import asyncio
from typing import Any, AsyncIterator, Dict, List, Literal, Union, cast

from langchain_core.callbacks import AsyncCallbackHandler
from langchain_core.outputs import LLMResult


class CustomAsyncIteratorCallbackHandler(AsyncCallbackHandler):
    """Callback handler that returns an async iterator with thinking process."""

    queue: asyncio.Queue[str]
    thinking_queue: asyncio.Queue[str]

    done: asyncio.Event

    @property
    def always_verbose(self) -> bool:
        return True

    def __init__(self) -> None:
        self.queue = asyncio.Queue()
        self.thinking_queue = asyncio.Queue()
        self.done = asyncio.Event()
        self.answer_prefix_tokens = ["Final", "Answer", ":"]
        self.answer_reached = False
        self.last_tokens = []
        self.full_thinking = ""
        self.prefix_buffer = []

    async def on_llm_start(
            self, serialized: Dict[str, Any], prompts: List[str], **kwargs: Any
    ) -> None:
        self.done.clear()
        self.answer_reached = False
        self.last_tokens = []
        self.full_thinking = ""
        self.prefix_buffer = []

    async def on_llm_new_token(self, token: str, **kwargs: Any) -> None:
        if token is not None and token != "":
            # 检测是否到达答案部分
            if not self.answer_reached:
                # 累积token到前缀缓冲
                self.prefix_buffer.append(token)
                # 检查缓冲中是否包含 "Final Answer:"
                current_content = "".join(self.prefix_buffer)
                if "Final Answer:" in current_content:
                    self.answer_reached = True
                    # 找到 "Final Answer:" 的位置
                    final_answer_index = current_content.find("Final Answer:")
                    # 将 "Final Answer:" 之前的内容放入思考队列
                    thinking_content = current_content[:final_answer_index]
                    if thinking_content:
                        self.thinking_queue.put_nowait(thinking_content)
                        self.full_thinking += thinking_content
                    # 将 "Final Answer:" 后面的内容放入答案队列
                    answer_content = current_content[final_answer_index + len("Final Answer:"):]
                    if answer_content:
                        self.queue.put_nowait(answer_content)
                    # 清空缓冲
                    self.prefix_buffer = []
                else:
                    # 还没有到达答案，这是思考过程（包括工具调用）
                    # 直接将token放入思考队列
                    self.thinking_queue.put_nowait(token)
                    self.full_thinking += token
            else:
                # 已经到达答案部分，但如果再次出现 "Final Answer:"，说明是新的答案
                if "Final Answer:" in token:
                    # 清空答案队列，只保留最后一个答案
                    while not self.queue.empty():
                        self.queue.get_nowait()
                    # 只取 ":" 后面的内容
                    answer_start = token.find(":") + 1
                    if answer_start < len(token):
                        self.queue.put_nowait(token[answer_start:])
                else:
                    # 正常的答案内容，放入答案队列
                    self.queue.put_nowait(token)

    async def on_llm_end(self, response: LLMResult, **kwargs: Any) -> None:
        self.done.set()

    async def on_llm_error(self, error: BaseException, **kwargs: Any) -> None:
        self.done.set()

    async def aiter(self) -> AsyncIterator[str]:
        while not self.queue.empty() or not self.done.is_set():
            done, other = await asyncio.wait(
                [
                    asyncio.ensure_future(self.queue.get()),
                    asyncio.ensure_future(self.done.wait()),
                ],
                return_when=asyncio.FIRST_COMPLETED,
            )

            if other:
                other.pop().cancel()

            token_or_done = cast(Union[str, Literal[True]], done.pop().result())

            if token_or_done is True:
                break

            yield token_or_done

    async def aiter_thinking(self) -> AsyncIterator[str]:
        # 继续获取思考队列中的内容，直到队列空且答案已经到达
        while True:
            try:
                # 尝试从思考队列获取内容
                token = await asyncio.wait_for(self.thinking_queue.get(), timeout=0.1)
                yield token
            except asyncio.TimeoutError:
                # 检查是否已经到达答案部分且队列为空
                if self.answer_reached and self.thinking_queue.empty():
                    break
                # 继续等待
                continue
import os
import json
from dotenv import load_dotenv

from openai import AsyncOpenAI
import ai.prompt


class Model:
    def __init__(self):
        load_dotenv()
        self._api_key = os.getenv("GROQ_API_KEY")
        self._model = os.getenv("MODEL")

        if not self._model:
            raise ValueError("MODEL не найден")
        elif not self._api_key:
            raise ValueError("API_KEY не найден")

        self._client = AsyncOpenAI(
            api_key=self._api_key,
            base_url="https://api.groq.com/openai/v1",
            timeout=60.0,
            max_retries=1,
        )

        self._response_format = {
            "type": "json_schema",
            "json_schema": {
                "name": "calendar_event",
                "strict": True,
                "schema": ai.prompt.EVENT_JSON_SCHEMA
            }
        }

        self._total_input_tokens = 0
        self._total_output_tokens = 0

    def _usage_update(self, input_tokens: int, output_tokens: int):
        self._total_input_tokens += input_tokens
        self._total_output_tokens += output_tokens

    async def close(self):
        await self._client.close()

    def get_spent_tokens(self) -> dict[str, int]:
        return {
            "input_tokens": self._total_input_tokens,
            "output_tokens": self._total_output_tokens
        }

    @staticmethod
    def _is_correct_user_input(text: str) -> bool:
        return len(text) < 250

    async def ask(self, text: str, timezone: str | None = None) -> dict:
        try:
            if not self._is_correct_user_input(text):
                raise ValueError("Некорректный ввод пользователя. (Длина сообщения)")

            response = await self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {
                        "role": "system",
                        "content": ai.prompt.create_prompt(timezone)
                    },
                    {
                        "role": "user",
                        "content": text
                    }
                ],
                response_format=self._response_format,
                reasoning_effort="low",
                temperature=0.1
            )

            content = response.choices[0].message.content

            if not content:
                raise ValueError("Модель вернула пустой ответ")

            try:
                result = json.loads(content)
            except json.decoder.JSONDecodeError:
                raise ValueError("Вернулся некорректный json")

            self._usage_update(
                response.usage.prompt_tokens,
                response.usage.completion_tokens
            )

            return result

        except Exception as err:
            print(f"ОШИБКА {type(err).__name__}: {err}. При отправке запроса в модель.")
            raise err


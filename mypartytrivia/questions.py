from abc import ABC, abstractmethod

import aiohttp

from mypartytrivia import models


class Provider(ABC):
    @abstractmethod
    async def fetch_question(self) -> tuple[models.Question, str]:
        ...


class TheTriviaAPI(Provider):
    async def fetch_question(self) -> tuple[models.Question, str]:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                "https://the-trivia-api.com/v2/questions?limit=1"
            ) as response:
                results = await response.json()
                result = results[0]
                answers = [models.Answer(text=result["correctAnswer"])]
                for other in result["incorrectAnswers"]:
                    answers.append(models.Answer(text=other))

                question = models.Question(
                    text=result["question"]["text"],
                    answers=answers,
                )

                correct_id = answers[0].id

                return (question, correct_id)

import random

from ..domain.models.element import Element


class QuizService:
    def __init__(self, elements: list[Element]):
        if len(elements) < 4:
            raise ValueError("A quiz requires at least four elements.")
        self.elements = elements
        self.mode = "symbols"
        self.score = 0
        self.streak = 0
        self.best_streak = 0
        self.question_number = 0
        self.answered = False
        self.last_correct: bool | None = None
        self.question: Element
        self.options: list[str]
        self.next_question()

    def next_question(self) -> None:
        self.question = random.choice(self.elements)
        correct_answer = self.answer_for(self.question)
        distractors = {
            self.answer_for(element)
            for element in self.elements
            if self.answer_for(element) != correct_answer
        }
        choices = [correct_answer, *random.sample(sorted(distractors), 3)]
        random.shuffle(choices)
        self.options = choices
        self.answered = False
        self.last_correct = None

    def answer_for(self, element: Element) -> str:
        if self.mode == "names":
            return element.name
        if self.mode == "categories":
            return element.category.value
        return element.symbol

    def prompt(self) -> str:
        if self.mode == "names":
            return f"¿Qué elemento tiene el símbolo {self.question.symbol}?"
        if self.mode == "categories":
            return f"¿A qué categoría pertenece {self.question.name}?"
        return f"¿Cuál es el símbolo del elemento {self.question.name}?"

    def submit(self, answer: str) -> bool:
        if self.answered:
            return self.last_correct is True
        self.answered = True
        self.question_number += 1
        self.last_correct = answer == self.answer_for(self.question)
        if self.last_correct:
            self.score += 1
            self.streak += 1
            self.best_streak = max(self.best_streak, self.streak)
        else:
            self.streak = 0
        return self.last_correct

    def change_mode(self, mode: str) -> None:
        if mode not in {"symbols", "names", "categories"}:
            raise ValueError(f"Unknown quiz mode: {mode}")
        self.mode = mode
        self.question_number = 0
        self.score = 0
        self.streak = 0
        self.next_question()

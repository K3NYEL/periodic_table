from ..domain.models.element import Element
from ..domain.repositories import ElementRepository


class SearchService:
    def __init__(self, repository: ElementRepository):
        self.repository = repository

    def search(self, query: str) -> list[Element]:
        return self.repository.search(query)

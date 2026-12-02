import json
import re
from pathlib import Path

from ..domain.models.element import Category, Element, Phase
from ..domain.repositories import ElementRepository


class JsonElementRepository(ElementRepository):
    def __init__(self, data_path: str | Path | None = None):
        project_root = Path(__file__).resolve().parents[3]
        self.data_path = Path(data_path) if data_path else project_root / "assets" / "data" / "elements.json"
        with self.data_path.open(encoding="utf-8") as data_file:
            records = json.load(data_file)

        self._elements = [
            Element(
                number=item["number"],
                symbol=item["symbol"],
                name=item["name"],
                weight=item.get("atomic_mass", item.get("weight", 0)),
                category=Category(item["category"]),
                phase=Phase(item["phase"]),
                electronegativity=item.get("electronegativity"),
                melting_point=item.get("melting_point"),
                group=item.get("group", 0),
                period=item.get("period", 0),
                block=item.get("block", ""),
                boiling_point=item.get("boiling_point"),
                sublimation_point=item.get("sublimation_point"),
                density=item.get("density"),
                density_unit=item.get("density_unit", ""),
                electron_configuration=item.get("electron_configuration", ""),
            )
            for item in records
        ]
        self._by_number = {element.number: element for element in self._elements}

    def get_all(self) -> list[Element]:
        return list(self._elements)

    def get_by_number(self, number: int) -> Element | None:
        return self._by_number.get(number)

    def search(self, query: str) -> list[Element]:
        query = query.strip().casefold()
        if not query:
            return self.get_all()
        property_filter = re.fullmatch(
            r"(?:z|n[uú]mero(?:\s+at[oó]mico)?|atomic number)\s*(>=|<=|>|<|=)\s*(\d+)",
            query,
        )
        if property_filter:
            operator, threshold = property_filter.groups()
            threshold_number = int(threshold)
            comparisons = {
                ">": lambda number: number > threshold_number,
                ">=": lambda number: number >= threshold_number,
                "<": lambda number: number < threshold_number,
                "<=": lambda number: number <= threshold_number,
                "=": lambda number: number == threshold_number,
            }
            return [
                element
                for element in self._elements
                if comparisons[operator](element.number)
            ]
        return [
            element
            for element in self._elements
            if query in element.name.casefold()
            or query in element.symbol.casefold()
            or query == str(element.number)
            or query in element.category.value.casefold()
            or query in element.phase.value.casefold()
            or query in element.block.casefold()
        ]

    def all(self) -> list[Element]:
        return self.get_all()

    def get(self, number: int) -> Element | None:
        return self.get_by_number(number)

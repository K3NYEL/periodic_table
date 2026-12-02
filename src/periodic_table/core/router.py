import re
from collections.abc import Callable
from urllib.parse import urlsplit


class AppRouter:
    def __init__(self, page):
        self.page = page
        self._routes: dict[str, Callable[[], object]] = {}
        self._element_route: Callable[[int], object] | None = None
        self.current_route = "/"

    def register(self, path: str, handler: Callable[[], object]) -> None:
        self._routes[path] = handler

    def register_element_route(self, handler: Callable[[int], object]) -> None:
        self._element_route = handler

    def start(self) -> None:
        self.page.on_route_change = self._on_route_change
        self.route("/")

    def navigate(self, path: str) -> None:
        self.page.navigate(path)

    def route(self, path: str):
        parsed = urlsplit(path)
        route_path = parsed.path or "/"
        self.current_route = route_path
        handler = self._routes.get(route_path)
        element_route = self._element_route
        if handler is None and element_route is not None:
            match = re.fullmatch(r"/element/(\d+)", route_path)
            if match:
                handler = lambda: element_route(int(match.group(1)))
        if handler is None:
            handler = self._routes.get("/not-found")
        if handler is None:
            return None

        view = handler()
        self.page.clean()
        self.page.add(view)
        self.page.update()
        return view

    def _on_route_change(self, event) -> None:
        self.route(event.route)

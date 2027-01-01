import logging
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class EvalCtx:
    _values: dict[str, float | int] = field(default_factory=dict)
    _eps: float = 1e-3

    def add(self, key: str, val: float) -> None:
        if (v := self._values.get(key)) is not None and v != val:
            logger.info(f"`{key}` is already present with `{self._values[key]}` and given `{val}`")

        self._values[key] = val

    def get(self, key: str) -> float | None:
        return self._values.get(key)

    def __str__(self) -> str:
        lines = ["Env:"]
        for k, v in self._values.items():
            lines.append(f" - '{k}': '{v}'")
        return "\n".join(lines)

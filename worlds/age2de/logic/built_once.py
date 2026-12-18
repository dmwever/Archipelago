from __future__ import annotations

import functools
from typing import TYPE_CHECKING, Any, Callable, Concatenate, ParamSpec, Protocol, TypeVar

if TYPE_CHECKING:
    from .Logic import Logic

Built = TypeVar("Built")
Asked = ParamSpec("Asked")


class HasLogic(Protocol):
    logic: Logic


Owner = TypeVar("Owner", bound=HasLogic)


def built_once(build: Callable[Concatenate[Owner, Asked], Built]) -> Callable[Concatenate[Owner, Asked], Built]:
    @functools.wraps(build)
    def built_or_reused(owner: Owner, *args: Asked.args, **kwargs: Asked.kwargs) -> Built:
        built_rules = owner.logic.built_rules
        key = (owner, build.__name__, args, tuple(kwargs.items()))
        if key not in built_rules:
            built_rules[key] = build(owner, *args, **kwargs)
        return built_rules[key]
    return built_or_reused


class ResolvedOnce:
    def resolved_once(self, world: Any, resolve: Callable[[], Built]) -> Built:
        if "_resolved_for" not in self.__dict__ or self.__dict__["_resolved_for"] is not world:
            object.__setattr__(self, "_resolved", resolve())
            object.__setattr__(self, "_resolved_for", world)
        return self.__dict__["_resolved"]

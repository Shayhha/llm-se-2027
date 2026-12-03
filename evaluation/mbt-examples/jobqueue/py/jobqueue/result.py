"""Result type, after shared/result.ts of the BGU PPL interpreters."""
from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Ok[T]:
    value: T


@dataclass(frozen=True)
class Failure:
    message: str


type Result[T] = Ok[T] | Failure


def bind[T, U](r: Result[T], f: Callable[[T], Result[U]]) -> Result[U]:
    """Chain a computation that can fail."""
    return f(r.value) if isinstance(r, Ok) else r


def either[T, U](r: Result[T], if_ok: Callable[[T], U], if_failure: Callable[[str], U]) -> U:
    """Fold a result into a single value."""
    return if_ok(r.value) if isinstance(r, Ok) else if_failure(r.message)

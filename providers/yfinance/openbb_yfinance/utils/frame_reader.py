"""Per-call acquisition of decoded Yahoo SDK frames."""

from collections.abc import Callable

from pandas import DataFrame

FrameReader = Callable[[Callable[[], DataFrame]], DataFrame]


def read_frame(fetch: Callable[[], DataFrame], reader: FrameReader | None) -> DataFrame:
    """Let a host acquire or replay a frame before the fetcher transforms it."""
    if reader is None:
        return fetch()
    # The fetcher can rename axes or otherwise modify its working frame.
    return reader(fetch).copy()

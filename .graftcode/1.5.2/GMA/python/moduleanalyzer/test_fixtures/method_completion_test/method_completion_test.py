from collections.abc import Awaitable


class MethodCompletionSamples:
    def get_sync(self) -> int:
        return 1

    async def get_async(self) -> int:
        return 2

    def get_deferred_sync(self) -> Awaitable[int]:
        async def _inner() -> int:
            return 3

        return _inner()

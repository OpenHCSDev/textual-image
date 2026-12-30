from typing import TYPE_CHECKING, Any, AsyncContextManager, cast

if TYPE_CHECKING:
    from textual.pilot import Pilot
from unittest import skipUnless
from unittest.mock import patch

from tests.data import TEXTUAL_ENABLED


@skipUnless(TEXTUAL_ENABLED, "Textual support disabled")
async def test_demo() -> None:
    from textual.app import App
    from textual.widgets import TabbedContent

    from textual_image.demo.widget import (
        AddImageButton,
        RemoveImageButton,
        WidthUnitSelect,
        WidthValueInput,
        run,
    )

    awaitable = None

    def run_wrapper(app: App[Any]) -> None:
        nonlocal awaitable
        awaitable = app.run_test()

    with patch.object(App, "run", run_wrapper):
        run("unicode")
        async with cast("AsyncContextManager[Pilot[Any]]", awaitable) as pilot:
            pilot.app.query_one(TabbedContent).active = "sizing-playground"
            await pilot.pause()
            pilot.app.query_one(WidthUnitSelect).value = "%"
            pilot.app.query_one(WidthValueInput).value = "100"

            pilot.app.query_one(TabbedContent).active = "many-images"
            await pilot.pause()
            await pilot.click(AddImageButton)
            await pilot.pause()
            await pilot.click(RemoveImageButton)

            await pilot.press("ctrl+r")
            await pilot.pause()
            await pilot.press("up")
            await pilot.press("enter")

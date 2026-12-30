#!/usr/bin/env python

"""Showcase textual-image's Textual Widgets on the zero-CSS Arena Terminal Engine."""

from argparse import ArgumentParser
from pathlib import Path
from typing import cast

from textual import on
from textual.app import App, ComposeResult
from textual.containers import Container, Grid, Horizontal, HorizontalScroll, ScrollableContainer
from textual.engine import AUTO, AutoHeight, AutoWidth, CenteredHull, PanelTone, RoundBorder, Scalar, SurfaceTone
from textual.reactive import reactive
from textual.screen import ModalScreen
from textual.widgets import Button, Footer, Header, Input, Label, OptionList, Select, TabbedContent, TabPane
from textual.widgets.option_list import Option

from textual_image.widget import HalfcellImage, SixelImage, TGPImage, UnicodeImage
from textual_image.widget import Image as AutoImage

TEST_IMAGE = Path(__file__).parent / ".." / "gracehopper.jpg"


RENDERING_METHODS = {
    "auto": AutoImage,
    "tgp": TGPImage,
    "sixel": SixelImage,
    "halfcell": HalfcellImage,
    "unicode": UnicodeImage,
}


class _DemoCell(RoundBorder, CenteredHull, Container):
    pass


class WidthValueInput(Input):
    hull_width = Scalar.from_number(10)


class HeightValueInput(Input):
    hull_width = Scalar.from_number(10)


class WidthUnitSelect(Select[str]):
    hull_width = Scalar.from_number(13)


class HeightUnitSelect(Select[str]):
    hull_width = Scalar.from_number(13)


class AddImageButton(Button):
    pass


class RemoveImageButton(Button):
    pass


class SizeGallery(Grid):
    """Gallery of images with different sizing options set."""

    hull_grid_size_columns = 3
    hull_grid_size_rows = 2

    image_type: reactive[str | None] = reactive(None, recompose=True)

    def compose(self) -> ComposeResult:
        if not self.image_type:
            return

        image_cls = RENDERING_METHODS[self.image_type]

        specs: tuple[tuple[str, str | int | None, str | int | None], ...] = (
            ("width: 50%; height: none;", "50%", None),
            ("width: auto; height: none;", "auto", None),
            ("width: none; height: auto;", None, "auto"),
            ("width: auto; height: auto;", "auto", "auto"),
            ("width: 15; height: auto;", 15, "auto"),
            ("width: auto; height: 50%;", "auto", "50%"),
        )
        for title, w_spec, h_spec in specs:
            with _DemoCell() as cell:
                cell.border_title = title
                img = image_cls(TEST_IMAGE)
                img.hull.set_width(w_spec)
                img.hull.set_height(h_spec)
                yield img


class SizingPlayground(RoundBorder, CenteredHull, Container):
    """Widget allowing interactive image sizing."""

    image_type: reactive[str | None] = reactive(None, recompose=True)

    def compose(self) -> ComposeResult:
        if not self.image_type:
            return

        image_cls = RENDERING_METHODS[self.image_type]

        with ScrollableContainer():
            img = image_cls(TEST_IMAGE)
            img.hull.set_width(AUTO)
            img.hull.set_height("1fr")
            yield img
        with Horizontal():
            units = ["cells", "%", "w", "h", "vw", "vh", "auto", "fr"]
            with Horizontal():
                yield Label("Width:")
                yield WidthValueInput(type="integer", id="width-value", max_length=3)
                yield WidthUnitSelect(
                    [(unit, unit) for unit in units], id="width-unit", prompt="unit", value="auto", allow_blank=False
                )
            with Horizontal():
                yield Label("Height:")
                yield HeightValueInput(type="integer", id="height-value", max_length=3)
                yield HeightUnitSelect(
                    [(unit, unit) for unit in units], id="height-unit", prompt="unit", value="auto", allow_blank=False
                )

    @on(Input.Changed)
    @on(Select.Changed)
    def size_changed(self, event: Input.Changed | Select.Changed) -> None:
        del event
        assert self.image_type
        image_cls = RENDERING_METHODS[self.image_type]

        w_in = self.query_one(WidthValueInput)
        w_un = self.query_one(WidthUnitSelect)
        h_in = self.query_one(HeightValueInput)
        h_un = self.query_one(HeightUnitSelect)

        width_value = w_in.value
        width_unit = w_un.value
        height_value = h_in.value
        height_unit = h_un.value

        w_in.disabled = width_unit == "auto"
        h_in.disabled = height_unit == "auto"

        w_suffix = "" if width_unit == "cells" else str(width_unit)
        h_suffix = "" if height_unit == "cells" else str(height_unit)

        if (width_unit == "auto" or width_value != "") and (height_unit == "auto" or height_value != ""):
            width = f"{width_value if width_unit != 'auto' else ''}{w_suffix}"
            height = f"{height_value if height_unit != 'auto' else ''}{h_suffix}"

            image = self.query_one(image_cls)
            image.hull.set_width(Scalar.parse(width))
            image.hull.set_height(Scalar.parse(height))


class ManyGallery(RoundBorder, Container):
    """Shows a changeable amount of images."""

    image_type: reactive[str | None] = reactive(None, recompose=True)
    image_count = reactive(8, recompose=True)

    def compose(self) -> ComposeResult:
        if not self.image_type:
            return
        image_cls = RENDERING_METHODS[self.image_type]

        with HorizontalScroll():
            for _ in range(self.image_count):
                img = image_cls(TEST_IMAGE)
                img.hull.set_width(AUTO)
                img.hull.set_height("50%")
                yield img
        with Horizontal():
            with Horizontal():
                yield RemoveImageButton("-", id="remove-image", disabled=self.image_count == 0)
            yield Label(f"Images: {self.image_count}")
            with Horizontal():
                yield AddImageButton("+", id="add-image")

    @on(Button.Pressed, AddImageButton)
    def add_image(self, event: Button.Pressed) -> None:
        del event
        self.image_count += 1

    @on(Button.Pressed, RemoveImageButton)
    def remove_image(self, event: Button.Pressed) -> None:
        del event
        self.image_count -= 1


class _ModalBox(AutoWidth, AutoHeight, SurfaceTone, Container):
    pass


class _MethodOptions(AutoHeight, OptionList):
    hull_width = Scalar.from_number(30)


class RenderingMethodSelectionScreen(CenteredHull, ModalScreen[str]):
    """Modal to select the rendering method."""

    BINDINGS = [("escape", "app.pop_screen", "cancel")]

    def __init__(
        self,
        current_method: str,
        name: str | None = None,
        id: str | None = None,
    ) -> None:
        super().__init__(name=name, id=id)
        self.current_method = current_method

    def compose(self) -> ComposeResult:
        with _ModalBox():
            options = _MethodOptions(*(Option(m, id=m) for m in RENDERING_METHODS.keys()))
            options.border_title = "Rendering method"
            options.highlighted = options.get_option_index(self.current_method)
            yield options

    @on(OptionList.OptionSelected)
    def set_rendering_method(self, event: OptionList.OptionSelected) -> None:
        self.dismiss(cast("str", event.option.prompt))


class DemoApp(PanelTone, App[None]):
    """App showcasing textual-image's image rendering capabilities."""

    BINDINGS = [("ctrl+r", "select_rendering_method", "rendering method")]

    image_type: reactive[str | None] = reactive(None, recompose=True)

    def compose(self) -> ComposeResult:
        yield Header()
        with TabbedContent():
            with TabPane("Size Gallery", id="size-gallery"):
                yield SizeGallery().data_bind(DemoApp.image_type)
            with TabPane("Sizing Playground", id="sizing-playground"):
                yield SizingPlayground().data_bind(DemoApp.image_type)
            with TabPane("Many Images", id="many-images"):
                yield ManyGallery().data_bind(DemoApp.image_type)
        yield Footer()

    def action_select_rendering_method(self) -> None:
        assert self.image_type
        self.push_screen(RenderingMethodSelectionScreen(self.image_type), lambda m: self.set_rendering_method(m))

    def set_rendering_method(self, rendering_method: str) -> None:
        self.image_type = rendering_method


def run(rendering_method: str = "auto") -> None:
    """Showcase textual-image's widgets."""
    app = DemoApp()
    app.image_type = rendering_method
    app.run()


if __name__ == "__main__":
    parser = ArgumentParser(description="Demo the capabilities of textual-image")
    parser.add_argument("-m", "--method", choices=RENDERING_METHODS.keys(), default="auto")
    arguments = parser.parse_args()
    run(arguments.method)

from __future__ import annotations

from functools import cached_property
from typing import TYPE_CHECKING

from bdbox import Model
from build123d import (
    MM,
    Axis,
    BuildPart,
    BuildSketch,
    Circle,
    Color,
    Mode,
    Plane,
    PolarLocations,
    Polygon,
    Select,
    chamfer,
    extrude,
    fillet,
    mirror,
    revolve,
)

from monobd.print_utils import PrintRotation, arrange

if TYPE_CHECKING:
    from build123d import Part


class M:
    grip_sep = 48 * MM
    diameter = 39.9 * MM
    height = 10.271 * MM
    thickness = 0.9 * MM
    base_thickness = 1.2 * MM


class DeWaltOrbitalSanderParts(Model):
    print_arrangement: bool = True

    thickness: float = M.thickness

    def build(self) -> Model.Geometry | None:
        return arrange(
            self.backing_plate_retainer_end_cap,
            pack_parts=self.print_arrangement,
        )

    @cached_property
    @PrintRotation(z=45, param="print_arrangement")
    def backing_plate_retainer_end_cap(self) -> Part:
        with BuildPart() as p:
            with BuildSketch(Plane.YZ):
                Polygon(
                    (0, 0),
                    (M.diameter / 2 - 0.3 * MM, 0),
                    (M.diameter / 2, 0.3 * MM),
                    (M.diameter / 2, M.height),
                    (M.diameter / 2 - self.thickness, M.height),
                    (
                        M.diameter / 2 - self.thickness,
                        M.base_thickness + 1 * MM,
                    ),
                    (
                        M.diameter / 2 - self.thickness - 1 * MM,
                        M.base_thickness,
                    ),
                    (0, M.base_thickness),
                )
            revolve()

            with PolarLocations(radius=0, count=4):
                angle = 76.25
                wp = Plane.YZ.rotated((0, 0, -angle / 2))
                with BuildSketch(wp) as sk:
                    Polygon(
                        (
                            (M.diameter / 2 - self.thickness / 2, 0),
                            (40.757 * MM / 2, 0),
                            (40.757 * MM / 2, 4.540 * MM),
                            (42 * MM / 2, 4.540 * MM),
                            (42 * MM / 2, 1.610 + 4.540 * MM),
                            (
                                M.diameter / 2 - self.thickness / 2,
                                1.610 + 4.540 * MM,
                            ),
                        )
                    )
                    chamfer(
                        sk.vertices().group_by(Axis.X)[1],
                        0.3 * MM,
                    )
                revolve(revolution_arc=angle)
                try:
                    fillet(
                        p.edges(Select.LAST)
                        .filter_by_position(Axis.Z, 4.5 * MM, 6.2 * MM)
                        .filter_by(Axis.Z),
                        1.0 * MM,
                    )
                except ValueError:
                    print("Fillet failed")  # noqa: T201

            with BuildPart() as p2:
                with PolarLocations(radius=M.grip_sep / 2, count=4):
                    with BuildSketch(Plane.YZ):
                        Polygon(
                            (0, 0),
                            (2.539 * MM / 2 - 0.3 * MM, 0),
                            (2.539 * MM / 2, 0.3 * MM),
                            (3.419 * MM / 2, 5.562 * MM),
                            (6.8 * MM / 2, 6.15 * MM),
                            (6.8 * MM / 2, 8.15 * MM),
                            (0, 8.15 * MM),
                        )
                        mirror(about=Plane.YZ)
                    extrude(amount=-M.grip_sep / 2 / 2)
                with BuildSketch():
                    Circle(radius=M.diameter / 2 - self.thickness / 2)
                extrude(amount=M.height, mode=Mode.SUBTRACT)
                fillet(
                    p2.edges().filter_by(Plane.YZ).filter_by(Plane.XZ),
                    0.4 * MM,
                )

        if not p.part:
            raise RuntimeError("Empty part")
        p.part.label = "Backing plate retainer end cap (N329803)"
        p.part.color = Color(0x00BBFF)  # 0044AA
        return p.part

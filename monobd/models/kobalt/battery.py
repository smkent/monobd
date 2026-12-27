from __future__ import annotations

import math
from enum import Enum
from functools import cached_property
from typing import TYPE_CHECKING

from bdbox import Model
from build123d import (
    MM,
    Align,
    Axis,
    BasePartObject,
    BaseSketchObject,
    BuildLine,
    BuildPart,
    BuildSketch,
    CenterArc,
    Color,
    CounterSinkHole,
    GridLocations,
    JernArc,
    Kind,
    Line,
    Locations,
    Mode,
    Plane,
    PolarLine,
    Polygon,
    Polyline,
    Pos,
    Rectangle,
    RectangleRounded,
    Rot,
    RotationLike,
    Select,
    Vector,
    chamfer,
    extrude,
    fillet,
    loft,
    make_face,
    mirror,
    offset,
    scale,
    sweep,
    validate_inputs,
)

from monobd.print_utils import PrintRotation, arrange

if TYPE_CHECKING:
    from collections.abc import Sequence

    from build123d import Part


class M:
    connection_angle_degrees = 8
    connect_base_len = 89 * MM
    front = Vector(71.8 * MM, 23.9 * MM, 0)
    front_y0 = front.Y * math.tan(math.radians(connection_angle_degrees))
    rail = Vector(
        52.8 * MM,
        71 * MM - (14 * MM * math.tan(math.radians(connection_angle_degrees))),
        14 * MM,
    )
    rail_cut = Vector(44.5 * MM, 62.8 * MM, 8.2 * MM)
    clip = Vector(4.1 * MM, 10 * MM, 10 * MM)


class FrontSegments(Enum):
    TOP = Axis(
        (0, M.front.Y, 0),
        (M.front.X / 2 - 12.7 * MM, -1.5 * MM, 0),
    )
    TOP_TILT = Axis(
        (M.front.X / 2 - 12.7 * MM, M.front.Y - 1.5 * MM, 0),
        (4.3 * MM, -1.4 * MM, 0),
    )
    CORNER_SIDE = Axis(
        (M.front.X / 2 - 8.4 * MM, M.front.Y - 2.9 * MM, 0),
        (0.4 * MM, -2.5 * MM, 0),
    )
    CORNER_BOTTOM = Axis(
        (M.front.X / 2 - 8 * MM, M.front.Y - 5.4 * MM, 0),
        (6.7 * MM, -0.5 * MM, 0),
    )
    SIDE = Axis(
        (M.front.X / 2, 0, 0),
        (1.3 * MM, -(M.front.Y - 5.9 * MM), 0),
    )


class PrintableCounterSinkHole(BasePartObject):
    def __init__(
        self,
        radius: float,
        counter_sink_radius: float,
        depth: float | None = None,
        counter_sink_angle: float = 82,  # Common tip angle
        scale_by: tuple[float, float] | None = (1, 1.05),
        mode: Mode = Mode.SUBTRACT,
    ) -> None:
        context: BuildPart | None = BuildPart._get_context(self)  # noqa: SLF001
        validate_inputs(context, self)
        if depth is None and context is not None:
            depth = context.max_dimension
        else:
            raise ValueError("No depth provided")
        with BuildPart() as p:
            CounterSinkHole(
                radius=radius,
                counter_sink_radius=counter_sink_radius,
                depth=depth,
                counter_sink_angle=counter_sink_angle,
                mode=Mode.ADD,
            )
            if scale_by:
                scale(by=(*scale_by, 1))
        if not p.part:
            raise RuntimeError("Empty part")
        super().__init__(part=p.part, mode=mode)


class BatteryContactSlots(BasePartObject):
    def __init__(
        self,
        rotation: RotationLike = (0, 0, 0),
        align: tuple[Align, Align, Align] = (
            Align.CENTER,
            Align.MAX,
            Align.MIN,
        ),
        mode: Mode = Mode.SUBTRACT,
    ) -> None:
        with BuildPart() as p:
            with (
                Locations(*(Pos(x * MM, 0) for x in (-11.5, 3.5, 11.5))),
                BuildSketch(),
            ):
                rad = 1.5 * MM
                with BuildLine():
                    arc = CenterArc((0, -15.3 * MM + rad), rad, 270, 90)
                    ax = (arc @ 1).X
                    Polyline(arc @ 1, (ax, -rad), (ax + rad, 0), (0, 0))
                    mirror(about=Plane.YZ)
                make_face()
            extrude(amount=M.rail.Z)
            stub_depth = 2.5 * MM
            with (
                Locations(Pos(-4 * MM, 0)),
                BuildSketch(Plane.XY.offset(M.rail.Z - stub_depth)),
            ):
                poly = Polygon(
                    (-2.5 * MM, -15.3 * MM),
                    (2.5 * MM, -15.3 * MM),
                    (2.5 * MM, -2.5 * MM),
                    ((1 + 2.5) * MM, 0),
                    (-(1 + 2.5) * MM, 0),
                    (-2.5 * MM, -2.5 * MM),
                )
                fillet(poly.vertices().group_by(Axis.Y)[0], 1.5 * MM)
            extrude(amount=stub_depth)
        if not p.part:
            raise RuntimeError("Empty part")
        super().__init__(
            part=p.part, rotation=rotation, align=align, mode=mode
        )


class BatteryRailProfile(BaseSketchObject):
    def __init__(
        self,
        rotation: float = 0,
        align: tuple[Align, Align] | None = None,
        mode: Mode = Mode.ADD,
        *,
        extend: float = 0,
        half: bool = True,
    ) -> None:
        with BuildSketch() as sk:
            Polygon(
                (0, -extend),
                (M.rail.X / 2, -extend),
                (M.rail.X / 2, M.rail.Y - (4.5 + 1.5) * MM),
                (M.rail_cut.X / 2, M.rail.Y - 1.5 * MM),
                (M.rail_cut.X / 2, M.rail.Y),
                (M.rail_cut.X / 2 - 3 * MM, M.rail.Y),
                (M.rail_cut.X / 2 - 3 * MM, M.rail.Y - 7 * MM),
                (0, M.rail.Y - 7 * MM),
            )
            if not half:
                mirror(about=Plane.YZ)
        super().__init__(
            obj=sk.sketch, rotation=rotation, align=align, mode=mode
        )


class BatteryRailChannelProfile(BaseSketchObject):
    def __init__(
        self,
        rotation: float = 0,
        align: tuple[Align, Align] | None = None,
        mode: Mode = Mode.ADD,
        *,
        fancy: bool = False,
        widen_tip: bool = True,
        add_z: float = 0 * MM,
    ) -> None:
        with BuildSketch() as sk:
            tip_thin = 1 * MM
            tip_p0, tip_p1 = (
                ((0 + 1.5) * MM, (4.0 + 1.5) * MM)
                if widen_tip
                else (14 * MM, 17.5 * MM)
            )
            Polygon(
                (0, 0),
                (M.rail_cut.Y, 0),
                (M.rail_cut.Y, M.rail_cut.Z + tip_thin - add_z),
                (M.rail_cut.Y - tip_p0, M.rail_cut.Z + tip_thin - add_z),
                (M.rail_cut.Y - tip_p1, M.rail_cut.Z - add_z),
                (0, M.rail_cut.Z - add_z),
            )
            RectangleRounded(
                M.clip.Y,
                M.clip.Z,
                0.8 * MM,
                align=(Align.MIN, Align.MIN),
            )
            if fancy:
                fillet(
                    sk.vertices(Select.LAST).group_by(Axis.Y)[0],
                    0.8 * MM,
                )
        super().__init__(
            obj=sk.sketch, rotation=rotation, align=align, mode=mode
        )


class BatteryClipProfile(BaseSketchObject):
    def __init__(
        self,
        rotation: float = 0,
        align: tuple[Align, Align] = (Align.MIN, Align.MIN),
        mode: Mode = Mode.ADD,
    ) -> None:
        with BuildSketch() as sk:
            x0 = (M.rail.X - M.rail_cut.X) / 2
            Polygon(
                (-x0, 0),
                (M.clip.X, 0),
                (M.clip.X, 1 * MM),
                (0, M.clip.Y),
                (-x0, M.clip.Y),
            )
        super().__init__(
            obj=sk.sketch, rotation=rotation, align=align, mode=mode
        )


class BatteryRail(BasePartObject):
    def __init__(
        self,
        rotation: RotationLike = (0, 0, 0),
        align: tuple[Align, Align, Align] | None = None,
        mode: Mode = Mode.ADD,
        *,
        extend: float = M.front_y0,
        hollow: bool = False,
        hollow_thickness: float = 3 * MM,
        fancy: bool = False,
        widen_tip: bool = True,
        add_z: float = 0.3 * MM,
    ) -> None:
        with BuildPart() as p:
            # Base shape
            with BuildSketch():
                BatteryRailProfile(half=True, extend=extend)
            extrude(amount=M.rail.Z)
            chamfer(
                p.edges()
                .filter_by(Plane.XY)
                .group_by(Axis.Z)[-1]
                .filter_by_position(Axis.X, M.rail_cut.X / 2, M.rail.X),
                1 * MM,
            )
            if hollow:
                with BuildSketch(Plane.XZ.offset(extend)):
                    inset = 3 * MM
                    Polygon(
                        (0, 0),
                        (M.rail_cut.X / 2 - hollow_thickness - inset, 0),
                        (M.rail_cut.X / 2 - hollow_thickness, M.rail.Z),
                        (0, M.rail.Z),
                    )
                extrude(amount=-(M.rail.Y + extend), mode=Mode.SUBTRACT)
                with BuildSketch(Plane.XY):
                    Polygon(
                        (0, M.rail.Y - 7 * MM),
                        (
                            M.rail_cut.X / 2 - hollow_thickness,
                            M.rail.Y - 7 * MM,
                        ),
                        (
                            0,
                            M.rail.Y
                            - 7 * MM
                            - (M.rail_cut.X / 2 - hollow_thickness),
                        ),
                    )
                extrude(amount=M.rail.Z, mode=Mode.SUBTRACT)

            # Channel
            channel_base_y = M.rail.Y - M.rail_cut.Y
            cut_width = (M.rail.X - M.rail_cut.X) / 2
            with (
                BuildSketch(Plane.YZ.offset(M.rail_cut.X / 2)),
                Locations(Pos(channel_base_y, 0, 0)),
            ):
                BatteryRailChannelProfile(
                    fancy=fancy,
                    widen_tip=widen_tip,
                    add_z=add_z,
                )
            extrude(amount=cut_width, mode=Mode.SUBTRACT)
            if fancy:
                chamfer(
                    (
                        p.edges(Select.LAST)
                        .filter_by(Plane.YZ)
                        .group_by(Axis.X)[-1]
                        + p.edges(Select.NEW)
                    ),
                    0.6 * MM,
                )

            # Rail voids
            cut_width = (M.rail.X - M.rail_cut.X) / 2
            with (
                BuildSketch(
                    Plane.YZ.offset(M.rail_cut.X / 2),
                    Plane.YZ.offset(-M.rail_cut.X / 2 - cut_width),
                ),
                Locations(Pos(M.rail.Y - 46.6 * MM, 12.25 * MM, 0)),
            ):
                for i in range(8):
                    sz_x = 4.3 * MM
                    sep_x = 1.2 * MM
                    with Locations(Pos((sz_x + sep_x) * i, -add_z / 2, 0)):
                        Rectangle(
                            sz_x,
                            (2.75 * MM if i < 6 else 1.5 * MM),
                            align=(Align.MAX, Align.MAX),
                        )
            extrude(amount=cut_width, mode=Mode.SUBTRACT)
            chamfer(
                p.edges(Select.LAST).filter_by(Plane.YZ).group_by(Axis.X)[-1],
                0.5 * MM,
            )

            # Mirror half shape into full shape
            mirror(about=Plane.YZ)

            # Battery contact slots
            if not hollow:
                with Locations(Pos(0, M.rail.Y - 7 * MM)):
                    BatteryContactSlots()
                if fancy:
                    chamfer(
                        p.edges()
                        .filter_by(Plane.XY)
                        .filter_by_position(
                            Axis.X,
                            -(M.rail_cut.X / 2 - 3 * MM),
                            (M.rail_cut.X / 2 - 3 * MM),
                        )
                        .filter_by_position(
                            Axis.Y,
                            M.rail.Y - 7 * MM - 15.3 * MM - 1,
                            M.rail.Y + 1,
                        )
                        .group_by(Axis.Z)[-1],
                        0.6 * MM,
                    )
        if not p.part:
            raise RuntimeError("Empty part")
        super().__init__(
            part=p.part, rotation=rotation, align=align, mode=mode
        )


class ToolRail(BasePartObject):
    def __init__(
        self,
        rotation: RotationLike = (0, 0, 0),
        align: tuple[Align, Align, Align] | None = None,
        mode: Mode = Mode.ADD,
        *,
        extend: float = M.front_y0,
        half: bool = False,
        fit: float = 0 * MM,
    ) -> None:
        with BuildPart() as p:
            # Base shape
            with BuildSketch():
                BatteryRailProfile(half=True, extend=extend)
                offset(amount=fit, kind=Kind.INTERSECTION)
            extrude(amount=M.rail.Z + fit)

            # End slope
            with BuildSketch(Plane.YZ):
                x0 = 7 * MM
                x1 = 5 * MM
                x2 = 10 * MM
                Polygon(
                    (M.rail.Y - x0, 0),
                    (M.rail.Y + x1 + x2, 0),
                    (M.rail.Y + x1 + fit, M.rail.Z + fit),
                    (M.rail.Y - x0, M.rail.Z + fit),
                )
            extrude(amount=M.rail_cut.X / 2 + fit)

            # Channel
            channel_base_y = M.rail.Y - M.rail_cut.Y
            with (
                BuildSketch(),
                Locations(Pos(M.rail_cut.X / 2 + fit, channel_base_y, 0)),
            ):
                Rectangle(
                    (M.rail.X - M.rail_cut.X) / 2,
                    M.connect_base_len,
                    align=(Align.MIN, Align.MIN),
                )
            extrude(amount=M.rail_cut.Z - fit, mode=Mode.SUBTRACT)

            # Clips
            with (
                BuildSketch(),
                Locations(Pos(M.rail_cut.X / 2, channel_base_y)),
            ):
                BatteryClipProfile()
                with BuildLine():
                    l0 = Line(
                        (0, M.clip.Y),
                        ((M.rail.X - M.rail_cut.X) / 2, M.clip.Y),
                    )
                    l1 = PolarLine(
                        start=l0 @ 1,
                        direction=((-M.clip.X, M.clip.Y - 1 * MM)),
                        length=Axis.Y,
                    )
                    Line(l0 @ 0, l1 @ 1)
                make_face()
                if fit:
                    offset(amount=fit, kind=Kind.INTERSECTION)
                    with Locations(Pos(-fit, 0, 0)):
                        Rectangle(
                            (M.rail.X - M.rail_cut.X) / 2 + M.clip.X + fit * 2,
                            fit,
                            align=(Align.MIN, Align.MAX),
                            mode=Mode.SUBTRACT,
                        )
            extrude(amount=M.clip.Z + fit)

            # Mirror half shape into full shape
            if not half:
                mirror(about=Plane.YZ)

        if not p.part:
            raise RuntimeError("Empty part")
        super().__init__(
            part=p.part, rotation=rotation, align=align, mode=mode
        )


class ConnectionProfile(BaseSketchObject):
    def __init__(
        self,
        rotation: float = 0,
        align: tuple[Align, Align] | None = None,
        mode: Mode = Mode.ADD,
        *,
        extend: float = 0,
        grip_inset: float = 0,
        grip_offset: float = 0,
    ) -> None:
        with BuildSketch() as sk:
            Polygon(
                (0, -extend),
                (M.front.X / 2, -extend),
                (M.front.X / 2, M.connect_base_len - 61 * MM + grip_offset),
                (
                    M.front.X / 2 - 1.9 * MM - grip_inset,
                    M.connect_base_len - 49 * MM + grip_offset + grip_inset,
                ),
                (
                    M.front.X / 2 - 1.9 * MM - grip_inset,
                    M.connect_base_len - 3 * MM,
                ),
                (0, M.connect_base_len),
            )
            mirror(about=Plane.YZ)
            fillet(list(sk.vertices().group_by(Axis.Y))[-2:], 15 * MM)
        super().__init__(
            obj=sk.sketch, rotation=rotation, align=align, mode=mode
        )


class FrontConnectionProfile(BaseSketchObject):
    def __init__(
        self,
        rotation: float = 0,
        align: tuple[Align, Align] = (Align.CENTER, Align.MIN),
        mode: Mode = Mode.ADD,
        *,
        vertical: bool = False,
        corners: bool = True,
        fancy: bool = True,
    ) -> None:
        adjustment = (
            math.cos(math.radians(M.connection_angle_degrees))
            if vertical
            else 1
        )
        with BuildSketch() as sk:
            x1 = M.front.X / 2
            Polygon(
                *(
                    (x, y * adjustment)
                    for x, y in (
                        (0, 0),
                        (x1, 0),
                        *(
                            (
                                (x1 - 1.3 * MM, M.front.Y - 5.9 * MM),
                                (x1 - 8 * MM, M.front.Y - 5.4 * MM),
                                (x1 - 8.4 * MM, M.front.Y - 2.9 * MM),
                                (x1 - 12.7 * MM, M.front.Y - 1.5 * MM),
                            )
                            if corners
                            else ((x1, M.front.Y),)
                        ),
                        (0, M.front.Y),
                    )
                )
            )
            mirror(about=Plane.YZ)
            if fancy:
                fillet(list(sk.vertices().group_by(Axis.Y))[1:-1], 0.4 * MM)
                fillet(list(sk.vertices().group_by(Axis.Y))[-1:], 15 * MM)
        super().__init__(
            obj=sk.sketch, rotation=rotation, align=align, mode=mode
        )


class FrontConnectionProfileV2(BaseSketchObject):
    def __init__(
        self,
        rotation: float = 0,
        align: tuple[Align, Align] = (Align.CENTER, Align.MIN),
        mode: Mode = Mode.ADD,
        axes: Sequence[Axis] = (),
        *,
        vertical: bool = False,
        fancy: bool = True,
        half: bool = False,
    ) -> None:
        axes = axes or (
            Axis.Y,
            *(axis.value for axis in FrontSegments),
            Axis.X,
        )
        adjustment = (
            math.cos(math.radians(M.connection_angle_degrees))
            if vertical
            else 1
        )
        with BuildSketch() as sk:
            with BuildLine():
                lines = []
                for i in range(len(axes) - 1):
                    axis, next_axis = axes[i], axes[i + 1]
                    lines.append(
                        PolarLine(
                            start=(lines[-1] @ 1 if lines else axis.position),
                            direction=axis.direction,
                            length=next_axis,
                        )
                    )
                Line(lines[0] @ 0, lines[-1] @ 1)
            make_face()
            if not half:
                mirror(about=Plane.YZ)
            if fancy:
                fillet(
                    list(sk.vertices().group_by(Axis.Y))[1:-1],
                    0.4 * MM,
                )
                if not half:
                    fillet(
                        list(sk.vertices().group_by(Axis.Y))[-1:],
                        15 * MM,
                    )
            if adjustment != 1:
                scale(by=(1, adjustment, 1))
        super().__init__(
            obj=sk.sketch, rotation=rotation, align=align, mode=mode
        )


class Kobalt24vBatteryMount(Model):
    print_arrangement: bool = True

    hollow: bool = True
    fancy: bool = True
    screw_holes: bool = True

    tool_mount_base_thickness: float = 7 * MM

    def build(self) -> Model.Geometry | None:
        return arrange(
            self.tool_mount,
            self.tool_mount_slim,
            self.battery_mount,
            pack_parts=self.print_arrangement,
        )

    @cached_property
    @PrintRotation(
        x=90 - M.connection_angle_degrees, param="print_arrangement"
    )
    def battery_mount(self) -> Part:  # noqa: C901
        fit = 0.3 * MM
        with BuildPart() as p:
            # Body shape
            with BuildSketch(Plane.XY):
                ConnectionProfile(extend=M.front_y0)
            with BuildSketch(Plane.XY.offset(M.front.Y)):
                ConnectionProfile(
                    extend=M.front_y0,
                    grip_offset=-10 * MM,
                    grip_inset=5 * MM,
                )
            loft()

            # Angle cut
            with BuildSketch(Plane.YZ.offset(-M.front.X / 2)):
                Polygon((-M.front_y0, 0), (0, 0), (-M.front_y0, M.front.Y))
            extrude(amount=M.front.X, mode=Mode.SUBTRACT)

            cut_y = M.connect_base_len + M.front_y0 * 2

            # Side angle cut
            with BuildSketch(Plane.XZ.offset(M.front_y0)):
                Rectangle(
                    M.front.X,
                    M.front.Y,
                    align=(Align.CENTER, Align.MIN),
                )
                FrontConnectionProfileV2(
                    axes=(
                        Axis.Y,
                        Axis((0, M.front.Y, 0), (1, 0, 0)),
                        FrontSegments.SIDE.value,
                        Axis.X,
                    ),
                    fancy=False,
                    vertical=True,
                    mode=Mode.SUBTRACT,
                )
            extrude(amount=-cut_y, mode=Mode.SUBTRACT)

            try:
                fillet(
                    p.edges().filter_by_position(
                        Axis.Y, 10 * MM, M.connect_base_len / 2
                    )
                    - p.edges().filter_by(Plane.XY),
                    15 * MM,
                )
            except ValueError:
                print("Side grip fillet failed")  # noqa: T201
            try:
                chamfer(
                    p.edges()
                    .filter_by(Plane.XY)
                    .group_by(Axis.Z)[-1]
                    .filter_by_position(
                        Axis.Y, 2 * MM, M.connect_base_len * 2
                    ),
                    4 * MM,
                )
                if self.fancy:
                    try:
                        ch_edges = p.edges(Select.LAST)
                        fillet(
                            ch_edges.filter_by(Plane.XY)
                            + ch_edges.filter_by_position(
                                Axis.Z, 0, M.front.Y - 4 * MM
                            ),
                            2 * MM,
                        )
                    except ValueError:
                        print("Top/bottom edge chamfer fillet failed")  # noqa: T201
            except ValueError:
                print("Top/bottom edge chamfer failed")  # noqa: T201

            # Front/top pattern cuts
            with BuildPart(mode=Mode.SUBTRACT):
                wp = Plane.XZ.rotated((M.connection_angle_degrees, 0, 0))
                lp = (
                    wp.moved(Pos(M.front.X / 2, M.front.Y, 0))
                    .rotated((-90, 0, 0))
                    .rotated((0, 0, -10))
                )
                with BuildLine(lp) as ln:
                    JernArc(
                        (0, 0),
                        tangent=(0, 1),
                        radius=M.connect_base_len / 2,
                        arc_size=-45,
                    )
                with BuildSketch(wp):
                    Rectangle(
                        M.front.X / 2,
                        M.front.Y,
                        align=(Align.MIN, Align.MIN),
                    )
                    FrontConnectionProfileV2(
                        axes=(
                            Axis.Y,
                            FrontSegments.TOP.value,
                            FrontSegments.TOP_TILT.value,
                            FrontSegments.CORNER_SIDE.value,
                            FrontSegments.CORNER_BOTTOM.value,
                            Axis((M.front.X / 2, 0, 0), (0, -1, 0)),
                            Axis.X,
                        ),
                        fancy=self.fancy,
                        half=True,
                        align=(Align.MIN, Align.MIN),
                        mode=Mode.SUBTRACT,
                    )
                sweep(path=ln.line)
                mirror(about=Plane.YZ)

            if self.fancy:
                new_edges = p.edges(Select.NEW).group_by(Axis.X)
                try:
                    fillet(new_edges[0] + new_edges[-1], 0.4 * MM)
                except ValueError:
                    print("Pattern cuts outer fillet failed")  # noqa: T201

            # Tool connector rail/cutout
            ToolRail(mode=Mode.SUBTRACT, fit=fit)

            if self.fancy:
                try:
                    chamfer(p.edges(Select.NEW).filter_by(wp), 1 * MM)
                except ValueError:
                    print("Front tool rail chamfer failed")  # noqa: T201

                try:
                    channel_edges = (
                        p.edges()
                        .filter_by(Plane.XY)
                        .group_by(Axis.Z)[1]
                        .sort_by_distance(Vector(0, M.rail_cut.Y / 2, 0))[:4]
                    )
                    chamfer(
                        channel_edges
                        + p.edges().filter_by(Plane.XY).group_by(Axis.Z)[0],
                        0.6 * MM,
                    )
                except ValueError:
                    print("Tool rail chamfer failed")  # noqa: T201

            if self.screw_holes:
                with (
                    Locations(
                        Pos(0, M.rail.Y / 2, M.rail.Z + fit) * Rot(180, 0, 0)
                    ),
                    GridLocations(0, 44 * MM, 1, 2),
                ):
                    PrintableCounterSinkHole(
                        radius=4.6 * MM / 2, counter_sink_radius=4.6 * MM
                    )
                chamfer(
                    p.edges(Select.LAST)
                    .filter_by(Plane.XY)
                    .group_by(Axis.Z)[-1],
                    1 * MM,
                )

        if not p.part:
            raise RuntimeError("Empty part")
        p.part.label = "Battery mount"
        p.part.color = Color(0x00BBFF)  # 0044AA
        return p.part

    @cached_property
    @PrintRotation(x=90, param="print_arrangement")
    def tool_mount(self) -> Part:
        with BuildPart() as p:
            BatteryRail(hollow=self.hollow, fancy=self.fancy)

            if self.tool_mount_base_thickness > 0:
                with BuildSketch(
                    Plane.XY.offset(-self.tool_mount_base_thickness)
                ):
                    ConnectionProfile(extend=5 * MM)
                extrude(amount=self.tool_mount_base_thickness)

            if self.tool_mount_base_thickness > 0 and self.screw_holes:
                with (
                    Locations(Pos(0, M.rail.Y / 2, 0)),
                    GridLocations(0, 44 * MM, 1, 2),
                ):
                    PrintableCounterSinkHole(
                        radius=4.6 * MM / 2, counter_sink_radius=4.6 * MM
                    )

            with BuildSketch(
                Plane.XZ.rotated((M.connection_angle_degrees, 0, 0))
            ):
                FrontConnectionProfile()
                if self.tool_mount_base_thickness > 0:
                    Rectangle(
                        M.front.X,
                        self.tool_mount_base_thickness,
                        align=(Align.CENTER, Align.MAX),
                    )
            with BuildSketch(Plane.XZ.offset(5 * MM)):
                FrontConnectionProfile(vertical=True)
                if self.tool_mount_base_thickness > 0:
                    Rectangle(
                        M.front.X,
                        self.tool_mount_base_thickness,
                        align=(Align.CENTER, Align.MAX),
                    )
            loft()

            if self.tool_mount_base_thickness > 0:
                chamfer(
                    p.edges().filter_by(Plane.XY).group_by(Axis.Z)[0], 1 * MM
                )

        if not p.part:
            raise RuntimeError("Empty part")
        p.part.label = "Tool mount"
        p.part.color = Color(0x00BBFF)  # 0044AA
        return p.part

    @cached_property
    @PrintRotation(
        x=90 - M.connection_angle_degrees, param="print_arrangement"
    )
    def tool_mount_slim(self) -> Part:
        with BuildPart() as p:
            BatteryRail(hollow=self.hollow, fancy=self.fancy)

            wp = Plane.XZ.rotated((M.connection_angle_degrees, 0, 0))
            if self.tool_mount_base_thickness > 0:
                with BuildSketch(Plane.XY):
                    rect = Rectangle(
                        M.rail.X, M.rail.Y, align=(Align.CENTER, Align.MIN)
                    )
                    fillet(
                        rect.vertices().group_by(Axis.Y)[-1],
                        (M.rail.X - M.rail_cut.X) / 2,
                    )
                extrude(amount=-self.tool_mount_base_thickness)

                z1 = M.rail.Z / math.cos(
                    math.radians(M.connection_angle_degrees)
                )
                with BuildSketch(wp):
                    Rectangle(
                        M.rail_cut.X, z1, align=(Align.CENTER, Align.MIN)
                    )
                with BuildSketch(
                    Plane.XZ.offset(
                        -min(self.tool_mount_base_thickness, 3 * MM)
                    ).rotated((M.connection_angle_degrees, 0, 0))
                ):
                    Rectangle(
                        M.rail_cut.X, z1, align=(Align.CENTER, Align.MIN)
                    )
                loft()
                chamfer(
                    (
                        p.edges(Select.LAST)
                        .filter_by(wp)
                        .group_by(Axis(wp.origin, wp.z_dir))[0]
                        - p.edges().filter_by(Axis.X)
                    ),
                    3 * MM,
                )

            if self.tool_mount_base_thickness > 0 and self.screw_holes:
                with (
                    Locations(Pos(0, M.rail.Y / 2, 0)),
                    GridLocations(0, 44 * MM, 1, 2),
                ):
                    PrintableCounterSinkHole(
                        radius=4.6 * MM / 2, counter_sink_radius=4.6 * MM
                    )

            with BuildSketch(wp):
                Rectangle(
                    M.front.X,
                    (M.front.Y + self.tool_mount_base_thickness) * 2,
                )
            extrude(
                amount=(M.front.Z + self.tool_mount_base_thickness),
                mode=Mode.SUBTRACT,
            )

            if self.tool_mount_base_thickness > 0:
                chamfer(
                    (
                        p.edges()
                        .filter_by(wp)
                        .group_by(Axis(wp.origin, wp.z_dir))[-1]
                        + p.edges().filter_by(Plane.XY).group_by(Axis.Z)[0]
                    ),
                    1.0 * MM,
                )

        if not p.part:
            raise RuntimeError("Empty part")
        p.part.label = "Tool mount slim"
        p.part.color = Color(0x00BBFF)  # 0044AA
        return p.part

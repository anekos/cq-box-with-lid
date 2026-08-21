from typing import Literal, cast

import cadquery as cq
from click_cadquery import BuildParam
from click_cadquery.git import version_number as ver
from pydantic import Field


class Param(BuildParam):
    size: Literal["outer", "inner"] = Field(
        "outer",
        description="width/height/depth の基準。inner は蓋を閉じた状態で収まる内寸",
    )
    width: int = Field(100, description="箱の Y [mm]")
    height: int = Field(100, description="箱の Z [mm] (蓋は含まない)")
    depth: int = Field(100, description="箱の X [mm]")
    thickness: float = Field(2.0, description="壁・底・天板の肉厚 [mm]")
    lip_height: float = Field(6.0, description="蓋の内リブ (差し込み部) の高さ [mm]")
    clearance: float = Field(
        0.4, description="内リブ本体と箱の内壁のすきま (片側) [mm]。ここは当てない"
    )
    bump: Literal["rib", "dot", "none"] = Field(
        "rib", description="はめあい用の突起の形状 (縦リブ / 球 / なし)"
    )
    bump_size: float = Field(1.5, description="突起の半径 [mm]")
    bump_interference: float = Field(
        0.15, description="突起が箱の内壁に食い込む量 (片側) [mm]。緩ければ増やす"
    )
    bumps_per_side: int = Field(2, description="1 辺あたりの突起の数")
    tab: bool = Field(False, description="蓋の外側に指かけタブを付ける")
    tab_width: float = Field(20.0, description="タブの幅 (辺に沿う方向) [mm]")
    tab_extend: float = Field(8.0, description="タブが蓋の外形から張り出す量 [mm]")
    tab_thickness: float | None = Field(
        None, description="タブの厚み [mm] (既定は天板と同じ thickness)"
    )
    part: Literal["both", "box", "lid"] = Field(
        "both", description="出力する部品 (両方 / 箱だけ / 蓋だけ)"
    )
    spacing: float = Field(
        10.0, description="両方出力するときに箱と蓋を並べる間隔 [mm]"
    )

    @property
    def outer_x(self) -> float:
        """箱の外寸 X。内寸指定なら左右の壁の分を足す。"""
        return self.depth + 2 * self.thickness if self.size == "inner" else self.depth

    @property
    def outer_y(self) -> float:
        return self.width + 2 * self.thickness if self.size == "inner" else self.width

    @property
    def outer_z(self) -> float:
        """箱の外寸 Z。

        内寸指定のときは底の 1 枚に加えて蓋のリブが入り込む分も足すので、
        指定した高さの物が蓋を閉じた状態でそのまま収まる。
        """
        if self.size == "inner":
            return self.height + self.thickness + self.lip_height
        return self.height

    @property
    def filename(self) -> str:
        part = "" if self.part == "both" else f"-{self.part}"
        return (
            f"v{ver()}-{self.width}w{self.height}h{self.depth}d"
            f"{self.thickness}t-{self.size}{part}.stl"
        )


def build_box(param: Param) -> cq.Workplane:
    """上面が開いた箱。Z=0 の上に置く。"""
    result = cq.Workplane("XY").box(
        length=param.outer_x,
        width=param.outer_y,
        height=param.outer_z,
        centered=(True, True, False),
    )

    # 上面を取り除いて内側に肉厚分だけシェル化する
    result = result.faces(">Z").shell(-param.thickness)

    # 角を丸める (外周・内周の縦エッジ)
    return result.edges("|Z").fillet(param.thickness / 2)


def _spread(length: float, count: int, margin: float) -> list[float]:
    """辺の長さ length の中央寄りに count 個を等間隔で配置した座標を返す。"""
    usable = length - 2 * margin
    if count <= 0 or usable <= 0:
        return []
    return [usable * ((i + 0.5) / count - 0.5) for i in range(count)]


def _dome(x: float, y: float, z: float, r: float) -> cq.Workplane:
    return cq.Workplane("XY").sphere(r).translate((x, y, z))


def _bump(param: Param, x: float, y: float, z0: float, z1: float) -> cq.Workplane:
    """(x, y) を中心軸とする突起。z0..z1 は内リブの範囲。"""
    r = param.bump_size

    if param.bump == "dot":
        return _dome(x, y, (z0 + z1) / 2, r)

    # 縦リブ: 差し込み側 (上) を球で丸めて挿入時の導入をつくる
    top = z1 - min(1.5 * r, (z1 - z0) / 2)
    if top - z0 < r:
        # リブを立てるには短すぎるのでドームだけにする
        return _dome(x, y, (z0 + z1) / 2, r)

    rib = (
        cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(r).extrude(top - z0)
    )
    return rib.union(_dome(x, y, top, r))


def _bumps(
    param: Param, lip_x: float, lip_y: float, z0: float, z1: float, corner_r: float
) -> cq.Workplane | None:
    """内リブの 4 面に、箱の内壁へ食い込む突起を並べる。"""
    if param.bump == "none" or param.bumps_per_side <= 0:
        return None

    # 面からの突出量 = 本体のすきま + 食い込み量
    inset = param.bump_size - (param.clearance + param.bump_interference)
    margin = corner_r + param.bump_size
    parts: list[cq.Workplane] = []

    for pos in _spread(lip_y, param.bumps_per_side, margin):
        for sx in (-1, 1):
            parts.append(_bump(param, sx * (lip_x / 2 - inset), pos, z0, z1))
    for pos in _spread(lip_x, param.bumps_per_side, margin):
        for sy in (-1, 1):
            parts.append(_bump(param, pos, sy * (lip_y / 2 - inset), z0, z1))

    if not parts:
        return None

    shapes = cast(list[cq.Shape], [p.val() for p in parts])
    return cq.Workplane("XY").newObject([cq.Compound.makeCompound(shapes)])


def _tab(param: Param) -> cq.Workplane | None:
    """蓋の外側に張り出す指かけタブ。天板と面一で、底面 (Z=0) に接地する。"""
    if not param.tab or param.tab_extend <= 0 or param.tab_width <= 0:
        return None

    thickness = (
        param.tab_thickness if param.tab_thickness is not None else param.thickness
    )
    width = min(param.tab_width, param.outer_y)
    overlap = param.thickness  # 天板に食い込ませて確実に一体化させる

    tab = cq.Workplane("XY").box(
        length=param.tab_extend + overlap,
        width=width,
        height=thickness,
        centered=(False, True, False),
    )
    tab = tab.translate((param.outer_x / 2 - overlap, 0, 0))

    # 張り出し側の角を丸める
    r = min(param.tab_extend / 2, width / 3)
    if r > 0.1:
        tab = tab.edges("|Z and >X").fillet(r)

    return tab


def build_lid(param: Param) -> cq.Workplane:
    """天板 + 箱の内側に差し込むリブを持つ蓋。リブが上を向いた印刷姿勢。"""
    t = param.thickness

    # 天板: 箱の外形と面一
    plate = cq.Workplane("XY").box(
        length=param.outer_x,
        width=param.outer_y,
        height=t,
        centered=(True, True, False),
    )
    plate = plate.edges("|Z").fillet(t / 2)

    # 内リブ: 箱の内寸から clearance だけ小さい枠 (ここは壁に当たらない)
    lip_x = param.outer_x - 2 * t - 2 * param.clearance
    lip_y = param.outer_y - 2 * t - 2 * param.clearance
    lip = (
        cq.Workplane("XY")
        .workplane(offset=t)
        .rect(lip_x, lip_y)
        .extrude(param.lip_height)
    )

    # 箱の内側の丸みに合わせて角を丸める
    corner_r = max(t / 2 - param.clearance, 0.0)
    if corner_r > 0.05:
        lip = lip.edges("|Z").fillet(corner_r)

    # 中身をくり抜いて枠だけ残す
    lip = (
        lip.faces(">Z")
        .workplane()
        .rect(lip_x - 2 * t, lip_y - 2 * t)
        .cutBlind(-param.lip_height)
    )

    result = plate.union(lip)

    tab = _tab(param)
    if tab is not None:
        result = result.union(tab)

    # 突起は最後に足す (clean=True だと球と壁面の接する部分が壊れるため抑止)
    bumps = _bumps(param, lip_x, lip_y, t, t + param.lip_height, corner_r)
    if bumps is not None:
        result = result.union(bumps, clean=False)

    return result


def build(param: Param) -> cq.Workplane:
    if param.part == "box":
        return build_box(param)
    if param.part == "lid":
        return build_lid(param)

    box = build_box(param)
    lid = build_lid(param)

    # タブの張り出しを含めて spacing だけ離して並べる
    box_bb = cast(cq.Shape, box.val()).BoundingBox()
    lid_bb = cast(cq.Shape, lid.val()).BoundingBox()
    dx = box_bb.xmax + param.spacing - lid_bb.xmin
    return box.add(lid.translate((dx, 0, 0)))

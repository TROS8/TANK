from wall.domain.models import ExposureClass, JointType, NormRules, TopSupport, WallInput, WallType
from wall.validation.rules import validate_wall_input


def _base_input() -> WallInput:
    return WallInput(
        wall_type=WallType.LONGITUDINAL,
        wall_height_m=4.0,
        water_height_max_m=3.5,
        water_height_min_m=0.2,
        panel_length_m=6.0,
        thickness_m=0.25,
        top_support=TopSupport.FREE,
        f_c_mpa=28.0,
        fy_mpa=420.0,
        cover_inner_m=0.05,
        cover_outer_m=0.05,
        has_lateral_fill=True,
        has_surcharge=False,
        surcharge_kpa=0.0,
        ext_groundwater_height_m=2.0,
        joint_spacing_m=4.0,
        joint_type=JointType.CONSTRUCTION,
        has_waterstop=True,
        exposure=ExposureClass.NORMAL,
        norm=NormRules(),
    )


def test_valid_input_has_no_blocking_issues() -> None:
    report = validate_wall_input(_base_input())
    assert report.is_valid


def test_water_height_above_wall_is_blocking() -> None:
    data = _base_input()
    data = WallInput(**{**data.__dict__, "water_height_max_m": 4.5})
    report = validate_wall_input(data)
    assert not report.is_valid
    assert any(i.field == "water_height_max_m" and i.blocking for i in report.issues)


def test_exposure_changes_min_cover_rule() -> None:
    data = _base_input()
    data = WallInput(**{**data.__dict__, "exposure": ExposureClass.CHEMICAL, "cover_inner_m": 0.05})
    report = validate_wall_input(data)
    assert not report.is_valid
    assert any(i.field == "cover_inner_m" and i.blocking for i in report.issues)


def test_expansion_joint_without_waterstop_is_blocking() -> None:
    data = _base_input()
    data = WallInput(
        **{
            **data.__dict__,
            "joint_type": JointType.EXPANSION,
            "has_waterstop": False,
        }
    )
    report = validate_wall_input(data)
    assert not report.is_valid
    assert any(i.field == "has_waterstop" and i.blocking for i in report.issues)

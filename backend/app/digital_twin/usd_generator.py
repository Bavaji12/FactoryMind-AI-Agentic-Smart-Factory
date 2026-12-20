from pathlib import Path


def generate_factory_usd(output_path: str | Path) -> Path:
    try:
        from pxr import Gf, Sdf, Usd, UsdGeom
    except ImportError as exc:
        raise RuntimeError("OpenUSD Python bindings (pxr) are not installed; USD export is unavailable.") from exc

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    stage = Usd.Stage.CreateNew(str(output))
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    UsdGeom.SetStageMetersPerUnit(stage, 1.0)
    UsdGeom.Xform.Define(stage, "/FactoryMind")
    UsdGeom.Xform.Define(stage, "/FactoryMind/ProductionLine")
    for index, machine_id in enumerate(("CNC-001", "ROBOT-002", "CONVEYOR-003", "PRESS-004", "ASSEMBLY-005")):
        machine = UsdGeom.Cube.Define(stage, f"/FactoryMind/ProductionLine/{machine_id}")
        machine.CreateSizeAttr(1.0)
        machine.AddTranslateOp().Set(Gf.Vec3d(index * 2.0, 0, 0))
        machine.GetPrim().CreateAttribute("factorymind:health", Sdf.ValueTypeNames.String).Set("HEALTHY")
    stage.GetRootLayer().Save()
    return output

"""Reproducible Stage-1 / Stage-2 self-hosting bootstrap verification.

Run explicitly with:
    SCHEDA_RUN_BOOTSTRAP=1 pytest -q tests/test_bootstrap.py
"""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from scheda.compiler import compile_file
from scheda.transpile_python import transpile_python_source

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = REPO_ROOT / "src"


@pytest.mark.skipif(
    os.environ.get("SCHEDA_RUN_BOOTSTRAP") != "1",
    reason="Slow self-hosting bootstrap check (~85s). Set SCHEDA_RUN_BOOTSTRAP=1 to run.",
)
def test_self_hosting_bootstrap_fixed_point(tmp_path: Path) -> None:
    entry_py = SRC_ROOT / "scheda" / "compiler.py"
    result = transpile_python_source(
        entry_py.read_text(encoding="utf-8"),
        verify=False,
        source_path=entry_py,
        project_root=SRC_ROOT,
        build_modules=True,
    )
    assert result.unsupported == ()

    for module in result.modules:
        module_path = tmp_path / (module.name.replace(".", "/") + ".ct")
        module_path.parent.mkdir(parents=True, exist_ok=True)
        module_path.write_text(module.scheda, encoding="utf-8")
    main_ct = tmp_path / "compiler.ct"
    main_ct.write_text(result.scheda, encoding="utf-8")

    # Stage 1: host Python compiler compiles transpiled compiler.ct.
    stage1_py = compile_file(main_ct)
    stage1_path = tmp_path / "compiler_stage1.py"
    stage1_path.write_text(stage1_py, encoding="utf-8")

    lib_init = SRC_ROOT / "scheda" / "libraries" / "__init__.py"
    namespace: dict[str, object] = {
        "__file__": str(lib_init),
        "__name__": "compiler_stage1",
    }
    exec(compile(stage1_py, str(stage1_path), "exec"), namespace)
    assert len(namespace["REGISTRY"]) >= 19  # type: ignore[arg-type]
    assert namespace["LOAD_ERRORS"] == {}

    # Stage-1 output must match host compiler byte-for-byte on representative examples.
    for relative_path, entrypoint in (
        ("examples/foundations/hello.ct", None),
        ("examples/showcases/byte_checksum.ct", "main"),
    ):
        example_path = REPO_ROOT / relative_path
        host_output = compile_file(example_path, entrypoint=entrypoint)
        stage1_output = namespace["compile_file"](  # type: ignore[operator]
            example_path,
            module_root=None,
            entrypoint=entrypoint,
            entrypoint_from_export=False,
            strict_needs=False,
        )
        assert stage1_output == host_output

    # Stage 2: Stage-1 compiler compiles compiler.ct to a fixed point.
    stage2_py = namespace["compile_file"](  # type: ignore[operator]
        main_ct,
        module_root=tmp_path,
        entrypoint=None,
        entrypoint_from_export=False,
        strict_needs=False,
    )
    assert stage2_py == stage1_py

import pytest

from cleartext.compiler import compile_source
from cleartext.errors import ClearTextError
from cleartext.parser import parse_source

POINT_CLASS = """using core.

Class Point:
  Field x as number.
  Field y as number, default 0.

  When created:
    expect x as number.
    Set property x on self to x.

  To shifted:
    expect dx as number.
    Set property x on self to property x on self plus dx.
    return self.

  To total:
    return property x on self plus property y on self.

To run:
  Set p to Point using 1.
  Call method shifted on p with 2.
  return method total on p.
"""


def _run(source: str):
    compiled = compile_source(source)
    namespace: dict[str, object] = {}
    exec(compile(compiled, "<cleartext>", "exec"), namespace)
    return namespace


def test_class_constructor_methods_and_fields_run() -> None:
    namespace = _run(POINT_CLASS)

    assert namespace["run"]() == 3


def test_class_parses_members() -> None:
    program = parse_source(POINT_CLASS)
    class_def = program.statements[0]

    assert class_def.name == "Point"
    assert [field.name for field in class_def.fields] == ["x", "y"]
    assert class_def.fields[1].default is not None
    assert class_def.constructor is not None
    assert class_def.constructor.python_name == "__init__"
    assert [method.name for method in class_def.methods] == ["shifted", "total"]


def test_class_compiles_to_python_class() -> None:
    compiled = compile_source(POINT_CLASS)

    assert "class Point:" in compiled
    assert "    y = 0" in compiled
    assert "    def __init__(self, x):" in compiled
    assert "        self.x = x" in compiled
    assert "    def shifted(self, dx):" in compiled
    assert "        self.x = (self.x + dx)" in compiled
    assert "        return self" in compiled
    assert "        return (self.x + self.y)" in compiled
    assert "    p = Point(1)" in compiled
    assert "    p.shifted(2)" in compiled
    assert "    return p.total()" in compiled


def test_class_field_default_and_zero_argument_creation() -> None:
    source = """using core.

Class Box:
  Field size as number, default 10.

  To grow:
    expect n as number.
    Set property size on self to property size on self plus n.

To run:
  Set box to Box.
  Call method grow on box with 5.
  return property size on box.
"""

    assert _run(source)["run"]() == 15


def test_class_instance_passes_as_typed_parameter() -> None:
    source = """using core.

Class Point:
  Field x as number.

  When created:
    expect x as number.
    Set property x on self to x.

To read:
  expect point as Point.
  return property x on point.

To run:
  Set point to Point using 4.
  return read using point.
"""

    assert _run(source)["run"]() == 4


def test_class_unknown_field_is_type_error() -> None:
    source = """using core.

Class Point:
  Field x as number.

To run:
  Set p to Point.
  return property y on p.
"""

    with pytest.raises(ClearTextError) as error:
        compile_source(source)

    assert "has no field `y`" in str(error.value)


def test_class_unknown_method_is_type_error() -> None:
    source = """using core.

Class Point:
  Field x as number.

To run:
  Set p to Point.
  return method nope on p.
"""

    with pytest.raises(ClearTextError) as error:
        compile_source(source)

    assert "has no method `nope`" in str(error.value)


def test_class_method_argument_type_is_checked() -> None:
    source = """using core.

Class Point:
  Field x as number.

  To set_x:
    expect value as number.
    Set property x on self to value.

To run:
  Set p to Point.
  Call method set_x on p with "one".
"""

    with pytest.raises(ClearTextError) as error:
        compile_source(source)

    assert "Expected `number` but got `string`." in str(error.value)


def test_class_constructor_must_not_return_value() -> None:
    source = """using core.

Class Point:
  Field x as number.

  When created:
    return 1.
"""

    with pytest.raises(ClearTextError) as error:
        compile_source(source)

    assert "must not return a value" in str(error.value)


def test_class_duplicate_members_are_rejected() -> None:
    with pytest.raises(ClearTextError) as field_error:
        compile_source(
            "using core.\n\nClass Box:\n  Field size as number.\n  Field size as number.\n"
        )
    assert "Duplicate field `size`" in str(field_error.value)

    with pytest.raises(ClearTextError) as method_error:
        compile_source(
            "using core.\n\nClass Box:\n  Field size as number.\n\n"
            "  To grow:\n    return 1.\n\n  To grow:\n    return 2.\n"
        )
    assert "Duplicate method `grow`" in str(method_error.value)


def test_class_name_may_not_collide_with_builtin_type() -> None:
    with pytest.raises(ClearTextError) as error:
        compile_source("using core.\n\nClass string:\n  Field x as number.\n")

    assert "collides with a built-in type" in str(error.value)


def test_set_property_requires_object_target() -> None:
    with pytest.raises(ClearTextError) as error:
        compile_source(
            "using core.\n\nTo run:\n  Set property x on 5 to 1.\n  return 0.\n"
        )

    assert "Property assignment requires an object value." in str(error.value)


def test_class_method_arity_is_checked() -> None:
    source = """using core.

Class Point:
  Field x as number.

  To set_x:
    expect value as number.
    Set property x on self to value.

To run:
  Set p to Point.
  Call method set_x on p.
"""

    with pytest.raises(ClearTextError) as error:
        compile_source(source)

    assert "missing required argument `value`" in str(error.value)

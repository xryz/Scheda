from pathlib import Path

from cleartext.cli import main
from cleartext.compiler import compile_source


def test_compiles_set_show_and_arithmetic() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "Set price to 24.99.\n"
        "Set tax_rate to 0.06.\n"
        "Set tax to price times tax_rate.\n"
        "Set total to price plus tax.\n"
        "Show total.\n"
    )

    assert "price = 24.99" in python
    assert "tax = (price * tax_rate)" in python
    assert "total = (price + tax)" in python
    assert "print(total)" in python


def test_compiles_function_definition_and_call() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "To calculate sales tax:\n"
        "  expect price as number.\n"
        "  expect rate as number.\n"
        "  return price times rate.\n\n"
        "Set tax to calculate sales tax using 24.99 and 0.06.\n"
        "Show tax.\n"
    )

    assert "def calculate_sales_tax(price, rate):" in python
    assert "    return (price * rate)" in python
    assert "tax = calculate_sales_tax(24.99, 0.06)" in python


def test_compiles_if_otherwise() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "Set threshold to 10.\n"
        "Set current to 12.\n"
        "If current is greater than threshold:\n"
        "  Show current.\n"
        "Otherwise:\n"
        "  Show threshold.\n"
    )

    assert "if (current > threshold):" in python
    assert "    print(current)" in python
    assert "else:" in python
    assert "    print(threshold)" in python


def test_compiles_repeat_loop() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "Set items to 1.\n"
        "Repeat for each item in items:\n"
        "  Show item.\n"
    )

    assert "for item in items:" in python
    assert "    print(item)" in python


def test_cli_stdout(capsys) -> None:
    exit_code = main(["compile", "examples/hello.ct", "--stdout"])

    assert exit_code == 0
    assert "name = 'Kris'" in capsys.readouterr().out


def test_cli_writes_file(tmp_path: Path) -> None:
    source_path = tmp_path / "hello.ct"
    source_path.write_text(
        'using core.\nusing io.\n\nSet name to "Kris".\nShow name.\n',
        encoding="utf-8",
    )

    exit_code = main(["compile", str(source_path)])

    assert exit_code == 0
    assert (tmp_path / "hello.py").read_text(encoding="utf-8").endswith("print(name)\n")

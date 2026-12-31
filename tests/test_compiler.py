import hashlib
import json
import uuid
from pathlib import Path

import pytest

from cleartext import ir
from cleartext.cli import main
from cleartext.compiler import compile_file, compile_source, lower_source_to_ir
from cleartext.errors import ClearTextError
from cleartext.formatter import format_source
from cleartext.libraries import get_library as get_library_contract
from cleartext.libraries import resolve_library as resolve_library_contract
from cleartext.libraries.contracts import FunctionContract, LibraryContract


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


def test_compiles_show_destination_and_call_statement() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        'Show "hello" in console.\n'
        'Show "panel" on terminal.\n'
        'Print "world".\n'
        'Set out_stream to "sink".\n'
        'Show "saved" in out_stream.\n'
        'Show "written" on out_stream.\n'
        "Call range numbers using 1 and 3.\n"
    )

    assert "print('hello')" in python
    assert "print('panel')" in python
    assert "print('world')" in python
    assert "print('saved', file=out_stream)" in python
    assert "print('written', file=out_stream)" in python
    assert "range_numbers(1, 3)" in python


def test_multi_file_project_example_compiles() -> None:
    python = compile_file(Path("examples/projects/multi_file/main.ct"))
    assert "def increment(value):" in python
    assert "result = increment(start)" in python


def test_packages_dictionary_alias_resolves_and_auto_loads_library(tmp_path: Path) -> None:
    (tmp_path / "cleartext.packages.toml").write_text(
        'schema_version = "1"\n'
        "\n"
        "[resolver]\n"
        'precedence = ["local", "explicit_namespace", "project_dictionary", "third_party", "first_party", "core_stdlib"]\n'
        'ambiguity_policy = "error"\n'
        'undefined_policy = "error"\n'
        "\n"
        "[[dictionary]]\n"
        'name = "vendor_terms"\n'
        'namespace = "vendor.quality"\n'
        'kind = "third_party"\n'
        'path = "dictionaries/vendor_terms.toml"\n',
        encoding="utf-8",
    )
    dictionary_dir = tmp_path / "dictionaries"
    dictionary_dir.mkdir(parents=True, exist_ok=True)
    (dictionary_dir / "vendor_terms.toml").write_text(
        "[[entry]]\n"
        'source_name = "gaussian score"\n'
        'target_name = "normal distribution cdf"\n',
        encoding="utf-8",
    )
    source_path = tmp_path / "main.ct"
    source_path.write_text(
        "using core.\n"
        "using io.\n\n"
        "Set value to gaussian score using 0.\n"
        "Show value.\n",
        encoding="utf-8",
    )

    python = compile_file(source_path)

    assert "import scipy.stats" in python
    assert "scipy.stats.norm.cdf(0)" in python


def test_packages_dictionary_precedence_prefers_third_party_over_first_party(
    tmp_path: Path,
) -> None:
    (tmp_path / "cleartext.packages.toml").write_text(
        'schema_version = "1"\n'
        "\n"
        "[resolver]\n"
        'precedence = ["local", "explicit_namespace", "project_dictionary", "third_party", "first_party", "core_stdlib"]\n'
        'ambiguity_policy = "error"\n'
        'undefined_policy = "error"\n'
        "\n"
        "[[dictionary]]\n"
        'name = "vendor_terms"\n'
        'namespace = "vendor.quality"\n'
        'kind = "third_party"\n'
        'path = "dictionaries/vendor_terms.toml"\n'
        "\n"
        "[[dictionary]]\n"
        'name = "org_terms"\n'
        'namespace = "org.quality"\n'
        'kind = "first_party"\n'
        'path = "dictionaries/org_terms.toml"\n',
        encoding="utf-8",
    )
    dictionary_dir = tmp_path / "dictionaries"
    dictionary_dir.mkdir(parents=True, exist_ok=True)
    (dictionary_dir / "vendor_terms.toml").write_text(
        "[[entry]]\n"
        'source_name = "gaussian score"\n'
        'target_name = "normal distribution cdf"\n',
        encoding="utf-8",
    )
    (dictionary_dir / "org_terms.toml").write_text(
        "[[entry]]\n"
        'source_name = "gaussian score"\n'
        'target_name = "not a real cleartext function"\n',
        encoding="utf-8",
    )
    source_path = tmp_path / "main.ct"
    source_path.write_text(
        "using core.\n"
        "using io.\n\n"
        "Set value to gaussian score using 0.\n"
        "Show value.\n",
        encoding="utf-8",
    )

    python = compile_file(source_path)

    assert "scipy.stats.norm.cdf(0)" in python


def test_packages_dictionary_precedence_can_prefer_first_party_over_third_party(
    tmp_path: Path,
) -> None:
    (tmp_path / "cleartext.packages.toml").write_text(
        'schema_version = "1"\n'
        "\n"
        "[resolver]\n"
        'precedence = ["local", "explicit_namespace", "project_dictionary", "first_party", "third_party", "core_stdlib"]\n'
        'ambiguity_policy = "error"\n'
        'undefined_policy = "error"\n'
        "\n"
        "[[dictionary]]\n"
        'name = "vendor_terms"\n'
        'namespace = "vendor.quality"\n'
        'kind = "third_party"\n'
        'path = "dictionaries/vendor_terms.toml"\n'
        "\n"
        "[[dictionary]]\n"
        'name = "org_terms"\n'
        'namespace = "org.quality"\n'
        'kind = "first_party"\n'
        'path = "dictionaries/org_terms.toml"\n',
        encoding="utf-8",
    )
    dictionary_dir = tmp_path / "dictionaries"
    dictionary_dir.mkdir(parents=True, exist_ok=True)
    (dictionary_dir / "vendor_terms.toml").write_text(
        "[[entry]]\n"
        'source_name = "quality score"\n'
        'target_name = "normal distribution cdf"\n',
        encoding="utf-8",
    )
    (dictionary_dir / "org_terms.toml").write_text(
        "[[entry]]\n"
        'source_name = "quality score"\n'
        'target_name = "square root"\n',
        encoding="utf-8",
    )
    source_path = tmp_path / "main.ct"
    source_path.write_text(
        "using core.\n"
        "using io.\n\n"
        "Set value to quality score using 9.\n"
        "Show value.\n",
        encoding="utf-8",
    )

    python = compile_file(source_path)

    assert "math.sqrt(9)" in python
    assert "scipy.stats.norm.cdf(9)" not in python


def test_packages_dictionary_namespace_qualified_word_resolves_ambiguity(
    tmp_path: Path,
) -> None:
    (tmp_path / "cleartext.packages.toml").write_text(
        'schema_version = "1"\n'
        "\n"
        "[resolver]\n"
        'precedence = ["local", "explicit_namespace", "project_dictionary", "third_party", "first_party", "core_stdlib"]\n'
        'ambiguity_policy = "error"\n'
        'undefined_policy = "error"\n'
        "\n"
        "[[dictionary]]\n"
        'name = "vendor_terms_a"\n'
        'namespace = "vendor.a"\n'
        'kind = "third_party"\n'
        'path = "dictionaries/vendor_a.toml"\n'
        "\n"
        "[[dictionary]]\n"
        'name = "vendor_terms_b"\n'
        'namespace = "vendor.b"\n'
        'kind = "third_party"\n'
        'path = "dictionaries/vendor_b.toml"\n',
        encoding="utf-8",
    )
    dictionary_dir = tmp_path / "dictionaries"
    dictionary_dir.mkdir(parents=True, exist_ok=True)
    (dictionary_dir / "vendor_a.toml").write_text(
        "[[entry]]\n"
        'source_name = "gaussian score"\n'
        'target_name = "normal distribution cdf"\n'
        'namespace = "vendor.a"\n',
        encoding="utf-8",
    )
    (dictionary_dir / "vendor_b.toml").write_text(
        "[[entry]]\n"
        'source_name = "gaussian score"\n'
        'target_name = "mean of csv column"\n'
        'namespace = "vendor.b"\n',
        encoding="utf-8",
    )
    source_path = tmp_path / "main.ct"
    source_path.write_text(
        "using core.\n"
        "using io.\n\n"
        "Set value to vendor.a::gaussian score using 0.\n"
        "Show value.\n",
        encoding="utf-8",
    )

    python = compile_file(source_path)

    assert "scipy.stats.norm.cdf(0)" in python


def test_compile_file_inlines_exported_module_functions(tmp_path: Path) -> None:
    module_dir = tmp_path / "helpers"
    module_dir.mkdir(parents=True, exist_ok=True)
    module_path = module_dir / "math.ct"
    module_path.write_text(
        "using core.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "Export increment.\n",
        encoding="utf-8",
    )
    main_path = tmp_path / "main.ct"
    main_path.write_text(
        "using core.\n"
        "using io.\n"
        "use helpers.math.\n\n"
        "Set result to increment using 2.\n"
        "Show result.\n",
        encoding="utf-8",
    )

    python = compile_file(main_path)

    assert "def increment(value):" in python
    assert "result = increment(2)" in python
    assert "print(result)" in python


def test_compile_file_includes_export_function_dependencies(tmp_path: Path) -> None:
    module_dir = tmp_path / "helpers"
    module_dir.mkdir(parents=True, exist_ok=True)
    module_path = module_dir / "math.ct"
    module_path.write_text(
        "using core.\n\n"
        "To add one:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return add one using value.\n\n"
        "Export increment.\n",
        encoding="utf-8",
    )
    main_path = tmp_path / "main.ct"
    main_path.write_text(
        "using core.\n"
        "using io.\n"
        "use helpers.math.\n\n"
        "Set result to increment using 2.\n"
        "Show result.\n",
        encoding="utf-8",
    )

    python = compile_file(main_path)

    assert "def add_one(value):" in python
    assert "def increment(value):" in python
    assert "return add_one(value)" in python


def test_compile_file_appends_entrypoint_main_guard(tmp_path: Path) -> None:
    source_path = tmp_path / "main.ct"
    source_path.write_text(
        "using core.\n"
        "using io.\n\n"
        "To run:\n"
        "  Show \"hello\".\n"
        "  return 0.\n\n"
        "Show \"loaded\".\n",
        encoding="utf-8",
    )

    python = compile_file(source_path, entrypoint="run")

    assert "def run():" in python
    assert 'if __name__ == "__main__":' in python
    assert "    run()" in python


def test_compile_file_entrypoint_export_uses_first_export(tmp_path: Path) -> None:
    source_path = tmp_path / "main.ct"
    source_path.write_text(
        "using core.\n"
        "using io.\n\n"
        "To start app:\n"
        "  Show \"hello\".\n"
        "  return 0.\n\n"
        "Export start app.\n",
        encoding="utf-8",
    )

    python = compile_file(source_path, entrypoint_from_export=True)

    assert "def start_app():" in python
    assert 'if __name__ == "__main__":' in python
    assert "    start_app()" in python


def test_compile_file_entrypoint_export_requires_export(tmp_path: Path) -> None:
    source_path = tmp_path / "main.ct"
    source_path.write_text(
        "using core.\n"
        "using io.\n\n"
        "To run:\n"
        "  Show \"hello\".\n"
        "  return 0.\n",
        encoding="utf-8",
    )

    with pytest.raises(ClearTextError, match="no `Export ...` function is declared"):
        compile_file(source_path, entrypoint_from_export=True)


def test_compiles_flask_callback_route_with_explicit_callback_reference() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n"
        "using webapps.\n\n"
        "To render status:\n"
        "  return \"ok\".\n\n"
        "Set app to make flask app using \"Callback Demo\".\n"
        "Set app to add flask callback page using app, \"/status\", callback render status.\n"
        "Set routes to describe flask routes using app.\n"
        "Show routes.\n"
    )

    assert "def render_status():" in python
    assert "return 'ok'" in python
    assert "add_url_rule" in python
    assert "render_status" in python


def test_rejects_unknown_callback_reference() -> None:
    with pytest.raises(ClearTextError, match="Unknown function"):
        compile_source(
            "using core.\n"
            "using io.\n"
            "using webapps.\n\n"
            "Set app to make flask app using \"Callback Demo\".\n"
            "Set app to add flask callback page using app, \"/status\", callback missing callback.\n"
        )


def test_compiles_flask_serve_app_on_port_call() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n"
        "using webapps.\n\n"
        "Set app to make flask app using \"Serve Demo\".\n"
        "Call serve flask app on port using app, 5000.\n"
    )

    assert ".run(host=\"127.0.0.1\", port=int(5000), debug=False)" in python
    assert "_cleartext_interop_guard" in python


def test_compiles_fasthtml_serve_app_on_port_call() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n"
        "using webapps.\n\n"
        "Set app to make fasthtml app using \"Serve Demo\".\n"
        "Call serve fasthtml app on port using app, 5001.\n"
    )

    assert ".serve(host=\"127.0.0.1\", port=int(5001))" in python
    assert "_cleartext_interop_guard" in python


def test_compiles_flask_serve_modes_on_port_calls() -> None:
    python = compile_source(
        "using core.\n"
        "using webapps.\n\n"
        "Set app to make flask app using \"Serve Demo\".\n"
        "Call serve flask app in development on port using app, 5000.\n"
        "Call serve flask app in production on port using app, 5000.\n"
    )

    assert ".run(host=\"127.0.0.1\", port=int(5000), debug=True, use_reloader=True)" in python
    assert ".run(host=\"127.0.0.1\", port=int(5000), debug=False, use_reloader=False)" in python
    assert "_cleartext_interop_guard" in python


def test_compiles_fasthtml_serve_modes_on_port_calls() -> None:
    python = compile_source(
        "using core.\n"
        "using webapps.\n\n"
        "Set app to make fasthtml app using \"Serve Demo\".\n"
        "Call serve fasthtml app in development on port using app, 5001.\n"
        "Call serve fasthtml app in production on port using app, 5001.\n"
    )

    assert ".serve(host=\"127.0.0.1\", port=int(5001), reload=True)" in python
    assert ".serve(host=\"127.0.0.1\", port=int(5001), reload=False)" in python
    assert "_cleartext_interop_guard" in python


def test_compiles_serial_open_send_expect_response_flow() -> None:
    python = compile_source(
        "using io.\n"
        "using hardware.\n\n"
        "With open serial device using \"loop://\", 115200, 0.1 as device:\n"
        "  Set response to send command and expect response using device, \"PING\\n\".\n"
        "  Show response.\n"
    )

    assert "with _cleartext_interop_guard(" in python
    assert "serial.serial_for_url(" in python
    assert "loop://" in python
    assert "baudrate=int(115200)" in python
    assert "timeout=float(0.1)" in python
    assert ".write(str('PING\\n').encode(" in python
    assert "utf-8" in python
    assert ".readline().decode(\"utf-8\", errors=\"replace\").strip()" in python


def test_compiles_read_serial_line_from_device_call() -> None:
    python = compile_source(
        "using io.\n"
        "using hardware.\n\n"
        "With open serial device using \"loop://\", 115200, 0.1 as device:\n"
        "  Set response to read serial line from device using device.\n"
        "  Show response.\n"
    )

    assert "serial.serial_for_url(" in python
    assert "loop://" in python
    assert "baudrate=int(115200)" in python
    assert "timeout=float(0.1)" in python
    assert ".readline().decode(\"utf-8\", errors=\"replace\").strip()" in python


def test_compiles_dry_run_serial_command_call() -> None:
    python = compile_source(
        "using io.\n"
        "using hardware.\n\n"
        "Set command to make serial command using \"COM3\", 115200, \"LED ON\\n\".\n"
        "Set preview to dry run serial command using command.\n"
        "Show preview.\n"
    )

    assert "dry-run serial command port=" in python
    assert ".get(\"port\", \"\")" in python
    assert "_cleartext_interop_guard" in python


def test_compiles_serial_capability_guarded_send_call() -> None:
    python = compile_source(
        "using io.\n"
        "using hardware.\n\n"
        "Set command to make serial command using \"loop://\", 115200, \"PING\\n\".\n"
        "Set capabilities to declare serial command capabilities using true, true.\n"
        "Set response to send serial command with capabilities using command, capabilities, 0.1.\n"
        "Show response.\n"
    )

    assert "\"allow_write\"" in python
    assert "\"allow_read_response\"" in python
    assert "serial capability blocked: write disabled" in python
    assert "serial capability blocked: read response disabled" in python
    assert "serial.serial_for_url(" in python
    assert "_cleartext_interop_guard" in python


def test_compiles_serial_policy_guarded_send_call() -> None:
    python = compile_source(
        "using io.\n"
        "using hardware.\n\n"
        "Set command to make serial command using \"loop://\", 115200, \"PING\\n\".\n"
        "Set policy to declare serial command policy using true, true, [\"PING\"], 16.\n"
        "Set response to send serial command with policy using command, policy, 0.1.\n"
        "Show response.\n"
    )

    assert "\"allowed_commands\"" in python
    assert "\"max_command_length\"" in python
    assert "serial policy blocked: command not in allowlist" in python
    assert "serial policy blocked: command too long" in python
    assert "serial.serial_for_url(" in python
    assert "_cleartext_interop_guard" in python


def test_compiles_serial_trust_profile_guarded_send_call() -> None:
    python = compile_source(
        "using io.\n"
        "using hardware.\n\n"
        "Set command to make serial command using \"loop://\", 115200, \"PING\\n\".\n"
        "Set trust to declare serial trust profile using [\"loop://\"], true, true, [\"PING\"], 16.\n"
        "Set response to send serial command with trust profile using command, trust, 0.1.\n"
        "Show response.\n"
    )

    assert "\"allowed_ports\"" in python
    assert "serial trust blocked: port not allowed" in python
    assert "serial trust blocked: command not in allowlist" in python
    assert "serial trust blocked: command too long" in python
    assert "serial.serial_for_url(" in python
    assert "_cleartext_interop_guard" in python


def test_compiles_serial_rate_limit_and_audit_flow() -> None:
    python = compile_source(
        "using io.\n"
        "using hardware.\n\n"
        "Set command to make serial command using \"loop://\", 115200, \"PING\\n\".\n"
        "Set trust to declare serial trust profile using [\"loop://\"], true, true, [\"PING\"], 16, 0.5.\n"
        "Set response to send serial command with trust profile and rate limit using command, trust, 0.75, 0.1.\n"
        "Set audit_line to format serial audit record using \"loop://\", \"PING\", response, 0.75.\n"
        "Set audit_path to append serial audit record to file using audit_line, \"examples/output/serial_audit.log\".\n"
        "Show response.\n"
        "Show audit_path.\n"
    )

    assert "\"min_interval_seconds\"" in python
    assert "serial trust blocked: rate limit active" in python
    assert "serial_audit port=" in python
    assert "open(\"a\", encoding=\"utf-8\")" in python
    assert "_cleartext_interop_guard" in python


def test_compiles_serial_policy_bundle_roundtrip_flow() -> None:
    python = compile_source(
        "using io.\n"
        "using hardware.\n\n"
        "Set command to make serial command using \"loop://\", 115200, \"PING\\n\".\n"
        "Set trust to declare serial trust profile using [\"loop://\"], true, true, [\"PING\"], 16, 0.5.\n"
        "Set bundle to declare serial policy bundle using \"loopback-default\", trust, \"baseline\".\n"
        "Set bundle_path to save serial policy bundle to file using bundle, \"examples/output/serial_policy_bundle.json\".\n"
        "Set loaded_bundle to load serial policy bundle from file using bundle_path.\n"
        "Set selected_trust to select trust profile from serial policy bundle using loaded_bundle.\n"
        "Set response to send serial command with policy bundle and rate limit using command, loaded_bundle, 0.75, 0.1.\n"
        "Show selected_trust[\"max_command_length\"].\n"
        "Show response.\n"
        "Show bundle_path.\n"
    )

    assert "\"schema_version\": \"1\"" in python
    assert "json.dumps(payload, ensure_ascii=False, sort_keys=True)" in python
    assert "serial policy bundle blocked: file read failed" in python
    assert "serial policy bundle blocked: invalid bundle format" in python
    assert "serial policy bundle blocked: missing trust profile" in python
    assert "serial policy bundle blocked: invalid trust profile" in python
    assert "_cleartext_interop_guard" in python


def test_compiles_serial_attestation_policy_guarded_send_call() -> None:
    python = compile_source(
        "using io.\n"
        "using hardware.\n\n"
        "Set command to make serial command using \"loop://\", 115200, \"PING\\n\".\n"
        "Set trust to declare serial trust profile using [\"loop://\"], true, true, [\"PING\"], 16.\n"
        "Set attestation to {port: \"loop://\", vendor_id: \"ABCD\", product_id: \"0001\", serial_number: \"SAFE-001\", transport: \"serial\"}.\n"
        "Set policy to declare serial attestation policy using [\"ABCD\"], [\"0001\"], [\"SAFE-\"].\n"
        "Set allowed to serial attestation satisfies policy using attestation, policy.\n"
        "Set response to send serial command with trust profile and attestation using command, trust, attestation, policy, 0.1.\n"
        "Show allowed.\n"
        "Show response.\n"
    )

    assert "\"allowed_vendor_ids\"" in python
    assert "\"allowed_product_ids\"" in python
    assert "\"required_serial_prefixes\"" in python
    assert "serial trust blocked: attestation unavailable" in python
    assert "serial trust blocked: vendor id not allowed" in python
    assert "serial trust blocked: product id not allowed" in python
    assert "serial trust blocked: serial prefix not allowed" in python
    assert "_cleartext_interop_guard" in python


def test_compiles_serial_attestation_policy_denied_flow() -> None:
    python = compile_source(
        "using io.\n"
        "using hardware.\n\n"
        "Set command to make serial command using \"loop://\", 115200, \"PING\\n\".\n"
        "Set trust to declare serial trust profile using [\"loop://\"], true, true, [\"PING\"], 16.\n"
        "Set attestation to {port: \"loop://\", vendor_id: \"1234\", product_id: \"0001\", serial_number: \"DEV-001\", transport: \"serial\"}.\n"
        "Set policy to declare serial attestation policy using [\"ABCD\"], [\"0002\"], [\"SAFE-\"].\n"
        "Set allowed to serial attestation satisfies policy using attestation, policy.\n"
        "Set response to send serial command with trust profile and attestation using command, trust, attestation, policy, 0.1.\n"
        "Show allowed.\n"
        "Show response.\n"
    )

    assert "False if not isinstance(att, dict) or \"_error\" in att" in python
    assert "vendor_id not in allowed_vendors" in python
    assert "product_id not in allowed_products" in python
    assert "not any(serial_number.startswith(prefix) for prefix in required_prefixes)" in python
    assert "serial trust blocked: vendor id not allowed" in python
    assert "serial trust blocked: product id not allowed" in python
    assert "serial trust blocked: serial prefix not allowed" in python
    assert "_cleartext_interop_guard" in python


def test_compiles_capture_serial_device_attestation_call() -> None:
    python = compile_source(
        "using io.\n"
        "using hardware.\n\n"
        "Set attestation to capture serial device attestation using \"loop://\".\n"
        "Show attestation[\"vendor_id\"].\n"
    )

    assert "serial.tools.list_ports.comports()" in python
    assert "\"serial trust blocked: attestation unavailable\"" in python
    assert "\"captured_at_epoch_seconds\"" in python
    assert "_cleartext_interop_guard" in python


def test_compiles_select_serial_port_matching_text_call() -> None:
    python = compile_source(
        "using io.\n"
        "using hardware.\n\n"
        "Set selected_port to select serial port matching text using \"usb\".\n"
        "Show selected_port.\n"
    )

    assert "serial.tools.list_ports.comports()" in python
    assert ".lower()" in python
    assert "_cleartext_interop_guard" in python


def test_compiles_diagnose_serial_port_permissions_call() -> None:
    python = compile_source(
        "using io.\n"
        "using hardware.\n\n"
        "Set diagnostics to diagnose serial port permissions using \"COM3\".\n"
        "Show diagnostics.\n"
    )

    assert "sys.platform" in python
    assert "serial diagnostics:" in python
    assert "_cleartext_interop_guard" in python


def test_compiles_convert_midi_notes_to_frequency_samples_call() -> None:
    python = compile_source(
        "using io.\n"
        "using media.\n\n"
        "Set frequencies to convert midi notes to frequency samples using [60, 64, 67].\n"
        "Show frequencies.\n"
    )

    assert "2.0 ** ((float(note) - 69.0) / 12.0)" in python
    assert "_cleartext_interop_guard" in python


def test_compiles_generate_waveform_from_note_names_call() -> None:
    python = compile_source(
        "using io.\n"
        "using media.\n\n"
        "Set melody to generate waveform from note names using [\"C4\", \"E4\", \"G4\"] and 0.2.\n"
        "Show melody.\n"
    )

    assert "pitch_map" in python
    assert "to_midi" in python
    assert "np.concatenate" in python
    assert "_cleartext_interop_guard" in python


def test_compiles_dashboard_page_from_table_and_chart_flow() -> None:
    python = compile_source(
        "using io.\n"
        "using data_apps.\n\n"
        "Set stations to [\"line-a\", \"line-b\", \"line-c\"].\n"
        "Set throughput to [91.5, 87.3, 94.8].\n"
        "Set chart to create bar chart using stations, throughput, \"Throughput by production line\".\n"
        "Set rows to [{\"line\": \"line-a\", \"throughput\": 91.5, \"status\": \"stable\"}].\n"
        "Set dashboard to make dashboard page from table and chart using rows, chart, \"Factory quality dashboard\".\n"
        "Set output_file to save dashboard page as html using dashboard, \"examples/output/factory_dashboard.html\".\n"
        "Show output_file.\n"
    )

    assert ".to_html(full_html=False, include_plotlyjs=\"cdn\")" in python
    assert "<table><thead><tr>" in python
    assert "write_text(str(dashboard), encoding=\"utf-8\")" in python
    assert "_cleartext_interop_guard" in python


def test_compiles_artifact_metadata_probe_flow() -> None:
    python = compile_source(
        "using io.\n"
        "using media.\n"
        "using data_apps.\n\n"
        "Set samples to create sine wave using 440, 0.1, 22050.\n"
        "Set wave_path to save wave file using samples, \"examples/output/metadata_probe.wav\", 22050.\n"
        "Set wave_meta_raw to describe wave file metadata using wave_path.\n"
        "Set wave_meta to normalize artifact metadata using wave_meta_raw.\n"
        "Set wave_mime to wave_meta[\"mime_type\"].\n"
        "Show wave_mime.\n"
        "Set html to \"<h1>Metadata Probe</h1>\".\n"
        "Set dashboard_path to save dashboard page as html using html, \"examples/output/metadata_probe.html\".\n"
        "Set html_meta_raw to describe html artifact metadata using dashboard_path.\n"
        "Set html_overlay to declare artifact metadata contract using \"html\", dashboard_path, \"text/html\", html_meta_raw[\"bytes\"], true, \"data_apps\", \"describe_html_artifact_metadata\".\n"
        "Set html_meta to merge artifact metadata using html_meta_raw, html_overlay.\n"
        "Set producer to html_meta[\"producer_library\"].\n"
        "Show producer.\n"
    )

    assert "\"kind\": \"wave\"" in python
    assert "\"mime_type\": \"audio/wav\"" in python
    assert "\"producer_library\": \"media\"" in python
    assert "\"kind\": \"html\"" in python
    assert "\"bytes\"" in python
    assert "\"producer_library\": \"data_apps\"" in python
    assert "\"extra\"" in python
    assert "_cleartext_interop_guard" in python


def test_compiles_artifact_metadata_normalization_flow() -> None:
    python = compile_source(
        "using io.\n"
        "using data_apps.\n\n"
        "Set metadata to {kind: \"html\", path: \"examples/output/demo.html\", bytes: \"42\", exists: 1, producer_library: \"\", producer_symbol: \"\"}.\n"
        "Set normalized to normalize artifact metadata using metadata.\n"
        "Show normalized[\"mime_type\"].\n"
        "Show normalized[\"bytes\"].\n"
    )

    assert "source.get(\"mime_type\", \"application/octet-stream\")" in python
    assert "int(float(raw))" in python
    assert "\"producer_library\"" in python
    assert "\"producer_symbol\"" in python
    assert "\"extra\"" in python
    assert "_cleartext_interop_guard" in python


def test_compiles_artifact_metadata_merge_flow() -> None:
    python = compile_source(
        "using io.\n"
        "using data_apps.\n\n"
        "Set base to declare artifact metadata contract using \"wave\", \"examples/output/demo.wav\", \"audio/wav\", 128, true, \"media\", \"describe_wave_file_metadata\".\n"
        "Set overlay to {bytes: 256, producer_symbol: \"normalize_artifact_metadata\", sha256: \"abc123\"}.\n"
        "Set merged to merge artifact metadata using base, overlay.\n"
        "Show merged[\"bytes\"].\n"
        "Show merged[\"producer_symbol\"].\n"
    )

    assert "**dict(" in python
    assert "\"producer_symbol\"" in python
    assert "\"sha256\"" in python
    assert "\"mime_type\"" in python
    assert "\"exists\"" in python
    assert "_cleartext_interop_guard" in python


def test_callback_reference_marks_function_as_used(tmp_path: Path, capsys) -> None:
    source_path = tmp_path / "callback.ct"
    source_path.write_text(
        "using core.\n"
        "using io.\n"
        "using webapps.\n\n"
        "To render status:\n"
        "  return \"ok\".\n\n"
        "Set app to make flask app using \"Callback Demo\".\n"
        "Set app to add flask callback page using app, \"/status\", callback render status.\n"
        "Show app.\n",
        encoding="utf-8",
    )

    exit_code = main(["validate", str(source_path), "--json"])
    payload = json.loads(capsys.readouterr().out)

    assert exit_code == 0
    assert payload["ok"] is True
    assert all(
        not (
            warning["code"] == "CTW1003"
            and warning.get("selector") == "render status"
        )
        for warning in payload["warnings"]
    )


def test_compiles_property_and_method_access_expressions() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "Set payload to {line: \"A1\"}.\n"
        "Set keys_ref to property keys on payload.\n"
        "Set line to method get on payload with \"line\".\n"
        "Show line.\n"
    )

    assert "keys_ref = payload.keys" in python
    assert "line = payload.get('line')" in python


def test_rejects_method_call_on_non_object_value() -> None:
    with pytest.raises(ClearTextError, match="Method calls require an object value"):
        compile_source(
            "using core.\n"
            "using io.\n\n"
            "Set value to 7.\n"
            "Set output to method bit_length on value.\n"
        )


def test_compiles_with_statement_to_python_with_block() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "Set payload to {line: \"A1\"}.\n"
        "With payload as active_payload:\n"
        "  Set line to method get on active_payload with \"line\".\n"
        "  Show line.\n"
        "Show payload.\n"
    )

    assert "with payload as active_payload:" in python
    assert "line = active_payload.get('line')" in python


def test_rejects_with_statement_for_non_object_manager() -> None:
    with pytest.raises(ClearTextError, match="`With` requires an object context manager value"):
        compile_source(
            "using core.\n"
            "using io.\n\n"
            "With 7 as value:\n"
            "  Show value.\n"
        )


def test_with_binding_name_does_not_escape_scope() -> None:
    with pytest.raises(ClearTextError, match="Unknown variable"):
        compile_source(
            "using core.\n"
            "using io.\n\n"
            "Set payload to {line: \"A1\"}.\n"
            "With payload as active_payload:\n"
            "  Show active_payload.\n"
            "Show active_payload.\n"
        )


def test_cli_compile_with_entrypoint_export_stdout(tmp_path: Path, capsys) -> None:
    source_path = tmp_path / "main.ct"
    source_path.write_text(
        "using core.\n"
        "using io.\n\n"
        "To run:\n"
        "  Show \"hello\".\n"
        "  return 0.\n\n"
        "Export run.\n",
        encoding="utf-8",
    )

    exit_code = main(
        [
            "compile",
            str(source_path),
            "--stdout",
            "--entrypoint-export",
        ]
    )
    output = capsys.readouterr().out

    assert exit_code == 0
    assert 'if __name__ == "__main__":' in output
    assert "    run()" in output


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


def test_compiles_function_call_with_comma_arguments() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "To calculate sales tax:\n"
        "  expect price as number.\n"
        "  expect rate as number.\n"
        "  return price times rate.\n\n"
        "Set tax to calculate sales tax using 24.99, 0.06.\n"
        "Show tax.\n"
    )

    assert "tax = calculate_sales_tax(24.99, 0.06)" in python


def test_compiles_comma_arguments_with_word_identifier() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "To merge values:\n"
        "  expect left as number.\n"
        "  expect right as number.\n"
        "  return left plus right.\n\n"
        "Set square to 4.\n"
        "Set total to merge values using 3, square.\n"
        "Show total.\n"
    )

    assert "square = 4" in python
    assert "total = merge_values(3, square)" in python


def test_compiles_function_call_with_comma_and_final_and_arguments() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "To calculate quality score:\n"
        "  expect throughput as number.\n"
        "  expect defect_rate as number.\n"
        "  expect downtime as number.\n"
        "  return throughput minus defect_rate minus downtime.\n\n"
        "Set score to calculate quality score using 94, 2, and 1.\n"
        "Show score.\n"
    )

    assert "score = calculate_quality_score(94, 2, 1)" in python


def test_compiles_local_function_named_arguments() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "To add numbers:\n"
        "  expect left as number.\n"
        "  expect right as number.\n"
        "  return left plus right.\n\n"
        "Set total to add numbers using right as 2 and left as 1.\n"
        "Show total.\n"
    )

    assert "def add_numbers(left, right):" in python
    assert "total = add_numbers(1, 2)" in python


def test_compiles_named_arguments_with_comma_separators() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "To add numbers:\n"
        "  expect left as number.\n"
        "  expect right as number.\n"
        "  return left plus right.\n\n"
        "Set total to add numbers using right as 2, left as 1.\n"
        "Show total.\n"
    )

    assert "total = add_numbers(1, 2)" in python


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


def test_compiles_repeat_with_core_iterable_contract() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "Set items to range numbers using 1 and 3.\n"
        "Repeat for each item in items:\n"
        "  Show item.\n"
    )

    assert "from cleartext.runtime import *" in python
    assert "range_numbers(1, 3)" in python
    assert "items = range_numbers(1, 3)" in python
    assert "for item in items:" in python
    assert "    print(item)" in python


def test_compiles_repeat_with_list_literal() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "Set items to [1, 2, 3].\n"
        "Repeat for each item in items:\n"
        "  Show item.\n"
    )

    assert "items = [1, 2, 3]" in python
    assert "for item in items:" in python
    assert "    print(item)" in python


def test_compiles_map_literal() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "Set payload to {\"name\": \"ClearText\", \"value\": 5}.\n"
        "Show payload.\n"
    )

    assert "payload = {'name': 'ClearText', 'value': 5}" in python
    assert "print(payload)" in python


def test_compiles_record_literal_with_identifier_keys() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "Set summary to {line: \"A1\", target_throughput: 96.5, stable: true}.\n"
        "Show summary.\n"
    )

    assert "summary = {'line': 'A1', 'target_throughput': 96.5, 'stable': True}" in python
    assert "print(summary)" in python


def test_compiles_record_literals_inside_list_literal() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "Set rows to [{line: \"A1\", status: \"stable\"}, {line: \"B1\", status: \"watch\"}].\n"
        "Show rows.\n"
    )

    assert "rows = [{'line': 'A1', 'status': 'stable'}, {'line': 'B1', 'status': 'watch'}]" in python
    assert "print(rows)" in python


def test_compiles_standard_result_envelope_flow() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n"
        "using result.\n\n"
        "Set payload to ok result using \"cached value\".\n"
        "If result is ok using payload:\n"
        "  Show result value using payload.\n"
        "Otherwise:\n"
        "  Show result error using payload.\n\n"
        "Set failed_payload to error result using \"request timed out\".\n"
        "Show result is ok using failed_payload.\n"
        "Show result error using failed_payload.\n"
    )

    assert "payload = _cleartext_interop_guard(" in python
    assert '{"ok": True, "value": \'cached value\', "error": ""}' in python
    assert "if _cleartext_interop_guard(" in python
    assert "print(_cleartext_interop_guard(" in python
    assert "failed_payload = _cleartext_interop_guard(" in python
    assert '{"ok": False, "value": None, "error": str(\'request timed out\')}' in python


def test_compiles_try_otherwise_statement() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "Try:\n"
        "  Set ratio to 10 divided by 0.\n"
        "  Show ratio.\n"
        "Otherwise:\n"
        "  Show \"fallback\".\n"
    )

    assert "try:" in python
    assert "    ratio = (10 / 0)" in python
    assert "except Exception:" in python
    assert "    print('fallback')" in python


def test_compiles_function_returning_from_try_otherwise() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "To safe reciprocal:\n"
        "  expect value as number.\n"
        "  Set output to 0.\n"
        "  Try:\n"
        "    Set output to 1 divided by value.\n"
        "  Otherwise:\n"
        "    Set output to 0.\n"
        "  return output.\n\n"
        "Set result to safe reciprocal using 0.\n"
        "Show result.\n"
    )

    assert "def safe_reciprocal(value):" in python
    assert "    try:" in python
    assert "        output = (1 / value)" in python
    assert "    except Exception:" in python
    assert "        output = 0" in python
    assert "    return output" in python


def test_compiles_map_field_access_syntax() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "Set payload to {\"name\": \"ClearText\", \"status\": {\"ok\": true}}.\n"
        "Set name to payload[\"name\"].\n"
        "Set ok to payload[\"status\"][\"ok\"].\n"
        "Show name.\n"
        "Show ok.\n"
    )

    assert "name = payload['name']" in python
    assert "ok = payload['status']['ok']" in python
    assert "print(name)" in python
    assert "print(ok)" in python


def test_rejects_map_field_access_on_non_object_values() -> None:
    with pytest.raises(
        ClearTextError,
        match="Map field access requires an object value.",
    ):
        compile_source(
            "using core.\n"
            "using io.\n\n"
            "Set bad to 3[\"name\"].\n"
            "Show bad.\n"
        )


def test_compiles_comma_call_with_collection_literal_arguments() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "To count items:\n"
        "  expect items as iterable[object].\n"
        "  return 1.\n\n"
        "Set total to count items using "
        "[{\"line\": \"A1\", \"ok\": true}, {\"line\": \"B2\", \"ok\": false}].\n"
        "Show total.\n"
    )

    expected = "total = count_items([{'line': 'A1', 'ok': True}, {'line': 'B2', 'ok': False}])"
    assert expected in python


def test_compiles_function_with_iterable_expect_contract() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "To count items:\n"
        "  expect items as iterable[number].\n"
        "  return 1.\n\n"
        "Set numbers to range numbers using 1 and 3.\n"
        "Set total to count items using numbers.\n"
        "Show total.\n"
    )

    assert "def count_items(items):" in python
    assert "numbers = range_numbers(1, 3)" in python
    assert "total = count_items(numbers)" in python


def test_rejects_mixed_list_when_iterable_number_is_required() -> None:
    with pytest.raises(
        ClearTextError,
        match="Expected `iterable\\[number\\]` but got `iterable\\[object\\]`",
    ):
        compile_source(
            "using core.\n"
            "using io.\n\n"
            "To consume:\n"
            "  expect items as iterable[number].\n"
            "  return 1.\n\n"
            "Set items to [1, \"two\"].\n"
            "Set total to consume using items.\n"
            "Show total.\n"
        )


def test_compiles_then_composition_expression() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3 then increment then square.\n"
        "Show result.\n"
    )

    assert "result = square(increment(3))" in python


def test_compiles_comma_then_composition_expression() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3, then increment, then square.\n"
        "Show result.\n"
    )

    assert "result = square(increment(3))" in python


def test_compiles_mixed_then_and_comma_composition_expression() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3 then increment, square.\n"
        "Show result.\n"
    )

    assert "result = square(increment(3))" in python


def test_compiles_comma_shorthand_composition_expression() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3, increment, square.\n"
        "Show result.\n"
    )

    assert "result = square(increment(3))" in python


def test_compiles_comma_shorthand_composition_with_and_joiner() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3, increment, and square.\n"
        "Show result.\n"
    )

    assert "result = square(increment(3))" in python


def test_compiles_comma_shorthand_single_step_with_and_joiner() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3, and square.\n"
        "Show result.\n"
    )

    assert "result = square(3)" in python


def test_compiles_colon_composition_expression() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3: increment, square.\n"
        "Show result.\n"
    )

    assert "result = square(increment(3))" in python


def test_compiles_colon_composition_with_and_joiner() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3: increment, and square.\n"
        "Show result.\n"
    )

    assert "result = square(increment(3))" in python


def test_compiles_semicolon_composition_expression() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3; increment; square.\n"
        "Show result.\n"
    )

    assert "result = square(increment(3))" in python


def test_compiles_semicolon_composition_with_and_joiner() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3; increment; and square.\n"
        "Show result.\n"
    )

    assert "result = square(increment(3))" in python


def test_compiles_pipe_composition_expression() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3 |> increment |> square.\n"
        "Show result.\n"
    )

    assert "result = square(increment(3))" in python


def test_compiles_pipe_composition_with_and_joiner() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3 |> increment |> and square.\n"
        "Show result.\n"
    )

    assert "result = square(increment(3))" in python


def test_compiles_arrow_composition_expression() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3 -> increment -> square.\n"
        "Show result.\n"
    )

    assert "result = square(increment(3))" in python


def test_compiles_arrow_composition_with_and_joiner() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3 -> increment -> and square.\n"
        "Show result.\n"
    )

    assert "result = square(increment(3))" in python


def test_compiles_indented_composition_block_expression() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3:\n"
        "  increment.\n"
        "  square.\n"
        "Show result.\n"
    )

    assert "result = square(increment(3))" in python


def test_compiles_indented_composition_block_with_bullets() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3:\n"
        "  - increment.\n"
        "  * and square.\n"
        "Show result.\n"
    )

    assert "result = square(increment(3))" in python


def test_compiles_indented_composition_block_with_delimiters() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3:\n"
        "  -> increment.\n"
        "  |> and square.\n"
        "Show result.\n"
    )

    assert "result = square(increment(3))" in python


def test_compiles_composition_with_final_and_joiner() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3, then increment, and square.\n"
        "Show result.\n"
    )

    assert "result = square(increment(3))" in python


def test_compiler_emits_python_imports_for_used_library(monkeypatch) -> None:
    base_io = get_library_contract("io")
    assert base_io is not None
    io_with_import = LibraryContract(
        name=base_io.name,
        description=base_io.description,
        namespace=base_io.namespace,
        version=base_io.version,
        python_imports=("from math import sqrt",),
        functions=base_io.functions,
        required_options=base_io.required_options,
    )

    def _patched_get_library(name: str):
        if name == "io":
            return io_with_import
        return get_library_contract(name)

    monkeypatch.setattr("cleartext.compiler.get_library", _patched_get_library)
    python = compile_source(
        "using core.\n"
        "using io.\n\n"
        "Set value to 9.\n"
        "Show value.\n"
    )

    assert "from math import sqrt" in python


@pytest.mark.parametrize(
    "example_name",
    [
        "foundations/hello.ct",
        "foundations/variables.ct",
        "foundations/functions.ct",
        "composition/function_composition.ct",
        "composition/composition_symbol_variants.ct",
        "composition/library_composition_chain.ct",
        "composition/punctuated_calls_and_composition.ct",
        "foundations/control_flow.ct",
        "foundations/result_envelope.ct",
        "foundations/try_otherwise.ct",
        "foundations/with_object_scope.ct",
        "foundations/repeat_numbers.ct",
        "literals/list_literal_repeat.ct",
        "literals/map_literal_payload.ct",
        "literals/record_literal_payload.ct",
        "literals/record_list_payload.ct",
        "literals/map_field_access.ct",
        "literals/object_property_method_access.ct",
        "literals/nested_json_literals.ct",
        "literals/json_alias_lookup.ct",
        "versioning/versioned_namespace_alias.ct",
        "versioning/versioned_library_csv.ct",
        "versioning/versioned_demo_defaults.ct",
        "literals/named_arguments_reordered.ct",
        "interop/form_email.ct",
        "interop/interop_math.ct",
        "interop/flask_callback_route.ct",
        "interop/flask_serve_app.ct",
        "interop/flask_serve_modes.ct",
        "interop/fasthtml_serve_app.ct",
        "interop/fasthtml_serve_modes.ct",
        "interop/serial_loopback_roundtrip.ct",
        "interop/serial_command_dry_run.ct",
        "interop/serial_capability_guard.ct",
        "interop/serial_policy_guard.ct",
        "interop/serial_trust_profile_guard.ct",
        "interop/serial_rate_limit_audit.ct",
        "interop/serial_policy_bundle_roundtrip.ct",
        "interop/serial_attestation_guard_allowed.ct",
        "interop/serial_attestation_guard_denied.ct",
        "interop/serial_permission_diagnostics.ct",
        "interop/dashboard_table_chart_page.ct",
        "interop/artifact_metadata_probe.ct",
    ],
)
def test_examples_compile_and_validate_clean_json(example_name: str, capsys) -> None:
    source_path = Path("examples") / example_name

    compile_exit = main(["compile", str(source_path), "--json", "--stdout"])
    compile_payload = json.loads(capsys.readouterr().out)
    assert compile_exit == 0
    assert compile_payload["ok"] is True
    assert compile_payload["warnings"] == []
    assert compile_payload["summary"]["warning_count"] == 0

    validate_exit = main(["validate", str(source_path), "--json"])
    validate_payload = json.loads(capsys.readouterr().out)
    assert validate_exit == 0
    assert validate_payload["ok"] is True
    assert validate_payload["warnings"] == []
    assert validate_payload["summary"]["warning_count"] == 0


@pytest.mark.parametrize(
    "example_name",
    [
        "foundations/hello.ct",
        "foundations/variables.ct",
        "foundations/functions.ct",
        "composition/function_composition.ct",
        "composition/composition_symbol_variants.ct",
        "composition/library_composition_chain.ct",
        "composition/punctuated_calls_and_composition.ct",
        "foundations/control_flow.ct",
        "foundations/result_envelope.ct",
        "foundations/try_otherwise.ct",
        "foundations/with_object_scope.ct",
        "foundations/repeat_numbers.ct",
        "literals/list_literal_repeat.ct",
        "literals/map_literal_payload.ct",
        "literals/record_literal_payload.ct",
        "literals/record_list_payload.ct",
        "literals/map_field_access.ct",
        "literals/object_property_method_access.ct",
        "literals/nested_json_literals.ct",
        "literals/json_alias_lookup.ct",
        "versioning/versioned_namespace_alias.ct",
        "versioning/versioned_library_csv.ct",
        "versioning/versioned_demo_defaults.ct",
        "literals/named_arguments_reordered.ct",
        "interop/form_email.ct",
        "interop/interop_math.ct",
        "interop/flask_callback_route.ct",
        "interop/flask_serve_app.ct",
        "interop/flask_serve_modes.ct",
        "interop/fasthtml_serve_app.ct",
        "interop/fasthtml_serve_modes.ct",
        "interop/serial_loopback_roundtrip.ct",
        "interop/serial_command_dry_run.ct",
        "interop/serial_capability_guard.ct",
        "interop/serial_policy_guard.ct",
        "interop/serial_trust_profile_guard.ct",
        "interop/serial_rate_limit_audit.ct",
        "interop/serial_policy_bundle_roundtrip.ct",
        "interop/serial_attestation_guard_allowed.ct",
        "interop/serial_attestation_guard_denied.ct",
        "interop/serial_permission_diagnostics.ct",
        "interop/dashboard_table_chart_page.ct",
        "interop/artifact_metadata_probe.ct",
    ],
)
def test_examples_emit_ir_json_stdout_clean(example_name: str, capsys) -> None:
    source_path = Path("examples") / example_name

    exit_code = main(["compile", str(source_path), "--emit-ir", "--json", "--stdout"])
    payload = json.loads(capsys.readouterr().out)
    ir_payload = json.loads(payload["output"])

    assert exit_code == 0
    assert payload["ok"] is True
    assert payload["output_kind"] == "ir"
    assert payload["stdout"] is True
    assert payload["warnings"] == []
    assert payload["summary"]["warning_count"] == 0
    assert ir_payload["kind"] == "program"


def test_lowers_to_ir_with_canonical_function_symbols() -> None:
    program = lower_source_to_ir(
        "using core.\n"
        "using io.\n\n"
        "To calculate sales tax:\n"
        "  expect price as number.\n"
        "  expect rate as number.\n"
        "  return price times rate.\n\n"
        "Set tax to calculate sales tax using 24.99 and 0.06.\n"
    )

    assert program.libraries == ["core", "io"]
    function = program.statements[0]
    assignment = program.statements[1]

    assert isinstance(function, ir.IRFunction)
    assert function.source_name == "calculate sales tax"
    assert function.symbol_name == "calculate_sales_tax"
    assert function.function_id == "local:calculate_sales_tax"
    assert [parameter.type_name for parameter in function.parameters] == ["number", "number"]
    assert function.node_id.startswith("ir:function:")
    assert isinstance(assignment, ir.IRAssign)
    assert assignment.node_id.startswith("ir:assign:")
    assert isinstance(assignment.expression, ir.IRCall)
    assert assignment.expression.symbol_name == "calculate_sales_tax"
    assert assignment.expression.target_id == "local:calculate_sales_tax"
    assert assignment.expression.expected_parameter_types == ("number", "number")
    assert assignment.expression.declared_return_type == "unknown"
    assert assignment.expression.resolved_type == "number"
    assert assignment.expression.node_id.startswith("ir:call:")


def test_lowers_library_function_call_to_contract_symbol() -> None:
    program = lower_source_to_ir(
        "using core.\n"
        "using io.\n\n"
        "Set items to range numbers using 1 and 3.\n"
        "Repeat for each item in items:\n"
        "  Show item.\n"
    )

    assignment = program.statements[0]
    assert isinstance(assignment, ir.IRAssign)
    assert isinstance(assignment.expression, ir.IRCall)
    assert assignment.expression.source_name == "range numbers"
    assert assignment.expression.symbol_name == "range_numbers"
    assert assignment.expression.target_id == "cleartext.core@1.0.0:range_numbers"
    assert assignment.expression.expected_parameter_types == ("number", "number")
    assert assignment.expression.declared_return_type == "iterable[number]"
    assert assignment.expression.resolved_type == "iterable[number]"


def test_lowers_library_function_alias_to_contract_symbol() -> None:
    program = lower_source_to_ir(
        "using core.\n"
        "using io.\n"
        "using stdlib.\n\n"
        "Set response to \"{\\\"name\\\":\\\"ClearText\\\"}\".\n"
        "Set name to json field using response and \"name\".\n"
    )

    assignment = program.statements[1]
    assert isinstance(assignment, ir.IRAssign)
    assert isinstance(assignment.expression, ir.IRCall)
    assert assignment.expression.source_name == "json field"
    assert assignment.expression.symbol_name == "stdlib.parse_json_field"
    assert assignment.expression.target_id == "cleartext.stdlib@0.2.0:stdlib.parse_json_field"


def test_compiler_emits_schema_python_expression_template() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n"
        "using stdlib.\n\n"
        "Set rows to count rows in csv file using \"examples/data/quality.csv\".\n"
        "Set total to sum numbers in csv column using \"examples/data/quality.csv\" "
        "and \"throughput\".\n"
        "Show rows.\n"
        "Show total.\n"
    )

    assert "from cleartext.stdlib_helpers" not in python
    assert "from cleartext.runtime import *" in python
    assert "csv.DictReader" in python
    assert "pathlib.Path('examples/data/quality.csv')" in python
    assert "float(row['throughput'])" in python


def test_compiler_resolves_library_function_alias() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n"
        "using stdlib.\n\n"
        "Set response to \"{\\\"name\\\":\\\"ClearText\\\"}\".\n"
        "Set project_name to json field using response and \"name\".\n"
        "Show project_name.\n"
    )

    assert "str(functools.reduce(" in python
    assert "json.loads(response)" in python
    assert "project_name =" in python
    assert "_cleartext_interop_guard(" in python


def test_compiles_optional_library_parameters_with_default_arguments(monkeypatch) -> None:
    optional_library = LibraryContract(
        name="optlib",
        description="Optional parameter test library",
        namespace="cleartext.optlib",
        version="0.1.0",
        functions=(
            FunctionContract(
                source_name="format metric",
                symbol_name="optlib.format_metric",
                parameter_types=("number", "string"),
                required_parameter_count=1,
                default_arguments=("'ms'",),
                return_type="string",
                python_expression='"value=%s unit=%s" % ({arg0}, {arg1})',
            ),
        ),
    )

    def _patched_resolve_library(name: str, version: str | None = None):
        if name == "optlib":
            return optional_library
        return resolve_library_contract(name, version)

    monkeypatch.setattr("cleartext.typesys.resolve_library", _patched_resolve_library)
    monkeypatch.setattr("cleartext.ir.resolve_library", _patched_resolve_library)

    python = compile_source(
        "using core.\n"
        "using io.\n"
        "using optlib.\n\n"
        "Set row to format metric using 5.\n"
        "Show row.\n"
    )

    assert "row = _cleartext_interop_guard(" in python
    assert "\"value=%s unit=%s\" % (5, 'ms')" in python


def test_compiles_library_function_named_arguments(monkeypatch) -> None:
    optional_library = LibraryContract(
        name="optlib",
        description="Optional parameter test library",
        namespace="cleartext.optlib",
        version="0.1.0",
        functions=(
            FunctionContract(
                source_name="format metric",
                symbol_name="optlib.format_metric",
                parameter_names=("value", "unit"),
                parameter_types=("number", "string"),
                required_parameter_count=1,
                default_arguments=("'ms'",),
                return_type="string",
                python_expression='"value=%s unit=%s" % ({arg0}, {arg1})',
            ),
        ),
    )

    def _patched_resolve_library(name: str, version: str | None = None):
        if name == "optlib":
            return optional_library
        return resolve_library_contract(name, version)

    monkeypatch.setattr("cleartext.typesys.resolve_library", _patched_resolve_library)
    monkeypatch.setattr("cleartext.ir.resolve_library", _patched_resolve_library)

    python = compile_source(
        "using core.\n"
        "using io.\n"
        "using optlib.\n\n"
        "Set row to format metric using unit as \"s\" and value as 5.\n"
        "Show row.\n"
    )

    assert "row = _cleartext_interop_guard(" in python
    assert "\"value=%s unit=%s\" % (5, 's')" in python


def test_unknown_parameter_type_accepts_any_argument_type(monkeypatch) -> None:
    unknown_library = LibraryContract(
        name="unknownlib",
        description="Unknown parameter type test library",
        namespace="cleartext.unknownlib",
        version="0.1.0",
        functions=(
            FunctionContract(
                source_name="box value",
                symbol_name="unknownlib.box_value",
                parameter_names=("value",),
                parameter_types=("unknown",),
                required_parameter_count=1,
                return_type="object",
                python_expression='{"value": {arg0}}',
            ),
        ),
    )

    def _patched_resolve_library(name: str, version: str | None = None):
        if name == "unknownlib":
            return unknown_library
        return resolve_library_contract(name, version)

    monkeypatch.setattr("cleartext.typesys.resolve_library", _patched_resolve_library)
    monkeypatch.setattr("cleartext.ir.resolve_library", _patched_resolve_library)

    python = compile_source(
        "using core.\n"
        "using io.\n"
        "using unknownlib.\n\n"
        "Set one to box value using 1.\n"
        "Set two to box value using \"text\".\n"
        "Show one.\n"
        "Show two.\n"
    )

    assert "one = _cleartext_interop_guard(" in python
    assert '{"value": 1}' in python
    assert "two = _cleartext_interop_guard(" in python
    assert '{"value": \'text\'}' in python


def test_compiles_object_typed_library_flow(monkeypatch) -> None:
    object_library = LibraryContract(
        name="objlib",
        description="Object flow test library",
        namespace="cleartext.objlib",
        version="0.1.0",
        functions=(
            FunctionContract(
                source_name="make object",
                symbol_name="objlib.make_object",
                parameter_names=("value",),
                parameter_types=("number",),
                required_parameter_count=1,
                return_type="object",
                python_expression='{"value": {arg0}}',
            ),
            FunctionContract(
                source_name="read object value",
                symbol_name="objlib.read_object_value",
                parameter_names=("item",),
                parameter_types=("object",),
                required_parameter_count=1,
                return_type="number",
                python_expression="float({arg0}['value'])",
            ),
        ),
    )

    def _patched_resolve_library(name: str, version: str | None = None):
        if name == "objlib":
            return object_library
        return resolve_library_contract(name, version)

    monkeypatch.setattr("cleartext.typesys.resolve_library", _patched_resolve_library)
    monkeypatch.setattr("cleartext.ir.resolve_library", _patched_resolve_library)

    python = compile_source(
        "using core.\n"
        "using io.\n"
        "using objlib.\n\n"
        "Set item to make object using 5.\n"
        "Set value to read object value using item.\n"
        "Show value.\n"
    )

    assert "item = _cleartext_interop_guard(" in python
    assert '{"value": 5}' in python
    assert "value = _cleartext_interop_guard(" in python
    assert "float(item['value'])" in python


def test_object_typed_library_argument_rejects_non_object(monkeypatch) -> None:
    object_library = LibraryContract(
        name="objlib",
        description="Object flow test library",
        namespace="cleartext.objlib",
        version="0.1.0",
        functions=(
            FunctionContract(
                source_name="read object value",
                symbol_name="objlib.read_object_value",
                parameter_names=("item",),
                parameter_types=("object",),
                required_parameter_count=1,
                return_type="number",
                python_expression="float({arg0}['value'])",
            ),
        ),
    )

    def _patched_resolve_library(name: str, version: str | None = None):
        if name == "objlib":
            return object_library
        return resolve_library_contract(name, version)

    monkeypatch.setattr("cleartext.typesys.resolve_library", _patched_resolve_library)
    monkeypatch.setattr("cleartext.ir.resolve_library", _patched_resolve_library)

    with pytest.raises(ClearTextError, match="Expected `object` but got `integer`"):
        compile_source(
            "using core.\n"
            "using io.\n"
            "using objlib.\n\n"
            "Set value to read object value using 5.\n"
            "Show value.\n"
        )


def test_optional_library_parameters_reject_too_many_arguments(monkeypatch) -> None:
    optional_library = LibraryContract(
        name="optlib",
        description="Optional parameter test library",
        namespace="cleartext.optlib",
        version="0.1.0",
        functions=(
            FunctionContract(
                source_name="format metric",
                symbol_name="optlib.format_metric",
                parameter_types=("number", "string"),
                required_parameter_count=1,
                default_arguments=("'ms'",),
                return_type="string",
            ),
        ),
    )

    def _patched_resolve_library(name: str, version: str | None = None):
        if name == "optlib":
            return optional_library
        return resolve_library_contract(name, version)

    monkeypatch.setattr("cleartext.typesys.resolve_library", _patched_resolve_library)
    monkeypatch.setattr("cleartext.ir.resolve_library", _patched_resolve_library)

    with pytest.raises(ClearTextError, match="expects between 1 and 2 argument\\(s\\), but got 3"):
        compile_source(
            "using core.\n"
            "using io.\n"
            "using optlib.\n\n"
            "Set row to format metric using 5 and \"ms\" and \"extra\".\n"
            "Show row.\n"
        )


def test_named_arguments_reject_positional_after_named() -> None:
    with pytest.raises(
        ClearTextError,
        match="Positional arguments cannot appear after named arguments",
    ):
        compile_source(
            "using core.\n"
            "using io.\n\n"
            "To add numbers:\n"
            "  expect left as number.\n"
            "  expect right as number.\n"
            "  return left plus right.\n\n"
            "Set total to add numbers using left as 1 and 2.\n"
            "Show total.\n"
        )


def test_lowers_using_with_explicit_version_selector() -> None:
    program = lower_source_to_ir(
        "using core@1.0.0.\n"
        "using io.\n\n"
        "Set items to range numbers using 1 and 3.\n"
    )

    assert program.libraries == ["core", "io"]


def test_ir_node_ids_are_deterministic_for_same_source() -> None:
    source = (
        "using core.\n"
        "using io.\n\n"
        "Set items to range numbers using 1 and 3.\n"
        "Repeat for each item in items:\n"
        "  Show item.\n"
    )
    program_a = lower_source_to_ir(source)
    program_b = lower_source_to_ir(source)

    assert program_a.node_id == program_b.node_id
    ids_a = _collect_ir_node_ids(program_a)
    ids_b = _collect_ir_node_ids(program_b)
    assert ids_a == ids_b
    assert len(ids_a) == len(set(ids_a))


def test_ir_expression_resolved_types_are_available() -> None:
    program = lower_source_to_ir(
        "using core.\n"
        "using io.\n\n"
        "Set price to 24.99.\n"
        "Set tax_rate to 0.06.\n"
        "Set tax to price times tax_rate.\n"
        "Show tax.\n"
    )

    price_assign = program.statements[0]
    rate_assign = program.statements[1]
    tax_assign = program.statements[2]
    show_statement = program.statements[3]

    assert isinstance(price_assign, ir.IRAssign)
    assert isinstance(price_assign.expression, ir.IRFloat)
    assert price_assign.expression.resolved_type == "float"
    assert isinstance(rate_assign, ir.IRAssign)
    assert isinstance(rate_assign.expression, ir.IRFloat)
    assert rate_assign.expression.resolved_type == "float"
    assert isinstance(tax_assign, ir.IRAssign)
    assert isinstance(tax_assign.expression, ir.IRBinary)
    assert tax_assign.expression.resolved_type == "float"
    assert isinstance(tax_assign.expression.left, ir.IRReference)
    assert tax_assign.expression.left.resolved_type == "float"
    assert isinstance(tax_assign.expression.right, ir.IRReference)
    assert tax_assign.expression.right.resolved_type == "float"
    assert isinstance(show_statement, ir.IRShow)
    assert isinstance(show_statement.expression, ir.IRReference)
    assert show_statement.expression.resolved_type == "float"


def test_cli_stdout(capsys) -> None:
    exit_code = main(["compile", "examples/foundations/hello.ct", "--stdout"])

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


def test_format_source_normalizes_multiline_chain_delimiters() -> None:
    source = (
        "using core.\n"
        "using io.\n\n"
        "Set result to 3:\n"
        "  |> increment.\n"
        "  * and square.\n"
        "Show result.\n"
    )

    formatted = format_source(source)

    assert "  -> increment.\n" in formatted
    assert "  -> and square.\n" in formatted
    assert "|> increment" not in formatted
    assert "* and square" not in formatted


def test_cli_format_writes_file_with_canonical_chain_delimiter(tmp_path: Path) -> None:
    source_path = tmp_path / "format.ct"
    source_path.write_text(
        "using core.\n"
        "using io.\n\n"
        "Set result to 3:\n"
        "  |> increment.\n"
        "  - square.\n"
        "Show result.\n",
        encoding="utf-8",
    )

    exit_code = main(["format", str(source_path)])

    assert exit_code == 0
    formatted = source_path.read_text(encoding="utf-8")
    assert "  -> increment.\n" in formatted
    assert "  -> square.\n" in formatted


def test_cli_format_stdout_supports_pipe_chain_delimiter(tmp_path: Path, capsys) -> None:
    source_path = tmp_path / "format_pipe.ct"
    source_path.write_text(
        "using core.\n"
        "using io.\n\n"
        "Set result to 3:\n"
        "  - increment.\n"
        "  * and square.\n"
        "Show result.\n",
        encoding="utf-8",
    )

    exit_code = main(
        ["format", str(source_path), "--stdout", "--chain-delimiter", "|>"]
    )

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "  |> increment.\n" in output
    assert "  |> and square.\n" in output


def test_cli_format_check_reports_required_changes(tmp_path: Path, capsys) -> None:
    source_path = tmp_path / "format_check.ct"
    source_path.write_text(
        "using core.\n"
        "using io.\n\n"
        "Set result to 3:\n"
        "  - increment.\n"
        "  * square.\n"
        "Show result.\n",
        encoding="utf-8",
    )

    exit_code = main(["format", str(source_path), "--check"])

    captured = capsys.readouterr()
    assert exit_code == 2
    assert "Formatting changes required" in captured.out
    assert "  - increment.\n" in source_path.read_text(encoding="utf-8")


def test_cli_format_check_reports_clean_file(tmp_path: Path, capsys) -> None:
    source_path = tmp_path / "format_clean.ct"
    source_path.write_text(
        "using core.\n"
        "using io.\n\n"
        "Set result to 3:\n"
        "  -> increment.\n"
        "  -> square.\n"
        "Show result.\n",
        encoding="utf-8",
    )

    exit_code = main(["format", str(source_path), "--check"])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Formatting is clean" in captured.out


def test_cli_format_rejects_stdout_check_combo(tmp_path: Path, capsys) -> None:
    source_path = tmp_path / "format_combo.ct"
    source_path.write_text(
        "using core.\n"
        "using io.\n\n"
        "Set result to 3:\n"
        "  -> increment.\n"
        "  -> square.\n"
        "Show result.\n",
        encoding="utf-8",
    )

    exit_code = main(["format", str(source_path), "--stdout", "--check"])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "--stdout" in captured.err
    assert "--check" in captured.err


def test_cli_format_check_directory_reports_required_changes(
    tmp_path: Path, capsys
) -> None:
    nested = tmp_path / "examples"
    nested.mkdir(parents=True, exist_ok=True)
    changed_path = nested / "needs_changes.ct"
    clean_path = nested / "clean.ct"
    changed_path.write_text(
        "using core.\n"
        "using io.\n\n"
        "Set result to 3:\n"
        "  - increment.\n"
        "  * square.\n"
        "Show result.\n",
        encoding="utf-8",
    )
    clean_path.write_text(
        "using core.\n"
        "using io.\n\n"
        "Set result to 3:\n"
        "  -> increment.\n"
        "  -> square.\n"
        "Show result.\n",
        encoding="utf-8",
    )

    exit_code = main(["format", str(nested), "--check"])

    captured = capsys.readouterr()
    assert exit_code == 2
    assert "files need changes" in captured.out
    assert str(changed_path) in captured.out
    assert "  - increment.\n" in changed_path.read_text(encoding="utf-8")


def test_cli_format_directory_writes_all_changed_files(tmp_path: Path, capsys) -> None:
    nested = tmp_path / "examples"
    nested.mkdir(parents=True, exist_ok=True)
    changed_path = nested / "needs_changes.ct"
    changed_path.write_text(
        "using core.\n"
        "using io.\n\n"
        "Set result to 3:\n"
        "  |> increment.\n"
        "  - square.\n"
        "Show result.\n",
        encoding="utf-8",
    )

    exit_code = main(["format", str(nested)])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Formatted 1 files under" in captured.out
    formatted_text = changed_path.read_text(encoding="utf-8")
    assert "  -> increment.\n" in formatted_text
    assert "  -> square.\n" in formatted_text


def test_cli_format_rejects_stdout_for_directory(tmp_path: Path, capsys) -> None:
    nested = tmp_path / "examples"
    nested.mkdir(parents=True, exist_ok=True)
    (nested / "clean.ct").write_text(
        "using core.\n"
        "using io.\n\n"
        "Set result to 3:\n"
        "  -> increment.\n"
        "  -> square.\n"
        "Show result.\n",
        encoding="utf-8",
    )

    exit_code = main(["format", str(nested), "--stdout"])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "files only" in captured.err


def test_cli_libraries_lists_loaded_contracts(capsys) -> None:
    exit_code = main(["libraries"])

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "Loaded libraries:" in output
    assert "- core (cleartext.core@1.0.0):" in output
    assert "Schema load errors: none" in output


def test_cli_libraries_verbose_shows_functions_and_options(capsys) -> None:
    exit_code = main(["libraries", "--verbose"])

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "functions:" in output
    assert "range numbers -> range_numbers" in output
    assert "normalize recipient -> str" in output
    assert "interop module: math" in output
    assert "required options:" in output
    assert "duplicate recipient handling" in output
    assert "aliases: json field, read json field" in output


def test_cli_libraries_returns_error_if_schema_load_fails(monkeypatch, capsys) -> None:
    class _FakeError:
        library_name = "broken"
        schema_path = Path("broken.toml")
        message = "missing `name`"

    monkeypatch.setattr("cleartext.cli.list_library_load_errors", lambda: [_FakeError()])

    exit_code = main(["libraries"])

    output = capsys.readouterr().out
    assert exit_code == 1
    assert "Schema load errors:" in output
    assert "broken (broken.toml): missing `name`" in output


def test_cli_libraries_json_output(capsys) -> None:
    exit_code = main(["libraries", "--json"])

    output = capsys.readouterr().out
    payload = json.loads(output)
    assert exit_code == 0
    assert payload["schema_version"] == "1"
    assert payload["command"] == "libraries"
    assert payload["compat"] == "libraries_json_v1"
    assert payload["warnings"] == []
    assert payload["summary"]["library_count"] >= 4
    assert payload["summary"]["function_count"] >= 1
    assert payload["summary"]["required_option_count"] >= 1
    assert payload["summary"]["schema_error_count"] == 0
    assert len(payload["summary"]["registry_fingerprint"]) == 64
    assert "libraries" in payload
    core = next(library for library in payload["libraries"] if library["name"] == "core")
    assert core["namespace"] == "cleartext.core"
    assert core["version"] == "1.0.0"
    assert core["reading_level"] == "general literacy with basic arithmetic"
    assert "functions" in core["assumed_knowledge"]
    assert core["domain_knowledge"] == ["general programming"]
    math_library = next(library for library in payload["libraries"] if library["name"] == "math")
    assert math_library["interop_module"] == "math"
    assert any(
        function["source_name"] == "square root"
        and function["symbol_name"] == "math.sqrt"
        for function in math_library["functions"]
    )
    email_library = next(
        library for library in payload["libraries"] if library["name"] == "email"
    )
    assert any(
        function["source_name"] == "normalize recipient"
        and function["symbol_name"] == "str"
        and function["parameter_types"] == ["string"]
        and function["return_type"] == "string"
        for function in email_library["functions"]
    )
    stdlib_library = next(
        library for library in payload["libraries"] if library["name"] == "stdlib"
    )
    assert any(
        function["source_name"] == "parse json field"
        and function["aliases"] == ["json field", "read json field"]
        for function in stdlib_library["functions"]
    )
    scientific_library = next(
        library for library in payload["libraries"] if library["name"] == "scientific"
    )
    assert scientific_library["requires"] == ["numpy", "pandas", "scipy"]
    assert payload["dependency_checks"] == []
    assert payload["schema_load_errors"] == []


def test_cli_resolve_word_json_resolves_core_stdlib_without_manifest(capsys) -> None:
    exit_code = main(["resolve-word", "range numbers", "--json"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["schema_version"] == "1"
    assert payload["command"] == "resolve-word"
    assert payload["compat"] == "resolve_word_json_v1"
    assert payload["ok"] is True
    assert payload["resolution"]["step"] == "core_stdlib"
    assert payload["resolution"]["source_kind"] == "library"
    assert payload["resolution"]["target_name"] == "range numbers"
    assert payload["resolution"]["library_id"] == "cleartext.core@1.0.0"


def test_cli_resolve_word_json_resolves_dictionary_precedence(tmp_path: Path, capsys) -> None:
    (tmp_path / "cleartext.packages.toml").write_text(
        'schema_version = "1"\n'
        "\n"
        "[resolver]\n"
        'precedence = ["local", "explicit_namespace", "project_dictionary", "third_party", "first_party", "core_stdlib"]\n'
        'ambiguity_policy = "error"\n'
        'undefined_policy = "error"\n'
        "\n"
        "[[dictionary]]\n"
        'name = "vendor_terms"\n'
        'namespace = "vendor.quality"\n'
        'kind = "third_party"\n'
        'path = "dictionaries/vendor_terms.toml"\n',
        encoding="utf-8",
    )
    dictionary_dir = tmp_path / "dictionaries"
    dictionary_dir.mkdir(parents=True, exist_ok=True)
    (dictionary_dir / "vendor_terms.toml").write_text(
        "[[entry]]\n"
        'source_name = "gaussian score"\n'
        'target_name = "normal distribution cdf"\n'
        'namespace = "vendor.quality"\n',
        encoding="utf-8",
    )

    exit_code = main(
        [
            "resolve-word",
            "gaussian score",
            "--json",
            "--path",
            str(tmp_path / "cleartext.packages.toml"),
        ]
    )

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["ok"] is True
    assert payload["resolution"]["step"] == "third_party"
    assert payload["resolution"]["source_kind"] == "dictionary"
    assert payload["resolution"]["target_name"] == "normal distribution cdf"
    assert payload["resolution"]["target_namespace"] == "vendor.quality"


def test_cli_resolve_word_json_errors_on_ambiguous_dictionary_entry(
    tmp_path: Path, capsys
) -> None:
    (tmp_path / "cleartext.packages.toml").write_text(
        'schema_version = "1"\n'
        "\n"
        "[resolver]\n"
        'precedence = ["local", "explicit_namespace", "project_dictionary", "third_party", "first_party", "core_stdlib"]\n'
        'ambiguity_policy = "error"\n'
        'undefined_policy = "error"\n'
        "\n"
        "[project_dictionary]\n"
        'path = "dictionaries/project.toml"\n',
        encoding="utf-8",
    )
    dictionary_dir = tmp_path / "dictionaries"
    dictionary_dir.mkdir(parents=True, exist_ok=True)
    (dictionary_dir / "project.toml").write_text(
        "[[entry]]\n"
        'source_name = "quality score"\n'
        'target_name = "normal distribution cdf"\n'
        'namespace = "vendor.a"\n'
        "\n"
        "[[entry]]\n"
        'source_name = "quality score"\n'
        'target_name = "mean of csv column"\n'
        'namespace = "vendor.b"\n',
        encoding="utf-8",
    )

    exit_code = main(
        [
            "resolve-word",
            "quality score",
            "--json",
            "--path",
            str(tmp_path / "cleartext.packages.toml"),
        ]
    )

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 1
    assert payload["ok"] is False
    assert payload["error"]["code"] == "CTP1102"
    assert payload["error"]["suggestions"] == [
        "vendor.a::quality score",
        "vendor.b::quality score",
    ]


def test_cli_resolve_word_json_errors_on_unknown_namespace_word_with_suggestions(
    tmp_path: Path, capsys
) -> None:
    (tmp_path / "cleartext.packages.toml").write_text(
        'schema_version = "1"\n'
        "\n"
        "[resolver]\n"
        'precedence = ["local", "explicit_namespace", "project_dictionary", "third_party", "first_party", "core_stdlib"]\n'
        'ambiguity_policy = "error"\n'
        'undefined_policy = "error"\n'
        "\n"
        "[[dictionary]]\n"
        'name = "vendor_terms"\n'
        'namespace = "vendor.quality"\n'
        'kind = "third_party"\n'
        'path = "dictionaries/vendor_terms.toml"\n',
        encoding="utf-8",
    )
    dictionary_dir = tmp_path / "dictionaries"
    dictionary_dir.mkdir(parents=True, exist_ok=True)
    (dictionary_dir / "vendor_terms.toml").write_text(
        "[[entry]]\n"
        'source_name = "gaussian score"\n'
        'target_name = "normal distribution cdf"\n'
        'namespace = "vendor.quality"\n',
        encoding="utf-8",
    )

    exit_code = main(
        [
            "resolve-word",
            "vendor.unknown::gaussian score",
            "--json",
            "--path",
            str(tmp_path / "cleartext.packages.toml"),
        ]
    )

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 1
    assert payload["ok"] is False
    assert payload["error"]["code"] == "CTP1104"
    assert "vendor.quality::gaussian score" in payload["error"]["suggestions"]


def test_cli_resolve_word_json_errors_on_undefined_word(capsys) -> None:
    exit_code = main(["resolve-word", "definitely missing phrase", "--json"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 1
    assert payload["ok"] is False
    assert payload["error"]["code"] == "CTP1103"
    assert payload["error"]["suggestions"] == []


def test_cli_readability_plain_output(capsys) -> None:
    exit_code = main(["readability", "examples/foundations/hello.ct"])

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "Readability profile for examples/foundations/hello.ct:" in output
    assert "- level:" in output
    assert "- score:" in output
    assert "cleartext.core@1.0.0" in output


def test_cli_readability_json_output(capsys) -> None:
    exit_code = main(["readability", "examples/foundations/hello.ct", "--json"])

    output = capsys.readouterr().out
    payload = json.loads(output)
    assert exit_code == 0
    assert payload["schema_version"] == "1"
    assert payload["command"] == "readability"
    assert payload["compat"] == "readability_json_v1"
    assert payload["ok"] is True
    assert payload["readability"]["score"] >= 1
    assert payload["readability"]["grade_band"] in {
        "Grade 6-8",
        "Grade 9-10",
        "Grade 11-12",
        "Post-secondary",
    }
    assert any(
        item["library_id"] == "cleartext.core@1.0.0"
        for item in payload["readability"]["library_profiles"]
    )
    assert payload["readability"]["assumed_knowledge"]


def test_cli_libraries_json_error_output(monkeypatch, capsys) -> None:
    class _FakeError:
        library_name = "broken"
        schema_path = Path("broken.toml")
        message = "invalid contract"

    monkeypatch.setattr("cleartext.cli.list_library_load_errors", lambda: [_FakeError()])

    exit_code = main(["libraries", "--json"])

    output = capsys.readouterr().out
    payload = json.loads(output)
    assert exit_code == 1
    assert payload["schema_version"] == "1"
    assert payload["command"] == "libraries"
    assert payload["compat"] == "libraries_json_v1"
    assert payload["warnings"] == []
    assert payload["summary"]["schema_error_count"] == 1
    assert len(payload["summary"]["registry_fingerprint"]) == 64
    assert payload["schema_load_errors"][0]["library_name"] == "broken"


def test_cli_libraries_check_deps_plain_output(monkeypatch, capsys) -> None:
    class _Status:
        def __init__(
            self,
            library_name: str,
            library_id: str,
            requires: tuple[str, ...],
            missing: tuple[str, ...],
        ):
            self.library_name = library_name
            self.library_id = library_id
            self.requires = requires
            self.missing = missing

    monkeypatch.setattr(
        "cleartext.cli.inspect_library_dependencies",
        lambda: [
            _Status("scientific", "cleartext.scientific@0.2.0", ("numpy", "pandas"), ("pandas",)),
            _Status("stdlib", "cleartext.stdlib@0.2.0", (), ()),
        ],
    )

    exit_code = main(["libraries", "--check-deps"])

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "Dependency checks:" in output
    assert "- scientific (cleartext.scientific@0.2.0): missing pandas" in output
    assert "- stdlib (cleartext.stdlib@0.2.0): ok" in output


def test_cli_libraries_check_deps_json_output(monkeypatch, capsys) -> None:
    class _Status:
        def __init__(
            self,
            library_name: str,
            library_id: str,
            requires: tuple[str, ...],
            missing: tuple[str, ...],
        ):
            self.library_name = library_name
            self.library_id = library_id
            self.requires = requires
            self.missing = missing

    monkeypatch.setattr(
        "cleartext.cli.inspect_library_dependencies",
        lambda: [
            _Status("scientific", "cleartext.scientific@0.2.0", ("numpy", "pandas"), ("pandas",)),
            _Status("stdlib", "cleartext.stdlib@0.2.0", (), ()),
        ],
    )

    exit_code = main(["libraries", "--check-deps", "--json"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["command"] == "libraries"
    assert payload["dependency_checks"][0]["library_name"] == "scientific"
    assert payload["dependency_checks"][0]["missing"] == ["pandas"]
    assert payload["summary"]["missing_dependency_count"] == 1
    assert payload["summary"]["libraries_with_missing_dependencies"] == 1


def test_cli_search_functions_plain_output(capsys) -> None:
    exit_code = main(["search-functions", "json field"])

    output = capsys.readouterr().out
    assert exit_code == 0
    assert 'Search results for "json field":' in output
    assert "parse json field (cleartext.stdlib@0.2.0) -> stdlib.parse_json_field" in output
    assert "aliases: json field, read json field" in output


def test_cli_search_functions_json_output(capsys) -> None:
    exit_code = main(["search-functions", "json field", "--json"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["schema_version"] == "1"
    assert payload["command"] == "search-functions"
    assert payload["compat"] == "search_functions_json_v1"
    assert payload["ok"] is True
    assert payload["summary"]["result_count"] >= 1
    assert len(payload["summary"]["registry_fingerprint"]) == 64
    first = payload["results"][0]
    assert first["source_name"] == "parse json field"
    assert first["aliases"] == ["json field", "read json field"]
    assert first["category"] == "data parsing"
    assert "json decoding" in first["concepts"]
    assert "json" in first["keywords"]
    assert first["examples"]
    assert first["symbol_name"] == "stdlib.parse_json_field"
    assert "matched_fields" in first
    assert payload["schema_load_errors"] == []


def test_cli_search_functions_matches_keywords_and_category(capsys) -> None:
    exit_code = main(["search-functions", "data parsing", "--json"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["results"]
    top = payload["results"][0]
    assert top["source_name"] == "parse json field"
    assert "category_exact" in top["matched_fields"] or "category" in top["matched_fields"]

    keyword_exit = main(["search-functions", "extract", "--json"])
    keyword_payload = json.loads(capsys.readouterr().out)
    assert keyword_exit == 0
    assert keyword_payload["results"]
    keyword_top = keyword_payload["results"][0]
    assert keyword_top["source_name"] == "parse json field"
    assert "keyword" in ",".join(keyword_top["matched_fields"]) or "token_coverage" in keyword_top[
        "matched_fields"
    ]


def test_cli_search_functions_matches_concepts(capsys) -> None:
    exit_code = main(["search-functions", "field extraction", "--json"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["results"]
    top = payload["results"][0]
    assert top["source_name"] == "parse json field"
    assert "concept_exact" in top["matched_fields"] or "concept" in top["matched_fields"]


def test_cli_search_functions_json_error_output(monkeypatch, capsys) -> None:
    class _FakeError:
        library_name = "broken"
        schema_path = Path("broken.toml")
        message = "invalid contract"

    monkeypatch.setattr("cleartext.cli.list_library_load_errors", lambda: [_FakeError()])

    exit_code = main(["search-functions", "json field", "--json"])
    payload = json.loads(capsys.readouterr().out)

    assert exit_code == 1
    assert payload["schema_version"] == "1"
    assert payload["command"] == "search-functions"
    assert payload["compat"] == "search_functions_json_v1"
    assert payload["summary"]["schema_error_count"] == 1
    assert payload["schema_load_errors"][0]["library_name"] == "broken"


def test_cli_search_functions_library_filter_plain_output(capsys) -> None:
    exit_code = main(["search-functions", "json field", "--library", "stdlib"])

    output = capsys.readouterr().out
    assert exit_code == 0
    assert 'Search results for "json field" in libraries: stdlib' in output
    assert "parse json field (cleartext.stdlib@0.2.0) -> stdlib.parse_json_field" in output


def test_cli_search_functions_library_filter_json_output(capsys) -> None:
    exit_code = main(
        [
            "search-functions",
            "json field",
            "--library",
            "cleartext.stdlib@0.2.0",
            "--json",
        ]
    )

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["library_filters"] == ["cleartext.stdlib@0.2.0"]
    assert payload["results"]
    assert all(item["library_name"] == "stdlib" for item in payload["results"])


def test_cli_search_functions_library_filter_no_results(capsys) -> None:
    exit_code = main(["search-functions", "json field", "--library", "math"])

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "Search results for \"json field\" in libraries: math" in output
    assert "- none" in output


def test_cli_search_functions_field_filter_symbol_only(capsys) -> None:
    exit_code = main(["search-functions", "parse_json_field", "--in", "symbol", "--json"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["search_fields"] == ["symbol"]
    assert payload["results"]
    top = payload["results"][0]
    assert top["source_name"] == "parse json field"
    assert "symbol_name" in top["matched_fields"] or "symbol_exact" in top["matched_fields"]


def test_cli_search_functions_field_filter_keyword_only(capsys) -> None:
    exit_code = main(["search-functions", "extract", "--in", "keyword", "--json"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["search_fields"] == ["keyword"]
    assert payload["results"]
    top = payload["results"][0]
    assert top["source_name"] == "parse json field"
    assert "keyword" in ",".join(top["matched_fields"]) or "token_coverage" in top[
        "matched_fields"
    ]


def test_cli_search_functions_field_filter_excludes_other_matches(capsys) -> None:
    exit_code = main(["search-functions", "read json field", "--in", "symbol", "--json"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["search_fields"] == ["symbol"]
    assert payload["results"] == []


def test_cli_search_functions_strict_plain_no_results(capsys) -> None:
    exit_code = main(["search-functions", "not-a-real-function", "--strict"])

    captured = capsys.readouterr()
    assert exit_code == 2
    assert 'Search results for "not-a-real-function":' in captured.out
    assert "- none" in captured.out
    assert "No search results (strict mode)." in captured.err


def test_cli_search_functions_strict_json_no_results(capsys) -> None:
    exit_code = main(["search-functions", "not-a-real-function", "--strict", "--json"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 2
    assert payload["command"] == "search-functions"
    assert payload["ok"] is False
    assert payload["strict"] is True
    assert payload["results"] == []
    assert payload["error"]["code"] == "CTS0001"


def test_cli_vocabulary_plain_output_grouped_by_category(capsys) -> None:
    exit_code = main(["vocabulary"])

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "Vocabulary grouped by category:" in output
    assert "- data parsing:" in output
    assert "parse json field (cleartext.stdlib@0.2.0) -> stdlib.parse_json_field" in output
    assert "aliases: json field, read json field" in output


def test_cli_vocabulary_json_output_grouped_by_concept(capsys) -> None:
    exit_code = main(["vocabulary", "--group-by", "concept", "--json"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["schema_version"] == "1"
    assert payload["command"] == "vocabulary"
    assert payload["compat"] == "vocabulary_json_v1"
    assert payload["ok"] is True
    assert payload["group_by"] == "concept"
    assert payload["summary"]["group_count"] >= 1
    assert payload["summary"]["function_count"] >= 1
    assert len(payload["summary"]["registry_fingerprint"]) == 64
    concept_group = next(
        group for group in payload["groups"] if group["group"] == "field extraction"
    )
    entry = next(
        function
        for function in concept_group["functions"]
        if function["source_name"] == "parse json field"
    )
    assert entry["symbol_name"] == "stdlib.parse_json_field"
    assert entry["aliases"] == ["json field", "read json field"]
    assert payload["schema_load_errors"] == []


def test_cli_vocabulary_library_filter_no_results(capsys) -> None:
    exit_code = main(["vocabulary", "--library", "not-a-real-library"])

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "Vocabulary grouped by category in libraries: not-a-real-library" in output
    assert "- none" in output


def test_cli_vocabulary_json_error_output(monkeypatch, capsys) -> None:
    class _FakeError:
        library_name = "broken"
        schema_path = Path("broken.toml")
        message = "invalid contract"

    monkeypatch.setattr("cleartext.cli.list_library_load_errors", lambda: [_FakeError()])

    exit_code = main(["vocabulary", "--json"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 1
    assert payload["schema_version"] == "1"
    assert payload["command"] == "vocabulary"
    assert payload["compat"] == "vocabulary_json_v1"
    assert payload["summary"]["schema_error_count"] == 1
    assert payload["schema_load_errors"][0]["library_name"] == "broken"


def test_cli_vocabulary_markdown_stdout(capsys) -> None:
    exit_code = main(["vocabulary", "--markdown"])

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "# ClearText Vocabulary" in output
    assert "Grouped by category" in output
    assert "## data parsing" in output
    assert "`parse json field` -> `stdlib.parse_json_field`" in output


def test_cli_vocabulary_markdown_writes_file(tmp_path: Path, capsys) -> None:
    output_path = tmp_path / "vocabulary.md"

    exit_code = main(["vocabulary", "--markdown", "--output", str(output_path)])

    stdout_text = capsys.readouterr().out
    assert exit_code == 0
    assert f"Wrote {output_path}" in stdout_text
    text = output_path.read_text(encoding="utf-8")
    assert "# ClearText Vocabulary" in text
    assert "## data parsing" in text


def test_cli_vocabulary_rejects_json_markdown_combo(capsys) -> None:
    exit_code = main(["vocabulary", "--json", "--markdown"])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "`vocabulary` cannot use --json and --markdown together." in captured.err


def test_cli_vocabulary_rejects_output_without_markdown(capsys, tmp_path: Path) -> None:
    exit_code = main(["vocabulary", "--output", str(tmp_path / "vocabulary.md")])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "`vocabulary --output` requires --markdown." in captured.err


def test_cli_run_examples_plain_skips_missing_dependencies(
    monkeypatch, tmp_path: Path, capsys
) -> None:
    (tmp_path / "hello.ct").write_text(
        'using core.\nusing io.\n\nSet name to "Kris".\nShow name.\n',
        encoding="utf-8",
    )
    (tmp_path / "scientific.ct").write_text(
        "using core.\nusing io.\nusing scientific.\n\n"
        "Set value to normal distribution cdf using 0.\n"
        "Show value.\n",
        encoding="utf-8",
    )

    class _Status:
        def __init__(self, library_name: str, library_id: str, missing: tuple[str, ...]):
            self.library_name = library_name
            self.library_id = library_id
            self.requires = ()
            self.missing = missing

    monkeypatch.setattr(
        "cleartext.cli.inspect_library_dependencies",
        lambda: [_Status("scientific", "cleartext.scientific@0.2.0", ("pandas",))],
    )

    exit_code = main(["run-examples", str(tmp_path)])

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "Example run" in output
    assert "- PASS hello.ct" in output
    assert "- SKIP scientific.ct (missing deps: scientific: pandas)" in output
    assert "Summary: 1 passed, 1 skipped, 0 failed" in output


def test_cli_run_examples_json_strict_skips_exit_code(monkeypatch, tmp_path: Path, capsys) -> None:
    (tmp_path / "scientific.ct").write_text(
        "using core.\nusing io.\nusing scientific.\n\n"
        "Set value to normal distribution cdf using 0.\n"
        "Show value.\n",
        encoding="utf-8",
    )

    class _Status:
        def __init__(self, library_name: str, library_id: str, missing: tuple[str, ...]):
            self.library_name = library_name
            self.library_id = library_id
            self.requires = ()
            self.missing = missing

    monkeypatch.setattr(
        "cleartext.cli.inspect_library_dependencies",
        lambda: [_Status("scientific", "cleartext.scientific@0.2.0", ("pandas",))],
    )

    exit_code = main(["run-examples", str(tmp_path), "--json", "--strict-skips"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 2
    assert payload["command"] == "run-examples"
    assert payload["ok"] is False
    assert payload["summary"]["example_count"] == 1
    assert payload["summary"]["skipped_count"] == 1
    assert payload["results"][0]["status"] == "skipped"


def test_cli_run_examples_reports_failures(tmp_path: Path, capsys) -> None:
    (tmp_path / "broken.ct").write_text("using core.\nusing io.\n\nShow total.\n", encoding="utf-8")

    exit_code = main(["run-examples", str(tmp_path), "--json"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 1
    assert payload["ok"] is False
    assert payload["summary"]["failed_count"] == 1
    assert payload["results"][0]["status"] == "failed"
    assert payload["results"][0]["error"]["code"] == "CT1002"


def test_cli_compile_json_errors(tmp_path: Path, capsys) -> None:
    valid = tmp_path / "valid.ct"
    valid.write_text(
        'using core.\nusing io.\n\nSet name to "Kris".\nShow name.\n',
        encoding="utf-8",
    )

    exit_code = main(["compile", str(valid), "--json-errors"])
    assert exit_code == 0
    assert capsys.readouterr().err == ""

    broken = tmp_path / "broken.ct"
    broken.write_text("using core.\nusing io.\n\nShow total.\n", encoding="utf-8")

    exit_code = main(["compile", str(broken), "--json-errors"])
    stderr_output = capsys.readouterr().err
    payload = json.loads(stderr_output)
    assert exit_code == 1
    assert payload["schema_version"] == "1"
    assert payload["command"] == "compile"
    assert payload["compat"] == "compile_json_v1"
    assert payload["ok"] is False
    assert payload["path"] == str(broken)
    assert payload["warnings"] == []
    assert payload["error"]["code"] == "CT1002"
    assert "possible_fixes" in payload["error"]
    assert payload["error"]["source_excerpt"]["line"] == 4
    assert payload["error"]["source_excerpt"]["line_text"] == "Show total."


def test_cli_compile_emit_ir_json_errors_success_stdout(tmp_path: Path, capsys) -> None:
    source_path = tmp_path / "hello.ct"
    source_path.write_text(
        'using core.\nusing io.\n\nSet name to "Kris".\nShow name.\n',
        encoding="utf-8",
    )

    exit_code = main(["compile", str(source_path), "--emit-ir", "--stdout", "--json-errors"])

    captured = capsys.readouterr()
    ir_payload = json.loads(captured.out)
    assert exit_code == 0
    assert captured.err == ""
    assert ir_payload["kind"] == "program"
    assert ir_payload["libraries"] == ["core", "io"]


def test_cli_compile_emit_ir_json_errors_failure_is_stderr_json(
    tmp_path: Path, capsys
) -> None:
    source_path = tmp_path / "broken.ct"
    source_path.write_text("using core.\nusing io.\n\nShow total.\n", encoding="utf-8")

    exit_code = main(["compile", str(source_path), "--emit-ir", "--json-errors"])

    captured = capsys.readouterr()
    payload = json.loads(captured.err)
    assert exit_code == 1
    assert captured.out == ""
    assert payload["schema_version"] == "1"
    assert payload["command"] == "compile"
    assert payload["compat"] == "compile_json_v1"
    assert payload["ok"] is False
    assert payload["path"] == str(source_path)
    assert payload["warnings"] == []
    assert payload["error"]["code"] == "CT1002"


def test_cli_exit_code_contract(tmp_path: Path, capsys) -> None:
    success = tmp_path / "success.ct"
    success.write_text(
        'using core.\nusing io.\n\nSet name to "Kris".\nShow name.\n',
        encoding="utf-8",
    )
    warning = tmp_path / "warning.ct"
    warning.write_text(
        'using core.\nusing io.\n\nSet name to "Kris".\nShow "done".\n',
        encoding="utf-8",
    )
    error = tmp_path / "error.ct"
    error.write_text("using core.\nusing io.\n\nShow total.\n", encoding="utf-8")

    assert main(["compile", str(success), "--stdout"]) == 0
    capsys.readouterr()
    assert main(["compile", str(error), "--json-errors"]) == 1
    capsys.readouterr()
    assert main(["compile", str(warning), "--strict-warnings"]) == 2
    capsys.readouterr()

    assert main(["validate", str(success)]) == 0
    capsys.readouterr()
    assert main(["validate", str(error), "--json-errors"]) == 1
    capsys.readouterr()
    assert main(["validate", str(warning), "--strict-warnings"]) == 2
    capsys.readouterr()


def test_cli_compile_json_success_stdout(tmp_path: Path, capsys) -> None:
    source_path = tmp_path / "hello.ct"
    source_path.write_text(
        'using core.\nusing io.\n\nSet name to "Kris".\nShow name.\n',
        encoding="utf-8",
    )

    exit_code = main(["compile", str(source_path), "--stdout", "--json"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["schema_version"] == "1"
    assert payload["command"] == "compile"
    assert payload["compat"] == "compile_json_v1"
    assert payload["warnings"] == []
    assert payload["ok"] is True
    assert payload["output_kind"] == "python"
    assert payload["stdout"] is True
    assert "print(name)" in payload["output"]
    assert payload["metadata"]["byte_count"] == len(payload["output"].encode("utf-8"))
    assert payload["metadata"]["line_count"] == _line_count(payload["output"])
    assert payload["metadata"]["sha256"] == hashlib.sha256(
        payload["output"].encode("utf-8")
    ).hexdigest()
    assert payload["summary"]["libraries"] == ["core", "io"]
    assert payload["summary"]["warning_count"] == 0
    assert payload["summary"]["source_line_count"] == _line_count(
        source_path.read_text(encoding="utf-8")
    )


def test_cli_compile_json_success_file(tmp_path: Path, capsys) -> None:
    source_path = tmp_path / "hello.ct"
    source_path.write_text(
        'using core.\nusing io.\n\nSet name to "Kris".\nShow name.\n',
        encoding="utf-8",
    )

    exit_code = main(["compile", str(source_path), "--json"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["schema_version"] == "1"
    assert payload["command"] == "compile"
    assert payload["compat"] == "compile_json_v1"
    assert payload["warnings"] == []
    assert payload["ok"] is True
    assert payload["output_kind"] == "python"
    assert payload["stdout"] is False
    assert payload["output_path"].endswith("hello.py")
    output_text = (tmp_path / "hello.py").read_text(encoding="utf-8")
    assert payload["metadata"]["byte_count"] == len(output_text.encode("utf-8"))
    assert payload["metadata"]["line_count"] == _line_count(output_text)
    assert payload["metadata"]["sha256"] == hashlib.sha256(
        output_text.encode("utf-8")
    ).hexdigest()
    assert payload["summary"]["libraries"] == ["core", "io"]
    assert payload["summary"]["warning_count"] == 0


def test_cli_compile_json_error_payload(tmp_path: Path, capsys) -> None:
    source_path = tmp_path / "broken.ct"
    source_path.write_text("using core.\nusing io.\n\nShow total.\n", encoding="utf-8")

    exit_code = main(["compile", str(source_path), "--json"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 1
    assert payload["schema_version"] == "1"
    assert payload["command"] == "compile"
    assert payload["compat"] == "compile_json_v1"
    assert payload["warnings"] == []
    assert payload["ok"] is False
    assert payload["error"]["code"] == "CT1002"
    assert "possible_fixes" in payload["error"]


def test_cli_emit_ir_stdout(tmp_path: Path, capsys) -> None:
    source_path = tmp_path / "hello.ct"
    source_path.write_text(
        'using core.\nusing io.\n\nSet name to "Kris".\nShow name.\n',
        encoding="utf-8",
    )

    exit_code = main(["compile", str(source_path), "--emit-ir", "--stdout"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["kind"] == "program"
    assert payload["libraries"] == ["core", "io"]
    first_statement = payload["statements"][0]
    assert first_statement["kind"] == "assign"
    assert first_statement["expression"]["resolved_type"] == "string"


def test_cli_emit_ir_json_success_stdout(tmp_path: Path, capsys) -> None:
    source_path = tmp_path / "hello.ct"
    source_path.write_text(
        'using core.\nusing io.\n\nSet name to "Kris".\nShow name.\n',
        encoding="utf-8",
    )

    exit_code = main(["compile", str(source_path), "--emit-ir", "--stdout", "--json"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["schema_version"] == "1"
    assert payload["command"] == "compile"
    assert payload["compat"] == "compile_json_v1"
    assert payload["warnings"] == []
    assert payload["ok"] is True
    assert payload["output_kind"] == "ir"
    assert payload["stdout"] is True
    ir_text = payload["output"]
    ir_payload = json.loads(ir_text)
    assert ir_payload["kind"] == "program"
    assert payload["metadata"]["byte_count"] == len(ir_text.encode("utf-8"))
    assert payload["metadata"]["line_count"] == _line_count(ir_text)
    assert payload["metadata"]["sha256"] == hashlib.sha256(ir_text.encode("utf-8")).hexdigest()
    assert payload["summary"]["libraries"] == ["core", "io"]
    assert payload["summary"]["warning_count"] == 0


def test_cli_emit_ir_writes_file(tmp_path: Path) -> None:
    source_path = tmp_path / "hello.ct"
    source_path.write_text(
        'using core.\nusing io.\n\nSet name to "Kris".\nShow name.\n',
        encoding="utf-8",
    )

    exit_code = main(["compile", str(source_path), "--emit-ir"])

    assert exit_code == 0
    ir_path = tmp_path / "hello.ir.json"
    payload = json.loads(ir_path.read_text(encoding="utf-8"))
    assert payload["kind"] == "program"
    assert payload["statements"][1]["kind"] == "show"


def test_cli_emit_ir_json_success_file(tmp_path: Path, capsys) -> None:
    source_path = tmp_path / "hello.ct"
    source_path.write_text(
        'using core.\nusing io.\n\nSet name to "Kris".\nShow name.\n',
        encoding="utf-8",
    )

    exit_code = main(["compile", str(source_path), "--emit-ir", "--json"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["schema_version"] == "1"
    assert payload["command"] == "compile"
    assert payload["compat"] == "compile_json_v1"
    assert payload["warnings"] == []
    assert payload["ok"] is True
    assert payload["output_kind"] == "ir"
    assert payload["stdout"] is False
    assert payload["output_path"].endswith("hello.ir.json")
    output_text = (tmp_path / "hello.ir.json").read_text(encoding="utf-8")
    assert payload["metadata"]["byte_count"] == len(output_text.encode("utf-8"))
    assert payload["metadata"]["line_count"] == _line_count(output_text)
    assert payload["metadata"]["sha256"] == hashlib.sha256(
        output_text.encode("utf-8")
    ).hexdigest()
    assert payload["summary"]["libraries"] == ["core", "io"]
    assert payload["summary"]["warning_count"] == 0


def test_cli_compile_json_reports_unused_library_warning(tmp_path: Path, capsys) -> None:
    source_path = tmp_path / "warn.ct"
    source_path.write_text(
        "using core.\nusing io.\nusing database.\n\nSet value to 1.\nShow value.\n",
        encoding="utf-8",
    )

    exit_code = main(["compile", str(source_path), "--json", "--stdout"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["warnings"]
    warning = payload["warnings"][0]
    assert warning["code"] == "CTW1001"
    assert warning["selector"] == "database"
    assert payload["summary"]["warning_count"] == 1


def test_cli_compile_json_reports_unused_variable_warning(tmp_path: Path, capsys) -> None:
    source_path = tmp_path / "warn_unused_var.ct"
    source_path.write_text(
        'using core.\nusing io.\n\nSet name to "Kris".\nShow "done".\n',
        encoding="utf-8",
    )

    exit_code = main(["compile", str(source_path), "--json", "--stdout"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["warnings"]
    warning = payload["warnings"][0]
    assert warning["code"] == "CTW1002"
    assert warning["selector"] == "name"
    assert payload["summary"]["warning_count"] == 1


def test_cli_compile_json_reports_unused_function_warning(tmp_path: Path, capsys) -> None:
    source_path = tmp_path / "warn_unused_fn.ct"
    source_path.write_text(
        "using core.\n"
        "using io.\n\n"
        "To helper:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        'Show "done".\n',
        encoding="utf-8",
    )

    exit_code = main(["compile", str(source_path), "--json", "--stdout"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["warnings"]
    warning_codes = {warning["code"] for warning in payload["warnings"]}
    assert "CTW1003" in warning_codes
    warning = next(w for w in payload["warnings"] if w["code"] == "CTW1003")
    assert warning["selector"] == "helper"
    assert payload["summary"]["warning_count"] >= 1


def test_cli_compile_json_reports_unused_parameter_warning(tmp_path: Path, capsys) -> None:
    source_path = tmp_path / "warn_unused_param.ct"
    source_path.write_text(
        "using core.\n"
        "using io.\n\n"
        "To greet:\n"
        "  expect name as string.\n"
        '  return "hi".\n\n'
        'Set output to greet using "Kris".\n'
        "Show output.\n",
        encoding="utf-8",
    )

    exit_code = main(["compile", str(source_path), "--json", "--stdout"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["warnings"]
    warning_codes = {warning["code"] for warning in payload["warnings"]}
    assert "CTW1004" in warning_codes
    warning = next(w for w in payload["warnings"] if w["code"] == "CTW1004")
    assert warning["selector"] == "greet.name"
    assert payload["summary"]["warning_count"] >= 1


def test_cli_compile_json_form_email_example_has_no_unused_email_warning(capsys) -> None:
    exit_code = main(["compile", "examples/interop/form_email.ct", "--json", "--stdout"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["ok"] is True
    assert payload["warnings"] == []
    assert "recipient = str('kris@example.com')" in payload["output"]
    assert "print(subject)" in payload["output"]
    assert "print(recipient)" in payload["output"]


def test_cli_compile_json_interop_math_example_imports_module(capsys) -> None:
    exit_code = main(["compile", "examples/interop/interop_math.ct", "--json", "--stdout"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["ok"] is True
    assert payload["warnings"] == []
    assert "from cleartext.runtime import *" in payload["output"]
    assert "math.sqrt" in payload["output"]
    assert "side = math.sqrt(area)" in payload["output"]
    assert "buckets = math.ceil(3.2)" in payload["output"]


def test_cli_generate_stub_stdout_for_math(capsys) -> None:
    exit_code = main(
        [
            "generate-stub",
            "--module",
            "math",
            "--name",
            "gen_math",
            "--stdout",
            "--max-functions",
            "5",
        ]
    )

    output = capsys.readouterr().out
    assert exit_code == 0
    assert 'name = "gen_math"' in output
    assert 'interop_module = "math"' in output
    assert "[[functions]]" in output


def test_cli_generate_stub_writes_file(tmp_path: Path) -> None:
    output_path = tmp_path / "gen_math.toml"

    exit_code = main(
        [
            "generate-stub",
            "--module",
            "math",
            "--name",
            "gen_math",
            "--output",
            str(output_path),
            "--max-functions",
            "3",
        ]
    )

    assert exit_code == 0
    text = output_path.read_text(encoding="utf-8")
    assert 'name = "gen_math"' in text
    assert 'interop_module = "math"' in text
    assert "[[functions]]" in text


def test_cli_generate_stub_unknown_parameters_default_to_unknown(
    monkeypatch, tmp_path: Path, capsys
) -> None:
    module_name = f"stubmod_{uuid.uuid4().hex}"
    module_path = tmp_path / f"{module_name}.py"
    module_path.write_text("def scale(value):\n    return value\n", encoding="utf-8")
    monkeypatch.syspath_prepend(str(tmp_path))

    exit_code = main(
        [
            "generate-stub",
            "--module",
            module_name,
            "--name",
            "gen_unknown",
            "--stdout",
            "--max-functions",
            "1",
        ]
    )

    output = capsys.readouterr().out
    assert exit_code == 0
    assert 'parameter_types = ["unknown"]' in output


def test_cli_generate_stub_unknown_parameters_can_fallback_to_number(
    monkeypatch, tmp_path: Path, capsys
) -> None:
    module_name = f"stubmod_{uuid.uuid4().hex}"
    module_path = tmp_path / f"{module_name}.py"
    module_path.write_text("def scale(value):\n    return value\n", encoding="utf-8")
    monkeypatch.syspath_prepend(str(tmp_path))

    exit_code = main(
        [
            "generate-stub",
            "--module",
            module_name,
            "--name",
            "gen_number",
            "--stdout",
            "--unknown-params-as",
            "number",
            "--max-functions",
            "1",
        ]
    )

    output = capsys.readouterr().out
    assert exit_code == 0
    assert 'parameter_types = ["number"]' in output


def test_cli_generate_stub_reports_skipped_callable_reasons(
    monkeypatch, tmp_path: Path, capsys
) -> None:
    module_name = f"stubmod_{uuid.uuid4().hex}"
    module_path = tmp_path / f"{module_name}.py"
    module_path.write_text(
        "def good(value: int) -> int:\n"
        "    return value\n\n"
        "def bad(*args):\n"
        "    return 1\n",
        encoding="utf-8",
    )
    monkeypatch.syspath_prepend(str(tmp_path))

    exit_code = main(
        [
            "generate-stub",
            "--module",
            module_name,
            "--name",
            "gen_reason",
            "--stdout",
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "[[functions]]" in captured.out
    assert "Skipped callables:" in captured.err
    assert "bad: varargs/kwargs are not supported" in captured.err


def test_cli_generate_stub_emits_keyword_only_python_expression_shim(
    monkeypatch, tmp_path: Path, capsys
) -> None:
    module_name = f"stubmod_{uuid.uuid4().hex}"
    module_path = tmp_path / f"{module_name}.py"
    module_path.write_text(
        "def measure(value: int, *, unit: str = 'ms') -> str:\n"
        "    return f\"{value}{unit}\"\n",
        encoding="utf-8",
    )
    monkeypatch.syspath_prepend(str(tmp_path))

    exit_code = main(
        [
            "generate-stub",
            "--module",
            module_name,
            "--name",
            "gen_kw",
            "--stdout",
        ]
    )

    output = capsys.readouterr().out
    assert exit_code == 0
    assert 'parameter_types = ["integer", "string"]' in output
    assert "required_parameter_count = 1" in output
    assert 'default_arguments = ["\'ms\'"]' in output
    assert f'python_expression = "{module_name}.measure({{arg0}}, unit={{arg1}})"' in output


def test_cli_generate_stub_skips_non_trailing_optional_defaults(
    monkeypatch, tmp_path: Path, capsys
) -> None:
    module_name = f"stubmod_{uuid.uuid4().hex}"
    module_path = tmp_path / f"{module_name}.py"
    module_path.write_text(
        "def odd(*, mode='fast', threshold):\n"
        "    return f\"{mode}:{threshold}\"\n",
        encoding="utf-8",
    )
    monkeypatch.syspath_prepend(str(tmp_path))

    exit_code = main(
        [
            "generate-stub",
            "--module",
            module_name,
            "--name",
            "gen_skip",
            "--stdout",
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "[[functions]]" not in captured.out
    assert "Skipped callables:" in captured.err
    assert "odd: required parameter appears after optional parameter" in captured.err


def test_cli_generate_stub_supports_optional_union_path_and_file_annotations(
    monkeypatch, tmp_path: Path, capsys
) -> None:
    module_name = f"stubmod_{uuid.uuid4().hex}"
    module_path = tmp_path / f"{module_name}.py"
    module_path.write_text(
        "from typing import IO\n"
        "from pathlib import Path\n"
        "import os\n\n"
        "def optional_int(value: int | None) -> int | None:\n"
        "    return value\n\n"
        "def union_number(value: int | float) -> float:\n"
        "    return float(value)\n\n"
        "def path_value(value: os.PathLike[str] | str) -> str:\n"
        "    return str(value)\n\n"
        "def file_value(value: IO[str]) -> int:\n"
        "    return 1\n\n"
        "def concrete_path(value: Path) -> str:\n"
        "    return str(value)\n",
        encoding="utf-8",
    )
    monkeypatch.syspath_prepend(str(tmp_path))

    exit_code = main(
        [
            "generate-stub",
            "--module",
            module_name,
            "--name",
            "gen_types",
            "--stdout",
        ]
    )

    output = capsys.readouterr().out
    assert exit_code == 0
    assert 'source_name = "optional int"' in output
    assert 'source_name = "union number"' in output
    assert 'source_name = "path value"' in output
    assert 'source_name = "file value"' in output
    assert 'source_name = "concrete path"' in output
    assert 'parameter_types = ["integer"]' in output
    assert 'parameter_types = ["number"]' in output
    assert output.count('parameter_types = ["string"]') >= 3


def test_cli_generate_stub_maps_custom_class_annotations_to_object(
    monkeypatch, tmp_path: Path, capsys
) -> None:
    module_name = f"stubmod_{uuid.uuid4().hex}"
    module_path = tmp_path / f"{module_name}.py"
    module_path.write_text(
        "class Payload:\n"
        "    pass\n\n"
        "def read_payload(value: Payload) -> Payload:\n"
        "    return value\n",
        encoding="utf-8",
    )
    monkeypatch.syspath_prepend(str(tmp_path))

    exit_code = main(
        [
            "generate-stub",
            "--module",
            module_name,
            "--name",
            "gen_object",
            "--stdout",
        ]
    )

    output = capsys.readouterr().out
    assert exit_code == 0
    assert 'parameter_types = ["object"]' in output
    assert 'return_type = "object"' in output


def test_cli_compile_strict_warnings_plain_fails_and_skips_output(
    tmp_path: Path, capsys
) -> None:
    source_path = tmp_path / "warn.ct"
    source_path.write_text(
        'using core.\nusing io.\n\nSet name to "Kris".\nShow "done".\n',
        encoding="utf-8",
    )

    exit_code = main(["compile", str(source_path), "--strict-warnings"])

    stderr_output = capsys.readouterr().err
    assert exit_code == 2
    assert "CTW1002" in stderr_output
    assert "Total warnings: 1" in stderr_output
    assert "Warnings treated as errors" in stderr_output
    assert not (tmp_path / "warn.py").exists()


def test_cli_compile_plain_warning_still_writes_output_and_exits_zero(
    tmp_path: Path, capsys
) -> None:
    source_path = tmp_path / "warn.ct"
    source_path.write_text(
        'using core.\nusing io.\n\nSet name to "Kris".\nShow "done".\n',
        encoding="utf-8",
    )

    exit_code = main(["compile", str(source_path)])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Wrote " in captured.out
    assert captured.err == ""
    assert (tmp_path / "warn.py").exists()


def test_cli_compile_json_strict_warnings_fails(tmp_path: Path, capsys) -> None:
    source_path = tmp_path / "warn.ct"
    source_path.write_text(
        'using core.\nusing io.\n\nSet name to "Kris".\nShow "done".\n',
        encoding="utf-8",
    )

    exit_code = main(["compile", str(source_path), "--json", "--strict-warnings"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 2
    assert payload["ok"] is False
    assert payload["error"]["code"] == "CTW0001"
    assert payload["warnings"]
    assert payload["warnings"][0]["code"] == "CTW1002"
    assert payload["summary"]["warning_count"] >= 1
    assert payload["summary"]["libraries"] == ["core", "io"]
    assert not (tmp_path / "warn.py").exists()


def test_cli_compile_json_errors_strict_warnings_fails_with_stderr_json(
    tmp_path: Path, capsys
) -> None:
    source_path = tmp_path / "warn.ct"
    source_path.write_text(
        'using core.\nusing io.\n\nSet name to "Kris".\nShow "done".\n',
        encoding="utf-8",
    )

    exit_code = main(["compile", str(source_path), "--json-errors", "--strict-warnings"])

    captured = capsys.readouterr()
    stdout_output = captured.out
    stderr_output = captured.err
    payload = json.loads(stderr_output)
    assert exit_code == 2
    assert stdout_output == ""
    assert payload["schema_version"] == "1"
    assert payload["command"] == "compile"
    assert payload["compat"] == "compile_json_v1"
    assert payload["ok"] is False
    assert payload["path"] == str(source_path)
    assert payload["error"]["code"] == "CTW0001"
    assert payload["warnings"]
    assert payload["warnings"][0]["code"] == "CTW1002"
    assert payload["summary"]["warning_count"] >= 1
    assert payload["summary"]["libraries"] == ["core", "io"]
    assert not (tmp_path / "warn.py").exists()


def test_cli_compile_json_errors_strict_warnings_success_writes_output(
    tmp_path: Path, capsys
) -> None:
    source_path = tmp_path / "clean.ct"
    source_path.write_text(
        'using core.\nusing io.\n\nSet name to "Kris".\nShow name.\n',
        encoding="utf-8",
    )

    exit_code = main(["compile", str(source_path), "--json-errors", "--strict-warnings"])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.err == ""
    assert (tmp_path / "clean.py").exists()


def test_cli_compile_stdout_json_errors_strict_warnings_success_prints_output(
    tmp_path: Path, capsys
) -> None:
    source_path = tmp_path / "clean.ct"
    source_path.write_text(
        'using core.\nusing io.\n\nSet name to "Kris".\nShow name.\n',
        encoding="utf-8",
    )

    exit_code = main(
        [
            "compile",
            str(source_path),
            "--stdout",
            "--json-errors",
            "--strict-warnings",
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.err == ""
    assert "name = 'Kris'" in captured.out
    assert not (tmp_path / "clean.py").exists()


def test_cli_validate_success_plain_and_json(tmp_path: Path, capsys) -> None:
    source_path = tmp_path / "valid.ct"
    source_path.write_text(
        'using core.\nusing io.\n\nSet name to "Kris".\nShow name.\n',
        encoding="utf-8",
    )

    exit_code = main(["validate", str(source_path)])
    plain_output = capsys.readouterr().out
    assert exit_code == 0
    assert "Validated" in plain_output

    exit_code = main(["validate", str(source_path), "--json"])
    json_output = capsys.readouterr().out
    payload = json.loads(json_output)
    assert exit_code == 0
    assert payload["schema_version"] == "1"
    assert payload["command"] == "validate"
    assert payload["compat"] == "validate_json_v1"
    assert payload["warnings"] == []
    assert payload["ok"] is True
    assert payload["path"] == str(source_path)
    assert payload["summary"]["libraries"] == ["core", "io"]
    assert payload["summary"]["resolved_libraries"] == [
        {
            "selector": "core",
            "resolved_name": "core",
            "namespace": "cleartext.core",
            "version": "1.0.0",
        },
        {
            "selector": "io",
            "resolved_name": "io",
            "namespace": "cleartext.io",
            "version": "1.0.0",
        },
    ]
    source_text = source_path.read_text(encoding="utf-8")
    assert payload["summary"]["source_sha256"] == hashlib.sha256(
        source_text.encode("utf-8")
    ).hexdigest()
    assert payload["summary"]["source_byte_count"] == len(source_text.encode("utf-8"))
    assert payload["summary"]["source_line_count"] == _line_count(source_text)
    assert payload["summary"]["statement_count"] == 2
    assert payload["summary"]["function_count"] == 0
    assert payload["summary"]["expression_count"] == 2
    assert payload["summary"]["warning_count"] == 0
    assert len(payload["summary"]["ast_fingerprint"]) == 64
    assert len(payload["summary"]["ir_fingerprint"]) == 64


def test_cli_validate_json_fingerprints_are_stable(tmp_path: Path, capsys) -> None:
    source_path = tmp_path / "valid.ct"
    source_path.write_text(
        'using core.\nusing io.\n\nSet name to "Kris".\nShow name.\n',
        encoding="utf-8",
    )

    first_exit = main(["validate", str(source_path), "--json"])
    first_payload = json.loads(capsys.readouterr().out)
    second_exit = main(["validate", str(source_path), "--json"])
    second_payload = json.loads(capsys.readouterr().out)

    assert first_exit == 0
    assert second_exit == 0
    assert first_payload["schema_version"] == "1"
    assert first_payload["command"] == "validate"
    assert first_payload["compat"] == "validate_json_v1"
    assert first_payload["warnings"] == []
    assert second_payload["schema_version"] == "1"
    assert second_payload["command"] == "validate"
    assert second_payload["compat"] == "validate_json_v1"
    assert second_payload["warnings"] == []
    assert first_payload["summary"]["source_sha256"] == second_payload["summary"]["source_sha256"]
    assert (
        first_payload["summary"]["ast_fingerprint"]
        == second_payload["summary"]["ast_fingerprint"]
    )
    assert (
        first_payload["summary"]["ir_fingerprint"]
        == second_payload["summary"]["ir_fingerprint"]
    )


def test_cli_validate_json_error(tmp_path: Path, capsys) -> None:
    source_path = tmp_path / "broken.ct"
    source_path.write_text("using core.\nusing io.\n\nShow total.\n", encoding="utf-8")

    exit_code = main(["validate", str(source_path), "--json"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 1
    assert payload["schema_version"] == "1"
    assert payload["command"] == "validate"
    assert payload["compat"] == "validate_json_v1"
    assert payload["warnings"] == []
    assert payload["ok"] is False
    assert payload["error"]["code"] == "CT1002"
    assert "possible_fixes" in payload["error"]
    assert payload["error"]["source_excerpt"]["line"] == 4
    assert payload["error"]["source_excerpt"]["line_text"] == "Show total."
    assert "^^^^^" in payload["error"]["source_excerpt"]["caret"]


def test_cli_validate_json_errors(tmp_path: Path, capsys) -> None:
    valid = tmp_path / "valid.ct"
    valid.write_text(
        'using core.\nusing io.\n\nSet name to "Kris".\nShow name.\n',
        encoding="utf-8",
    )

    exit_code = main(["validate", str(valid), "--json-errors"])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.out == ""
    assert captured.err == ""

    broken = tmp_path / "broken.ct"
    broken.write_text("using core.\nusing io.\n\nShow total.\n", encoding="utf-8")

    exit_code = main(["validate", str(broken), "--json-errors"])
    captured = capsys.readouterr()
    payload = json.loads(captured.err)
    assert exit_code == 1
    assert captured.out == ""
    assert payload["schema_version"] == "1"
    assert payload["command"] == "validate"
    assert payload["compat"] == "validate_json_v1"
    assert payload["warnings"] == []
    assert payload["error"]["code"] == "CT1002"
    assert payload["error"]["source_excerpt"]["line"] == 4
    assert payload["error"]["source_excerpt"]["line_text"] == "Show total."


def test_cli_validate_json_reports_unused_library_warning(tmp_path: Path, capsys) -> None:
    source_path = tmp_path / "warn.ct"
    source_path.write_text(
        "using core.\nusing io.\nusing database.\n\nSet value to 1.\nShow value.\n",
        encoding="utf-8",
    )

    exit_code = main(["validate", str(source_path), "--json"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["warnings"]
    warning = payload["warnings"][0]
    assert warning["code"] == "CTW1001"
    assert warning["selector"] == "database"
    assert payload["summary"]["warning_count"] == 1


def test_cli_validate_json_reports_unused_variable_warning(tmp_path: Path, capsys) -> None:
    source_path = tmp_path / "warn_unused_var.ct"
    source_path.write_text(
        'using core.\nusing io.\n\nSet name to "Kris".\nShow "done".\n',
        encoding="utf-8",
    )

    exit_code = main(["validate", str(source_path), "--json"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["warnings"]
    warning = payload["warnings"][0]
    assert warning["code"] == "CTW1002"
    assert warning["selector"] == "name"
    assert payload["summary"]["warning_count"] == 1


def test_cli_validate_json_reports_unused_function_warning(tmp_path: Path, capsys) -> None:
    source_path = tmp_path / "warn_unused_fn.ct"
    source_path.write_text(
        "using core.\n"
        "using io.\n\n"
        "To helper:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        'Show "done".\n',
        encoding="utf-8",
    )

    exit_code = main(["validate", str(source_path), "--json"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["warnings"]
    warning_codes = {warning["code"] for warning in payload["warnings"]}
    assert "CTW1003" in warning_codes
    warning = next(w for w in payload["warnings"] if w["code"] == "CTW1003")
    assert warning["selector"] == "helper"
    assert payload["summary"]["warning_count"] >= 1


def test_cli_validate_json_reports_unused_parameter_warning(tmp_path: Path, capsys) -> None:
    source_path = tmp_path / "warn_unused_param.ct"
    source_path.write_text(
        "using core.\n"
        "using io.\n\n"
        "To greet:\n"
        "  expect name as string.\n"
        '  return "hi".\n\n'
        'Set output to greet using "Kris".\n'
        "Show output.\n",
        encoding="utf-8",
    )

    exit_code = main(["validate", str(source_path), "--json"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["warnings"]
    warning_codes = {warning["code"] for warning in payload["warnings"]}
    assert "CTW1004" in warning_codes
    warning = next(w for w in payload["warnings"] if w["code"] == "CTW1004")
    assert warning["selector"] == "greet.name"
    assert payload["summary"]["warning_count"] >= 1


def test_cli_validate_strict_warnings_plain_fails(tmp_path: Path, capsys) -> None:
    source_path = tmp_path / "warn.ct"
    source_path.write_text(
        'using core.\nusing io.\n\nSet name to "Kris".\nShow "done".\n',
        encoding="utf-8",
    )

    exit_code = main(["validate", str(source_path), "--strict-warnings"])

    stderr_output = capsys.readouterr().err
    assert exit_code == 2
    assert "CTW1002" in stderr_output
    assert "Total warnings: 1" in stderr_output
    assert "Warnings treated as errors" in stderr_output


def test_cli_validate_plain_warning_still_exits_zero_and_prints_validated(
    tmp_path: Path, capsys
) -> None:
    source_path = tmp_path / "warn.ct"
    source_path.write_text(
        'using core.\nusing io.\n\nSet name to "Kris".\nShow "done".\n',
        encoding="utf-8",
    )

    exit_code = main(["validate", str(source_path)])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Validated " in captured.out
    assert captured.err == ""


def test_cli_compile_strict_warnings_plain_lists_deterministic_multi_warning_order(
    tmp_path: Path, capsys
) -> None:
    source_path = tmp_path / "warn_many.ct"
    source_path.write_text(
        "using core.\n"
        "using io.\n"
        "using database.\n\n"
        "To helper:\n"
        "  expect value as number.\n"
        "  return 1.\n\n"
        'Set name to "Kris".\n'
        'Show "done".\n',
        encoding="utf-8",
    )

    exit_code = main(["compile", str(source_path), "--strict-warnings"])

    stderr_output = capsys.readouterr().err
    assert exit_code == 2
    assert "Total warnings: 4" in stderr_output
    warning_lines = [
        line.strip()
        for line in stderr_output.splitlines()
        if line.startswith("CTW")
    ]
    assert warning_lines[0].startswith("CTW1001")
    assert warning_lines[1].startswith("CTW1003")
    assert warning_lines[2].startswith("CTW1004")
    assert warning_lines[3].startswith("CTW1002")
    assert "Warnings treated as errors" in stderr_output


def test_cli_validate_strict_warnings_plain_lists_deterministic_multi_warning_order(
    tmp_path: Path, capsys
) -> None:
    source_path = tmp_path / "warn_many.ct"
    source_path.write_text(
        "using core.\n"
        "using io.\n"
        "using database.\n\n"
        "To helper:\n"
        "  expect value as number.\n"
        "  return 1.\n\n"
        'Set name to "Kris".\n'
        'Show "done".\n',
        encoding="utf-8",
    )

    exit_code = main(["validate", str(source_path), "--strict-warnings"])

    stderr_output = capsys.readouterr().err
    assert exit_code == 2
    assert "Total warnings: 4" in stderr_output
    warning_lines = [
        line.strip()
        for line in stderr_output.splitlines()
        if line.startswith("CTW")
    ]
    assert warning_lines[0].startswith("CTW1001")
    assert warning_lines[1].startswith("CTW1003")
    assert warning_lines[2].startswith("CTW1004")
    assert warning_lines[3].startswith("CTW1002")
    assert "Warnings treated as errors" in stderr_output


def test_cli_validate_json_strict_warnings_fails(tmp_path: Path, capsys) -> None:
    source_path = tmp_path / "warn.ct"
    source_path.write_text(
        'using core.\nusing io.\n\nSet name to "Kris".\nShow "done".\n',
        encoding="utf-8",
    )

    exit_code = main(["validate", str(source_path), "--json", "--strict-warnings"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 2
    assert payload["ok"] is False
    assert payload["error"]["code"] == "CTW0001"
    assert payload["warnings"]
    assert payload["warnings"][0]["code"] == "CTW1002"
    assert payload["summary"]["warning_count"] >= 1
    assert payload["summary"]["libraries"] == ["core", "io"]


def test_cli_validate_json_errors_strict_warnings_fails_with_stderr_json(
    tmp_path: Path, capsys
) -> None:
    source_path = tmp_path / "warn.ct"
    source_path.write_text(
        'using core.\nusing io.\n\nSet name to "Kris".\nShow "done".\n',
        encoding="utf-8",
    )

    exit_code = main(["validate", str(source_path), "--json-errors", "--strict-warnings"])

    captured = capsys.readouterr()
    payload = json.loads(captured.err)
    assert exit_code == 2
    assert captured.out == ""
    assert payload["schema_version"] == "1"
    assert payload["command"] == "validate"
    assert payload["compat"] == "validate_json_v1"
    assert payload["ok"] is False
    assert payload["path"] == str(source_path)
    assert payload["error"]["code"] == "CTW0001"
    assert payload["warnings"]
    assert payload["warnings"][0]["code"] == "CTW1002"
    assert payload["summary"]["warning_count"] >= 1


def test_cli_validate_json_errors_strict_warnings_success_is_silent(
    tmp_path: Path, capsys
) -> None:
    source_path = tmp_path / "clean.ct"
    source_path.write_text(
        'using core.\nusing io.\n\nSet name to "Kris".\nShow name.\n',
        encoding="utf-8",
    )

    exit_code = main(["validate", str(source_path), "--json-errors", "--strict-warnings"])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.out == ""
    assert captured.err == ""


def test_cli_validate_check_deps_json_reports_missing_dependency(
    monkeypatch, tmp_path: Path, capsys
) -> None:
    source_path = tmp_path / "uses_scientific.ct"
    source_path.write_text(
        "using core.\n"
        "using io.\n"
        "using scientific.\n\n"
        "Set value to normal distribution cdf using 0.\n"
        "Show value.\n",
        encoding="utf-8",
    )

    class _Status:
        def __init__(self, library_name: str, library_id: str, missing: tuple[str, ...]):
            self.library_name = library_name
            self.library_id = library_id
            self.requires = ()
            self.missing = missing

    monkeypatch.setattr(
        "cleartext.cli.inspect_library_dependencies",
        lambda: [_Status("scientific", "cleartext.scientific@0.2.0", ("pandas",))],
    )

    exit_code = main(["validate", str(source_path), "--json", "--check-deps"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["command"] == "validate"
    assert payload["ok"] is True
    assert payload["dependency_issues"]
    issue = payload["dependency_issues"][0]
    assert issue["selector"] == "scientific"
    assert issue["library_id"] == "cleartext.scientific@0.2.0"
    assert issue["missing"] == ["pandas"]
    assert payload["summary"]["dependency_issue_count"] == 1


def test_cli_validate_check_deps_strict_warnings_json_fails(
    monkeypatch, tmp_path: Path, capsys
) -> None:
    source_path = tmp_path / "uses_scientific.ct"
    source_path.write_text(
        "using core.\n"
        "using io.\n"
        "using scientific.\n\n"
        "Set value to normal distribution cdf using 0.\n"
        "Show value.\n",
        encoding="utf-8",
    )

    class _Status:
        def __init__(self, library_name: str, library_id: str, missing: tuple[str, ...]):
            self.library_name = library_name
            self.library_id = library_id
            self.requires = ()
            self.missing = missing

    monkeypatch.setattr(
        "cleartext.cli.inspect_library_dependencies",
        lambda: [_Status("scientific", "cleartext.scientific@0.2.0", ("pandas",))],
    )

    exit_code = main(
        ["validate", str(source_path), "--json", "--check-deps", "--strict-warnings"]
    )

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 2
    assert payload["ok"] is False
    assert payload["error"]["code"] == "CTW0001"
    assert payload["dependency_issues"][0]["missing"] == ["pandas"]
    assert payload["summary"]["dependency_issue_count"] == 1


def test_cli_validate_check_deps_plain_reports_stderr(monkeypatch, tmp_path: Path, capsys) -> None:
    source_path = tmp_path / "uses_scientific.ct"
    source_path.write_text(
        "using core.\n"
        "using io.\n"
        "using scientific.\n\n"
        "Set value to normal distribution cdf using 0.\n"
        "Show value.\n",
        encoding="utf-8",
    )

    class _Status:
        def __init__(self, library_name: str, library_id: str, missing: tuple[str, ...]):
            self.library_name = library_name
            self.library_id = library_id
            self.requires = ()
            self.missing = missing

    monkeypatch.setattr(
        "cleartext.cli.inspect_library_dependencies",
        lambda: [_Status("scientific", "cleartext.scientific@0.2.0", ("pandas",))],
    )

    exit_code = main(["validate", str(source_path), "--check-deps"])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert f"Validated {source_path}" in captured.out
    assert "CTW2001 [scientific] Missing declared dependency modules: pandas" in captured.err


def test_cli_compile_json_errors_strict_warning_order_is_deterministic(
    tmp_path: Path, capsys
) -> None:
    source_path = tmp_path / "warn_order.ct"
    source_path.write_text(
        "using core.\n"
        "using io.\n"
        "using database.\n\n"
        "To helper:\n"
        "  expect value as number.\n"
        "  return 1.\n\n"
        'Set name to "Kris".\n'
        'Show "done".\n',
        encoding="utf-8",
    )

    first_exit = main(
        ["compile", str(source_path), "--json-errors", "--strict-warnings"]
    )
    first_payload = json.loads(capsys.readouterr().err)
    second_exit = main(
        ["compile", str(source_path), "--json-errors", "--strict-warnings"]
    )
    second_payload = json.loads(capsys.readouterr().err)

    assert first_exit == 2
    assert second_exit == 2
    first_codes = [warning["code"] for warning in first_payload["warnings"]]
    second_codes = [warning["code"] for warning in second_payload["warnings"]]
    assert first_codes == ["CTW1001", "CTW1003", "CTW1004", "CTW1002"]
    assert second_codes == first_codes
    first_lines = [warning["span"]["line"] for warning in first_payload["warnings"]]
    second_lines = [warning["span"]["line"] for warning in second_payload["warnings"]]
    assert first_lines == [3, 5, 6, 9]
    assert second_lines == first_lines


def test_cli_validate_json_errors_strict_warning_order_is_deterministic(
    tmp_path: Path, capsys
) -> None:
    source_path = tmp_path / "warn_order.ct"
    source_path.write_text(
        "using core.\n"
        "using io.\n"
        "using database.\n\n"
        "To helper:\n"
        "  expect value as number.\n"
        "  return 1.\n\n"
        'Set name to "Kris".\n'
        'Show "done".\n',
        encoding="utf-8",
    )

    first_exit = main(
        ["validate", str(source_path), "--json-errors", "--strict-warnings"]
    )
    first_payload = json.loads(capsys.readouterr().err)
    second_exit = main(
        ["validate", str(source_path), "--json-errors", "--strict-warnings"]
    )
    second_payload = json.loads(capsys.readouterr().err)

    assert first_exit == 2
    assert second_exit == 2
    first_codes = [warning["code"] for warning in first_payload["warnings"]]
    second_codes = [warning["code"] for warning in second_payload["warnings"]]
    assert first_codes == ["CTW1001", "CTW1003", "CTW1004", "CTW1002"]
    assert second_codes == first_codes
    first_lines = [warning["span"]["line"] for warning in first_payload["warnings"]]
    second_lines = [warning["span"]["line"] for warning in second_payload["warnings"]]
    assert first_lines == [3, 5, 6, 9]
    assert second_lines == first_lines


def test_cli_compile_emit_ir_strict_warnings_plain_fails_and_skips_ir_file(
    tmp_path: Path, capsys
) -> None:
    source_path = tmp_path / "warn_ir.ct"
    source_path.write_text(
        'using core.\nusing io.\n\nSet name to "Kris".\nShow "done".\n',
        encoding="utf-8",
    )

    exit_code = main(["compile", str(source_path), "--emit-ir", "--strict-warnings"])

    stderr_output = capsys.readouterr().err
    assert exit_code == 2
    assert "CTW1002" in stderr_output
    assert "Total warnings: 1" in stderr_output
    assert "Warnings treated as errors" in stderr_output
    assert not (tmp_path / "warn_ir.ir.json").exists()


def test_cli_compile_emit_ir_json_strict_warnings_fails(tmp_path: Path, capsys) -> None:
    source_path = tmp_path / "warn_ir.ct"
    source_path.write_text(
        'using core.\nusing io.\n\nSet name to "Kris".\nShow "done".\n',
        encoding="utf-8",
    )

    exit_code = main(
        ["compile", str(source_path), "--emit-ir", "--json", "--strict-warnings"]
    )

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 2
    assert payload["ok"] is False
    assert payload["error"]["code"] == "CTW0001"
    assert payload["warnings"]
    assert payload["warnings"][0]["code"] == "CTW1002"
    assert payload["summary"]["warning_count"] >= 1
    assert not (tmp_path / "warn_ir.ir.json").exists()


def test_cli_compile_emit_ir_json_errors_strict_warnings_fails_with_stderr_json(
    tmp_path: Path, capsys
) -> None:
    source_path = tmp_path / "warn_ir.ct"
    source_path.write_text(
        'using core.\nusing io.\n\nSet name to "Kris".\nShow "done".\n',
        encoding="utf-8",
    )

    exit_code = main(
        ["compile", str(source_path), "--emit-ir", "--json-errors", "--strict-warnings"]
    )

    captured = capsys.readouterr()
    payload = json.loads(captured.err)
    assert exit_code == 2
    assert captured.out == ""
    assert payload["schema_version"] == "1"
    assert payload["command"] == "compile"
    assert payload["compat"] == "compile_json_v1"
    assert payload["ok"] is False
    assert payload["path"] == str(source_path)
    assert payload["error"]["code"] == "CTW0001"
    assert payload["warnings"]
    assert payload["warnings"][0]["code"] == "CTW1002"
    assert payload["summary"]["warning_count"] >= 1
    assert not (tmp_path / "warn_ir.ir.json").exists()


def test_cli_compile_json_warning_order_is_deterministic(tmp_path: Path, capsys) -> None:
    source_path = tmp_path / "warn_order.ct"
    source_path.write_text(
        "using core.\n"
        "using io.\n"
        "using database.\n\n"
        "To helper:\n"
        "  expect value as number.\n"
        "  return 1.\n\n"
        'Set name to "Kris".\n'
        'Show "done".\n',
        encoding="utf-8",
    )

    first_exit = main(["compile", str(source_path), "--json", "--stdout"])
    first_payload = json.loads(capsys.readouterr().out)
    second_exit = main(["compile", str(source_path), "--json", "--stdout"])
    second_payload = json.loads(capsys.readouterr().out)

    assert first_exit == 0
    assert second_exit == 0
    first_codes = [warning["code"] for warning in first_payload["warnings"]]
    second_codes = [warning["code"] for warning in second_payload["warnings"]]
    assert first_codes == ["CTW1001", "CTW1003", "CTW1004", "CTW1002"]
    assert second_codes == first_codes
    first_lines = [warning["span"]["line"] for warning in first_payload["warnings"]]
    second_lines = [warning["span"]["line"] for warning in second_payload["warnings"]]
    assert first_lines == [3, 5, 6, 9]
    assert second_lines == first_lines


def test_cli_validate_json_warning_order_is_deterministic(tmp_path: Path, capsys) -> None:
    source_path = tmp_path / "warn_order.ct"
    source_path.write_text(
        "using core.\n"
        "using io.\n"
        "using database.\n\n"
        "To helper:\n"
        "  expect value as number.\n"
        "  return 1.\n\n"
        'Set name to "Kris".\n'
        'Show "done".\n',
        encoding="utf-8",
    )

    first_exit = main(["validate", str(source_path), "--json"])
    first_payload = json.loads(capsys.readouterr().out)
    second_exit = main(["validate", str(source_path), "--json"])
    second_payload = json.loads(capsys.readouterr().out)

    assert first_exit == 0
    assert second_exit == 0
    first_codes = [warning["code"] for warning in first_payload["warnings"]]
    second_codes = [warning["code"] for warning in second_payload["warnings"]]
    assert first_codes == ["CTW1001", "CTW1003", "CTW1004", "CTW1002"]
    assert second_codes == first_codes
    first_lines = [warning["span"]["line"] for warning in first_payload["warnings"]]
    second_lines = [warning["span"]["line"] for warning in second_payload["warnings"]]
    assert first_lines == [3, 5, 6, 9]
    assert second_lines == first_lines


def test_cli_compile_json_warning_payload_fields_are_precise(
    tmp_path: Path, capsys
) -> None:
    source_path = tmp_path / "warn_payload.ct"
    source_path.write_text(
        "using core.\n"
        "using io.\n"
        "using database.\n\n"
        "To helper:\n"
        "  expect value as number.\n"
        "  return 1.\n\n"
        'Set name to "Kris".\n'
        'Show "done".\n',
        encoding="utf-8",
    )

    exit_code = main(["compile", str(source_path), "--json", "--stdout"])
    payload = json.loads(capsys.readouterr().out)

    assert exit_code == 0
    warnings = payload["warnings"]
    assert [warning["code"] for warning in warnings] == [
        "CTW1001",
        "CTW1003",
        "CTW1004",
        "CTW1002",
    ]
    assert warnings[0]["selector"] == "database"
    assert warnings[0]["span"]["line"] == 3
    assert warnings[1]["selector"] == "helper"
    assert warnings[1]["span"]["line"] == 5
    assert warnings[2]["selector"] == "helper.value"
    assert warnings[2]["span"]["line"] == 6
    assert warnings[3]["selector"] == "name"
    assert warnings[3]["span"]["line"] == 9
    assert all(warning["span"]["column"] >= 1 for warning in warnings)
    assert all(warning["span"]["length"] >= 1 for warning in warnings)


def test_cli_validate_json_warning_payload_fields_are_precise(
    tmp_path: Path, capsys
) -> None:
    source_path = tmp_path / "warn_payload.ct"
    source_path.write_text(
        "using core.\n"
        "using io.\n"
        "using database.\n\n"
        "To helper:\n"
        "  expect value as number.\n"
        "  return 1.\n\n"
        'Set name to "Kris".\n'
        'Show "done".\n',
        encoding="utf-8",
    )

    exit_code = main(["validate", str(source_path), "--json"])
    payload = json.loads(capsys.readouterr().out)

    assert exit_code == 0
    warnings = payload["warnings"]
    assert [warning["code"] for warning in warnings] == [
        "CTW1001",
        "CTW1003",
        "CTW1004",
        "CTW1002",
    ]
    assert warnings[0]["selector"] == "database"
    assert warnings[0]["span"]["line"] == 3
    assert warnings[1]["selector"] == "helper"
    assert warnings[1]["span"]["line"] == 5
    assert warnings[2]["selector"] == "helper.value"
    assert warnings[2]["span"]["line"] == 6
    assert warnings[3]["selector"] == "name"
    assert warnings[3]["span"]["line"] == 9
    assert all(warning["span"]["column"] >= 1 for warning in warnings)
    assert all(warning["span"]["length"] >= 1 for warning in warnings)


@pytest.mark.parametrize(
    "example_name",
    [
        "interop/stdlib_filesystem_walk.ct",
        "interop/stdlib_fetch_and_parse.ct",
        "interop/stdlib_csv_parse.ct",
        "interop/scientific_quality_analysis.ct",
        "interop/nicegui_quality_dashboard.ct",
        "interop/p5_3d_box.ct",
        "showcases/factory_quality_dashboard.ct",
        "literals/optional_defaults_and_named_args.ct",
        "literals/object_telemetry_flow.ct",
        "literals/object_batch_from_list.ct",
        "showcases/feature_showcase.ct",
        "interop/sqlite_quality_store.ct",
        "interop/plotly_quality_chart.ct",
        "interop/dashboard_table_chart_page.ct",
        "interop/artifact_metadata_probe.ct",
        "interop/pil_badge_image.ct",
        "interop/desktop_window_tk.ct",
        "interop/pyautogui_desktop_snapshot.ct",
        "interop/cadquery_bracket_model.ct",
        "interop/office_excel_com_report.ct",
        "interop/flask_quality_status_app.ct",
        "interop/flask_callback_route.ct",
        "interop/flask_serve_app.ct",
        "interop/flask_serve_modes.ct",
        "interop/fasthtml_status_app.ct",
        "interop/fasthtml_serve_app.ct",
        "interop/fasthtml_serve_modes.ct",
        "interop/audio_tone_and_midi.ct",
        "interop/audio_note_name_waveform.ct",
        "composition/punctuation_media_pipeline.ct",
        "interop/serial_microcontroller_probe.ct",
        "interop/serial_loopback_roundtrip.ct",
        "interop/serial_command_dry_run.ct",
        "interop/serial_capability_guard.ct",
        "interop/serial_policy_guard.ct",
        "interop/serial_trust_profile_guard.ct",
        "interop/serial_rate_limit_audit.ct",
        "interop/serial_policy_bundle_roundtrip.ct",
        "interop/serial_attestation_guard_allowed.ct",
        "interop/serial_attestation_guard_denied.ct",
        "interop/serial_permission_diagnostics.ct",
        "interop/qr_and_markdown_artifacts.ct",
    ],
)
def test_richer_examples_compile_and_validate(example_name: str, capsys) -> None:
    source_path = Path("examples") / example_name

    compile_exit = main(["compile", str(source_path), "--json", "--stdout"])
    compile_payload = json.loads(capsys.readouterr().out)
    assert compile_exit == 0
    assert compile_payload["ok"] is True

    validate_exit = main(["validate", str(source_path), "--json"])
    validate_payload = json.loads(capsys.readouterr().out)
    assert validate_exit == 0
    assert validate_payload["ok"] is True


def _collect_ir_node_ids(program: ir.IRProgram) -> list[str]:
    ids: list[str] = [program.node_id]

    def visit_statement(statement: ir.IRStatement) -> None:
        ids.append(statement.node_id)
        if isinstance(statement, ir.IRAssign):
            visit_expression(statement.expression)
            return
        if isinstance(statement, ir.IRShow):
            visit_expression(statement.expression)
            return
        if isinstance(statement, ir.IRReturn):
            visit_expression(statement.expression)
            return
        if isinstance(statement, ir.IRFunction):
            for parameter in statement.parameters:
                ids.append(parameter.node_id)
            for child in statement.body:
                visit_statement(child)
            return
        if isinstance(statement, ir.IRIf):
            visit_expression(statement.condition)
            for child in statement.then_body:
                visit_statement(child)
            for child in statement.otherwise_body:
                visit_statement(child)
            return
        if isinstance(statement, ir.IRRepeat):
            visit_expression(statement.collection)
            for child in statement.body:
                visit_statement(child)
            return
        if isinstance(statement, ir.IRTry):
            for child in statement.try_body:
                visit_statement(child)
            for child in statement.otherwise_body:
                visit_statement(child)
            return
        if isinstance(statement, ir.IRWith):
            visit_expression(statement.manager)
            for child in statement.body:
                visit_statement(child)
            return
        raise AssertionError(f"Unhandled IR statement: {statement!r}")

    def visit_expression(expression: ir.IRExpression) -> None:
        ids.append(expression.node_id)
        if isinstance(expression, ir.IRBinary):
            visit_expression(expression.left)
            visit_expression(expression.right)
            return
        if isinstance(expression, ir.IRCall):
            for argument in expression.arguments:
                visit_expression(argument)
            return
        if isinstance(expression, ir.IRPropertyAccess):
            visit_expression(expression.collection)
            return
        if isinstance(expression, ir.IRMethodCall):
            visit_expression(expression.collection)
            for argument in expression.arguments:
                visit_expression(argument)
            return
        if isinstance(
            expression,
            (
                ir.IRString,
                ir.IRInteger,
                ir.IRFloat,
                ir.IRBoolean,
                ir.IRReference,
                ir.IRFunctionReference,
                ir.IRMap,
                ir.IRMapAccess,
                ir.IRList,
            ),
        ):
            if isinstance(expression, ir.IRList):
                for item in expression.items:
                    visit_expression(item)
            if isinstance(expression, ir.IRMap):
                for _, item in expression.entries:
                    visit_expression(item)
            if isinstance(expression, ir.IRMapAccess):
                visit_expression(expression.collection)
            return
        raise AssertionError(f"Unhandled IR expression: {expression!r}")

    for statement in program.statements:
        visit_statement(statement)
    return ids


def _line_count(text: str) -> int:
    return 0 if not text else text.count("\n") + (0 if text.endswith("\n") else 1)


def test_compiles_repeat_while_break_continue_runtime() -> None:
    python = compile_source(
        "using core.\n\n"
        "To sum_to_break:\n"
        "  expect n as integer.\n"
        "  Set i to 0.\n"
        "  Set total to 0.\n"
        "  Repeat while i is less than n:\n"
        "    Set i to i plus 1.\n"
        "    If i is equal to 4:\n"
        "      break.\n"
        "    If i is equal to 2:\n"
        "      continue.\n"
        "    Set total to total plus i.\n"
        "  return total.\n"
    )
    assert "while " in python
    assert "break" in python
    assert "continue" in python
    namespace: dict = {}
    exec(python, namespace)
    assert namespace["sum_to_break"](10) == 4


def test_repeat_while_zero_iterations_and_type_error() -> None:
    python = compile_source(
        "using core.\n\n"
        "To done:\n"
        "  expect n as integer.\n"
        "  Repeat while n is greater than 0:\n"
        "    Set n to n minus 1.\n"
        "  return n.\n"
    )
    namespace: dict = {}
    exec(python, namespace)
    assert namespace["done"](0) == 0
    assert namespace["done"](3) == 0
    with pytest.raises(ClearTextError):
        compile_source(
            "using core.\n\n"
            "To bad:\n"
            "  expect n as integer.\n"
            "  Repeat while n:\n"
            "    Set n to n minus 1.\n"
            "  return n.\n"
        )
    with pytest.raises(ClearTextError):
        compile_source(
            "using core.\n\n"
            "To loose:\n"
            "  expect n as integer.\n"
            "  break.\n"
            "  return n.\n"
        )


def test_zero_parameter_function_called_by_bare_name() -> None:
    python = compile_source(
        "using core.\n\n"
        "To answer:\n"
        "  return 42.\n\n"
        "To use:\n"
        "  return answer plus 1.\n\n"
        "Set total to use.\n"
    )
    namespace: dict = {}
    exec(python, namespace)
    assert namespace["use"]() == 43
    assert namespace["answer"]() == 42


def test_zero_parameter_function_call_respects_parameters_and_variables() -> None:
    python = compile_source(
        "using core.\n\n"
        "To answer:\n"
        "  return 7.\n\n"
        "To shadow:\n"
        "  expect answer as integer.\n"
        "  return answer plus 1.\n\n"
        "To local:\n"
        "  Set answer to 3.\n"
        "  return answer plus answer.\n"
    )
    namespace: dict = {}
    exec(python, namespace)
    assert namespace["shadow"](4) == 5
    assert namespace["local"]() == 6


def test_stdlib_group1_digest_json_and_exit() -> None:
    python = compile_source(
        "using core.\n"
        "using stdlib.\n\n"
        "To digest demo:\n"
        "  return sha256 of text using \"abc\".\n\n"
        "To json demo:\n"
        "  return json text from value using {\"a\": 1, \"b\": 2}.\n\n"
        "To stop now:\n"
        "  Set never to finish with status using 3.\n"
        "  return 0.\n"
    )
    namespace: dict = {}
    exec(python, namespace)
    assert namespace["digest_demo"]() == (
        "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
    assert namespace["json_demo"]() == '{"a": 1, "b": 2}'
    with pytest.raises(SystemExit) as excinfo:
        namespace["stop_now"]()
    assert excinfo.value.code == 3


def test_stdlib_group1_time_env_stdin_and_command() -> None:
    python = compile_source(
        "using core.\n"
        "using stdlib.\n\n"
        "To clock demo:\n"
        "  Set stamp to timestamp.\n"
        "  Set started to monotonic.\n"
        "  return stamp.\n\n"
        "To env demo:\n"
        "  expect name as string.\n"
        "  return environment variable using name.\n\n"
        "To stdin demo:\n"
        "  return stdin.\n\n"
        "To run demo:\n"
        "  Set r to run command using [\"echo\", \"hi\"].\n"
        "  return r[\"stdout\"].\n"
    )
    namespace: dict = {}
    exec(python, namespace)
    assert namespace["clock_demo"]().endswith("Z")
    assert namespace["env_demo"]("CT_TEST_MISSING_VARIABLE") == ""
    import io as _io
    import sys as _sys
    old = _sys.stdin
    _sys.stdin = _io.StringIO("piped\n")
    try:
        assert namespace["stdin_demo"]() == "piped\n"
    finally:
        _sys.stdin = old
    assert namespace["run_demo"]() == "hi\n"


def test_try_otherwise_with_binds_error_message() -> None:
    python = compile_source(
        "using core.\n"
        "using stdlib.\n\n"
        "To describe failure:\n"
        "  Try:\n"
        "    Set v to parse json field using \"not json\" and \"field\".\n"
        "    return \"no failure\".\n"
        "  Otherwise with problem:\n"
        "    return problem.\n"
        "  return \"end\".\n"
    )
    namespace: dict = {}
    exec(python, namespace)
    message = namespace["describe_failure"]()
    assert isinstance(message, str)
    assert "failed" in message or "Expecting" in message


def test_stdlib_binary_bytes_helpers(tmp_path) -> None:
    target = str(tmp_path / "blob.bin")
    python = compile_source(
        "using core.\n"
        "using stdlib.\n\n"
        "To bytes demo:\n"
        "  expect path as string.\n"
        "  Set blob to bytes from text using \"hi\".\n"
        "  Set written to write bytes to file using path and blob.\n"
        "  Set got to read file as bytes using path.\n"
        "  return hex from bytes using got.\n\n"
        "To endian demo:\n"
        "  Set b to little endian bytes using 258 and 2.\n"
        "  return little endian integer using b.\n\n"
        "To byte demo:\n"
        "  expect n as integer.\n"
        "  return signed byte value using n.\n\n"
        "To text demo:\n"
        "  expect s as string.\n"
        "  Set b to bytes from hex using s.\n"
        "  return text from bytes using b.\n"
    )
    namespace: dict = {}
    exec(python, namespace)
    assert namespace["bytes_demo"](target) == "6869"
    with open(target, "rb") as fh:
        assert fh.read() == b"hi"
    assert namespace["endian_demo"]() == 258
    assert namespace["byte_demo"](255) == -1
    assert namespace["byte_demo"](127) == 127
    assert namespace["text_demo"]("6869") == "hi"


def test_stdlib_toml_and_regex_glob_helpers(tmp_path) -> None:
    (tmp_path / "a.txt").write_text("x", encoding="utf-8")
    (tmp_path / "b.md").write_text("y", encoding="utf-8")
    python = compile_source(
        "using core.\n"
        "using stdlib.\n\n"
        "To toml demo:\n"
        "  expect text as string.\n"
        "  Set parsed to parse toml text using text.\n"
        "  return toml text from value using parsed.\n\n"
        "To regex demo:\n"
        "  expect text as string.\n"
        "  If matches regular expression using text and \"[0-9]+\":\n"
        "    return find regular expression using text and \"[0-9]+\".\n"
        "  return \"none\".\n\n"
        "To replace demo:\n"
        "  expect text as string.\n"
        "  return replace regular expression using text and \"[0-9]+\" and \"#\".\n\n"
        "To glob demo:\n"
        "  expect name as string.\n"
        "  If glob match using name and \"*.tmp\":\n"
        "    return 1.\n"
        "  return 0.\n\n"
        "To globlist demo:\n"
        "  expect root as string.\n"
        "  return glob paths matching using root and \"*.txt\".\n"
    )
    namespace: dict = {}
    exec(python, namespace)
    toml_in = 'name = "x"\nport = 8080\n[server]\nhost = "localhost"\n'
    toml_out = namespace["toml_demo"](toml_in)
    assert 'name = "x"' in toml_out
    assert "[server]" in toml_out
    assert 'host = "localhost"' in toml_out
    assert namespace["regex_demo"]("abc123def") == "123"
    assert namespace["regex_demo"]("abc") == "none"
    assert namespace["replace_demo"]("a1b22") == "a#b#"
    assert namespace["glob_demo"]("x.tmp") == 1
    assert namespace["glob_demo"]("x.txt") == 0
    found = namespace["globlist_demo"](str(tmp_path))
    assert [p.rsplit("/", 1)[-1] for p in found] == ["a.txt"]


def test_stdlib_group4_permissions_locks_tasks_and_sockets(tmp_path) -> None:
    target = tmp_path / "x.txt"
    target.write_text("a", encoding="utf-8")
    python = compile_source(
        "using core.\n"
        "using stdlib.\n\n"
        "To mark done:\n"
        "  return 1.\n\n"
        "To mode demo:\n"
        "  expect path as string.\n"
        "  return change file mode using path and \"600\".\n\n"
        "To uid demo:\n"
        "  return user id for name using \"root\".\n\n"
        "To lock demo:\n"
        "  expect path as string.\n"
        "  Set h to lock file using path.\n"
        "  return unlock file using h.\n\n"
        "To task demo:\n"
        "  Set t to start task using callback mark done.\n"
        "  Set done to wait for task using t.\n"
        "  return done.\n\n"
        "To echo demo:\n"
        "  expect host as string.\n"
        "  expect port as integer.\n"
        "  Set conn to connect tcp using host and port.\n"
        "  Set n to send text on socket using conn and \"ping\".\n"
        "  Set reply to receive text from socket using conn and 16.\n"
        "  Set closed to close socket using conn.\n"
        "  return reply.\n"
    )
    namespace: dict = {}
    exec(python, namespace)
    assert namespace["mode_demo"](str(target)) is True
    assert (target.stat().st_mode & 0o777) == 0o600
    assert namespace["uid_demo"]() == 0
    assert namespace["lock_demo"](str(target)) is True
    assert namespace["task_demo"]() is True
    import socket
    import threading
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)

    def serve() -> None:
        conn, _ = srv.accept()
        conn.sendall(conn.recv(16))
        conn.close()

    threading.Thread(target=serve, daemon=True).start()
    try:
        assert namespace["echo_demo"]("127.0.0.1", srv.getsockname()[1]) == "ping"
    finally:
        srv.close()


def test_comments_and_runtime_error_spans() -> None:
    python = compile_source(
        "# Full-line comment\n"
        "using core. # inline library comment\n"
        "using reverse.\n\n"
        "To greet: # inline\n"
        "  expect name as string.\n"
        "  Set tag to \"a#b\". # hash inside string stays\n"
        "  return tag.\n\n"
        "To boom:\n"
        "  Set never to halt using \"bad\".\n"
        "  return 0.\n"
    )
    namespace: dict = {}
    exec(python, namespace)
    assert namespace["greet"]("x") == "a#b"
    with pytest.raises(RuntimeError) as excinfo:
        namespace["boom"]()
    message = str(excinfo.value)
    assert "ClearText runtime error in boom at line" in message
    assert "line 10" in message


def test_stdlib_directory_snapshot_and_diff(tmp_path) -> None:
    (tmp_path / "a.txt").write_text("one", encoding="utf-8")
    python = compile_source(
        "using core.\n"
        "using stdlib.\n\n"
        "To watch demo:\n"
        "  expect root as string.\n"
        "  expect newfile as string.\n"
        "  Set before to directory snapshot using root.\n"
        "  Set n to append text to file using newfile and \"x\".\n"
        "  Set after to directory snapshot using root.\n"
        "  return changed paths between using before and after.\n"
    )
    namespace: dict = {}
    exec(python, namespace)
    changed = namespace["watch_demo"](str(tmp_path), str(tmp_path / "new.txt"))
    assert changed == [str(tmp_path / "new.txt")]


def test_stdlib_inotify_watch_directory(tmp_path) -> None:
    python = compile_source(
        "using core.\n"
        "using stdlib.\n\n"
        "To watch start:\n"
        "  expect root as string.\n"
        "  return watch directory using root.\n\n"
        "To watch poll:\n"
        "  expect watch as object.\n"
        "  expect wait_ms as integer.\n"
        "  return poll watch using watch and wait_ms.\n\n"
        "To watch close:\n"
        "  expect watch as object.\n"
        "  return close watch using watch.\n"
    )
    namespace: dict = {}
    exec(python, namespace)
    watch = namespace["watch_start"](str(tmp_path))
    try:
        target = tmp_path / "new.txt"
        target.write_text("hi", encoding="utf-8")
        events = namespace["watch_poll"](watch, 500)
        assert str(target) in events
    finally:
        assert namespace["watch_close"](watch) is True


def test_stdlib_run_tasks_together_async_bridge() -> None:
    python = compile_source(
        "using core.\n"
        "using stdlib.\n\n"
        "To task one:\n"
        "  return 1.\n\n"
        "To task two:\n"
        "  return 2.\n\n"
        "To both:\n"
        "  Set results to run tasks together using [callback task one, callback task two].\n"
        "  return results.\n"
    )
    namespace: dict = {}
    exec(python, namespace)
    assert namespace["both"]() == [1, 2]


def test_byte_type_checked_range() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n"
        "To add byte:\n"
        "  expect b as byte.\n"
        "  Set b to b plus 10.\n"
        "  return b.\n"
    )
    namespace: dict = {}
    exec(python, namespace)
    assert namespace["add_byte"](10) == 20
    with pytest.raises(RuntimeError, match="line 5.*not a byte"):
        namespace["add_byte"](250)
    with pytest.raises(RuntimeError, match="line 4.*not a byte"):
        namespace["add_byte"](300)


def test_function_without_return_is_a_procedure() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n"
        "To announce:\n"
        "  Show \"hi\".\n"
    )
    namespace: dict = {}
    exec(python, namespace)
    assert namespace["announce"]() is None


def test_string_concatenation_and_nested_library_call_in_list() -> None:
    python = compile_source(
        "using core.\n"
        "using io.\n"
        "using reverse.\n"
        "Set label to \"a\" plus \"b\".\n"
        "Set x to 7.\n"
        "Set line to join text using [\"value: \", text of using x] and \"\".\n"
        "Show label.\n"
        "Show line.\n"
    )
    namespace: dict = {}
    exec(python, namespace)
    assert namespace["label"] == "ab"
    assert namespace["line"] == "value: 7"


def test_unknown_parameter_type_is_declarable_and_runs() -> None:
    python = compile_source(
        "using core.\n"
        "To echo:\n"
        "  expect value as unknown.\n"
        "  return value.\n"
        "To bump:\n"
        "  expect value as unknown.\n"
        "  return value plus 1.\n"
    )
    namespace: dict = {}
    exec(python, namespace)
    assert namespace["echo"]("text") == "text"
    assert namespace["echo"](7) == 7
    assert namespace["bump"](4) == 5


def test_function_reads_module_level_variable() -> None:
    python = compile_source(
        "using core.\n"
        "Set LIMIT to 5.\n"
        "To bump:\n"
        "  expect value as unknown.\n"
        "  return value plus LIMIT.\n"
    )
    namespace: dict = {}
    exec(python, namespace)
    assert namespace["bump"](1) == 6


def test_repeat_over_unknown_typed_source_is_allowed() -> None:
    python = compile_source(
        "using core.\n"
        "To count:\n"
        "  expect items as unknown.\n"
        "  Set n to 0.\n"
        "  Repeat for each item in items:\n"
        "    Set n to n plus 1.\n"
        "  return n.\n"
    )
    namespace: dict = {}
    exec(python, namespace)
    assert namespace["count"]([1, 2, 3]) == 3


def test_module_exports_class_and_values(tmp_path: Path) -> None:
    module_dir = tmp_path / "helpers"
    module_dir.mkdir(parents=True)
    (module_dir / "geom.ct").write_text(
        "using core.\n\n"
        "Set SCALE to 2.\n"
        "Set BONUS to 1.\n\n"
        "Class Point:\n"
        "  Field x as number, default 0.\n\n"
        "  When created:\n"
        "    expect x as number.\n"
        "    Set property x on self to x.\n\n"
        "  To scaled:\n"
        "    expect factor as number.\n"
        "    Set current to property x on self.\n"
        "    Set product to current times factor.\n"
        "    return Point using product.\n\n"
        "Export class Point.\n"
        "Export value SCALE.\n"
        "Export value BONUS.\n",
        encoding="utf-8",
    )
    main_path = tmp_path / "main.ct"
    main_path.write_text(
        "using core.\n"
        "use helpers.geom.\n\n"
        "To run:\n"
        "  Set p to Point using 3.\n"
        "  Set scaled to method scaled on p with SCALE.\n"
        "  Set value to property x on scaled.\n"
        "  return value plus BONUS.\n",
        encoding="utf-8",
    )

    python = compile_file(main_path)
    assert "class Point:" in python
    assert "SCALE = 2" in python
    namespace: dict[str, object] = {}
    exec(compile(python, "<cleartext>", "exec"), namespace)
    assert namespace["run"]() == 7


def test_module_root_resolves_imports_from_project_root(tmp_path: Path) -> None:
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "values.ct").write_text(
        "using core.\n\n"
        "Set FACTOR to 5.\n\n"
        "To scaled:\n"
        "  expect value as number.\n"
        "  return value times FACTOR.\n\n"
        "Export value FACTOR.\n"
        "Export scaled.\n",
        encoding="utf-8",
    )
    entry_dir = tmp_path / "pkg"
    entry_path = entry_dir / "main.ct"
    entry_path.write_text(
        "using core.\n"
        "use pkg.values.\n\n"
        "To run:\n"
        "  return scaled using 3.\n",
        encoding="utf-8",
    )

    python = compile_file(entry_path, module_root=tmp_path)
    namespace: dict[str, object] = {}
    exec(compile(python, "<cleartext>", "exec"), namespace)
    assert namespace["run"]() == 15

    no_root = pytest.raises(ClearTextError)
    with no_root as error:
        compile_file(entry_path)
    assert "not found" in str(error.value).lower()


def test_module_export_rejects_unknown_class_and_value(tmp_path: Path) -> None:
    (tmp_path / "mod.ct").write_text(
        "using core.\n\n"
        "To run:\n"
        "  return 1.\n\n"
        "Export class Missing.\n",
        encoding="utf-8",
    )
    main_path = tmp_path / "main.ct"
    main_path.write_text(
        "using core.\nuse mod.\n\nTo start:\n  return run.\n",
        encoding="utf-8",
    )
    with pytest.raises(ClearTextError) as class_error:
        compile_file(main_path)
    assert "exports unknown class `Missing`" in str(class_error.value)

    (tmp_path / "mod.ct").write_text(
        "using core.\n\n"
        "To run:\n"
        "  return 1.\n\n"
        "Export value missing.\n",
        encoding="utf-8",
    )
    with pytest.raises(ClearTextError) as value_error:
        compile_file(main_path)
    assert "exports unknown value `missing`" in str(value_error.value)


def test_empty_list_return_merges_with_typed_list_return() -> None:
    python = compile_source(
        "using core.\n\n"
        "To pick:\n"
        "  If 1 is equal to 2:\n"
        "    return [\"a\", \"b\"].\n"
        "  Otherwise:\n"
        "    return [].\n\n"
        "To start:\n"
        "  return pick.\n",
    )
    assert "def pick():" in python


def test_nested_function_can_be_passed_as_a_callback() -> None:
    python = compile_source(
        "using core.\n"
        "using reverse.\n"
        "\n"
        "To outer:\n"
        "  Set x to 1.\n"
        "  To inner:\n"
        "    expect r as unknown.\n"
        "    return r.\n"
        "  Call set property using callback inner, \"_m\", and true.\n"
        "  return x.\n",
    )
    namespace: dict[str, object] = {}
    exec(compile(python, "<cleartext>", "exec"), namespace)
    assert namespace["outer"]() == 1

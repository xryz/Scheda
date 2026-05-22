from __future__ import annotations

from cleartext.libraries.contracts import LibraryContract, RequiredOption

LIBRARY = LibraryContract(
    name="email",
    description="Email object contracts. No implicit delivery behavior is inferred.",
    required_options=(
        RequiredOption(
            name="duplicate recipient handling",
            expected_values=("reject duplicates", "send once", "send to all"),
        ),
    ),
)


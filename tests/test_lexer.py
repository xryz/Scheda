from cleartext.lexer import TokenKind, tokenize


def test_tokenizes_basic_program_with_spans() -> None:
    tokens = tokenize('using core.\n\nSet name to "Kris".\nShow name.\n')

    assert [token.kind for token in tokens[:3]] == [TokenKind.WORD, TokenKind.WORD, TokenKind.DOT]
    assert tokens[0].value == "using"
    assert tokens[0].span.line == 1
    assert tokens[0].span.column == 1
    assert any(token.kind == TokenKind.STRING and token.value == '"Kris"' for token in tokens)
    assert tokens[-1].kind == TokenKind.EOF


def test_tokenizes_indentation() -> None:
    tokens = tokenize(
        "using core.\n\n"
        "To calculate sales tax:\n"
        "  expect price as number.\n"
        "  return price.\n"
    )

    assert [token.kind for token in tokens].count(TokenKind.INDENT) == 1
    assert [token.kind for token in tokens].count(TokenKind.DEDENT) == 1


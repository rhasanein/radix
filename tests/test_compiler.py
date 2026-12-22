"""The compiler's contract: these sentences compile to exactly these programs.

Each row is a sentence, the Lisp form stage 1 must write for it, and the
JavaScript stage 2 must write for that form. The rows come from the README;
a change that breaks one changes what the compiler means, not how it says it.
"""

from __future__ import annotations

import shutil
import subprocess

import pytest

from radix.compiler import compile_sentence, to_javascript, to_lisp
from radix.compiler.to_javascript import MAX_DEPTH, RESERVED, Form, read, tokenize
from radix.syntax.lexicon import default_lexicon

CONTRACT = [
    # The ت on the verb is feminine, so the feminine noun is the agent,
    # even though it comes second.
    (
        "ضربت موسى سلمى",
        "(hit :agent salma :patient musa)",
        "hit({agent: salma, patient: musa});",
    ),
    # No ت: the first noun is the agent.
    (
        "ضرب موسى سلمى",
        "(hit :agent musa :patient salma)",
        "hit({agent: musa, patient: salma});",
    ),
    # Diacritics are stripped before anything reads the words.
    (
        "ضَرَبَتْ موسى سلمى",
        "(hit :agent salma :patient musa)",
        "hit({agent: salma, patient: musa});",
    ),
]


@pytest.mark.parametrize(("sentence", "lisp", "js"), CONTRACT)
def test_stage1(sentence, lisp, js):
    assert to_lisp(sentence) == lisp


@pytest.mark.parametrize(("sentence", "lisp", "js"), CONTRACT)
def test_stage2(sentence, lisp, js):
    assert to_javascript(lisp) == js


@pytest.mark.parametrize(("sentence", "lisp", "js"), CONTRACT)
def test_whole_compiler(sentence, lisp, js):
    assert compile_sentence(sentence) == js


def test_read_keeps_argument_order():
    form = read("(hit :patient musa :agent salma)")
    assert form.name == "hit"
    assert list(form.args.items()) == [("patient", "musa"), ("agent", "salma")]


def test_read_nested_forms():
    form = read("(say :agent musa :message (hit :agent salma :patient isa))")
    assert form == Form(
        "say",
        {"agent": "musa", "message": Form("hit", {"agent": "salma", "patient": "isa"})},
    )


@pytest.mark.parametrize(
    ("lisp", "tokens"),
    [
        ("(hit :agent salma)", ["(", "hit", ":agent", "salma", ")"]),
        # Parentheses split from words even with no space beside them.
        ("(say :message(hit))", ["(", "say", ":message", "(", "hit", ")", ")"]),
        ("  (rain)\n", ["(", "rain", ")"]),
        ("", []),
    ],
)
def test_tokenize(lisp, tokens):
    assert tokenize(lisp) == tokens


@pytest.mark.parametrize(
    ("lisp", "js"),
    [
        # A sentence inside a sentence: what Musa said is itself a call.
        (
            "(say :agent musa :message (hit :agent salma :patient isa))",
            "say({agent: musa, message: hit({agent: salma, patient: isa})});",
        ),
        # Two levels down, and a nested form with no arguments.
        (
            "(think :agent salma :thought (say :agent musa :message (rain)))",
            "think({agent: salma, thought: say({agent: musa, message: rain({})})});",
        ),
        # The nested form can come first; the order is kept as written.
        (
            "(say :message (hit :agent salma :patient isa) :agent musa)",
            "say({message: hit({agent: salma, patient: isa}), agent: musa});",
        ),
    ],
)
def test_nested_forms(lisp, js):
    assert to_javascript(lisp) == js


def test_form_with_no_arguments():
    assert to_javascript("(rain)") == "rain({});"


def test_whitespace_around_the_form_is_ignored():
    assert to_javascript("  (hit  :agent salma\n:patient musa) ") == (
        "hit({agent: salma, patient: musa});"
    )


@pytest.mark.parametrize(
    ("lisp", "message"),
    [
        ("hit :agent salma", "not a form"),
        ("()", "empty form"),
        ("(hit :agent)", "without a value"),
        ("(hit agent salma)", "expected a keyword"),
        ("(hit :agent salma :agent musa)", "given twice"),
        ("(hit : salma)", "not a JavaScript identifier"),
        ("(hit :agent سلمى)", "not a JavaScript identifier"),
        ("((hit) :agent salma)", "expected a word, got a form"),
        ("(hit (:agent) salma)", "expected a keyword"),
        ("(hit :agent salma", "missing"),
        ("(say :message (hit :agent salma)", "missing"),
        ("(hit :agent salma))", "after the form"),
        ("(hit) (hit)", "after the form"),
        ("", "not a form"),
        # Spelled like identifiers, but JavaScript keeps them for itself.
        ("(class)", "'class' is a reserved word"),
        ("(hit :agent null)", "'null' is a reserved word"),
        ("(say :message (new :agent musa))", "'new' is a reserved word"),
        ("(hit :__proto__ musa)", "__proto__ cannot be a keyword"),
    ],
)
def test_bad_forms_are_refused(lisp, message):
    with pytest.raises(ValueError, match=message):
        to_javascript(lisp)


def test_a_reserved_word_can_be_a_key():
    assert to_javascript("(teach :class musa)") == "teach({class: musa});"


def nested(depth):
    return "(say :message " * (depth - 1) + "(rain)" + ")" * (depth - 1)


def test_forms_nest_up_to_a_limit():
    assert to_javascript(nested(MAX_DEPTH)).count("say(") == MAX_DEPTH - 1
    for depth in (MAX_DEPTH + 1, 100_000):
        with pytest.raises(ValueError, match="nest more than 100 deep"):
            to_javascript(nested(depth))


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_node_agrees_on_what_is_reserved():
    # In strict mode, declaring a constant with each name has to fail, and the
    # words the lexicon uses have to work.
    script = """
      const works = (name) => {
        try { new Function(`"use strict"; const ${name} = 1;`); return true; }
        catch { return false; }
      };
      console.log(process.argv.slice(1).filter(works).join(" "));
    """
    lexicon = default_lexicon()
    glosses = [w.gloss for w in [*lexicon.nouns, *lexicon.verbs]]
    out = subprocess.run(
        ["node", "-e", script, *sorted(RESERVED), *glosses],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    # await is only reserved in modules, which new Function is not
    assert out.split() == ["await", *glosses]


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
@pytest.mark.parametrize(("sentence", "lisp", "js"), CONTRACT)
def test_output_runs_in_node(sentence, lisp, js):
    # The smallest world the program can run in: two people and one verb.
    prelude = (
        'const salma = "salma", musa = "musa";\n'
        "function hit({agent, patient}) { console.log(`${agent} hit ${patient}`); }\n"
    )
    out = subprocess.run(
        ["node", "-e", prelude + compile_sentence(sentence)],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    args = read(lisp).args
    assert out == f"{args['agent']} hit {args['patient']}\n"


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_nested_output_runs_in_node():
    # The inner call runs first and its result becomes the outer argument.
    prelude = (
        'const salma = "salma", musa = "musa", isa = "isa";\n'
        "function hit({agent, patient}) { return `${agent} hit ${patient}`; }\n"
        "function say({agent, message}) { console.log(`${agent} said: ${message}`); }\n"
    )
    js = to_javascript("(say :agent musa :message (hit :agent salma :patient isa))")
    out = subprocess.run(
        ["node", "-e", prelude + js], capture_output=True, text=True, check=True
    ).stdout
    assert out == "musa said: salma hit isa\n"


def test_other_verbs_compile_through_the_parser():
    # Stage 1 is the parser: semantics puts Musa first although he is named last.
    assert to_lisp("أكل الخبز موسى") == "(eat :agent musa :patient bread)"


@pytest.mark.parametrize(
    ("sentence", "status"),
    [("ضربت موسى عيسى", "ungrammatical")],
)
def test_sentences_without_a_winner_do_not_compile(sentence, status):
    """The compiler stops rather than guess at what the sentence means."""
    with pytest.raises(ValueError, match=status):
        to_lisp(sentence)

"""Run the compiled program: the sentence, acted out in node.

Stage 2 writes `hit({agent: salma, patient: musa});` and leaves `hit`,
`salma` and `musa` for someone else to define. `prelude` defines them from
the lexicon: every noun is its own name as a string, and every verb is a
function that says, in English, who did it to whom.

    run_sentence("ضربت موسى سلمى")  ->  "salma hit musa"
    run_sentence("ضرب موسى سلمى")   ->  "musa hit salma"

The same three words give two programs, and the ت is the only difference.

`say` is defined too, for reported speech, and its message is whatever the
inner call returned:

    run_sentence("قال موسى ضربت سلمى عيسى")  ->  "musa said: salma hit isa"
"""

from __future__ import annotations

import json
import shutil
import subprocess

from radix.compiler.to_javascript import to_javascript
from radix.compiler.to_lisp import to_lisp
from radix.syntax.lexicon import Lexicon, default_lexicon

# The English past tense of each gloss, for the sentence the program prints.
# A verb not listed here prints its gloss as it is.
PAST = {
    "hit": "hit",
    "help": "helped",
    "eat": "ate",
    "drink": "drank",
    "read": "read",
    "write": "wrote",
    "carry": "carried",
}


def prelude(lexicon: Lexicon | None = None) -> str:
    """JavaScript that defines every word in the lexicon."""
    lexicon = lexicon or default_lexicon()
    lines = [f"const {n.gloss} = {json.dumps(n.gloss)};" for n in lexicon.nouns]
    for verb in lexicon.verbs:
        past = PAST.get(verb.gloss, verb.gloss)
        lines.append(
            f"function {verb.gloss}({{agent, patient}}) "
            f"{{ return `${{agent}} {past} ${{patient}}`; }}"
        )
    lines.append(
        "function say({agent, message}) { return `${agent} said: ${message}`; }"
    )
    return "\n".join(lines) + "\n"


def run_javascript(js: str, lexicon: Lexicon | None = None) -> str:
    """Run one compiled statement after the prelude and return what it says."""
    node = shutil.which("node")
    if node is None:
        raise ValueError("running needs node, and node is not installed")
    program = prelude(lexicon) + f"console.log({js.removesuffix(';')});\n"
    done = subprocess.run(
        [node, "-e", program],
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    if done.returncode != 0:
        # node prints the source line and a stack; the line naming the error is enough.
        errors = [line for line in done.stderr.splitlines() if "Error" in line]
        raise ValueError(f"the program failed: {(errors or ['no output'])[0]}")
    return done.stdout.strip()


def run_sentence(sentence: str, lexicon: Lexicon | None = None) -> str:
    """Compile an Arabic sentence, run it, and return what happened."""
    return run_javascript(to_javascript(to_lisp(sentence)), lexicon)

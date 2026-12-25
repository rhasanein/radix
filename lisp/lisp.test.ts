import assert from "node:assert/strict";
import { execFileSync, spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { compile, LispError } from "./compile.ts";
import { read } from "./read.ts";

const here = fileURLToPath(new URL(".", import.meta.url));

/** What the program prints when it runs. */
function run(lisp: string): string {
  return execFileSync("node", ["-"], { input: compile(lisp), encoding: "utf8" }).trimEnd();
}

/** The line, the column and the message of a refusal. */
function refusal(lisp: string): string {
  try {
    compile(lisp);
  } catch (error) {
    assert.ok(error instanceof LispError, String(error));
    return error.at ? `${error.at.line}:${error.at.column} ${error.message}` : error.message;
  }
  return assert.fail(`${lisp} compiled`);
}

test("the tree keeps who does what by role", () => {
  assert.deepEqual(read("(hit :agent salma)"), [
    {
      type: "call",
      callee: { type: "name", name: "hit", at: { line: 1, column: 2 } },
      by: "role",
      roles: [
        { role: "agent", value: { type: "name", name: "salma", at: { line: 1, column: 13 } } },
      ],
      at: { line: 1, column: 1 },
    },
  ]);
});

test("each form becomes its JavaScript", () => {
  const pairs = [
    ["(define x 1)", "const x = 1;"],
    ["(define (double n) (* n 2))", "function double(n) {\n  return n * 2;\n}"],
    ["(define (hit :agent :patient) agent)", "function hit({agent, patient}) {\n  return agent;\n}"],
    ["(fn (n) (* n 2))", "n => n * 2;"],
    ["(if (< a b) a b)", "a < b ? a : b;"],
    ["(let ((x 1) (y 2)) (+ x y))", "((x, y) => x + y)(1, 2);"],
    ["((fn (x) x) 1)", "(x => x)(1);"],
    ["(f)", "f();"],
    ['(print "a" true)', 'console.log("a", true);'],
    ["; a comment\n(f 1) ; another", "f(1);"],
  ];
  for (const [lisp, js] of pairs) assert.equal(compile(lisp), js);
});

test("the order written in the Lisp survives JavaScript's own order", () => {
  const pairs = [
    ["(* (+ 1 2) 3)", "(1 + 2) * 3;"],
    ["(- 1 (- 2 3))", "1 - (2 - 3);"],
    ["(- 10 2 3)", "10 - 2 - 3;"],
    ["(and (or a b) c)", "(a || b) && c;"],
    ["(not (= a b))", "!(a === b);"],
    ["(- 1 -2)", "1 - -2;"],
    ["(- (- 5))", "- -5;"],
  ];
  for (const [lisp, js] of pairs) assert.equal(compile(lisp), js);
});

test("roles can come in any order, places can't", () => {
  const byRole = '(define (hit :agent :patient) (+ agent " hit " patient))';
  assert.equal(run(`${byRole} (print (hit :agent "Salma" :patient "Musa"))`), "Salma hit Musa");
  assert.equal(run(`${byRole} (print (hit :patient "Musa" :agent "Salma"))`), "Salma hit Musa");
  const byPlace = '(define (hit a b) (+ a " hit " b))';
  assert.equal(run(`${byPlace} (print (hit "Musa" "Salma"))`), "Musa hit Salma");
});

test("the examples run", () => {
  const example = (name: string) => run(readFileSync(`${here}examples/${name}.lisp`, "utf8"));
  assert.equal(example("hit"), "Salma hit Musa\nSalma hit Musa");
  assert.equal(example("arabic"), "ضرب زيد عمرا\nضرب زيد عمرا");
  assert.equal(example("count"), "6 7");
});

test("a refusal says what is wrong and where", () => {
  const cases = [
    ["(if a b)", '1:8 expected a value, but found ")"'],
    ["(hit :agent salma", '1:18 expected a role or ")", but the text ended'],
    ["(f 1))", '1:6 expected a value, but found ")"'],
    ["(define x\n  (class))", "2:4 class is a reserved word in JavaScript"],
    ["(is-happy salma)", "1:2 is-happy is not a name JavaScript can use"],
    ["(hit :agent a :agent b)", "1:6 agent is given twice"],
    ["(define x 1) (define x 2)", "1:1 x is given twice"],
    ["(fn (x) (define x 2) x)", "1:1 x is given twice"],
    ["(define (f) (define x 1))", "1:1 a body has to end with a value, not a definition"],
    ["(f :__proto__ x)", "1:4 __proto__ cannot be a role"],
    ["(define (f :class) 1)", "1:12 class is a reserved word in JavaScript"],
    ['(print "a)', "1:11 expected a letter or a closing quote, but the text ended"],
  ];
  for (const [lisp, message] of cases) assert.equal(refusal(lisp), message);
});

test("a role that is only a key can be a reserved word", () => {
  assert.equal(compile("(f :class musa)"), "f({ class: musa });");
});

test("deep nesting is refused, not a crash, and stays quick", () => {
  assert.equal(refusal("(".repeat(200_000)), "the forms are nested too deep");
  for (const [open, close] of [
    ["(- ", " 1)"],
    ["(", " 1)"],
    ["(f :a ", ")"],
    ["(let ((x ", ")) x)"],
  ])
    compile(open.repeat(100) + "f" + close.repeat(100));
});

// The Python compiler's second stage turns the same role forms into JavaScript.
// The two must agree on every form its first stage can write.
test("a sentence compiles to the program the Python compiler writes", () => {
  const sentences = ["ضربت موسى سلمى", "ضرب موسى سلمى", "قال موسى قالت سلمى أكل الخبز زيد"];
  for (const sentence of sentences) {
    const printed = execFileSync("python3", ["-m", "radix", "compile", sentence], {
      cwd: `${here}..`,
      encoding: "utf8",
    });
    const [lisp, js] = printed.trim().split("\n");
    assert.equal(compile(lisp).replace(/\s/g, ""), js.replace(/\s/g, ""));
  }
});

test("the command line prints the JavaScript, the tree or the problem", () => {
  const cli = (args: string[], input = "") => {
    const done = spawnSync("node", [`${here}cli.ts`, ...args], { input, encoding: "utf8" });
    return [done.status, done.stdout.trim(), done.stderr.trim()];
  };
  assert.deepEqual(cli([], "(+ 1 2)"), [0, "1 + 2;", ""]);
  assert.equal(JSON.parse(cli(["--tree"], "(+ 1 2)")[1] as string)[0].operator, "+");
  assert.deepEqual(cli([], "(+ 1)"), [1, "", 'input:1:5: expected a value, but found ")"']);
});

import assert from "node:assert/strict";
import { test } from "node:test";
import { compile, LispError } from "./compile.ts";
import { read } from "./read.ts";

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

/**
 * The syntax tree in, JavaScript out.
 *
 * Every function here takes one node, asks for the JavaScript of the nodes
 * inside it, and puts the answers together. What they build is JavaScript's own
 * syntax tree (ESTree); escodegen prints it, with the parentheses and quotes
 * JavaScript needs.
 */

import escodegen from "escodegen";
import type * as js from "estree";
import type { Definition, Expression, Operator, Params, Statement } from "./tree.ts";

export function generate(program: Statement[]): string {
  const body = program.map(statement);
  return escodegen.generate(
    { type: "Program", sourceType: "module", body },
    { format: { indent: { style: "  " }, quotes: "double" } },
  );
}

function isDefinition(node: Statement): node is Definition {
  return node.type === "constant" || node.type === "function";
}

function statement(node: Statement): js.Statement {
  if (!isDefinition(node)) return { type: "ExpressionStatement", expression: expression(node) };
  if (node.type === "function")
    return {
      type: "FunctionDeclaration",
      id: name(node.name),
      params: params(node.params),
      body: block(node.body),
    };
  return {
    type: "VariableDeclaration",
    kind: "const",
    declarations: [
      { type: "VariableDeclarator", id: name(node.name), init: expression(node.value) },
    ],
  };
}

function expression(node: Expression): js.Expression {
  switch (node.type) {
    case "number":
      return number(node.value);
    case "string":
    case "boolean":
      return { type: "Literal", value: node.value };
    case "name":
      return name(node.name);
    case "if":
      return {
        type: "ConditionalExpression",
        test: expression(node.test),
        consequent: expression(node.then),
        alternate: expression(node.otherwise),
      };
    case "lambda":
      return arrow(node.params, node.body);
    case "let":
      // a function of the new names, called at once with their values
      return call(
        arrow({ by: "place", names: node.bindings.map((b) => b.name) }, node.body),
        node.bindings.map((b) => expression(b.value)),
      );
    case "print":
      return call(
        {
          type: "MemberExpression",
          object: name("console"),
          property: name("log"),
          computed: false,
          optional: false,
        },
        node.values.map(expression),
      );
    case "operation":
      return operation(node.operator, node.values.map(expression));
    case "call":
      return call(
        expression(node.callee),
        node.by === "place" ? node.values.map(expression) : [byRole(node.roles)],
      );
  }
}

function name(text: string): js.Identifier {
  return { type: "Identifier", name: text };
}

/** ESTree has no negative numbers, only a minus in front of one. */
function number(value: number): js.Expression {
  if (value < 0 || Object.is(value, -0))
    return { type: "UnaryExpression", operator: "-", prefix: true, argument: number(-value) };
  return { type: "Literal", value };
}

function call(callee: js.Expression, args: js.Expression[]): js.CallExpression {
  return { type: "CallExpression", callee, arguments: args, optional: false };
}

/**
 * (hit :agent salma :patient musa) becomes hit({agent: salma, patient: musa}).
 * The roles stay on the words, as case endings do in Arabic, so the order they
 * come in doesn't change who did it.
 */
function byRole(roles: { role: string; value: Expression }[]): js.ObjectExpression {
  return {
    type: "ObjectExpression",
    properties: roles.map(({ role, value }) => ({
      type: "Property",
      kind: "init",
      key: name(role),
      value: expression(value),
      computed: false,
      method: false,
      shorthand: false,
    })),
  };
}

/** Roles arrive as one object, which the function takes apart by name. */
function params({ by, names }: Params): js.Pattern[] {
  if (by === "place") return names.map(name);
  return [
    {
      type: "ObjectPattern",
      properties: names.map((role) => ({
        type: "Property",
        kind: "init",
        key: name(role),
        value: name(role),
        computed: false,
        method: false,
        shorthand: true,
      })),
    },
  ];
}

function arrow(given: Params, body: Statement[]): js.ArrowFunctionExpression {
  const [only] = body;
  const short = body.length === 1 && !isDefinition(only);
  return {
    type: "ArrowFunctionExpression",
    params: params(given),
    body: short ? expression(only) : block(body),
    expression: short,
  };
}

/** The last thing in a body is what the function gives back. */
function block(body: Statement[]): js.BlockStatement {
  return {
    type: "BlockStatement",
    body: body.map((node, i) =>
      i === body.length - 1 && !isDefinition(node)
        ? { type: "ReturnStatement", argument: expression(node) }
        : statement(node),
    ),
  };
}

const BINARY = {
  "+": "+",
  "-": "-",
  "*": "*",
  "/": "/",
  "<": "<",
  ">": ">",
  "<=": "<=",
  ">=": ">=",
  "=": "===",
} as const;

/** (+ a b c) is a + b + c, two at a time from the left. */
function operation(operator: Operator, values: js.Expression[]): js.Expression {
  if (values.length === 1)
    return {
      type: "UnaryExpression",
      operator: operator === "not" ? "!" : "-",
      prefix: true,
      argument: values[0],
    };
  return values.reduce((left, right) => {
    if (operator === "and" || operator === "or")
      return { type: "LogicalExpression", operator: operator === "and" ? "&&" : "||", left, right };
    if (operator === "not") throw new Error("not takes one value");
    return { type: "BinaryExpression", operator: BINARY[operator], left, right };
  });
}

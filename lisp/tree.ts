/** The syntax tree: what grammar.peggy builds and generate.ts walks. */

export type Place = { line: number; column: number };

/** Whether arguments are told apart by a marked role or by where they stand. */
export type Params = { by: "role" | "place"; names: string[] };

export type Definition =
  | { type: "constant"; name: string; value: Expression; at: Place }
  | { type: "function"; name: string; params: Params; body: Statement[]; at: Place };

export type Expression =
  | { type: "number"; value: number; at: Place }
  | { type: "string"; value: string; at: Place }
  | { type: "boolean"; value: boolean; at: Place }
  | { type: "name"; name: string; at: Place }
  | { type: "if"; test: Expression; then: Expression; otherwise: Expression; at: Place }
  | { type: "let"; bindings: { name: string; value: Expression }[]; body: Statement[]; at: Place }
  | { type: "lambda"; params: Params; body: Statement[]; at: Place }
  | { type: "print"; values: Expression[]; at: Place }
  | { type: "operation"; operator: Operator; values: Expression[]; at: Place }
  | Call;

export type Call =
  | { type: "call"; callee: Expression; by: "place"; values: Expression[]; at: Place }
  | {
      type: "call";
      callee: Expression;
      by: "role";
      roles: { role: string; value: Expression }[];
      at: Place;
    };

export type Operator =
  "+" | "-" | "*" | "/" | "<" | ">" | "<=" | ">=" | "=" | "and" | "or" | "not";

export type Statement = Definition | Expression;

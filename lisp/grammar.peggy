// Lisp in, a syntax tree out. tree.ts names every kind of node.
//
// Peggy tries the choices of a rule in order and keeps the first that fits,
// so where two could match, the more particular one is written first. It never
// goes back into a rule that worked, so rules that start alike are kept as one:
// reading the same nested forms twice at every level would double the work.

{{
  // Words JavaScript keeps for itself. No constant or function can have one
  // as its name. A role can, when it is only a key: {class: musa} is fine.
  const RESERVED = new Set(
    `await break case catch class const continue debugger default delete do else
     enum export extends false finally for function if implements import in
     instanceof interface let new null package private protected public return
     static super switch this throw true try typeof var void while with yield
     arguments eval`.split(/\s+/),
  );

  // Arabic letters count: JavaScript takes the letters of any script.
  const IDENTIFIER = /^[$_\p{ID_Start}][$\p{ID_Continue}]*$/u;
}}

{
  const node = (type, fields) => {
    const { line, column } = location().start;
    return { type, ...fields, at: { line, column } };
  };

  const usable = (text) => {
    if (!IDENTIFIER.test(text)) error(`${text} is not a name JavaScript can use`);
    if (RESERVED.has(text)) error(`${text} is a reserved word in JavaScript`);
    return text;
  };

  // JavaScript refuses two constants of one name, and quietly drops the first
  // of two equal keys.
  const once = (names) => {
    const twice = names.find((name, i) => names.indexOf(name) !== i);
    if (twice !== undefined) error(`${twice} is given twice`);
  };

  const defined = (body) =>
    body.filter((n) => n.type === "constant" || n.type === "function").map((n) => n.name);

  // What a function gives back is the last thing in its body.
  const check = (names, body) => {
    once([...names, ...defined(body)]);
    if (["constant", "function"].includes(body.at(-1).type))
      error("a body has to end with a value, not a definition");
  };
}

program
  = _ body:statement* { once(defined(body)); return body; }

statement
  = definition
  / expression

// (define x 1)
// (define (double n) (* n 2))
// (define (hit :agent :patient) ...)
definition
  = open "define" end name:name value:expression close
    { return node("constant", { name, value }); }
  / open "define" end open name:name params:params close body:statement+ close
    { check(params.names, body); return node("function", { name, params, body }); }

// By role or by place, never both.
params
  = names:role|1..|
    { names.forEach(usable); return { by: "role", names }; }
  / names:name*
    { return { by: "place", names }; }

expression
  = number
  / string
  / boolean
  / name:name { return node("name", { name }); }
  / if
  / let
  / lambda
  / print
  / operation
  / call

if
  = open "if" end test:expression then:expression otherwise:expression close
    { return node("if", { test, then, otherwise }); }

// (let ((x 1) (y 2)) (+ x y))
let
  = open "let" end open bindings:binding* close body:statement+ close
    { check(bindings.map((b) => b.name), body); return node("let", { bindings, body }); }

binding
  = open name:name value:expression close { return { name, value }; }

// (fn (n) (* n 2))
lambda
  = open "fn" end open params:params close body:statement+ close
    { check(params.names, body); return node("lambda", { params, body }); }

print
  = open "print" end values:expression|1..| close { return node("print", { values }); }

operation
  = open operator:"not" end value:expression close
    { return node("operation", { operator, values: [value] }); }
  / open operator:"-" end values:expression|1..| close
    { return node("operation", { operator, values }); }
  / open operator:$("<=" / ">=" / "<" / ">" / "=") end left:expression right:expression close
    { return node("operation", { operator, values: [left, right] }); }
  / open operator:$("+" / "*" / "/" / "and" / "or") end values:expression|2..| close
    { return node("operation", { operator, values }); }

// (hit :agent salma :patient musa) says who does what by role, (hit salma musa)
// by place.
call
  = open callee:callee args:args close { return node("call", { callee, ...args }); }

args
  = roles:pair|1..| { once(roles.map((r) => r.role)); return { by: "role", roles }; }
  / values:expression* { return { by: "place", values }; }

callee
  = name:name { return node("name", { name }); }
  / &"(" @expression

pair
  = role:role value:expression { return { role, value }; }

// Words

number "a number"
  = text:$("-"? [0-9]+ ("." [0-9]+)?) end { return node("number", { value: Number(text) }); }

string
  = quote characters:character* unquote _
    { return node("string", { value: characters.join("") }); }

quote "a string" = '"'
unquote "a closing quote" = '"'

character "a letter"
  = [^"\\]
  / "\\n" { return "\n"; }
  / "\\t" { return "\t"; }
  / "\\" @["\\]

boolean "true or false"
  = value:("true" / "false") end { return node("boolean", { value: value === "true" }); }

name "a name"
  = !(special end) text:$letter+ _ { return usable(text); }

// {__proto__: x} sets what the object inherits from instead of adding a key, so
// the role would disappear from the program.
role "a role"
  = ":" text:$letter+ _
    {
      if (text === "__proto__") error("__proto__ cannot be a role");
      if (!IDENTIFIER.test(text)) error(`${text} is not a name JavaScript can use`);
      return text;
    }

special "a name"
  = "define" / "if" / "let" / "fn" / "print" / "not" / "and" / "or"
  / "<=" / ">=" / "<" / ">" / "=" / "+" / "-" / "*" / "/"

letter = [^ \t\r\n()";:]

end "a space" = !letter _

open '"("' = "(" _
close '")"' = ")" _

_ "a space" = ([ \t\r\n] / ";" [^\r\n]*)*

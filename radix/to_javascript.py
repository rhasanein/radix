def to_javascript(lisp):
    pieces = lisp.strip("()").split()
    name = pieces[0]
    rest = pieces[1:]

    args = {}
    for i in range(0, len(rest), 2):
        label = rest[i].lstrip(":")
        value = rest[i + 1]
        args[label] = value

    return name, args


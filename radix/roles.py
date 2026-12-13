from radix.tokenizer import tokenize 

GENDER = {"موسى": "m", "سلمى": "f"}
NAMES = {"موسى": "musa", "سلمى": "salma"}
VERBS = {"ضرب": "hit"}

def find_roles(sentence):
    words = tokenize(sentence)
    verb, first_noun, second_noun = words
    feminine = verb.endswith("ت")

    if feminine and GENDER[second_noun] == "f":
        agent, patient = second_noun, first_noun
    else:
        agent, patient = first_noun, second_noun

    stem = verb.removesuffix("ت")
    return f"({VERBS[stem]} :agent {NAMES[agent]} :patient {NAMES[patient]})"


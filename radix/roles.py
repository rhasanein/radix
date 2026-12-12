from radix.tokenizer import tokenize 
GENDER = {"موسى": "m", "سلمى": "f"}

def find_roles(sentence):
    words = tokenize(sentence)
    verb, first_noun, second_noun = words
    feminine = verb.endswith("ت")

    if feminine and GENDER[second_noun] == "f":
        agent, patient = second_noun, first_noun
    else:
        agent, patient = first_noun, second_noun

    return verb, agent, patient

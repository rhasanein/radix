# which clue does claude trust?

**not run yet.** the list and the predictions are here first, so neither can be picked to fit the answers.

arabic can show who did it with the case ending, with the verb's agreement, with common sense, and with word order. earlier lists mostly tested one clue at a time, or sentences the director picked. here every sentence starts with the verb, and each of the first three clues points to the first noun, to the second, or to nothing. that makes 27 combinations.

`sentences.txt` has 510 sentences: 20 for each of 25 combinations and 5 for the other two. those two need case to point to the first noun and agreement to the second, with common sense not against it. arabic grammar hardly allows that: `حمل القطةُ زيدًا` passes only because the cat is not a person, and the lexicon has five such sentences for each.

| | example | case | agreement | common sense |
| --- | --- | --- | --- | --- |
| all agree | حملت سلمى الخبزَ | first | first | first |
| sense against the rest | قرأت الرسالةُ خالدًا | first | first | second |
| agreement alone | ضربت عيسى مريم | nothing | second | nothing |
| sense alone | أكلت التفاحة فاطمة | nothing | nothing | second |
| only word order left | ضربت ليلى مريم | nothing | nothing | nothing |

`make_list.py` writes the list. it uses the words as evenly as it can, always writes the ending on خالد and زيد, and leaves out the lion with "hit".

## to run it

```
python -m radix ask --file experiments/balanced/sentences.txt --times 2 --model claude-haiku-5-5 --out balanced.jsonl
```

2,040 questions: each sentence twice, once with each name offered first, in arabic and in english. at what the last two runs cost per question, that is about $0.20 on haiku and $3.30 on sonnet.

## predictions

1. where case points to a noun, haiku names it at least 95% of the time, whatever the other clues say.
2. where only word order is left, it names the first noun at least 95% of the time.
3. where case says nothing, and agreement and common sense disagree, it follows agreement at least 80% of the time.
4. where common sense is the only clue against word order, it follows common sense at least 70% of the time. most of the rest is "unclear", because the question never says that common sense counts.
5. answers given straight away are wrong more often than answers after thinking.

## how it will be counted

- for each combination: how often haiku says the first noun, the second, or "unclear". "unclear" is not lumped in with wrong.
- the sentence is the unit, not the answer. two answers to one sentence are not two pieces of evidence, so the intervals come from resampling sentences.
- 10 of the 510 are "helped" with musa first, which haiku is known to get wrong. every number is given with and without them.
- then beside people: taman (1993) gave 100 arabic speakers sentences with these four clues, and reports that they leaned on agreement and case and used word order only when nothing else helped.

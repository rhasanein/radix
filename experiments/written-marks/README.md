# does it matter how the ending is written?

arabic can show who did it with a letter (the alif in `خالدا`), with a mark on the last letter (`خالدًا`), or with every vowel written (`خَالِدًا`). the guess, written before any answers: a model uses the ending better when a letter carries it than when a small mark does.

it doesn't look that way. claude haiku 5.5 read the ending in all three.

```
python -m radix ask --file marks.txt --times 6 --model claude-haiku-5-5 --out marks.jsonl
```

66 sentences, each asked 6 times in arabic and 6 in english: 792 questions, $0.06, effort medium. sentences: `marks.txt`. data: `2026-12-25-marks-haiku.jsonl`.

every sentence with an ending has a partner with the same names in the same order and the roles swapped, so always naming the first one gets half of these right and never both of a pair.

| how the ending is written | example | sentences | doer first | receiver first |
| --- | --- | --- | --- | --- |
| a letter, on the receiver only | ضرب خالدا زيد | 12 | 36/36 | 36/36 |
| a mark on both names | ضرب خالدًا زيدٌ | 24 | 72/72 | 72/72 |
| every mark | ضَرَبَ خَالِدًا زَيْدٌ | 24 | 72/72 | 71/72 |

- the one mistake was `سَاعَدَتْ مَرْيَمَ فَاطِمَةُ`, once in 6 tries. it named maryam, the first name.
- the other 6 sentences show no ending (`ضربت مريم فاطمة`), so only word order is left. haiku named the first one 36 times out of 36 and never said "unclear".
- english: 396/396.

## noticed afterwards

answers took more tokens when the receiver came first: about 200 on average, against 83 when the doer did. that includes haiku's hidden thinking. so it gets both right, but one seems to take more work. i saw this after looking at the answers, so it is an idea to test, not a result.

## caveats

one model, four names and three verbs. scores this close to perfect can't show a small difference between the three ways of writing. the letter labels one name and the marks label both, so those rows aren't an even comparison either.

none of these sentences has musa in it. the ones haiku got wrong in `../who-did-what/` haven't been asked again with the choices in both orders.

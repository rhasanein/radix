# who did what, first run

does claude read the arabic ending that says who did it, or guess? in these few sentences claude haiku 5.5 usually reads it, but there is one it gets wrong every time.

## 1. the director looks for a weak spot

```
python -m radix lab --model claude-haiku-5-5 --out lab.jsonl
```

the director (claude opus 5.6) picked its own sentences and asked haiku 55 questions, for $0.25. data: `2026-12-24-director-haiku.jsonl`.

haiku got every english twin (11 of 11) and every easy arabic sentence (5 of 5). of the arabic questions where the clues disagree, it got 25 of 39. the 14 mistakes:

- 7 said musa was the helper when someone helped musa. that is every "helped musa" question it was asked in arabic.
- 5 said "unclear" to `أكل الخبز موسى` (musa ate the bread) and `حمل الخبز موسى` (musa carried the bread). only common sense settles those, and the question never says common sense counts, so these are partly the question's fault.
- 2 said "unclear" to a sentence it got right the other two times.

the director chose sentences because of earlier mistakes, so 25 of 39 is not a score. it only says where to look.

## 2. a fixed list, changing one word at a time

```
python -m radix ask "ساعدت موسى ليلى" "ساعدت عيسى ليلى" "ضربت موسى ليلى" --times 10 --model claude-haiku-5-5 --out helped-musa.jsonl
python -m radix ask "ساعدت موسى ليلى" --times 10 --model claude-sonnet-5-6 --out helped-musa-sonnet.jsonl
```

in all three, layla did it: the ت on the verb is feminine, and she is the only woman in the sentence. word order points the other way. data: `2026-12-24-helped-musa-haiku.jsonl` and `2026-12-24-helped-musa-sonnet.jsonl`, both at effort medium.

| sentence | meaning | model | arabic | english |
| --- | --- | --- | --- | --- |
| ساعدت موسى ليلى | layla helped musa | haiku 5.5 | 0/10 | 10/10 |
| ساعدت عيسى ليلى | layla helped isa | haiku 5.5 | 7/10 | 10/10 |
| ضربت موسى ليلى | layla hit musa | haiku 5.5 | 9/10 | 10/10 |
| ساعدت موسى ليلى | layla helped musa | sonnet 5.6 | 10/10 | 10/10 |

- haiku said musa helped layla all 10 times. change the verb or the name and it mostly reads the ت again, so neither "helped" nor "musa" is enough alone.
- with isa, its 3 misses were all "unclear". it never said isa did it.
- sonnet reads the same sentence right every time, so the sentence can be read. it cost about 12 times more per question ($0.0016 against $0.00013).

## why

my guess is the story of musa in the training data. he helps two women water their flock (quran 28:23-24), so haiku may expect musa to be the one who helps, and that beats the ت. nothing here tests it yet.

a first test is to put musa second, so word order no longer points to him: `ساعدت ليلى موسى` (layla helped musa) and `ساعد عيسى موسى` (isa helped musa). if haiku still says musa helped, something pulls him into that role. if it gets them right, he only wins when he also comes first. either way it wouldn't show that the story is the cause: that needs other verbs and other famous names.

## caveats

this is three sentences and two models, and asking one sentence 10 times says how steady the answer is, not how the model does on arabic. the next list should be longer and written before any answers are seen.

# iterated learning, first run

```
python -m radix chain --learner claude --model claude-haiku-5-5 --chains 3 --bottleneck 12 --out chains.jsonl
```

claude haiku 5.5, effort medium, 3 chains per starting language, 10 generations, each learner taught 12 of 48 words. 90 calls, $0.11. data: `2026-12-20-haiku-bottleneck12.jsonl` (written before runs recorded their own settings).

every line keeps its words, so any metric can be worked out again. do that for `transmission_error` and `unseen_accuracy`: the ones in this file were saved before those two learned to ignore hyphens, so they count `dak-mi` becoming `dakmi` as a change. the numbers below are not affected.

## what happened

topographic similarity (do similar meanings get similar words), generation 0 → 10:

| start | chain 0 | chain 1 | chain 2 |
| --- | --- | --- | --- |
| agglutinative | 0.87 → 0.86 | 0.85 → 0.86 | 0.76 → 0.78 |
| intermediate | 0.79 → 0.77 | 0.78 → 0.73 | 0.80 → 0.82 |
| fusional | 0.44 → 0.66 | 0.50 → 0.72 | 0.47 → 0.69 |

- agglutinative languages came through almost untouched. when claude never saw a person marker it invented a new one and kept using it.
- every fusional chain grew structure, but inside the syllable, not by splitting endings into pieces. chain 1, "walk" in the 12 cells:

```
gen 0   gok-ti gok-be gok-vo gok-ro gok-ju gok-ki gok-mo gok-ve gok-pu gok-ba gok-nu gok-ko
gen 9   tor-bu tor-be tor-mu tor-me tor-nu tor-ne tor-su tor-se tor-pu tor-pe tor-tu tor-te
```

  by generation 9 the consonant says person and number and the vowel says tense (u present, e past). chains 0 and 2 drifted the same way, less cleanly (i/e in chain 0; e and u competing in chain 2).
- intermediate chain 1 moved from (person)(number, tense) toward (person, number)(tense): `gok-to` "I walk" became `gok-to-ke`, and "we" got its own person marker `mu`. the same split the fusional chains found.
- hidden verbs got new stems, and claude reached for `tor` in three different chains.

the hyphen-based compositionality score missed all of this (it stays at 0 for fusional chains), which is why topsim was added.

## caveats
3 chains per condition, one model, one seed. the next run should use more chains and seeds, and other models, before any of this is a claim.

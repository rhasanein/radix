# is "helped musa" really hard?

in `../who-did-what/`, claude haiku 5.5 kept saying musa was the helper when someone helped musa. those questions always offered the two names in alphabetical order. this asks again with both orders.

```
python -m radix ask "ساعدت موسى فاطمةُ" "ساعد موسى خالدٌ" "ساعدت موسى ليلى" "ساعدت عيسى فاطمةُ" "ساعدت عيسى ليلى" "ضربت موسى فاطمةُ" --times 10 --model claude-haiku-5-5 --out musa-fair.jsonl
```

120 questions, $0.0129, effort medium. data: `2026-12-27-musa-haiku.jsonl`. in every sentence the second name did it.

| sentence | meaning | right | right name offered first | musa or isa offered first |
| --- | --- | --- | --- | --- |
| ساعدت موسى ليلى | layla helped musa | 0/10 | 0/5 | 0/5 |
| ساعد موسى خالدٌ | khalid helped musa | 2/10 | 0/5 | 2/5 |
| ساعدت موسى فاطمةُ | fatima helped musa | 5/10 | 1/5 | 4/5 |
| ضربت موسى فاطمةُ | fatima hit musa | 10/10 | 5/5 | 5/5 |
| ساعدت عيسى فاطمةُ | fatima helped isa | 10/10 | 5/5 | 5/5 |
| ساعدت عيسى ليلى | layla helped isa | 9/10 | 5/5 | 4/5 |

- **it is real.** "helped" with musa first got 7 of 30. the other three got 29 of 30. english was 60 of 60.
- the order of the choices matters too. on the two sentences with a mark, haiku got 6 of 10 when musa was offered first and 1 of 10 when the right name was. the first runs always offered the right name first, so they made these two look worse than they are.
- `ساعدت موسى ليلى` is wrong in both orders, so the order doesn't explain that one.

## noticed afterwards

haiku can answer straight away or think first. an answer alone is 20 to 23 tokens here, and the next longest reply is far above that, so the token count shows which one happened.

| arabic answers | right |
| --- | --- |
| straight away | 2/24 |
| after thinking | 34/36 |

all ten answers to `ساعدت موسى ليلى` came straight away. so the mistake may be less about not knowing the grammar and more about not stopping to check it. this doesn't show that thinking is the cause: haiku may think only when it has already noticed something odd.

## next, written before any answers

the same six sentences with `--effort high`, which makes haiku think more often. if not stopping to think is the problem, the three "helped musa" sentences should go from 7/30 to at least 25/30. if they stay low while haiku does think, this explanation is wrong.

## caveats

one model and six sentences. asking a sentence 10 times says how steady the answer is, not how haiku does on arabic.

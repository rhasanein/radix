# does root-pattern morphology in the arabic language attenuate the universal shape bias?

**raghad hasanein**
symsys 195w: does language influence thought? · advisor: dr. noah hermalin · march 2026

## motivation

human thought diverges in numerous ways, and exploring this variation is profoundly intertwined with the very tool we use to externalize it: language. whether spoken, written, or exercised through other signals, language serves as more than a communication vessel, and pursuing its inquiries has become foundational to the field of linguistics, namely the core question of whether language influences thought.

in this project, i propose the hypothesis that there is a contrast between the cognitive habits of speakers of strictly concatenative languages (e.g., english) and those of non-concatenative, root-and-pattern languages (e.g., arabic). the experiment is implemented through radix, a game. the hypothesis, guided by dr. hermalin and refined through a stanford paper on the shape bias and communicative efficiency (portelance et al., 2021), is not that arabic speakers will ignore shape entirely, but that they will show a significant attenuation of the shape bias relative to english speakers, preferring internal texture over outer form, which reflects the nature of their language. the shapes are deliberately abstract (blobs rather than geometric forms) to control for the universal shape bias, and internal variation uses stripe texture rather than countable dots to eliminate number-marking confounds.

this inquiry into morphological architecture is quite personal, i must say; i have spoken arabic my entire life, and i have long been fascinated by its grammar. we can think of its morphological system as a rhizomatic tree, with the root carrying the greatest semantic weight, branching into derivations. one might argue that english is not purely concatenative, citing its ablaut patterns (*sing, sang, sung*). however, according to bybee and moder (1983), the most productive english ablaut class (with ~18 members) operates through phonological similarity to a prototype: speakers assign new verbs to it based on sound, not by applying generative morphological rules, as the semantically aware grammatical engine of the arabic lexicon does. this is a necessary distinction, as it lends legitimacy to this specific inquiry.

additionally, despite the profound cognitive implications of linguistic diversity, historical bias toward english and other indo-european languages has distorted existing psycholinguistic theory toward linear, stem-and-affix processing as the assumed universal mode of morphological representation, and arabic remains significantly understudied. ultimately, radix asks: does the continuous cognitive habit of extracting internal structure (roots, in arabic) from an external frame seep into non-linguistic visual categorization?

## literature review

the foundational inquiry of my question is inherent to the sapir-whorf hypothesis, which suggests that the structure of a language influences its speakers' dimensions of experience. as kay and kempton (1984) show, modern empirical research rejects the extreme stance that language absolutely determines thought, in favor of a more modest relativity.

on grammatical structures that direct attention, lucy and gaskins (2001) compared object classification preferences in english and yucatec maya speakers. the two languages differ fundamentally in how they encode individuation: english nouns for discrete objects encode quantification as part of their basic meaning, whereas yucatec nouns treat all inanimate objects as quantificationally neutral and draw attention to material composition. lucy and gaskins found that this grammatical difference predicted non-linguistic behavior: when presented with objects and asked to choose the most similar alternative, english speakers overwhelmingly matched by shape, while yucatec speakers matched by material. both strategies are rational, but they diverge along the axis that each language grammatically centers. notably, this effect was not reducible to task strategy; rather, it reflected a profound difference in the habit of attention that each language directs.

imai and gentner (1997) extend this finding developmentally, comparing english- and japanese-speaking children and adults on a word extension task. japanese, like yucatec, is a classifier language that does not grammatically distinguish count from mass nouns, and thus does not center shape-based individuation. while both groups treated complex objects similarly (extending names by shape), they diverged for simple objects and substances, with english speakers weighting shape and japanese speakers weighting material. even more surprisingly, this divergence appeared very early on (at the age of 2), which suggests that language begins to shape categorization habits before explicit consciousness develops. their gradient effect is particularly relevant here: the shape bias is not simply present or absent across languages, but stronger or weaker depending on the habitual encoding in each language.

additionally, majid et al. (2004) expand this principle beyond object categorization to spatial cognition. this establishes the theoretical backbone of the present paper: grammatical structure does not solely describe how speakers talk about the world; it shapes how they habitually attend to it.

the cognitive habits documented above all arise from differences in how languages grammatically encode external properties of referents, namely number, individuation, and spatial direction. i propose a different but analogous mechanism: the morphological architecture of a language, specifically the way it constructs meaning within a word, can habituate speakers to attending to internal structure over boundary form.

it is necessary to understand what makes arabic morphology structurally distinctive. in most indo-european and afro-asiatic languages outside the semitic family, morphology is concatenative: meaning is built by chaining discrete units; a stem occupies the center, and affixes attach to its left or right boundary. the surface form of the word is therefore a linear sequence, and meaning is recoverable by a left-to-right parse of that sequence. mccarthy (1981) identified this as the dominant, but not universal, mode of word formation and proposed the alternative instantiated in arabic. in arabic, surface word forms are not built by concatenation but by the interleaving of two abstract morphemic units onto a template. the consonantal root, typically three consonants, carries the core semantic meaning and is distributed discontinuously through the word. the word pattern, composed primarily of vowels, specifies phonological structure and morphosyntactic properties. neither unit appears as an isolable surface string; both must be internally reconstructed by the language processor every time a word is encountered. to exemplify, the root k-t-b, carrying the semantic field of writing, surfaces in *kataba* (he wrote), *kitaabun* (book), *maktabun* (office), and *kaatibun* (writer): forms that share no isolable string of segments.

boudelaa and marslen-wilson (2015) provide experimental evidence that arabic roots and word patterns function as genuine abstract cognitive entities, not merely convenient linguistic descriptions. across five cross-modal priming experiments covering the major subdivisions of the arabic lexicon (deverbal nouns, verbs, and primitive nouns), they demonstrate that words sharing a root morpheme prime each other strongly, and that this priming is independent of semantic transparency: a word whose meaning is ambiguous with respect to its root still primes other words sharing that root just as strongly as a semantically transparent pair. this suggests that the processing is genuinely morphological, operating on abstract structural units that persist beneath the surface even when meaning does not make them obvious.

before the hypothesis can be evaluated, a confound must be addressed: human visual categorization is not neutral. it carries a default preference for outer boundary form over other perceptual dimensions such as texture, color, or material, and this tendency is the shape bias. portelance et al. (2021) suggest that the shape bias emerges in neural emergent-communication agents when there is sufficient communicative need to distinguish objects by shape. when agents are trained on games that require shape discrimination, they develop lexical categories organized by shape and show a corresponding shape bias, while color and texture distinctions become less encoded as shape becomes more communicatively necessary. taking this into consideration, the prediction, again, is not that arabic speakers are insensitive to shape, or that english speakers are insensitive to internal features; both groups perceive both dimensions. the prediction is that the relative weighting of outer boundary versus internal texture in ambiguous categorization decisions will differ systematically between the two groups.

## project description

> **play the experiment:** [rhasanein.github.io/radix/experiment](https://rhasanein.github.io/radix/experiment/) · code in [`experiment/`](../experiment/)

[![a radix trial: a target blob above three options](figure1-trial.png)](https://rhasanein.github.io/radix/experiment/)

*figure 1. a radix trial. one option shares the target's outline, one shares its texture, and one shares neither; their order is shuffled on every trial. click the figure to play.*

radix (figure 1) is a game whose name grafts onto arabic morphology and, personally, onto numeral systems. the task is simple: participants are shown abstract visual objects and asked to group a target with one of several match options. each trial presents a target blob at the top center and asks the participant to select its closest match from the options below. the critical manipulation is that matches vary in two dimensions: boundary (the outer contour of the blob, analogous to the linear, concatenative stem of an english word) and internal texture (a striped fill analogous to the interleaved arabic root-pattern threading). a participant who consistently selects the boundary match is behaving like a concatenative processor, reading meaning off the outside; a participant who consistently selects the texture match is behaving like a root-pattern processor, reconstructing meaning from internal structure. the third option controls for random responding and allows the response distribution to be meaningfully interpreted.

this repository builds the task as a web game: [`experiment/`](../experiment/) presents four trials (two outlines × two textures), records each choice with its response time, and exports the results as a csv. a lasso tool, in which participants would physically circle their chosen option, is still planned. the study was conducted as a pilot with a small but theoretically motivated sample: three monolingual english speakers and three arabic speakers for whom english functions only as a lingua franca.

## results and future work

the results were consistent with the hypothesis that arabic morphology habituates speakers to privileging internal structure over surface boundary in visual categorization. across the trial set, arabic-speaking participants selected the internal texture match (the option sharing the target's stripe pattern but not its outer contour) on approximately 66% of trials, while english-speaking participants selected it on approximately 33% of trials, preferring the boundary-matching option at a comparable rate. this produces a 33-percentage-point gap between the two groups in the predicted direction: arabic speakers weighted internal texture more heavily, and english speakers weighted outer boundary more heavily.

however, it is important to be precise about what these numbers can and cannot support: with three participants per group, no statistical inference is possible. the most immediate priority for future work is therefore scale; a replication with a minimum of thirty participants per group (ideally more) would provide the statistical power necessary to determine whether the observed directional difference is reliable.

recruitment should also control carefully for bilingualism. the arabic-speaking participants in this pilot were selected on the criterion that arabic is their primary language of daily life, but a larger study would need to formally assess language dominance, age of acquisition, and fluency in english (or lack thereof), since attenuation of arabic morphological habits through sustained english exposure is a confound. i reckon this is likely, given that most media consumed globally favors american english.

finally, future work should consider the relationship between arabic morphological awareness and task performance within the arabic-speaking group, as not all arabic speakers have equal explicit awareness of root-pattern structure. a more accurate variable may be the internalization of root-pattern morphology specifically, rather than arabic cultural background or some other correlated variable.

## bibliography

boudelaa, s., & marslen-wilson, w. d. (2015). structure, form, and meaning in the mental lexicon: evidence from arabic.

bybee, j. l., & moder, c. l. (1983). morphological classes as natural categories.

imai, m., & gentner, d. (1997). a cross-linguistic study of early word meaning: universal ontology and linguistic influence.

kay, p., & kempton, w. (1984). what is the sapir-whorf hypothesis?

lucy, j. a., & gaskins, s. (2001). grammatical categories and the development of classification preferences: a comparative approach. in m. bowerman & s. c. levinson (eds.).

majid, a., bowerman, m., kita, s., haun, d. b. m., & levinson, s. c. (2004). can language restructure cognition? the case for space.

mccarthy, j. j. (1981). a prosodic theory of nonconcatenative morphology.

portelance, e., frank, m. c., jurafsky, d., sordoni, a., & laroche, r. (2021). the emergence of the shape bias results from communicative efficiency.

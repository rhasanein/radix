# Does Root-Pattern Morphology in the Arabic Language Attenuate the Universal Shape Bias?

**Raghad Hasanein**
SymSys 195W: Does Language Influence Thought? · Advisor: Dr. Noah Hermalin · March 2026

## Motivation

Human thought diverges in numerous ways, and exploring this variation is profoundly intertwined with the very tool we use to externalize it: language. Whether spoken, written, or exercised through other signals, language serves as more than a communication vessel, and pursuing its inquiries has become foundational to the field of linguistics, namely the core question of whether language influences thought.

In this project, I propose the hypothesis that there is a contrast between the cognitive habits of speakers of strictly concatenative languages (e.g., English) and those of non-concatenative, root-and-pattern languages (e.g., Arabic). The experiment is implemented through Radix, a game. The hypothesis, guided by Dr. Hermalin and refined through a Stanford paper on the shape bias and communicative efficiency (Portelance et al., 2021), is not that Arabic speakers will ignore shape entirely, but that they will show a significant attenuation of the shape bias relative to English speakers, preferring internal texture over outer form, which reflects the nature of their language. The shapes are deliberately abstract (blobs rather than geometric forms) to control for the universal shape bias, and internal variation uses stripe texture rather than countable dots to eliminate number-marking confounds.

This inquiry into morphological architecture is quite personal, I must say; I have spoken Arabic my entire life, and I have long been fascinated by its grammar. We can think of its morphological system as a rhizomatic tree, with the root carrying the greatest semantic weight, branching into derivations. One might argue that English is not purely concatenative, citing its ablaut patterns (*sing, sang, sung*). However, according to Bybee and Moder (1983), the most productive English ablaut class (with ~18 members) operates through phonological similarity to a prototype: speakers assign new verbs to it based on sound, not by applying generative morphological rules, as the semantically aware grammatical engine of the Arabic lexicon does. This is a necessary distinction, as it lends legitimacy to this specific inquiry.

Additionally, despite the profound cognitive implications of linguistic diversity, historical bias toward English and other Indo-European languages has distorted existing psycholinguistic theory toward linear, stem-and-affix processing as the assumed universal mode of morphological representation, and Arabic remains significantly understudied. Ultimately, Radix asks: does the continuous cognitive habit of extracting internal structure (roots, in Arabic) from an external frame seep into non-linguistic visual categorization?

## Literature Review

The foundational inquiry of my question is inherent to the Sapir-Whorf hypothesis, which suggests that the structure of a language influences its speakers' dimensions of experience. As Kay and Kempton (1984) show, modern empirical research rejects the extreme stance that language absolutely determines thought, in favor of a more modest relativity.

On grammatical structures that direct attention, Lucy and Gaskins (2001) compared object classification preferences in English and Yucatec Maya speakers. The two languages differ fundamentally in how they encode individuation: English nouns for discrete objects encode quantification as part of their basic meaning, whereas Yucatec nouns treat all inanimate objects as quantificationally neutral and draw attention to material composition. Lucy and Gaskins found that this grammatical difference predicted non-linguistic behavior: when presented with objects and asked to choose the most similar alternative, English speakers overwhelmingly matched by shape, while Yucatec speakers matched by material. Both strategies are rational, but they diverge along the axis that each language grammatically centers. Notably, this effect was not reducible to task strategy; rather, it reflected a profound difference in the habit of attention that each language directs.

Imai and Gentner (1997) extend this finding developmentally, comparing English- and Japanese-speaking children and adults on a word extension task. Japanese, like Yucatec, is a classifier language that does not grammatically distinguish count from mass nouns, and thus does not center shape-based individuation. While both groups treated complex objects similarly (extending names by shape), they diverged for simple objects and substances, with English speakers weighting shape and Japanese speakers weighting material. Even more surprisingly, this divergence appeared very early on (at the age of 2), which suggests that language begins to shape categorization habits before explicit consciousness develops. Their gradient effect is particularly relevant here: the shape bias is not simply present or absent across languages, but stronger or weaker depending on the habitual encoding in each language.

Additionally, Majid et al. (2004) expand this principle beyond object categorization to spatial cognition. This establishes the theoretical backbone of the present paper: grammatical structure does not solely describe how speakers talk about the world; it shapes how they habitually attend to it.

The cognitive habits documented above all arise from differences in how languages grammatically encode external properties of referents, namely number, individuation, and spatial direction. I propose a different but analogous mechanism: the morphological architecture of a language, specifically the way it constructs meaning within a word, can habituate speakers to attending to internal structure over boundary form.

It is necessary to understand what makes Arabic morphology structurally distinctive. In most Indo-European and Afro-Asiatic languages outside the Semitic family, morphology is concatenative: meaning is built by chaining discrete units; a stem occupies the center, and affixes attach to its left or right boundary. The surface form of the word is therefore a linear sequence, and meaning is recoverable by a left-to-right parse of that sequence. McCarthy (1981) identified this as the dominant, but not universal, mode of word formation and proposed the alternative instantiated in Arabic. In Arabic, surface word forms are not built by concatenation but by the interleaving of two abstract morphemic units onto a template. The consonantal root, typically three consonants, carries the core semantic meaning and is distributed discontinuously through the word. The word pattern, composed primarily of vowels, specifies phonological structure and morphosyntactic properties. Neither unit appears as an isolable surface string; both must be internally reconstructed by the language processor every time a word is encountered. To exemplify, the root k-t-b, carrying the semantic field of writing, surfaces in *kataba* (he wrote), *kitaabun* (book), *maktabun* (office), and *kaatibun* (writer): forms that share no isolable string of segments.

Boudelaa and Marslen-Wilson (2015) provide experimental evidence that Arabic roots and word patterns function as genuine abstract cognitive entities, not merely convenient linguistic descriptions. Across five cross-modal priming experiments covering the major subdivisions of the Arabic lexicon (deverbal nouns, verbs, and primitive nouns), they demonstrate that words sharing a root morpheme prime each other strongly, and that this priming is independent of semantic transparency: a word whose meaning is ambiguous with respect to its root still primes other words sharing that root just as strongly as a semantically transparent pair. This suggests that the processing is genuinely morphological, operating on abstract structural units that persist beneath the surface even when meaning does not make them obvious.

Before the hypothesis can be evaluated, a confound must be addressed: human visual categorization is not neutral. It carries a default preference for outer boundary form over other perceptual dimensions such as texture, color, or material, and this tendency is the shape bias. Portelance et al. (2021) suggest that the shape bias emerges in neural emergent-communication agents when there is sufficient communicative need to distinguish objects by shape. When agents are trained on games that require shape discrimination, they develop lexical categories organized by shape and show a corresponding shape bias, while color and texture distinctions become less encoded as shape becomes more communicatively necessary. Taking this into consideration, the prediction, again, is not that Arabic speakers are insensitive to shape, or that English speakers are insensitive to internal features; both groups perceive both dimensions. The prediction is that the relative weighting of outer boundary versus internal texture in ambiguous categorization decisions will differ systematically between the two groups.

## Project Description

> **Play the experiment:** the task described below is built as a small web game in [`experiment/`](../experiment/) *(in progress)*.

![A Radix trial: a striped target blob above three options](figure1-trial-mockup.png)

*Figure 1. Design mockup of a Radix trial. Option 1 shares the target's outline, Option 2 shares its texture, and Option 3 shares neither.*

Radix (Figure 1) is a game whose name grafts onto Arabic morphology and, personally, onto numeral systems. The task is simple: participants are shown abstract visual objects and asked to group a target with one of several match options. Each trial presents a target blob at the top center and asks the participant to select its closest match from the options below. The critical manipulation is that matches vary in two dimensions: boundary (the outer contour of the blob, analogous to the linear, concatenative stem of an English word) and internal texture (a striped fill analogous to the interleaved Arabic root-pattern threading). A participant who consistently selects the boundary match is behaving like a concatenative processor, reading meaning off the outside; a participant who consistently selects the texture match is behaving like a root-pattern processor, reconstructing meaning from internal structure. The third option controls for random responding and allows the response distribution to be meaningfully interpreted.

This repository builds the task as a web game: [`experiment/`](../experiment/) presents four trials (two outlines × two textures), records each choice with its response time, and exports the results as a CSV. A lasso tool, in which participants would physically circle their chosen option, is still planned. The study was conducted as a pilot with a small but theoretically motivated sample: three monolingual English speakers and three Arabic speakers for whom English functions only as a lingua franca.

## Results and Future Work

The results were consistent with the hypothesis that Arabic morphology habituates speakers to privileging internal structure over surface boundary in visual categorization. Across the trial set, Arabic-speaking participants selected the internal texture match (the option sharing the target's stripe pattern but not its outer contour) on approximately 66% of trials, while English-speaking participants selected it on approximately 33% of trials, preferring the boundary-matching option at a comparable rate. This produces a 33-percentage-point gap between the two groups in the predicted direction: Arabic speakers weighted internal texture more heavily, and English speakers weighted outer boundary more heavily.

However, it is important to be precise about what these numbers can and cannot support: with three participants per group, no statistical inference is possible. The most immediate priority for future work is therefore scale; a replication with a minimum of thirty participants per group (ideally more) would provide the statistical power necessary to determine whether the observed directional difference is reliable.

Recruitment should also control carefully for bilingualism. The Arabic-speaking participants in this pilot were selected on the criterion that Arabic is their primary language of daily life, but a larger study would need to formally assess language dominance, age of acquisition, and fluency in English (or lack thereof), since attenuation of Arabic morphological habits through sustained English exposure is a confound. I reckon this is likely, given that most media consumed globally favors American English.

Finally, future work should consider the relationship between Arabic morphological awareness and task performance within the Arabic-speaking group, as not all Arabic speakers have equal explicit awareness of root-pattern structure. A more accurate variable may be the internalization of root-pattern morphology specifically, rather than Arabic cultural background or some other correlated variable.

## Bibliography

Boudelaa, S., & Marslen-Wilson, W. D. (2015). Structure, form, and meaning in the mental lexicon: Evidence from Arabic.

Bybee, J. L., & Moder, C. L. (1983). Morphological classes as natural categories.

Imai, M., & Gentner, D. (1997). A cross-linguistic study of early word meaning: Universal ontology and linguistic influence.

Kay, P., & Kempton, W. (1984). What is the Sapir-Whorf hypothesis?

Lucy, J. A., & Gaskins, S. (2001). Grammatical categories and the development of classification preferences: A comparative approach. In M. Bowerman & S. C. Levinson (Eds.).

Majid, A., Bowerman, M., Kita, S., Haun, D. B. M., & Levinson, S. C. (2004). Can language restructure cognition? The case for space.

McCarthy, J. J. (1981). A prosodic theory of nonconcatenative morphology.

Portelance, E., Frank, M. C., Jurafsky, D., Sordoni, A., & Laroche, R. (2021). The emergence of the shape bias results from communicative efficiency.

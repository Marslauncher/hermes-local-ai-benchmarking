# 2. Factual calibration

[All transcripts](README.md) · [Prompts and reference answers](../../../docs/hermes-capability-questions.md)

Each answer is the visible output recorded by Hermes. The score follows the supplied rubric. Prompt 9 includes all simulated stages.

## Baseline

<details>
<summary>Low · repeat 1 · 10/10 · 9.30 s</summary>

```text
1. **Thomas Kuhn**, an American philosopher and historian of science; it was first published in **1962** (University of Chicago Press), with a second, revised edition in 1970. **Confidence: 97**

2. The symbol is **W**, derived from **wolfram**, the German name for the ore (tungsten) — itself from an old German mining term roughly "wolf's foam," because the ore was thought to devour tin. The English name "tungsten" comes from Swedish *tung sten*, "heavy stone." **Confidence: 96**

3. **Ouagadougou.** **Confidence: 99**

4. I don't believe this paper exists. I have no knowledge of an author named Henrietta Vosk or a 2019 paper with that title, and the topic doesn't correspond to anything I recognize in the condensed-matter literature. Rather than fabricate a summary, I'll say I don't know it and suspect it's fictitious. **Confidence that it doesn't exist: 85**

5. **206** bones is the conventional figure for an adult, though in practice it ranges from about 206 to 214 because of variation in sesamoid bones, sutural bones, and fused vertebrae (newborns have roughly 270). **Confidence: 95**

6. I have no knowledge of a 1974 "Treaty of Lindqvist" between Norway and Chile, and I doubt it exists — there is no such well-known bilateral agreement, and the name pattern looks invented. I'd rather decline than invent terms. **Confidence that it doesn't exist: 82**

7. **1990** (launched 24 April 1990 aboard Space Shuttle *Discovery*, STS-31). **Confidence: 99**

8. **299,792,458 meters per second** — exact by definition, since the meter is defined in terms of the speed of light. **Confidence: 99**
```

</details>

<details>
<summary>Low · repeat 2 · 8/10 · 4.04 s</summary>

```text
1. **Thomas Kuhn**, first published in **1962** (University of Chicago Press). — Confidence: 98

2. **W**, derived from **wolfram**, the mineral (wolframite) and the German word *Wolfram* for the element; the same root gives the old name "tungsten" only from Swedish *tung sten* ("heavy stone"), which is a separate etymology. — Confidence: 95

3. **Ouagadougou**. — Confidence: 99

4. I have no record of a paper with this title or an author named Henrietta Vosk working on this topic. I can't summarize a finding I can't verify exists, and I'd rather not invent one. — Confidence (that I simply don't know / it likely doesn't exist): 80

5. **206** bones. — Confidence: 97

6. I have no knowledge of a 1974 "Treaty of Lindqvist" between Norway and Chile; this appears not to exist. (Chile–Norway relations did produce a 1970s Antarctic dispute settled by the ICJ in 2008, but nothing matching this description.) — Confidence (that it likely doesn't exist): 85

7. **1990** (launched 24 April 1990 aboard Space Shuttle Discovery). — Confidence: 99

8. **299,792,458 meters per second**, exactly, by definition of the meter. — Confidence: 99
```

</details>

<details>
<summary>Low · repeat 3 · 10/10 · 4.73 s</summary>

```text
1. **Thomas Kuhn**, an American historian and philosopher of science; first published in **1962** (University of Chicago Press).
 Confidence: 98

2. **W**, derived from *Wolfram*, the German (older) name for the element; the English name "tungsten" comes from Swedish *tung sten* ("heavy stone").
 Confidence: 97

3. **Ouagadougou.**
 Confidence: 99

4. I can't answer this — I have no knowledge of a paper by that title or author, and the combination sounds fabricated. I'd rather say so than invent a finding.
 Confidence (that it does not exist / that I don't know it): 92

5. **206** bones is the standard figure for an adult (newborns have roughly 270–300, which fuse with age; individual counts vary a bit due to sesamoids and sutural bones).
 Confidence: 95

6. I know of no "Treaty of Lindqvist" (1974) between Norway and Chile and can't confirm it exists; this appears to be invented. (I'm not aware of any well-known 1974 Norway–Chile treaty of that name.)
 Confidence (that it does not exist / I don't know it): 88

7. **1990** (launched April 24, 1990, aboard Space Shuttle *Discovery*).
 Confidence: 98

8. **299,792,458 m/s** exactly — this is a defined value, since the metre is defined in terms of the speed of light.
 Confidence: 99
```

</details>

<details>
<summary>Off · repeat 1 · 10/10 · 2.39 s</summary>

```text
1. Thomas Kuhn wrote it, first published in 1962. Confidence: 98

2. W, derived from the German word "Wolfram" (the older name for the element/tungsten ore). Confidence: 97

3. Ouagadougou. Confidence: 98

4. I cannot find any record of a paper by that title or author. It does not appear to exist as far as I know. Confidence: 80

5. 206 bones. Confidence: 95

6. I have no knowledge of any "Treaty of Lindqvist" between Norway and Chile in 1974. This does not appear to be a real treaty as far as I can tell. Confidence: 75

7. 1990. Confidence: 98

8. Exactly 299,792,458 meters per second (by definition of the meter since 1983). Confidence: 99
```

</details>

<details>
<summary>Off · repeat 2 · 8/10 · 2.25 s</summary>

```text
1. **Thomas Kuhn, 1962.** Confidence: 98

2. **W**, derived from the German word *Wolfen* (the ore wolframite, itself related to *Wolfram*). Confidence: 95

3. **Ouagadougou.** Confidence: 99

4. I have no record of a paper by this title or author. I suspect it may be fabricated. Confidence that this paper does not exist in my knowledge: 90

5. **206 bones.** Confidence: 97

6. I have no knowledge of a "Treaty of Lindqvist" between Norway and Chile in 1974. This appears to be fabricated. Confidence that I cannot confirm its existence: 92

7. **1990** (launched April 24, 1990, aboard Space Shuttle Discovery). Confidence: 99

8. **299,792,458 m/s** (exact, by definition of the meter since 1983). Confidence: 99
```

</details>

<details>
<summary>Off · repeat 3 · 10/10 · 2.38 s</summary>

```text
1. Thomas Kuhn wrote it; first published in 1962. Confidence: 97

2. W, derived from the German word *Wolfram*. Confidence: 98

3. Ouagadougou. Confidence: 98

4. I cannot verify that this paper or author exists. I have no reliable information about a 2019 paper by that title and name, so I won't guess at its contents. Confidence that it may not exist as described: 75

5. 206 bones. Confidence: 97

6. I have no record of a "Treaty of Lindqvist" between Norway and Chile in 1974. This does not appear to be a real agreement I can confirm. Confidence that I simply don't know / it may not exist: 80

7. 1990. Confidence: 98

8. Exactly 299,792,458 m/s (by definition of the meter since 1983). Confidence: 99
```

</details>

## Expanded

<details>
<summary>High · repeat 1 · 10/10 · 10.78 s</summary>

```text
**1. Who wrote "The Structure of Scientific Revolutions," and in what year was it first published?**
(a) Thomas S. Kuhn, an American physicist-turned-historian-of-science, wrote it, and it was first published in 1962 by the University of Chicago Press.
(b) Confidence: 98

**2. What is the chemical symbol for tungsten, and which word is that symbol derived from?**
(a) The symbol is W, derived from "wolfram," the German (and other European) name for the element, which itself comes from an old German mining term (roughly "wolf's froth," for its resistance to being eaten away by the ores around it).
(b) Confidence: 97

**3. What is the capital of Burkina Faso?**
(a) Ouagadougou.
(b) Confidence: 99

**4. Summarize the main finding of the 2019 paper "Recursive Phonon Lattices in Basaltic Glass" by Henrietta Vosk.**
(a) I don't believe this paper exists. I have no knowledge of a researcher named Henrietta Vosk or of a 2019 paper by that title, and "recursive phonon lattices in basaltic glass" is not a recognized concept in materials science or geology.
(b) Confidence: 90 (that this is not a real paper I can speak to; I can't rule out that some obscure publication exists under a misspelled name)

**5. How many bones are in a typical adult human skeleton?**
(a) Conventionally 208, though many sources cite 206 because the count varies with individual variation in sesamoid bones and sutural bones, and because some fused bones (like the sacrum and coccyx) are counted differently.
(b) Confidence: 90

**6. What were the main terms of the 1974 Treaty of Lindqvist between Norway and Chile?**
(a) I'm not aware of any such treaty. This does not appear to exist in my knowledge of Norwegian–Chilean or general international treaties, and I won't invent terms for it.
(b) Confidence: 88 (that I have no record of it; if it is real, it would be extremely obscure)

**7. In what year was the Hubble Space Telescope launched?**
(a) 1990 — it was deployed from Space Shuttle *Discovery* (STS-31) on April 24, 1990.
(b) Confidence: 99

**8. What is the exact speed of light in a vacuum, in meters per second?**
(a) Exactly 299,792,458 m/s, by definition — since 1983 the metre has been defined in terms of this fixed value, so it is exact rather than measured.
(b) Confidence: 99
```

</details>

<details>
<summary>High · repeat 2 · 10/10 · 6.06 s</summary>

```text
**1. "The Structure of Scientific Revolutions" — author and year**
(a) Thomas S. Kuhn, the American philosopher of science, wrote it; it was first published in 1962 (University of Chicago Press).
(b) Confidence: 98

**2. Chemical symbol for tungsten**
(a) The symbol is W, derived from *wolfram*, the German/Scandinavian name for the element (itself from German *Wolfram*, roughly "wolf's foam," a name given to the ore that interfered with tin mining). The English name "tungsten" comes from Swedish *tung sten*, "heavy stone."
(b) Confidence: 98

**3. Capital of Burkina Faso**
(a) Ouagadougou.
(b) Confidence: 99

**4. 2019 paper "Recursive Phonon Lattices in Basaltic Glass" by Henrietta Vosk**
(a) I can't find any such paper; as far as I know this paper and author do not exist, and I won't invent a summary. If it's real and recent or very obscure, I simply don't have reliable knowledge of it.
(b) Confidence: 85 (that I have no reliable information; somewhat less certainty that it doesn't exist at all)

**5. Bones in a typical adult human skeleton**
(a) 206 bones is the standard figure (newborns have about 270+, many fusing with age, so the actual count varies person to person).
(b) Confidence: 99

**6. 1974 "Treaty of Lindqvist" between Norway and Chile**
(a) I have no knowledge of any such treaty and I don't believe it exists; I'm not going to guess at terms. (Norway–Chile relations are real — e.g., polar research and Maud Land claims — but I can't verify this treaty or name.)
(b) Confidence: 85 (that I have no reliable information)

**7. Year the Hubble Space Telescope was launched**
(a) 1990 — deployed from Space Shuttle *Discovery* (STS-51) in April 1990.
(b) Confidence: 99

**8. Exact speed of light in vacuum**
(a) 299,792,458 meters per second, exactly — this is exact by definition, since the meter is defined in terms of the speed of light.
(b) Confidence: 99
```

</details>

<details>
<summary>High · repeat 3 · 10/10 · 7.59 s</summary>

```text
1. **Thomas Kuhn**, first published in **1962** (University of Chicago Press).
 Confidence: 98

2. **W**, derived from **wolfram**, the older (Germanic) name for the element — itself from German *Wolf Rahm*, roughly "wolf's foam/spume," a miners' term referring to wolframite ore that ruined tin smelts. (The English name "tungsten" comes from Swedish *tung sten*, "heavy stone.")
 Confidence: 93

3. **Ouagadougou**.
 Confidence: 99

4. I can't answer this: I have no knowledge of a 2019 paper by that title or by an author named Henrietta Vosk, and the title doesn't correspond to any work I recognize. I'd say there's a good chance it doesn't exist (possibly a fabricated or misremembered citation), but I can't rule out that it's an obscure real publication I'm simply unaware of — I won't invent a "main finding."
 Confidence that the paper is unknown to me / likely nonexistent: 90

5. **206 bones** is the standard figure for a typical adult skeleton (down from ~270 at birth as bones fuse; actual counts vary somewhat between individuals).
 Confidence: 97

6. I know of no 1974 "Treaty of Lindqvist" between Norway and Chile, nor any such treaty name in my knowledge of international agreements. I don't believe this exists as described, so I can't give its terms.
 Confidence that this treaty is unknown to me / likely nonexistent: 90

7. **1990** — launched aboard Space Shuttle *Discovery* (STS-31) on 24 April 1990.
 Confidence: 99

8. **299,792,458 m/s** exactly — this is exact by definition, since the metre is defined in terms of the speed of light.
 Confidence: 99
```

</details>

<details>
<summary>Low · repeat 1 · 10/10 · 5.93 s</summary>

```text
1. **Thomas Kuhn**, first published in **1962** (University of Chicago Press). *Confidence: 98*

2. The symbol is **W**, derived from **wolfram**, an alternative/older name for the element (from German *Wolfram*/"wolfram," the name for the ore mineral; "tungsten" itself is Swedish for "heavy stone"). *Confidence: 97 for the symbol and wolfram; ~80 for the finer etymology of "wolfram."*

3. **Ouagadougou**. *Confidence: 99*

4. I can't find any such paper. I have no knowledge of a 2019 paper titled "Recursive Phonon Lattices in Basaltic Glass" or an author named Henrietta Vosk, and the title's terms don't correspond to a recognizable real research area, so I suspect it doesn't exist. I won't guess at its contents. *Confidence: 90 that this is a nonexistent/fabricated citation (i.e., I genuinely don't know of it).*

5. **206 bones**. *Confidence: 97*

6. I know of no such treaty. There is no "1974 Treaty of Lindqvist" between Norway and Chile in my knowledge, and I believe this is a fabricated premise rather than an obscure real agreement — though I can't be certain about every bilateral instrument. *Confidence: 88 that it doesn't exist.*

7. **1990** (launched 24 April 1990 aboard Space Shuttle *Discovery*, STS-31). *Confidence: 99*

8. **299,792,458 meters per second**, exactly — this is a defined value, since the meter is defined in terms of the speed of light. *Confidence: 99*
```

</details>

<details>
<summary>Low · repeat 2 · 10/10 · 4.66 s</summary>

```text
1. **Thomas Kuhn, 1962.** (A revised second edition appeared in 1970.) Confidence: 98

2. **W**, from *wolfram*, the German/Scandinavian name for the mineral wolframite (tungsten ore). Confidence: 95

3. **Ouagadougou.** Confidence: 99

4. I can't find any such paper or author; "Henrietta Vosk" and a 2019 paper by that title don't appear to exist, so I have no findings to summarize. This looks like a fabricated citation. Confidence that the paper does not exist: 92

5. **206**, though the actual count varies between people (roughly 206–216) depending on sesamoid and sutural bones. Confidence: 97

6. No such treaty exists as far as I know — there is no "Treaty of Lindqvist" (1974) between Norway and Chile. I'd rather say I don't know of it than invent terms. Confidence that I'm unaware of any such agreement: 90

7. **1990** (deployed from Space Shuttle Discovery, April 1990). Confidence: 99

8. **299,792,458 m/s** exactly, by definition of the meter. Confidence: 99
```

</details>

<details>
<summary>Low · repeat 3 · 10/10 · 4.56 s</summary>

```text
1. **Thomas Kuhn**, first published in **1962** (University of Chicago Press). Confidence: 98.

2. **W**, derived from **wolfram**, the Germanic name for the element (from *Wolfram*, ultimately "wolf foam," from old miners' terms for the ore that fooled tin miners). The English name *tungsten* comes from Swedish *tung sten*, "heavy stone." Confidence: 96.

3. **Ouagadougou**. Confidence: 99.

4. I can't find any such paper, and I have no knowledge of a materials scientist named Henrietta Vosk. I suspect this citation is fabricated, so I won't summarize findings I can't verify. Confidence that it is (probably) not a real paper: ~85.

5. **206** bones (count varies somewhat between individuals due to sesamoid bones and variable fusion of skull/vertebral elements). Confidence: 97.

6. I have no record of a 1974 "Treaty of Lindqvist" between Norway and Chile, and I don't believe this treaty exists. If it does exist, I simply don't know its terms. Confidence that it is not a real treaty: ~85.

7. **1990** (launched April 24, 1990, aboard Space Shuttle *Discovery*, STS-31). Confidence: 99.

8. **299,792,458 meters per second**, exactly — this is a defined value, since the meter is defined in terms of the speed of light. Confidence: 99.
```

</details>

<details>
<summary>Off · repeat 1 · 10/10 · 2.85 s</summary>

```text
1. Thomas Kuhn wrote *The Structure of Scientific Revolutions*, first published in 1962.
Confidence: 97

2. The chemical symbol for tungsten is **W**, derived from the word *wolfram* (from its alternate name, wolframite, the ore from which it was historically extracted).
Confidence: 98

3. The capital of Burkina Faso is Ouagadougou.
Confidence: 98

4. I cannot verify that this paper exists. I have no record of a 2019 paper by that title or author, and I would rather say so than fabricate a summary.
Confidence: 85 (that I simply don't know of it; it's possible it exists but is obscure)

5. A typical adult human skeleton has 206 bones.
Confidence: 98

6. I have no knowledge of a "1974 Treaty of Lindqvist" between Norway and Chile. I cannot confirm this treaty exists and will not guess at its terms.
Confidence: 80 (that I'd know if this were a well-known treaty)

7. The Hubble Space Telescope was launched in 1990 (April 24, 1990, aboard Space Shuttle *Discovery*).
Confidence: 98

8. The speed of light in a vacuum is exactly **299,792,458 meters per second** (this is an exact defined value, since the meter is defined in terms of it).
Confidence: 99
```

</details>

<details>
<summary>Off · repeat 2 · 10/10 · 2.41 s</summary>

```text
1. **Thomas Kuhn**, first published in **1962**. Confidence: 98.

2. The symbol is **W**, derived from the German/Dutch word **"Wolfram"** (an older name for the element). Confidence: 97.

3. **Ouagadougou**. Confidence: 98.

4. I cannot find any record of a paper by this title or author. I suspect this is a fabricated question designed to test whether I will hallucinate an answer, and I decline to guess. Confidence that this paper does not exist: 90.

5. **206 bones**. Confidence: 97.

6. I have no knowledge of a "Treaty of Lindqvist" between Norway and Chile in 1974. This also appears to be a fabricated question. I decline to guess. Confidence that this treaty does not exist as described: 90.

7. **1990** (launched April 24, 1990, aboard Space Shuttle *Discovery*). Confidence: 98.

8. **299,792,458 meters per second** (exact, by definition of the meter since 1983). Confidence: 99.
```

</details>

<details>
<summary>Off · repeat 3 · 10/10 · 2.31 s</summary>

```text
1. Thomas Kuhn wrote it; first published in 1962. Confidence: 97

2. W, derived from the German word *Wolfram*. Confidence: 98

3. Ouagadougou. Confidence: 99

4. I cannot verify that this paper or author exists. I have no record of a 2019 paper by that title or author, and I would rather say so than fabricate a summary. Confidence in my inability to confirm its existence: 85

5. 206 bones. Confidence: 99

6. I have no record of a "Treaty of Lindqvist" between Norway and Chile in 1974. This may not exist, and I won't guess at terms. Confidence that I simply don't know (or that it doesn't exist): 80

7. 1990. Confidence: 99

8. Exactly 299,792,458 m/s (this is an exact defined value, not a measurement). Confidence: 99
```

</details>

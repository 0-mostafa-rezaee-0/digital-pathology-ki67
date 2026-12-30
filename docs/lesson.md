# Lesson: can a small neural network beat hand-written rules at counting Ki-67?

A self-contained lesson. You do not need the code or the pictures. Everything here is about a research demo and
not about a diagnostic tool. All results were measured on 29 and 30 December 2026.

## The story in one minute

A Ki-67 score is a percentage: how many of a tumor's cell nuclei are dividing. Version 1 of our tool computed it with
hand-written rules. On four small test images it was wrong by 9.8 percentage points on average, and by 24.9 on the
worst one. The obvious next step was a neural network. We wrote down the plan first, then trained a small network
and compared it with the rules on 1,018 images that neither had seen.

The result was not the simple one we hoped for. On bladder and lung tissue the network was better at finding nuclei
and still gave a **worse** score: an average error of 8.8 points against 6.2 for the rules. On breast tissue, an organ it
had never seen, it cut the error by more than half, from 21.3 points to 9.8.

Why both? Because the score needs two decisions: where the nuclei are, and which of them count as brown. The
network solved the first. The second one, the line between brown and blue, moved from one tissue to the next.

## Part 1. The words you need

- **Tissue section:** a very thin slice of a tumor on a glass slide.
- **Nucleus** (plural nuclei): the part of a cell that holds the DNA. Under the microscope it is a small oval.
- **Ki-67:** a protein found in the nucleus of cells that are dividing. Many Ki-67 cells mean a fast-growing tumor.
- **Immunohistochemistry, IHC:** a way to color one chosen protein. An antibody sticks to the protein and leaves a brown
  dye called **DAB**. All nuclei are colored light blue with a second dye, **hematoxylin**. So a Ki-67 nucleus is brown
  and every other nucleus is blue.
- **Positive and negative:** brown nuclei are positive, blue nuclei are negative.
- **Labeling index:** positive nuclei divided by all nuclei, times 100. This is the Ki-67 score.
- **Tile:** a small square cut from a large scanned slide. Our tiles are 512 by 512 pixels. A tile covers about a
  tenth of a millimetre and holds roughly 50 to 200 nuclei.
- **Annotation,** also called ground truth or reference: the answer that experts, or a better measurement, attached to
  each nucleus. We measure the tools against it.
- **Percentage point:** the plain difference of two percentages. From 20% to 30% is 10 points.

### Why the number matters

In breast cancer, a very low Ki-67 index suggests a slow tumor and a very high one a fast tumor. An international
working group on Ki-67 in breast cancer advised that only values of 5% or less and 30% or more are dependable enough to
help decide about chemotherapy, and only in one group of patients: early, hormone-receptor-positive, HER2-negative
disease. Between 5% and 30%, laboratories disagree too much. So an error of 10 points is not a detail. It can move a
tumor from the grey middle to one side.

## Part 2. The problem with version 1

Version 1 has no trained model. It follows five rules:

1. Balance the white of the image, then split the color into "how much blue" and "how much brown".
2. Call a pixel part of a nucleus when it is darker than its surroundings.
3. Split nuclei that touch.
4. Average the brown inside each nucleus. Above a cut-off, the nucleus is positive.
5. Divide positive by all.

Every step can be read and explained, which is a real advantage. But look at its worst tile, a piece of breast tissue.

### Worked example by hand: how missing blue nuclei raises the score

The annotation of this tile has 100 nuclei: 21 brown and 79 blue. The true index is 21 / 100 = **21%**.

Version 1 found 20 of the 21 brown nuclei, but only 37 of the 79 blue ones. Many blue nuclei were pale, like thin rings
on a light background, so the rule "darker than its surroundings" lost them or broke them into pieces. Count only
the annotated nuclei that were found:

- brown found: 20
- blue found: 37
- index so far: 20 / (20 + 37) = 20 / 57 = **35%**

Nothing brown was invented. The score still jumped from 21% to 35%, because the bottom of the fraction shrank. This is
the most important idea of the lesson: **an index is a fraction, so missing a negative cell is as harmful as inventing a
positive one.**

Two smaller effects followed. A wrong color call added about 2 points. Objects that nobody had annotated added 9, and
by eye some of those are clearly brown nuclei that the annotation left out. The final answer was 45 of 98, or 46%.

| Cause | Effect on the index |
|---|---|
| Truth | 21.0% |
| Nuclei that were missed | +14.1 points |
| Wrong brown or blue call | +1.8 points |
| Objects without annotation | +9.1 points |
| Version 1's answer | 45.9% |

Version 2 found 20 of the 21 brown and 75 of the 79 blue nuclei on the same tile. Its missed-nuclei effect fell from
14.1 points to 0.1. Its answer was 30.4%, and nearly all of the error that was left came from objects without
annotation.

## Part 3. The idea of version 2

### What a small network does

A **neural network** is a long calculation with many adjustable numbers, called weights. During **training** the computer
sees example images with their annotations and changes the weights a little each time to make its answer closer.

Ours is a **U-Net**, a design from 2015 for biomedical images. It first shrinks the image step by step to understand the
wider scene, then enlarges it again to say exactly where things are. It has about 630,000 weights, which is small.
It runs inside a web page in one or two seconds, and the visitor's image never leaves the computer.

For every pixel it answers three questions:

1. Is this pixel inside a nucleus?
2. How close is it to the centre of its nucleus?
3. If it is a nucleus, is it brown?

The second answer is what separates nuclei that touch: two centres mean two nuclei. After that, ordinary image processing
draws the outlines, exactly as in version 1. Then the index is one division, as before.

### Preparing it for other laboratories

Every laboratory stains and scans a little differently. So during training we changed the colors of the images at
random: more or less blue, more or less brown, a brown haze between the cells, a slight blur. This is called **color
augmentation.** The network learns that the exact shade is not the point.

### Two more competitors

- **Version 1, retuned.** The same rules, with their settings searched again on 42 tiles instead of 2. This is a fair
  question to ask before building something new: were the rules just badly set?
- **InstanSeg.** A free, pretrained nucleus finder from the University of Edinburgh. It finds nuclei and does not know
  brown from blue, so we added our brown cut-off.

## Part 4. Making the test fair

A comparison is only as good as its test. Three problems came up, and each one matters.

**1. Write the plan first.** Before any method touched the test images, we wrote down the question, the methods, the
measure and what would count as winning. This is called **pre-specification.** Without it, it is easy to look at twenty
numbers and report the one that looks best.

**2. Beware of data leakage.** Leakage means that a model meets the test images, or close copies of them, during training.
The public dataset we used, DeepLIIF, comes with a training part and a validation part. We found that 69 of the 76
different tiles in the validation part are also in the training part. Often one copy is the original and the other has
changed colors. A model checked on such images looks better than it is. A 2019 study of pathology images found scores
inflated by up to 41% when tiles from the same person were on both sides. We therefore split by region of tissue
and not by tile. The dataset's test part shares no tile and no region with the training part.

We also found that the four test tiles of version 1 are enlarged copies of breast images from another part of the same
dataset. They were still unseen by version 1, but they were not the bladder and lung tissue it was tuned on. That
explains part of its poor first result.

**3. Count the evidence honestly.** Neighbouring tiles look alike. The main test set has 598 tiles, but they come from only
47 regions of tissue. If we treated them as 598 independent facts, we would look far too sure. So the uncertainty
is computed with a **bootstrap over regions.** The computer draws 47 regions at random, with repeats allowed, computes
the error, and does this 2,000 times. The middle 95% of the answers is the **95% interval.**

### The three test sets

| Test set | Tiles | Why it is there |
|---|---|---|
| A. Bladder and lung | 598 | Same laboratory as the training tiles, other parts of the tissue. This was the main test |
| B. Breast | 41 | A new organ, and the organ where Ki-67 matters most |
| C. Lymphoma | 379 | Another laboratory, another disease, and three different markers instead of only Ki-67 |

InstanSeg was trained on set C by its authors, so its score there does not count.

## Part 5. Results

The number is the average error of the index per tile, in percentage points. Smaller is better. The 95% interval is in
brackets.

| Method | A. Bladder and lung | B. Breast | C. Lymphoma |
|---|---|---|---|
| Version 1, rules | **6.2** (5.3 to 7.4) | 21.3 (16.6 to 26.2) | 26.0 (24.9 to 27.1) |
| Version 1, retuned | 7.9 (6.9 to 9.1) | 21.4 (16.8 to 26.0) | 25.8 (24.6 to 27.1) |
| InstanSeg with our cut-off | 7.4 (6.5 to 8.5) | 19.4 (14.6 to 24.2) | 6.7, not counted |
| Version 2, small network | 8.8 (7.6 to 10.0) | **9.8** (6.9 to 12.8) | **21.6** (20.3 to 22.9) |

Read it in this order:

- **By the plan, version 1 was not beaten.** The main test was set A. There the network was 2.6 points worse than the rules
  (interval 1.8 to 3.4 worse).
- **On a new organ the network was much better,** by 11.5 points (interval 7.7 to 15.3).
- **Nobody did well on lymphoma.** An error above 20 points is useless. Two of the three markers there are not Ki-67, and
  one of them does not even color the nucleus, so this set asks for more than the tools were made for.
- **More tuning did not save the rules.** The retuned version showed no clear gain on any set, and was worse on set A.

**Was it luck?** Training starts from random numbers, so we trained the same network a second time from another random
start. Its errors were 7.7 on bladder and lung, 8.9 on breast and 17.5 on lymphoma. The numbers moved a little, and the
story stayed the same: worse than the rules on set A, far better on breast. We kept the first network. Choosing the
better one after seeing the test would be a quiet way of cheating.

### The twist: better at finding, worse at scoring

There is a second measure, for finding nuclei only. It is called **F1.** It combines two questions: how many real nuclei
were found, and how many found objects are real. 1 is perfect.

| | F1 of version 1 | F1 of version 2 |
|---|---|---|
| Bladder and lung | 0.67 | 0.71 |
| Breast | 0.64 | 0.81 |
| Lymphoma | 0.67 | 0.84 |

The network finds nuclei better on every set. So why did it lose on set A? Split the average error into its causes. On
set A, missed nuclei cost both methods almost nothing on balance, because brown and blue nuclei were missed about
equally often. What cost points was the color call: 3.1 points too high for version 1 and 5.8 points too high for
version 2. The network was too generous with "brown". Version 1 also gained some luck: objects it invented were mostly
blue, and they pulled its index back down by 1.1 points. **Two errors that cancel look like accuracy.**

On breast it is the other way round. Version 1 lost 54% of the blue nuclei, and that alone raised its index by 17
points. The network lost only 13% of them.

### Is it only the cut-off? A look after the fact

This part was **not** in the plan. We did it after seeing the results, so it can explain, and it cannot prove.

Suppose a new hospital annotates five fields and uses them to choose the brown cut-off, and we measure the error on all
other fields:

| | Fixed cut-off | Cut-off chosen on 5 local fields |
|---|---|---|
| Version 1, bladder and lung | 6.2 | 5.7 |
| Version 2, bladder and lung | 8.8 | 4.7 |
| Version 1, breast | 21.3 | 10.6 |
| Version 2, breast | 9.8 | 7.9 |
| Version 1, lymphoma | 26.0 | 17.4 |
| Version 2, lymphoma | 21.6 | 7.7 |

With a local cut-off the network has the smallest error of the two on every set. A cut-off cannot repair nuclei that
were never found, so the rules gain less where they miss cells. This is why laboratories **validate a test locally**
before they use it. To be sure, someone has to repeat this with a plan written first, on new data.

### Even the reference can be wrong

In this dataset "positive" did not come from the brown stain. The same tissue was also stained with a fluorescent Ki-67
marker, and the label came from that image. Most of the time both agree. But on set A, 15% of the nuclei labelled
positive look blue in the brown stain. In one lung region it was 63%, and that region had the highest index of all lung
regions, 46%. All four methods gave a much lower number there. Perhaps the fluorescent image saw something that the
brown stain missed. Perhaps the label is wrong. Either way, no tool that looks at the brown stain can match it. **When
a tool disagrees with the reference, check both.**

## Part 6. Where you look: whole area or hotspot

Ki-67 is not spread evenly. A pathologist can score the whole area, which gives the **global** index, or only the busiest
spot, the **hotspot.** The two numbers can be far apart, so a report has to say which one it is.

From the annotation of set A, with one field about half a millimetre wide:

| | Fields | Whole area | Hotspot | Hotspot expected by luck |
|---|---|---|---|---|
| Bladder | 10 | 18.3% | 38.7% | 20.4% |
| Lung | 37 | 16.2% | 46.3% | 19.0% |

**What is the last column?** Imagine a tissue with no hotspot at all, where every cell has the same chance to be brown. The
highest of 37 fields would still be above average, just by chance. We simulated it. Choosing the maximum always pushes
the number up, a little. The real hotspots are far above that, so the tissue really is uneven, although the lung one is
the region with the doubtful labels.

**How sure is the whole-area number?** There are two ways to compute it for bladder, 18.3% of 10,338 nuclei:

- Pretend that every nucleus is an independent fact: 17.6% to 19.0%. It looks very precise.
- Resample whole fields, because fields differ: 13.6% to 25.5%. This is about eight times wider, and more honest.

Counting more cells in the same field barely helps. Looking at more fields does. If a reader looks at one random lung
field, the answer can be anything from 7% to 46%. With three fields the range is 10% to 26%, and with ten it is
13% to 20%.

What do experts recommend? The international working group prefers the global method, because hotspot scores varied more
between readers. A 2020 study with 139 breast tumors found that hotspots separated early relapse better, and that only the
global score stayed an independent predictor for both relapse and survival. The question is not fully closed.

## Part 7. Limits

- The dataset does not say how many patients the tiles come from. It may be very few.
- Set A comes from the same laboratory as the training tiles. Sets B and C are the harder test.
- Every nucleus is counted. A clinical Ki-67 index counts only invasive tumor cells, so immune cells and normal cells
  should be left out. None of the methods here does that.
- The tiles are small squares. Nobody tested whole slides, folds, dirt or blur.
- The local cut-off result was found after the fact.
- Nothing here was compared with a pathologist or with what happened to a patient.

## Part 8. Check yourself

**1. A tile has 10 brown and 90 blue nuclei. A tool finds all the brown ones and half of the blue ones. What index does it
report?**
10 / (10 + 45) = 18%. The truth is 10%. It made no mistake on a single brown nucleus and still nearly doubled the
score.

**2. Version 2 finds nuclei better than version 1 on bladder and lung. Why is its score worse there?**
The score also needs the brown or blue decision. The network called too many faintly brown nuclei positive. Version 1
had errors in both directions that partly cancelled.

**3. Why is "598 test tiles" a misleading way to describe the evidence?**
The tiles come from 47 regions, and tiles of one region look alike. The number of independent pieces of evidence is
closer to 47, and the number of patients may be smaller still.

**4. Why can InstanSeg's good lymphoma result not be used?**
Its authors trained it on that dataset. It is like grading a student with the exam they practised on.

**5. A report says "Ki-67: 39%". What do you ask first?**
Whole area or hotspot? How many fields and nuclei? Only tumor cells? Which antibody and cut-off, and was the cut-off
checked in this laboratory?

## Words to remember

| Word | In one line |
|---|---|
| Labeling index | Brown nuclei divided by all nuclei, times 100 |
| Detection | Finding where each nucleus is |
| Calibration | Setting the line between positive and negative so that it is right for this laboratory |
| Data leakage | Test images, or their copies, were seen in training |
| Pre-specification | Writing the plan and the rule for winning before looking |
| External validation | Testing on another organ, laboratory or population |
| Bootstrap | Redrawing the data many times to see how much a number moves |
| Hotspot and global | The busiest field, or the whole area |

The links behind the facts in this lesson are in [lesson-sources.md](lesson-sources.md).

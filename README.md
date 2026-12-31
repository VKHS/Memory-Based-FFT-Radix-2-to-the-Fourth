# Memory-based FFT in radix 2⁴

**How one 256-point transform becomes a flow graph, a pipeline and a memory-based processor, first in radix 16 and then in radix 2⁴.**

Abdolvahab Khalili Sadaghiani · [ORCID 0000-0003-4870-2768](https://orcid.org/0000-0003-4870-2768) · [MIT License](LICENSE)

The author's papers on FFT and DCT processors are the [references 15 to 21](#author-papers). The sister page [Memory-based FFT in radix 2³](https://github.com/VKHS/Memory-Based-FFT-Radix-2-Cubed) goes the same way with 64 points; [section 5.5](#family) compares the two.

<a id="film-1"></a>

<img src="figures/film-01-processor-in-3d.svg" width="960" height="662" alt="Film: 256 samples of two tones fall into sixteen memory banks and stand there as pillars. In every clock sixteen pillars pass the read rotator, four rows of arches, the twiddle factors and the write rotator and fly back to their places. After 32 clocks two towers are left, X[27] and X[70].">

**Film 1.** The memory-based radix-2⁴ processor and the values of a signal. 256 samples of two tones fall into sixteen memory banks. In every clock sixteen words leave sixteen banks, meet in pairs under the arches and fly back to the places they came from. After 32 clocks two towers are left, one for each tone. [Section 4.6](#signal) explains what to look for.

<img src="figures/01-overview.svg" width="960" height="606" alt="Six machines in two rows and three columns. Rows: radix 16 and radix 2 to the fourth. Columns: flow graph, pipeline, memory-based processor, each with its number of adders, multipliers and clocks for N = 256.">

**Figure 1.** One transform, six machines. Every row starts with the flow graph, where each butterfly is a unit of its own. Folding it once gives the pipeline, with one unit per stage. Folding it again gives the memory-based processor, with one unit for all stages. The second row repeats the three steps after the radix-16 butterfly has been opened into four radix-2 levels.

1. [The FFT in radix 16](#part-1)
2. [From the flow graph to a pipeline](#part-2)
3. [From the pipeline to a memory-based processor](#part-3)
4. [One step further: radix 2⁴](#part-4)
5. [The differences](#part-5)
6. [The machines in Verilog](#part-6)
7. [Run it yourself](#part-7)

**Fifteen films follow the data clock by clock.** They run by themselves. To stop a film and go through it one clock at a time, download [`clock-by-clock.html`](clock-by-clock.html) and open it in a browser.

| | Films |
|---|---|
| Radix 16 | [2 the FFT itself](#film-2) · [3 R16SDF pipeline](#film-3) · [4 R16MDC pipeline](#film-4) |
| From the pipeline to the memory | [5 belt and shelf](#film-5) · [6 stored and recalled](#film-6) · [7 memory-based processor](#film-7) |
| From radix 16 to radix 2⁴ | [8 the butterfly opens](#film-8) · [9 R2⁴SDF pipeline](#film-9) · [10 both on the same clock](#film-10) |
| Radix 2⁴ in the memory | [11 sixteen words per clock](#film-11) · [12 one word per clock](#film-12) |
| A signal in radix 2⁴ | [1 the processor in 3D](#film-1) · [13 five control bits](#film-13) · [14 one clock in slow motion](#film-14) · [15 the pipeline in 3D](#film-15) |

**The interim results have graphics of their own.** [Sections 3.2 to 3.5](#interim) show how they are stored and recalled when the pipeline becomes a memory-based processor. [Film 8](#film-8), [Film 10](#film-10) and [Figure 23](#figure-23) show what happens to them when radix 16 becomes radix 2⁴.

**The machines are here in Verilog too.** [Section 6](#part-6) puts the crucial lines of the flow graph, the pipeline and the memory-based processor side by side and shows what changes from radix 16 to radix 2⁴. [Figure 29](#figure-29) follows one word through the waveforms of all three.

**The colours follow one system.**

- Cool colours are data, one colour for each value from 0 to 15. Dark and light tones take turns. A word has the colour of the butterfly it waits for. Figures 12 and 14 use the same colours for the bank and Figure 13 (a) for the slot.
- Warm colours are rotations. Orange-red is a full complex multiplier. Yellow is a fixed rotation by a multiple of 22.5°, a power of $`W_{16}`$, which needs only adders and three constants. An empty outline is $`-j`$, which is only a swap and a sign.
- Solid blocks and combs are butterflies, that is, adders and subtractors.
- The films use the same colours in softer tones. In most films word 42 wears a ring, so you can follow one word through all machines.
- In the 3D films a word is a pillar. Its height is the size of the complex number, and the hand on its top is the angle.

**Many pictures name a word by two hexadecimal digits.** Word 42 is then `2A`, because $`42=2\cdot 16+10`$ and `A` is the digit 10. The first digit is the row of the word, the second digit its column. Radix 16 takes exactly one of these digits per stage, so the names show directly which words meet.

All machines are drawn for $`N=256`$, the smallest length with two radix-16 stages. The text gives the rule for any $`N=16^{\nu}`$. The indices, exponents, register contents and clock numbers are read from simulated machines in [`models/`](models), and the tests compare these machines with a reference FFT. The films are drawn from the same data. The models have no extra pipeline registers; in real hardware such registers add a constant latency.

---

<a id="part-1"></a>

## 1. The FFT in radix 16

### 1.1 Two rounds of 16-point transforms

The 256-point DFT is

```math
X[k]=\sum_{n=0}^{255}x[n]\,W_{256}^{\,nk},\qquad W_N=e^{-j2\pi/N}.
```

Computed as written, it takes $`256\times 256=65536`$ complex multiplications. The FFT [1] avoids most of them by writing both indices with two hexadecimal digits:

```math
n=16n_1+n_0,\qquad k=k_0+16k_1,\qquad n_1,n_0,k_0,k_1\in\{0,\dots,15\}.
```

The product of the two indices then has four parts:

```math
nk=16\,n_1k_0+256\,n_1k_1+n_0k_0+16\,n_0k_1 .
```

The second part disappears because $`W_{256}^{256}=1`$. The first and the last part belong to 16-point transforms because $`W_{256}^{16}=W_{16}`$. Only $`n_0k_0`$ remains as a rotation of the 256-point transform:

```math
X[k_0+16k_1]=\underbrace{\sum_{n_0=0}^{15}W_{16}^{\,n_0k_1}}_{\text{stage 2}}\;\underbrace{W_{256}^{\,n_0k_0}}_{\text{twiddle}}\;\underbrace{\sum_{n_1=0}^{15}x[16n_1+n_0]\,W_{16}^{\,n_1k_0}}_{\text{stage 1: }A[k_0,n_0]}
```

So the transform has three steps: sixteen 16-point DFTs, 256 twiddle factors, and sixteen 16-point DFTs again.

<img src="figures/02-index-map.svg" width="960" height="1068" alt="Three 16 by 16 tables: the input indices, the twiddle exponents n0 k0 and the output indices. Below, the magnitudes of a tone at k = 27 after each stage: 256 words of 1, 16 words of 16, one word of 256.">

**Figure 2.** The three tables are the same 256 words of memory at three moments.

- **(a)** The input fills the table row by row. Stage 1 takes one column, the sixteen samples with the same $`n_0`$, and replaces it by its 16-point DFT. The row number was $`n_1`$; it is now $`k_0`$.
- **(b)** Every word is multiplied by $`W_{256}^{n_0k_0}`$. The first row and the first column have exponent 0. Of the other 225 words, the one with exponent 64 is multiplied by $`-j`$, so 224 true rotations remain. Sixteen of them are multiples of 22.5°.
- **(c)** Stage 2 takes one row, the sixteen words with the same $`k_0`$, and replaces it by its 16-point DFT. The column number was $`n_0`$; it is now $`k_1`$. The word in row $`k_0`$ and column $`k_1`$ is $`X[k_0+16k_1]`$.
- **(d)** A pure tone at $`k=27`$ shows what the stages do. Stage 1 collects its 256 words in row $`k_0=11`$. Stage 2 collects this row in column $`k_1=1`$. Every stage finds one hexadecimal digit of the frequency, the lowest digit first.

<a id="film-2"></a>

<img src="figures/film-02-fft.svg" width="960" height="584" alt="Film: 256 complex numbers as hands of small dials. Butterflies work down the columns, twiddle factors turn the hands, butterflies work along the rows, and two hands are left.">

**Film 2.** The transform with its values, step by step. The input is the sum of two tones, one at $`k=27`$ and a weaker one at $`k=70`$. Each dial is one complex word. Its hand shows the phase, and the size compared with the largest word of the same moment.

- **Stage 1** goes from column to column. The panel on the right shows the sixteen sums of one butterfly: the sixteen hands of the column are turned for each $`k_0`$ and put end to end. Fourteen of the sixteen chains close and give zero. Only $`k_0=6`$ and $`k_0=11`$ get somewhere, because $`27=11+16\cdot 1`$ and $`70=6+16\cdot 4`$.
- **The twiddle factors** turn every hand by $`n_0k_0/256`$ of a circle. No hand changes its length.
- **Stage 2** goes from row to row and adds in the same way. Two words are left: $`X[27]`$ with the size 256 and $`X[70]`$ with the size 153.6.

### 1.2 The radix-16 butterfly

<img src="figures/03-radix-16-butterfly.svg" width="960" height="642" alt="The radix-16 butterfly as a comb with sixteen dots, its signal flow graph with four radix-2 levels, and the sixteen powers of W16 on the unit circle.">

**Figure 3.** The 16-point DFT used in both stages is the *radix-16 butterfly*, a larger relative of the base-8 step in [2].

- **(a)** Its symbol in the following figures is a comb with one dot for every word that it takes and returns.
- **(b)** Inside are four levels of radix-2 butterflies. A radix-2 butterfly is one addition and one subtraction, so there are $`4\times 8\times 2=64`$ complex adders. Between the levels nine words are multiplied by $`-j`$ and eight words by another power of $`W_{16}`$. All eight stand behind level II.
- **(c)** Every fourth power of $`W_{16}`$ is free. A rotation by 45° costs two real adders and two real multiplications by the constant $`1/\sqrt2`$. A rotation by 22.5° costs two real adders and four multiplications by the constants $`\cos 22.5°`$ and $`\sin 22.5°`$. With $`1/\sqrt2\approx 181/256`$, $`\cos 22.5°\approx 473/512`$ and $`\sin 22.5°\approx 196/512`$ each of these multiplications is only two or three more real adders, so no multiplier is needed inside the butterfly. For example, $`5v=v+4v`$ and $`473v=512v-8\cdot 5v+v`$.

### 1.3 The flow graph

<img src="figures/04-radix-16-flow-graph.svg" width="960" height="1246" alt="The complete 256-point radix-16 flow graph: 256 horizontal lines, sixteen butterflies with legs sixteen lines apart, a column with the twiddle factors, and sixteen butterflies on neighbouring lines.">

**Figure 4.** The complete radix-16 FFT for $`N=256`$. Three things in this graph decide what the hardware will look like:

- **The computation is in place.** A butterfly returns its results to the lines from which it took its words. 256 words of storage are enough.
- **The leg distance.** The legs of a butterfly are 16 lines apart in stage 1 and 1 line apart in stage 2. These distances become the delays of the pipeline.
- **The output order.** Line $`16a_1+a_0`$ holds $`X[a_1+16a_0]`$: the two hexadecimal digits of the line number are exchanged.

For any $`N=16^{\nu}`$ there are $`\nu\,`$ stages with $`N/16`$ butterflies each. In stage $`s`$ the legs are $`N/16^{s}`$ lines apart, and between the stages stand $`\nu-1`$ columns of twiddle factors. For $`N=256`$ this is 2048 complex additions, 224 twiddle multiplications, and 256 fixed rotations inside the butterflies.

---

<a id="part-2"></a>

## 2. From the flow graph to a pipeline

### 2.1 Fold once: one butterfly per stage

The sixteen butterflies of a stage do the same work on different words. If the words come one after the other, one butterfly can do the work of all sixteen, at sixteen different clocks. This is *folding*.

<img src="figures/05-folding.svg" width="960" height="556" alt="The 32 butterflies as a table with two rows and sixteen columns, drawn for four machines. The number in each cell is the clock at which the butterfly runs.">

**Figure 5.** The 32 butterflies as a table, one row per stage. A frame is one piece of hardware, and the number in a cell is the clock at which this butterfly runs.

- **(a)** In the flow graph every butterfly has its own frame.
- **(b), (c)** In a pipeline each row shares one frame. The two pipelines differ in how many words arrive per clock.
- **(d)** In the memory-based processor all butterflies share one frame. That is the second fold, in section 3.

The last line of the figure is the key to all three machines: between two stages a word waits *on a line*, *in a delay*, or *at an address*. Section 3.2 shows the difference.

### 2.2 One word per clock: R16SDF

Let the word of line $`n`$ arrive at clock $`n`$. Lines become clocks, and the legs of a stage-1 butterfly, 16 lines apart, are now 16 clocks apart. The butterfly can start when its last leg arrives; the fifteen other words wait in fifteen delays of 16 words. In stage 2 the legs are 1 clock apart, which needs fifteen delays of 1 word. For any $`N=16^{\nu}`$ the delays of all stages add up to

```math
15\left(\frac N{16}+\frac N{256}+\dots+1\right)=N-1\ \text{words}.
```

The results go back into the delays from which the words came. This gives the pipeline its name: radix-16 *single-path delay feedback*, R16SDF. The type is described in [3], and [9] is a survey of all pipelined FFTs.

<img src="figures/06-r16sdf-registers.svg" width="960" height="600" alt="All 255 registers of the R16SDF pipeline at clock 250, when the first butterfly computes, and at clock 266, when the registers move their words one place to the right.">

**Figure 6.** The complete R16SDF pipeline for $`N=256`$, drawn register by register. Words move from left to right. The row above the pipeline shows the sixteen registers of the last delay in full.

- **(a) Clock 250, stage 1 computes.** Butterfly 10 takes $`x[10],x[26],\dots,x[234]`$ from the right ends of the fifteen delays and $`x[250]`$ directly from the input. Result $`k_0=0`$ leaves at once. Results $`k_0=1,\dots,15`$ enter the left ends of the delays, where fifteen places have just become free.
- **(b) Clock 266, stage 1 fills.** The butterfly is idle and the fifteen delays form one chain of 240 registers. Every word moves one place, one result leaves at the right end, and one sample of the next transform enters at the left end.

Only one word per clock passes from stage 1 to stage 2, so one full multiplier is enough for all twiddle factors.

The clock counter, which counts modulo 256, is the whole control. Written in hexadecimal it has two digits: stage 1 computes when the first digit is `F`, and stage 2 computes when the second digit is `F`. In all other clocks the stage fills.

<a id="film-3"></a>

<img src="figures/film-03-r16sdf.svg" width="960" height="466" alt="Film: words glide through fifteen arches of sixteen registers above butterfly 1 and fifteen single registers above butterfly 2, one register per clock.">

**Film 3.** The R16SDF pipeline in a running stream. The clock counts modulo 256.

- **An arch is one delay.** Its sixteen registers start and end at a gate of the butterfly. Every word moves one register per clock, in every clock.
- **Clocks 0 to 239.** Stage 1 only fills. The pale words are the new samples. The full ones in front of them are stage-1 results of the transform before.
- **Clocks 240 to 255.** In each clock sixteen words of one colour stand at the sixteen gates, and butterfly 1 lights up. The numbers on its bar are the $`k_0`$ of the results. Result 0 leaves at once, the others go into the next arch.
- **Follow the ring.** Word `2A` is $`x[42]`$. It waits for its fifteen partners, becomes $`A[2,10]`$, is multiplied by $`W_{256}^{20}`$ and leaves as $`X[162]`$, 255 clocks after it came in.

<img src="figures/07-r16sdf-clocks.svg" width="960" height="560" alt="Clock diagram of the R16SDF pipeline: 512 clocks with input, occupied registers, butterflies, twiddles and output, and the clocks 254 to 271 with every word written out.">

**Figure 7.** The same pipeline over time.

- **(a)** The 240 registers of stage 1 fill with inputs, turn into results within sixteen clocks, and empty while the next inputs move in. From then on they are always full. Butterfly 1 works in the clocks 240 to 255, and butterfly 2 in one clock of every sixteen.
- **(b)** Every word between clock 254 and clock 271. $`X[0]`$ leaves at clock $`255=N-1`$. After that one result leaves in every clock, in the order $`X[0],X[16],X[32],\dots`$ of the flow graph.

### 2.3 Sixteen words per clock: R16MDC

Figure 7 also shows the weakness of R16SDF: each butterfly works in only one clock out of sixteen. A radix-16 butterfly is busy only if it gets sixteen new words in every clock. The radix-16 *multi-path delay commutator*, R16MDC, does this. Its lane $`m`$ receives $`x[16m+t]`$ at clock $`t`$.

Now the words need a new order between the stages. Butterfly 1 delivers sixteen different $`k_0`$ in one clock, but butterfly 2 needs sixteen words with the same $`k_0`$. The commutator exchanges the two directions: lane $`k_0`$ is delayed by $`k_0`$ clocks, a switch turns by one lane per clock, and lane $`n_0`$ is delayed by $`15-n_0`$ clocks.

<img src="figures/08-r16mdc.svg" width="960" height="1062" alt="The R16MDC pipeline with two butterflies, fifteen multipliers, two triangles of registers and a rotating switch, and four tables that show how the commutator transposes a 16 by 16 block of words.">

**Figure 8.** The R16MDC pipeline and its commutator.

- **(a)** The hardware at clock 17 of a running stream. The two triangles of registers hold 120 words each.
- **(b)** The same 256 words at four places of the commutator. The delays shear the block, the switch turns every column, and the second delays shear it back. Rows have become columns.

Both butterflies now work in every clock and a transform enters every 16 clocks. For any $`N=16^{\nu}`$ the storage is $`N-16`$ words. The price is one full multiplier for every lane with $`k_0\ne 0`$, fifteen per twiddle column instead of one.

<a id="film-4"></a>

<img src="figures/film-04-r16mdc.svg" width="960" height="628" alt="Film: sixteen lanes of words pass butterfly 1, wait in a triangle of registers, change lanes in a switch, gather in columns of one colour and pass butterfly 2.">

**Film 4.** The R16MDC pipeline. One transform is coloured. The hollow circles belong to the transforms before and after it, so every register always holds a word.

- **In front of the switch** a column holds sixteen different $`k_0`$, one on each lane. Lane $`k_0`$ waits $`k_0`$ clocks, so the column leaves word by word.
- **The switch** turns by one lane per clock and puts each word on the lane of its $`n_0`$.
- **Behind the switch** a new column gathers. All its words have the same $`k_0`$, so they have the same colour, and they reach butterfly 2 together.
- Both butterflies light up in every clock. The last column of the transform passes butterfly 2 in clock 30.

The radix-4 member of this family, R4MDC, is the FFT engine of the Bartlett spectral density estimator in [17].

---

<a id="part-3"></a>

## 3. From the pipeline to a memory-based processor

### 3.1 Fold again: one butterfly for all stages

A pipeline has one butterfly per stage, so its hardware grows with $`\log N\,`$. But the stages also do the same work. So fold once more: one butterfly runs all butterflies of stage 1, then all butterflies of stage 2, and so on. Each run through the data is called a *pass*.

The delays cannot follow this fold. A delay makes every word wait for the same number of clocks, 16 in stage 1 and 1 in stage 2, and one delay cannot do both. A memory has no fixed waiting time: a word stays at its address until it is read. So the registers become a RAM of $`N\,`$ words, and the wiring of the delays becomes a sequence of addresses.

| In the pipeline | In the memory-based processor |
|---|---|
| $`\nu\,`$ butterflies, one per stage | 1 butterfly, $`\nu\,`$ passes |
| delays of $`N/16^{s}`$ words | a RAM of $`N\,`$ words, split into 16 banks |
| results feed back into the delays | results return to the addresses they came from |
| commutator with delays and a switch | read rotator and write rotator |
| place of a word in the stream | address of the word |
| hexadecimal digits of the clock | counter with the stage and the butterfly number $`b`$ |

The two folds are not limited to the FFT. For the discrete cosine transform there is a pipeline in [18] and a memory-based processor in [19], and [20] computes the rows and then the columns of a two-dimensional DCT on one engine.

<img src="figures/09-memory-radix-16.svg" width="960" height="632" alt="The memory-based radix-16 processor at clock 10: sixteen banks with their addresses, read rotator, radix-16 butterfly, fifteen multipliers, write rotator and the write-back path.">

**Figure 9.** The complete processor at clock 10 of stage 1. Every bank delivers one word, the sixteen framed ones. The read rotator puts them into the order of the slots $`m=0,\dots,15`$, that is, into the order of the butterfly's legs. The results are multiplied by $`W_{256}^{bm}`$, the write rotator turns them back, and they replace the sixteen words that were read. The colours in the memory show the progress: the words of the butterflies 0 to 9 already wait for stage 2.

<a id="interim"></a>

### 3.2 Where the interim results wait

The 256 words $`A[k_0,n_0]`$ are *interim results*: stage 1 has made them and stage 2 has not used them yet. Every machine must keep them for some time and find them again. Here lies the real difference between a pipeline and a memory-based processor. To see it, follow one of them, $`A[2,10]`$, the word 42.

<img src="figures/10-three-ways-to-wait.svg" width="960" height="1088" alt="The way of the interim result A[2,10] in three machines. R16SDF: 37 registers in the clocks 251 to 287. R16MDC: 7 registers in the clocks 11 to 17. Memory: one place, address 42, in the clocks 11 to 18. Three tables give the waiting times of all 256 interim results.">

**Figure 10.** One interim result, three ways to wait. In (a) and (b) the number in a circle is the clock at which the word stands there, in (c) it is the address. The orange 20 is the exponent of its twiddle factor $`W_{256}^{20}`$.

- **(a) R16SDF: the word moves.** Butterfly 1 makes $`A[2,10]`$ in clock 250. The word goes through 32 registers of stage 1 and 5 registers of stage 2, one in every clock. Butterfly 2 takes it in clock 287. The machine knows where the word is because it knows how far the word has moved.
- **(b) R16MDC: the word moves less.** It waits 2 clocks on lane 2, changes to lane 10 in the switch and waits 5 clocks more.
- **(c) Memory: the word rests.** It is stored once, at address 42, which is row 2 of bank 12. It is recalled once, 8 clocks later. In between nothing moves. The machine only has to come back to the same address.
- **The tables** give the waiting time of all 256 interim results: $`16k_0+15-n_0`$ clocks in R16SDF, $`15+k_0-n_0`$ in R16MDC and $`16+k_0-n_0`$ in the memory. The wait is long in R16SDF because only one word per clock goes on to stage 2.

A delay does not have to move its words. A shift register works like a conveyor belt. A small memory with a counter as its address works like a shelf, and it does the same job.

<a id="film-5"></a>

<img src="figures/film-05-belt-and-shelf.svg" width="960" height="486" alt="Film: above, sixteen words move through a shift register, one place per clock. Below, sixteen words rest in a memory while the address moves from place to place. Both give out the same word in every clock.">

**Film 5.** One delay of sixteen words, built twice.

- **The belt.** All sixteen words move on by one place in every clock. That means sixteen words are written per clock.
- **The shelf.** The address points to one place per clock. The old word leaves, the new word takes its place, and the address goes on to the next place. The fifteen other words rest. One word is written per clock.
- **The output is the same** in every clock. The belt remembers by moving, the shelf remembers by the address.

<img src="figures/11-fifteen-delays-one-memory.svg" width="960" height="606" alt="Stage 1 of the pipeline with fifteen shift registers, with fifteen small memories under one common address, and as one memory of 256 words. Words written per clock: 240, 15 and 0.">

**Figure 11.** From the fifteen delays of stage 1 to one memory. The colour is $`k_0`$, the digit is $`n_0`$ in hexadecimal.

- **(a) Fifteen belts.** These are the 240 registers of Figure 6 (b). All 240 words are written in every clock.
- **(b) Fifteen shelves.** All fifteen use the same address. In every clock fifteen words are taken out, and each is put one shelf further down. A word rests for sixteen clocks and then moves by one shelf.
- **(c) One memory.** Now the words stop moving. Stage 2 can reach every address, so a result stays where it was stored first. In the picture stage 2 has already used the grey row and takes the next one. The order that was built into the wiring of the delays is now the order of the addresses.

This saves many write operations. The table counts the words written into registers or memory for every input sample:

<!-- writes -->
| | Rule | $`N=256`$ | $`N=4096`$ |
|---|---|---:|---:|
| R16SDF with belts | $`N-1`$ | 255 | 4095 |
| R16MDC with belts | $`N/16-1`$ | 15 | 255 |
| R16SDF with shelves | $`15\nu\,`$ | 30 | 45 |
| memory-based | $`\nu+1`$ | 3 | 4 |
<!-- end of writes -->

A memory-based processor writes every word once when it is loaded and once in every pass. One access to a RAM needs more energy than one register, so the gain in power is smaller than the gain in this table, but it grows with $`N\,`$.

### 3.3 Sixteen words from sixteen banks

The butterfly takes sixteen words and returns sixteen words in every clock. A memory with one read port and one write port handles only one of each. Therefore the memory is split into sixteen banks, and the sixteen words of every butterfly must lie in sixteen different banks, in *every* stage.

<img src="figures/12-bank-map.svg" width="960" height="566" alt="Two maps from addresses to banks. With bank = a1 a stage-2 butterfly finds all its words in one bank. With bank = (a1 + a0) mod 16 every row and every column contains all sixteen banks. The third table shows the addresses inside the sixteen banks.">

**Figure 12.** Addresses are written as $`a=16a_1+a_0`$. A butterfly of stage 1 is a column of the table, a butterfly of stage 2 is a row.

- **(a)** The simple choice, bank $`=a_1`$, is right for stage 1. In stage 2 all sixteen words lie in the same bank, and one butterfly would need sixteen clocks.
- **(b)** The digit sum is right for both stages. The sixteen addresses of a butterfly differ in exactly one hexadecimal digit. This digit runs through 0 to 15, and so does the digit sum modulo 16.
- **(c)** The same map seen from the sixteen memories: the bank is the digit sum, the row is the address without its lowest digit.

The argument holds for any number of digits, so the rule for $`N=16^{\nu}`$ is

```math
\text{bank}(a)=\Big(\sum_{i=0}^{\nu-1}a_i\Big)\bmod 16,\qquad \text{row}(a)=\lfloor a/16\rfloor .
```

For two banks and radix 2 this is the parity rule of Pease [10], for which Cohen gave a simple control [11]. Johnson solved the problem for any radix [12]. The digit sum also makes the rotators simple. If $`s`$ is the sum of the digits that the butterfly leaves unchanged, slot $`m`$ always lies in bank $`(m+s)\bmod 16`$, so the rotators only have to turn by $`s`$.

### 3.4 The 32 clocks

First the interim results alone, from the clock in which stage 1 stores them to the clock in which stage 2 recalls them:

<a id="film-6"></a>

<img src="figures/film-06-stored-and-recalled.svg" width="960" height="630" alt="Film: in the clocks 0 to 15 sixteen results of sixteen colours are stored per clock in sixteen different banks. In the clocks 16 to 31 one row of one colour is recalled per clock. A circle around every word grows while it waits.">

**Film 6.** The 256 interim results are stored in one order and recalled in another.

- **Clocks 0 to 15: stage 1 stores.** A butterfly makes sixteen results with sixteen different $`k_0`$, so sixteen colours arrive in every clock. The rotator sends them to sixteen different banks, and each one goes into the row with the number $`k_0`$.
- **Clocks 16 to 31: stage 2 recalls.** It takes one whole row per clock, sixteen words of one colour. The second rotator puts them into the order of $`n_0`$.
- **The circle around a word** grows while the word waits. The list on the right shows that the sixteen words of a row were stored in sixteen different clocks. They are recalled in the same clock.

The commutator of Figure 8 turns rows into columns with delays and a switch. The memory does it with the order of the addresses.

Now the whole transform:

<a id="film-7"></a>

<img src="figures/film-07-memory-radix-16.svg" width="960" height="632" alt="Film: 256 words rest in sixteen banks. In every clock sixteen of them pass the read rotator, the butterfly, the multipliers and the write rotator and return to their addresses.">

**Film 7.** One transform in the memory-based processor.

- **The words rest.** In each clock sixteen of them leave sixteen different banks, cross the read rotator, go through the butterfly and the multipliers, cross back and return to the addresses they came from.
- **The dials** show the values of the same 256 words, in the order of Figure 2. The input is that of Film 2. Stage 1 finishes one column per clock, stage 2 one row.
- **Follow the ring.** In the pipelines word `2A` travelled through the registers. Here it stays at address `2A`. It works twice: in clock 10 with the addresses `0A`, `1A`, … `FA`, and in clock 18 with the addresses `20` to `2F`.

<img src="figures/13-memory-radix-16-clocks.svg" width="960" height="954" alt="All 32 clocks of the memory-based radix-16 processor: the address read from each bank, the rotation, the fifteen twiddle exponents, and five snapshots of the memory.">

**Figure 13.** The whole transform.

- **(a)** One column is one clock. Every bank appears once in every column: no conflict and no idle bank. In stage 1 the addresses run along diagonals of the banks, in stage 2 all banks read the same row.
- **(b)** The multipliers work in stage 1 and pass the words unchanged in stage 2, because the last stage has no twiddle factors.
- **(c)** The memory after every eighth clock. Stage 1 replaces the inputs column by column, stage 2 replaces the results of stage 1 row by row.

### 3.5 More than two stages

For $`N=16^{\nu}`$ the address has $`\nu\,`$ hexadecimal digits, and between any two passes all $`N\,`$ words are interim results.

<img src="figures/14-three-passes.svg" width="960" height="640" alt="The memory for N = 4096 as a cube of 16 by 16 by 16 words. The word at address 2A7 meets partners along the first axis in pass 1, along the second in pass 2 and along the third in pass 3. A time line shows how long it rests between the passes.">

**Figure 14.** The memory for $`N=4096`$ as a cube of $`16\times 16\times 16`$ words, with one axis for each hexadecimal digit of the address. The colour is the bank. The example is the word at address `2A7`, that is, 679.

- **Every pass works along one axis.** The sixteen partners differ in the highest digit in pass 1, in the middle digit in pass 2 and in the lowest digit in pass 3. In every pass the sixteen digit sums are different, so the sixteen words lie in sixteen different banks.
- **The word keeps its address.** It is recalled, changed and stored again in the clocks 167, 295 and 554. As the first interim result it rests for 128 clocks, as the second for 259. No second memory is needed for interim results.
- **At the end** address `2A7` holds $`X[1954]`$. Here 1954 is `7A2`, the same digits in reversed order.

A transform takes $`\nu N/16`$ clocks: 32 for $`N=256`$, 768 for $`N=4096`$, 16384 for $`N=65536`$.

**The shortest wait** sets the reserve for the hardware, because an interim result must be back in the memory before it is recalled. The shortest wait is $`N/256`$ clocks, between the first two passes. For $`N=4096`$ this is 16 clocks, so up to 15 pipeline registers in the datapath cost no time. For $`N=256`$ it is only one clock: the first butterfly of stage 2 needs a result of every butterfly of stage 1, and with pipeline registers stage 2 has to start a little later.

**Continuous streams.** While one memory is being transformed, the next samples need a place. Two memories of $`N\,`$ words that change their roles after every transform are enough [13]. If one sample arrives per clock, a new transform is due every $`N\,`$ clocks, and the single butterfly needs $`\nu N/16`$ of them. For $`N=4096`$ it is busy in 768 of 4096 clocks, less than a fifth of the time. Section 4.5 shows how to use this reserve.

A processor of this kind, with a radix-16 butterfly and a conflict-free memory in many banks, is described in [14]. Two published estimators are built around its relatives with a smaller radix: a 512-point radix-8 FFT with eight banks computes the power spectrum and the bispectrum of biomedical signals in [15], and a radix-2² FFT is the core of the Welch estimator in [16].

---

<a id="part-4"></a>

## 4. One step further: radix 2⁴

### 4.1 One bit at a time

Radix 16 treats the butterfly as one closed block of 64 adders. Figure 3 showed what is inside: four levels of radix-2 butterflies. **Radix 2⁴ opens the block and lets every level be a stage of its own.** The additions and rotations stay the same. The unit that can be folded becomes 32 times smaller: 2 adders instead of 64.

<a id="film-8"></a>

<img src="figures/film-08-butterfly-opens.svg" width="960" height="648" alt="Film: sixteen cards go into a closed radix-16 butterfly and come out as sixteen results. Then the block opens and the cards pass four levels. The cards contain one, two, four, eight and sixteen of the inputs.">

**Film 8.** The radix-16 butterfly, first closed and then open. A card is one word. Its sixteen fields are the sixteen inputs of the butterfly. A hand in a field means that this input is part of the word, and its angle is the factor of the input.

- **Closed.** Each input word contains one sample, each result contains all sixteen. What happens in between cannot be seen and cannot be stored.
- **Open.** After level I every word contains two samples, after level II four, after level III eight, after level IV all sixteen. The last cards are the results of the closed block.
- **New interim results.** The words after the levels I, II and III exist in the closed block too, but only inside one clock. In radix 2⁴ they are words of their own, and words can wait. Everything in this section follows from this.

<img src="figures/15-one-tone.svg" width="960" height="416" alt="A tone at k = 27 in the memory. Radix 16: 256, 16 and 1 words. Radix 2 to the fourth: 256, 128, 64, 32, 16, 8, 4, 2 and 1 words, one bit of k per level.">

**Figure 15.** The tone of Figure 2 in both algorithms. A radix-16 stage finds four bits of $`k\,`$ at once. A radix-2⁴ level finds one bit and halves the number of words that the tone occupies. After four levels both have reached the same point, in a different row, because radix 2⁴ writes the bits of $`k\,`$ in reversed order.

### 4.2 Moving the rotations

The ordinary radix-2 FFT also has radix-2 levels. Its problem is the rotations: general twiddle factors follow every level except the last four. Radix 2⁴ is radix 2 with its rotations moved to better places. To see how, write the two hexadecimal digits of stage 1 with their bits:

```math
n_1=8p_1+4p_2+2p_3+p_4,\qquad k_0=q_1+2q_2+4q_3+8q_4 .
```

Level I adds and subtracts the words with $`p_1=0`$ and $`p_1=1`$ and so produces the bit $`q_1`$. Level II turns $`p_2`$ into $`q_2`$, level III turns $`p_3`$ into $`q_3`$, and level IV turns $`p_4`$ into $`q_4`$.

<img src="figures/16-moving-rotations.svg" width="960" height="1010" alt="The rule for moving a rotation behind a butterfly, the exponents of radix 2 and their new places in radix 2 to the fourth, and maps of all rotations on the 256 lines for radix 2, 2 squared, 2 cubed and 2 to the fourth.">

**Figure 16.** From radix 2 to radix 2⁴.

- **(a) The rule.** An angle that is the same on both legs of a butterfly can be applied after the butterfly.
- **(b) The move.** After level I, radix 2 rotates by the exponent $`(64p_2+32p_3+16p_4+n_0)\,q_1`$. Only $`64p_2q_1`$ depends on $`p_2`$ and has to stay in front of level II. The other terms may move on: $`32p_3q_1`$ and $`16p_4q_1`$ behind level II, and $`n_0q_1`$ behind level IV. The same is done with the exponents of the levels II and III. What remains after level I and after level III is $`1`$ or $`-j`$. What remains after level II is a power of $`W_{16}`$. All general angles meet after level IV, and their sum is $`n_0(q_1+2q_2+4q_3+8q_4)=n_0k_0`$, exactly the twiddle factor of radix 16.
- **(c) The result.** The number of general rotations falls from 392 in radix 2 to 304, 264 and 208 in radix 2², 2³ and 2⁴. For hardware it matters even more that they now stand in one row of the map instead of four, because in a pipeline every such row is one full multiplier.

Written as formulas, stage 1 has become four short sums and one twiddle factor:

```math
\begin{aligned}
\text{level I} && u&=\sum_{p_1=0}^{1}(-1)^{p_1q_1}\;x[128p_1+64p_2+32p_3+16p_4+n_0]\\
\text{level II} && v&=\sum_{p_2=0}^{1}(-1)^{p_2q_2}\,(-j)^{p_2q_1}\;u\\
\text{level III} && w&=\sum_{p_3=0}^{1}(-1)^{p_3q_3}\,W_{16}^{\,(2p_3+p_4)(q_1+2q_2)}\;v\\
\text{level IV} && A[k_0,n_0]&=\sum_{p_4=0}^{1}(-1)^{p_4q_4}\,(-j)^{p_4q_3}\;w\\
\text{twiddle} && B[k_0,n_0]&=A[k_0,n_0]\;W_{256}^{\,n_0k_0}
\end{aligned}
```

Radix 2⁴ belongs to the family that started with radix 2² [4] and radix 2³ [5]. The form used here, with all fixed rotations behind level II, follows the pipeline of Oh and Lim [6]. The whole family, for any radix $`r^k`$, is derived in [7].

### 4.3 The flow graph

<img src="figures/17-radix-2-4-flow-graph.svg" width="960" height="1256" alt="The complete 256-point radix-2 to the fourth flow graph with eight levels of radix-2 butterflies, -j after the levels I and III, powers of W16 after level II and the full twiddle factors after level IV.">

**Figure 17.** The complete radix-2⁴ FFT on the same 256 lines as Figure 4. Every comb of the radix-16 graph has become 32 small combs of the same colour, eight in each level. Compare the two graphs line by line:

- **The leg distances** are 128, 64, 32, 16, 8, 4, 2 and 1.
- **The full twiddle factors** are those of radix 16, but their rows come in the order $`k_0=0,8,4,12,2,10,6,14,1,9,5,13,3,11,7,15`$. Reversing the four bits of the row number gives $`k_0`$.
- **The output order** is bit reversal: line $`a`$ holds $`X\,`$ at the index with the eight bits of $`a`$ in reversed order.

For any $`N\,`$ the pattern repeats every four levels: $`-j`$, powers of $`W_{16}`$, $`-j`$, full twiddle factors.

### 4.4 The pipeline: R2⁴SDF

Now fold the graph as in section 2. Every level gets one radix-2 butterfly and one delay as long as its leg distance.

<img src="figures/18-r2-4sdf-registers.svg" width="960" height="498" alt="All 255 registers of the R2 to the fourth SDF pipeline at the clocks 250 and 138: delays of 128, 64, 32, 16, 8, 4, 2 and 1 words, each with its own radix-2 butterfly.">

**Figure 18.** The R2⁴SDF pipeline on the same scale as the R16SDF pipeline of Figure 6.

- **The registers are the same.** The first four delays hold $`128+64+32+16=240`$ words, as many as stage 1 of radix 16. The last four hold $`8+4+2+1=15`$, as many as stage 2. The total is again $`N-1`$.
- **The full multiplier stands in the same place** between the two groups. Inside a group there are two places for $`-j`$ and one $`W_{16}`$ rotator, which is set to one of the powers $`0,1,2,3,4,6`$ and $`9`$.
- **The control is the same counter, read in binary.** A level computes when its bit is 1.

At clock $`250=(1111\,1010)_2`$ the levels I, II, III and IV of the first group work at the same time. This is the moment when the radix-16 butterfly works. At clock $`138=(1000\,1010)_2`$ only level I of the first group works, while the radix-16 butterfly is idle.

<a id="film-9"></a>

<img src="figures/film-09-r2-4sdf.svg" width="960" height="652" alt="Film: words go through coils of 128, 64, 32, 16, 8, 4, 2 and 1 registers and meet their partners at the gates of eight small butterflies. Below, the clocks in which each level computes.">

**Film 9.** The R2⁴SDF pipeline with the same stream as in Film 3.

- **The coils.** Fifteen delays of 16 have become delays of 128, 64, 32 and 16, and fifteen delays of 1 have become delays of 8, 4, 2 and 1. There are still 255 registers.
- **At the gates.** A word goes around once and meets the partner that is just coming in. The sum (+) goes on at once, the difference (−) takes the free place in the coil.
- **The bars** show when each level computes. They are the eight bits of the clock counter. The large butterfly of Film 3 rests in 240 of 256 clocks; each small one works in half of all clocks.

[Film 15](#film-15) shows the same pipeline in 3D, with the values of a signal.

The two pipelines have the same registers but not the same butterflies. Put them on one clock and follow the sixteen words of one radix-16 butterfly:

<a id="film-10"></a>

<img src="figures/film-10-same-clock.svg" width="960" height="700" alt="Film: stage 1 of R16SDF above and the first four levels of R2 to the fourth SDF below, in the same stream. Sixteen coloured words meet in one clock above and in pairs in 32 small butterflies below. Two counters show the additions, 64 in both.">

**Film 10.** Stage 1 of R16SDF and the first four levels of R2⁴SDF on the same clock, with 240 registers each. Only the words $`x[10],x[26],\dots,x[250]`$ are coloured.

- **Above, radix 16.** Fifteen words wait until $`x[250]`$ comes in. In clock 250 the large butterfly makes all 64 additions at once. After that it has nothing to do for these words.
- **Below, radix 2⁴.** The words meet in pairs. The first pair, $`x[10]`$ and $`x[138]`$, meets in clock 138, the last one in clock 474. No level ever makes more than 2 additions in one clock.
- **The counters** end at the same number, 64.

<img src="figures/19-tower-or-steps.svg" width="960" height="1090" alt="The sixteen words of one butterfly over 496 clocks. In R16SDF they meet at clock 250. In R2 to the fourth SDF they meet in pairs in nineteen clocks between 138 and 474, and the interim results between the levels wait 0 to 192 clocks. Below, the 64 additions as one tower and as steps.">

**Figure 19.** The same sixteen words over time.

- **(a) One large butterfly.** All sixteen bars end at clock 250, and sixteen results begin.
- **(b) 32 small butterflies.** The bars between them are the new interim results. They wait in the delays for the next level, 0 to 192 clocks after level I, 0 to 96 after level II and 0 to 48 after level III. Each word stays in this part of the pipeline for 240 clocks, as in radix 16.
- **(c) The additions.** Radix 16 needs a tower of 64 adders in one clock. Radix 2⁴ takes the same 64 additions in steps of 2, 4, 6 and 8.

What is true for one butterfly is true for all of them:

<img src="figures/20-adders-at-work.svg" width="960" height="706" alt="Bars for the adders of both pipelines over 256 clocks. Radix 16 uses 2048 of 32768 possible additions, radix 2 to the fourth 2048 of 4096.">

**Figure 20.** Why radix 2⁴ needs eight times fewer adders. The solid area is the work, 2048 complex additions per transform in both pipelines. Radix 16 needs all 64 adders of a stage in the same clock, when the four bits of its digit are 1 1 1 1. Radix 2⁴ does the additions of level I whenever the first bit is 1, whatever the other three bits are. The work spreads over half of all clocks, and 2 adders do what 16 did before.

There is a second gain. In a delay-feedback stage the results pass from the delay through the butterfly and back into the delay. The last stage has delays of one register, so its complete butterfly must settle within one clock. In R16SDF this is a chain of four additions and a $`W_{16}`$ rotation. In R2⁴SDF it is one addition.

The radix-2² member of this family, a 64-point R2²SDF pipeline without multipliers, computes the FFT of the Bartlett spectral density estimator in [21].

### 4.5 The memory-based radix-2⁴ processor

The last step is to put the open butterfly into the memory-based processor.

<img src="figures/21-memory-radix-2-4.svg" width="960" height="834" alt="The memory-based radix-2 to the fourth processor at clock 10 with the open butterfly between the rotators, and the passes and clocks for N = 256 to 16384.">

**Figure 21.** The memory-based radix-2⁴ processor.

- **(a)** The processor for $`N=256`$ at the same clock as in Figure 9. Memory, bank map, rotators, the fifteen multipliers and the 32 clocks are unchanged. Only the order inside a group is new: slot $`m`$ now returns the result whose $`k_0`$ is $`m`$ with its four bits reversed, and the exponents follow this order.
- **(b)** With sixteen words per clock the open butterfly is not cheaper than the closed one. What it gives is freedom. **The first freedom is the length.** If $`\log_2 N\,`$ is not a multiple of four, one, two or three address bits are left for the last pass, and the butterfly stops after level I, II or III. So the same machine transforms every power of two. The bank map needs one small extension: a last digit of one, two or three bits is multiplied by 8, 4 or 2 before the digits are added.

<a id="film-11"></a>

<img src="figures/film-11-memory-radix-2-4.svg" width="960" height="632" alt="Film: the memory-based processor with the open butterfly. Sixteen words meet in pairs at the levels I, II, III and IV in every clock.">

**Film 11.** The memory-based radix-2⁴ processor. Memory, banks and rotators are those of Film 7. Inside the butterfly the sixteen words now meet in pairs, four times in each clock: 8, 4, 2 and 1 lines apart. The dials show that the rows come in the order of the reversed bits.

**The second freedom is the number of words per clock.** A closed radix-16 butterfly always needs sixteen words at once. The open butterfly can be folded once more, level by level.

<img src="figures/22-words-per-clock.svg" width="960" height="776" alt="The open butterfly for 16, 8, 4, 2 and 1 words per clock, with the number of adders, multipliers, rotators, registers, banks and clocks of each version.">

**Figure 22.** The same processor with $`P=16,8,4,2`$ and 1 words per clock. Half the words need half the banks and, down to $`P=2`$, half the adders, and the adders stay busy in every clock. The version with $`P=1`$ is a small R2⁴SDF pipeline with delays of 8, 4, 2 and 1 words that is used again in every pass. The last row gives a conflict-free bank map for each version; for $`P=2`$ it is the parity of the address bits.

Now there are two kinds of interim results, those between two passes and those between two levels. They wait in different places:

<a id="figure-23"></a>

<img src="figures/23-between-recall-and-store.svg" width="960" height="1080" alt="The sixteen words at the addresses 10 to 250 between recalling and storing for 16, 8, 4, 2 and 1 words per clock. The same 32 small butterflies take 1, 3, 7, 15 and 31 clocks, and the interim results between the levels wait up to 12 clocks in registers.">

**Figure 23.** One butterfly of stage 1 in the five versions of Figure 22.

- **Between two passes** a word rests in the memory (thin line). An orange ring is an access: the word is recalled or stored.
- **Between two levels** it stays inside the butterfly (broad bar) and waits a few clocks in a register. With 16 words per clock nothing has to wait, because all four levels work in the same clock. With 8, 4, 2 and 1 words per clock there are 8, 12, 14 and 15 registers for this.
- **The 32 small butterflies are the same** in all five panels. They take 1, 3, 7, 15 or 31 clocks. Panel (e) is Figure 19 (b) with the delays 8, 4, 2, 1 in place of 128, 64, 32, 16.
- **One access serves four levels.** In every pass a word is recalled once and stored once, as in radix 16. A processor that makes only one radix-2 level per pass needs four times as many passes and accesses.

<a id="film-12"></a>

<img src="figures/film-12-one-word.svg" width="960" height="566" alt="Film: one word per clock leaves a memory of 256 words, runs through loops of 8, 4, 2 and 1 registers and returns to its address.">

**Film 12.** The smallest version, $`P=1`$: the memory of Film 7 and the loops of Film 9 in one machine. A red frame marks the address that is read, a dark frame the address that is written.

- **One word per clock** leaves its address, runs through delays of 8, 4, 2 and 1 registers and is back at the same address 15 clocks later.
- **One butterfly** of Film 11 takes 16 clocks here. The transform takes $`2\cdot 256+15=527`$ clocks, with 8 adders and one full multiplier.

This makes it possible to fit the processor to the task. A transform takes $`\lceil\log_{16}N\rceil\,N/P\,`$ clocks. To follow a stream of one sample per clock it must finish within $`N\,`$ clocks, so

```math
P\ \ge\ \lceil\log_{16} N\rceil .
```

For $`N=4096`$ four words per clock are enough: 16 adders and 4 full multipliers, instead of the 64 adders and 15 multipliers of the radix-16 butterfly.

<a id="signal"></a>

### 4.6 A signal on its way through the processor

Most films so far show *where* every word is. The next ones also show *what* it is. The signal is that of Film 2, the sum of two complex tones: one at $`k=27`$ with the size 1 and one at $`k=70`$ with the size 0.6. In these films every radix-2 level is scaled by $`1/\sqrt2`$. Then no part of the machine changes the *energy*, the sum of the squared sizes of all 256 words. The transform only moves it from word to word, and this is what you see.

What to look for in [Film 1](#film-1) at the top of this page:

- **Loading.** Every sample falls into the bank that belongs to its address. All pillars are low, and the two tones cannot be seen.
- **Clocks 0 to 15.** Sixteen words take off from a diagonal, one from each bank. The read rotator brings them into the order of the butterfly's legs. Under the arches the pairs are added and subtracted. The flags show the rotations, and the write rotator sends the words home. Two of them come back high, fourteen come back flat.
- **Clocks 16 to 31.** A whole row takes off in every clock. Fourteen of the sixteen rows are flat. In clock 22 the sixteen words of row 6 become one tower, $`X[70]`$. In clock 29 the sixteen words of row 13 become $`X[27]`$.

<img src="figures/24-memory-landscapes.svg" width="960" height="852" alt="Seventeen small landscapes: the memory after loading and after every second clock. 256 low pillars, then two rows of sixteen high pillars, then two towers.">

**Figure 24.** The memory of Film 1 after every second clock. The large number is the clock.

- **(a)** The 256 samples have sizes between 0.4 and 1.6.
- **(b) Stage 1** finds $`k_0`$, the lower four bits of the frequency. Because $`27=11+16\cdot 1`$ and $`70=6+16\cdot 4`$, only the rows with $`k_0=11`$ and $`k_0=6`$ get energy. They are the rows 13 and 6, since the row number is $`k_0`$ with its bits reversed.
- **(c) Stage 2** finds $`k_1`$, the upper four bits, and gathers each row in one word. The address of a tower is its frequency with the eight bits reversed: $`216=(1101\,1000)_2`$ holds $`X[27]`$ with $`27=(0001\,1011)_2`$, and $`98=(0110\,0010)_2`$ holds $`X[70]`$ with $`70=(0100\,0110)_2`$.

**Who sends every word to the right place at the right time?** A counter with five bits.

<a id="film-13"></a>

<img src="figures/film-13-five-bits.svg" width="960" height="676" alt="Film: a counter of five bits stands above the processor. The first bit chooses the address rule of the banks. Each of the other four bits switches one layer of the read rotator, which turns sixteen lanes by 8, 4, 2 or 1. In every clock sixteen words arrive in the order of the butterfly's legs.">

**Film 13.** The five bits and the parts that they control. The names on the words are their addresses.

- **The stage bit** chooses between two address rules. In stage 1 bank $`j`$ opens the row $`(j-b)\bmod 16`$, in stage 2 every bank opens the row $`b`$. The same bit sets all twiddle exponents to 0 in stage 2.
- **The other four bits**, $`b_3`$, $`b_2`$, $`b_1`$ and $`b_0`$, are the number $`b`$ of the butterfly. Each of them switches one layer of the rotator. If the bit is 1, the layer turns the sixteen lanes by 8, 4, 2 or 1. If it is 0, the lanes go straight on. Together they turn by $`b`$, and every word arrives at its leg.
- **The flags** are the twiddle exponents $`b\,k_0`$. They come from the same four bits.
- **The way back** needs nothing new: the write rotator turns by $`b`$ in the other direction. The film shows it as a flight.

In Verilog these rules are four lines. No table of addresses is stored anywhere:

<!-- control -->
```verilog
wire [3:0] leg  = j[3:0] - b;                         // the leg whose word lies in bank j
wire [3:0] row  = !run ? n[7:4] : stage ? b : leg;    // the row that bank j opens
wire [3:0] from = m[3:0] + b;                         // read rotator: leg m comes from bank m + b
wire [7:0] e    = stage ? 8'd0 : b * k0;              // the exponent of its twiddle factor
```
<!-- end of control -->

**What happens between two clock edges?** Here is clock 10 once more, stretched to more than half a minute:

<a id="film-14"></a>

<img src="figures/film-14-slow-motion.svg" width="960" height="846" alt="Film: sixteen words as arrows pass the four levels of the open butterfly. Each arrow has a blue part for the tone at k = 27 and a purple part for the tone at k = 70. Level I separates the colours, level II leaves eight arrows, level III four, level IV two. Bars below show that the energy stays the same.">

**Film 14.** Sixteen words in the open butterfly. Every word is an arrow. Since the signal is a sum of two tones, every arrow has two parts: blue for $`k=27`$ and purple for $`k=70`$.

- **Level I finds the lowest bit of the frequency.** It adds and subtracts words that lie 128 samples apart, eight lines in the picture. A tone with an odd $`k\,`$ has opposite values there, a tone with an even $`k\,`$ equal ones. So the blue parts cancel in the eight sums, and the purple parts cancel in the eight differences. Now every word belongs to one tone.
- **The levels II, III and IV** find the next three bits in the same way. The rotations before them, $`-j`$ and the powers of $`W_{16}`$, turn the arrows until each pair is parallel or opposite again. Eight words are left, then four, then two.
- **The twiddle factors** turn these two by $`60/256`$ and $`110/256`$ of a circle.
- **The clock edge** stores all sixteen words at the addresses they came from. The energy bar has the same length from the first to the last step. Only its number of pieces falls, from 16 to 2.

**And in the pipeline?** The same signal, one sample per clock:

<a id="film-15"></a>

<img src="figures/film-15-pipeline-in-3d.svg" width="960" height="676" alt="Film: samples come in as pillars and move through loops of 128, 64, 32, 16, 8, 4, 2 and 1 registers. At eight arches two words meet and are added and subtracted. Two words carry flags: word 2A becomes zero, word D8 grows into the tower X[27].">

**Film 15.** The R2⁴SDF pipeline of Film 9 in 3D. The same 256 samples come in again and again.

- **The loops** are the delays of 128, 64, 32, 16, 8, 4, 2 and 1 registers. The arch at a loop is its small butterfly, and the number in the arch is the clock bit that controls it. When the bit is 1, the word at the end of the loop meets the word that comes in.
- **Two words carry a flag.** Word `2A` is zero after level II, because it belongs to $`k_0=4`$, and the signal has no such tone. Word `D8` grows at every level and leaves the pipeline as $`X[27]`$.
- **Compare it with Film 1.** There the words rest, and only sixteen of them move in a clock. Here all words move on in every clock. The memory shows both towers at the end of the transform; the pipeline gives them out one after the other, $`X[70]`$ in clock 97 and $`X[27]`$ in clock 215.

---

<a id="part-5"></a>

## 5. The differences

### 5.1 What every step keeps and what it changes

| Step | Stays the same | Changes |
|---|---|---|
| flow graph → pipeline | the stages, the butterfly, the twiddle factors | the $`N/16`$ butterflies of a stage become one; lines become clocks; leg distances become delays |
| pipeline → memory-based | the butterfly, the twiddle factors, a storage of about $`N\,`$ words | $`\nu\,`$ butterflies become one; delays become addresses, so interim results rest and no longer move; the stream becomes passes; new parts are the bank map and the rotators |
| radix 16 → radix 2⁴ | every addition, every rotation, the storage | one unit of 64 adders becomes four levels with interim results between them; the levels can be folded, used in part, and spread over time |

<img src="figures/25-timetables.svg" width="960" height="1096" alt="The 256 lines of the flow graph with the clock as horizontal axis, for R16SDF, R2 to the fourth SDF, R16MDC and three memory-based processors. The butterflies are the same, only their clocks differ.">

**Figure 25.** One flow graph, six timetables: every clock of every machine in one picture. Each panel has the 256 lines of Figure 4 or Figure 17, with the clock running to the right. A comb stands at the clock in which its butterfly works. A line starts when its word arrives and ends when its result leaves.

- **The combs are the same** in all machines of one radix. Only their clocks differ. This is what folding does.
- **A pipeline with one word per clock** draws a parallelogram: every word stays for 255 clocks. In a stream the next transform fits exactly behind it, so no register is ever empty.
- **A memory-based processor** draws a rectangle: all 256 words are there from the first clock. The width is the time for one transform. With 16 instead of 8 words per clock it is about half as long.

### 5.2 Radix 16 against radix 2⁴

| | Radix 16 | Radix 2⁴ |
|---|---|---|
| Unit that is folded | a butterfly with 64 complex adders | a level with 2 complex adders |
| Bits of $`k\,`$ found at a time | 4 | 1 |
| Rotations | $`W_N`$ after every stage, $`-j`$ and $`W_{16}`$ hidden in the butterfly | $`-j`$ after the levels I and III, powers of $`W_{16}`$ after level II, $`W_N`$ after level IV |
| Work for $`N=256`$ | 2048 additions, 224 twiddles, 256 fixed rotations | the same |
| Control of the pipeline | hexadecimal digit is `F` | bit is 1 |
| Pipeline with 1 word per clock | $`64\nu\,`$ adders, 6.25 % at work | $`8\nu\,`$ adders, 50 % at work |
| Shortest feedback loop | four additions and one $`W_{16}`$ rotation | one addition |
| Pipeline with adders always busy | 16 words per clock | 2, 4, 8 or 16 words per clock |
| Memory-based, words per clock | 16 | 16, 8, 4, 2 or 1 |
| Transform length | $`N=16^{\nu}`$ | any power of two |
| Output order | hexadecimal digits reversed | bits reversed |

In one sentence: radix 2⁴ does not save operations against radix 16, it saves hardware that would stand idle.

### 5.3 All numbers

The numbers are for $`N=256`$; the rule for $`N=16^{\nu}`$ stands in brackets where it depends on $`N\,`$. $`P\,`$ is the number of words per clock. *Adders* are complex adders, *at work* is the part of the clocks in which they compute, *words* are registers and memory together, and *clocks* are counted per transform in a continuous run.

<!-- numbers -->
| Design | P | Adders | At work | $`W_{16}`$ rotators | Full multipliers | Words | Clocks |
|---|---:|---:|---:|---:|---:|---:|---:|
| R16SDF | 1 | 128 $`(64\nu)`$ | 6.25 % | 16 $`(8\nu)`$ | 1 $`(\nu-1)`$ | 255 $`(N-1)`$ | 256 $`(N)`$ |
| R16MDC | 16 | 128 $`(64\nu)`$ | 100 % | 16 $`(8\nu)`$ | 15 $`(15\nu-15)`$ | 240 $`(N-16)`$ | 16 $`(N/16)`$ |
| memory, radix 16 | 16 | 64 | 100 % | 8 | 15 | 256 $`(N)`$ | 32 $`(\nu N/16)`$ |
| R2⁴SDF | 1 | 16 $`(8\nu)`$ | 50 % | 2 $`(\nu)`$ | 1 $`(\nu-1)`$ | 255 $`(N-1)`$ | 256 $`(N)`$ |
| R2⁴MDC | 2 | 16 $`(8\nu)`$ | 100 % | 4 $`(2\nu)`$ | 2 $`(2\nu-2)`$ | 254 $`(N-2)`$ | 128 $`(N/2)`$ |
| R2⁴MDC | 4 | 32 $`(16\nu)`$ | 100 % | 6 $`(3\nu)`$ | 4 $`(4\nu-4)`$ | 252 $`(N-4)`$ | 64 $`(N/4)`$ |
| R2⁴MDC | 8 | 64 $`(32\nu)`$ | 100 % | 12 $`(6\nu)`$ | 8 $`(8\nu-8)`$ | 248 $`(N-8)`$ | 32 $`(N/8)`$ |
| memory, radix 2⁴ | 16 | 64 | 100 % | 8 | 15 | 256 $`(N)`$ | 32 $`(\nu N/16)`$ |
| memory, radix 2⁴ | 8 | 32 | 100 % | 6 | 8 | 264 $`(N+8)`$ | 64 $`(\nu N/8)`$ |
| memory, radix 2⁴ | 4 | 16 | 100 % | 3 | 4 | 268 $`(N+12)`$ | 128 $`(\nu N/4)`$ |
| memory, radix 2⁴ | 2 | 8 | 100 % | 2 | 2 | 270 $`(N+14)`$ | 256 $`(\nu N/2)`$ |
| memory, radix 2⁴ | 1 | 8 | 50 % | 1 | 1 | 271 $`(N+15)`$ | 512 $`(\nu N)`$ |
<!-- end -->

R2⁴MDC is the radix-2⁴ version of the commutator pipeline of section 2.3 [8]; with 16 words per clock it has the same adders, full multipliers and registers as R16MDC. A continuous stream needs a second memory of $`N\,`$ words in the memory-based designs. A single transform takes 1, 3, 7 or 15 clocks more than the table says for $`P=8`$, 4, 2 or 1 (Figure 22), because the last words are still in the registers of the folded butterfly.

<img src="figures/26-comparison.svg" width="960" height="566" alt="Two logarithmic charts for N = 4096: complex adders and full multipliers against words per clock. The designs lie on lines of equal adder use: 6.25, 50 and 100 percent.">

**Figure 26.** All designs for $`N=4096`$ in one picture. A point further to the left on the same line is the same design idea, folded further.

- **(a)** In the adders there are only three lines. R16SDF stands alone at 6.25 %. The one-word versions of radix 2⁴ share the 50 % line. All others use their adders in every clock.
- **(b)** The multipliers do not depend on the radix, only on the kind of machine. In a memory-based processor they rest during the last pass, so its line lies higher.

### 5.4 Which one to use

| Task | Design | For $`N=4096`$ |
|---|---|---|
| stream with 1 word per clock, least memory | R2⁴SDF | 24 adders, 2 full multipliers, 4095 words |
| the same stream, fewest adders | memory-based radix 2⁴ with $`P=4`$ | 16 adders, 4 full multipliers, two memories of 4096 words |
| stream with 2, 4, 8 or 16 words per clock | R2⁴MDC, or R16MDC for 16 words | 24, 48, 96 or 192 adders; 4, 8, 16 or 30 full multipliers; about 4090 words |
| low data rate, or many transform lengths on one machine | memory-based radix 2⁴ with $`P=1`$ or 2 | 8 adders, 1 or 2 full multipliers, 4096 words |
| one block as fast as one butterfly allows | memory-based with $`P=16`$; closed and open butterfly are equal, only the open one accepts lengths other than $`16^{\nu}`$ | 64 adders, 15 full multipliers, 768 clocks |

<a id="family"></a>

### 5.5 Radix 2³ or radix 2⁴?

Every pipeline of the family with one word per clock has $`2\log_2N\,`$ adders and $`N-1`$ registers. The members differ only in their rotations. The table counts them in the simulated flow graphs, as *full multipliers / rotators for multiples of 22.5° / rotators for multiples of 45°*. Places that only need $`-j`$ are free.

<!-- family -->
| $`N\,`$ | Radix 2 | Radix 2² | Radix 2³ | Radix 2⁴ |
|---:|---:|---:|---:|---:|
| 64 | 2 / 1 / 1 | 1 / 1 / 0 | 1 / 0 / 2 | 1 / 1 / 0 |
| 256 | 4 / 1 / 1 | 2 / 1 / 0 | 2 / 0 / 2 | 1 / 2 / 0 |
| 512 | 5 / 1 / 1 | 3 / 0 / 1 | 2 / 0 / 3 | 2 / 2 / 0 |
| 1024 | 6 / 1 / 1 | 3 / 1 / 0 | 2 / 1 / 3 | 2 / 2 / 0 |
| 2048 | 7 / 1 / 1 | 4 / 0 / 1 | 3 / 0 / 3 | 2 / 2 / 1 |
| 4096 | 8 / 1 / 1 | 4 / 1 / 0 | 3 / 0 / 4 | 2 / 3 / 0 |
| 65536 | 12 / 1 / 1 | 6 / 1 / 0 | 4 / 1 / 5 | 3 / 4 / 0 |
<!-- end of family -->

- **What radix 2⁴ gains.** Full multipliers are the most expensive part of a pipeline, and no other column of the table has fewer. In the memory-based processor radix 2⁴ also saves passes: three instead of the four of radix 2³ for $`N=4096`$, four instead of six for $`N=65536`$. Every pass that is saved is one read and one write less for each word.
- **What it costs.** A rotator for 22.5° needs three constants, a rotator for 45° only $`1/\sqrt2`$. A radix-2⁴ processor at full width has 16 banks and 64 adders, a radix-2³ processor 8 banks and 24 adders.
- **Which one to take.** For 256, 2048, 4096 and 65536 points radix 2⁴ saves a full multiplier. For 1024 points both need two. For 64 and 512 points radix 2³ needs no more full multipliers, and its rotators are simpler.

The [sister page](https://github.com/VKHS/Memory-Based-FFT-Radix-2-Cubed) shows radix 8 and radix 2³ with 64 points in the same figures and films.

### 5.6 The same machines in published designs

These architectures at work in processors that the author of this page has published:

| Processor | Its transform | On this page |
|---|---|---|
| power spectrum and bispectrum estimator for biomedical signals [15] | memory-based FFT, radix 8, 512 points, eight banks | section 3.5 |
| Welch estimator without multipliers [16] | memory-based FFT, radix 2², 128 points, scalable | sections 3 and 4.5 |
| Bartlett estimator with an R4MDC FFT [17] | pipelined FFT, multi-path delay commutator, radix 4 | section 2.3 |
| Bartlett estimator without multipliers [21] | pipelined FFT, single-path delay feedback, radix 2², 64 points | section 4.4 |
| DCT processor for IoT devices [18] | pipelined DCT | section 2 |
| low-power DCT processor [19] | memory-based DCT | section 3 |
| 2D-DCT processor [20] | rows and columns on one modified Loeffler engine | section 3.1 |

---

<a id="part-6"></a>

## 6. The machines in Verilog

The folder [`rtl/`](rtl) holds the machines of Figure 1 and of the films as synthesizable Verilog for $`N=256`$. They follow the simulated models clock by clock: every register holds the word that the films show. All machines share the same butterfly and the same multiplier, so they all give the same bits. The R2⁴MDC pipeline and the memory-based processors with 2, 4 and 8 words per clock exist only as models.

| | Flow graph | Pipeline | Memory-based |
|---|---|---|---|
| Radix 16 | [`fft256_r16_flow_graph`](rtl/radix16/fft256_r16_flow_graph.v) | [`fft256_r16_pipeline`](rtl/radix16/fft256_r16_pipeline.v), R16SDF<br>[`fft256_r16_pipeline_mdc`](rtl/radix16/fft256_r16_pipeline_mdc.v), R16MDC | [`fft256_r16_memory`](rtl/radix16/fft256_r16_memory.v) |
| Radix 2⁴ | [`fft256_r24_flow_graph`](rtl/radix2_4/fft256_r24_flow_graph.v) | [`fft256_r24_pipeline`](rtl/radix2_4/fft256_r24_pipeline.v), R2⁴SDF | [`fft256_r24_memory`](rtl/radix2_4/fft256_r24_memory.v), 16 words per clock<br>[`fft256_r24_memory_1`](rtl/radix2_4/fft256_r24_memory_1.v), 1 word per clock |

### 6.1 Three scenarios, five crucial parts

Five parts of the code decide what kind of machine it is. They have the numbers [1] to [5] in every file. At each of them a comment compares the three scenarios, and an arrow marks the one that you are reading:

```verilog
// [1] WHERE AN INTERIM RESULT WAITS
//     flow graph    on a wire        stage 2 takes C[a] in the same clock
//     pipeline      in a belt        place[i] <= place[i-1]: every word moves in every clock
//  => memory-based  at an address    word[wa] <= d: the word rests until it is recalled
```

<img src="figures/27-verilog-three-machines.svg" width="960" height="793" alt="Small drawings of the radix-16 flow graph, pipeline and memory-based processor with the numbers 1 to 5, and below them the Verilog lines of each machine for the five crucial parts.">

**Figure 27.** The same five places in three machines, in the hardware and in the code.

- **[1] Where an interim result waits.** This is the heart of the difference. On a wire it does not wait at all. In a pipeline the assignment `place[i] <= place[i-1]` moves every word in every clock. In a memory `word[wa] <= d` stores a word once, and `word[ra]` recalls it when the address comes back.
- **[2] How the sixteen words meet.** The input of the same butterfly shows it. The flow graph connects lines, the pipeline connects the ends of its delays and the input, and the memory-based processor computes an address for every bank.
- **[3] How many butterflies there are.** The flow graph builds them in a loop. The pipeline has one per stage and the signal `work`. The memory-based processor has only one, and it works in every clock.
- **[4] Where the twiddle factor comes from.** The product $`k_0n_0`$ is a constant in the flow graph. In the pipeline it is made from the clock, in the memory-based processor from the number of the butterfly.
- **[5] What one more register changes.** The parameter `PIPE` puts registers behind the multipliers, for a faster clock. In the flow graph nothing else changes. In the pipeline the counter of stage 2 runs behind. In the memory-based processor stage 2 has to wait for the last result, as described in section 3.5.

<details>
<summary>The five parts as text</summary>

```verilog
// [1] Where an interim result waits
// flow graph, radix16/fft256_r16_flow_graph.v: on a wire
wire [CW-1:0] C [0:255];

// pipeline, parts/delay.v: in a belt: every word moves
place[0] <= in;
for (i = 1; i < D; i = i + 1)
    place[i] <= place[i-1];

// memory-based, parts/bank.v: at an address: the word rests
assign q = word[ra];
always @(posedge clk)
    if (we) word[wa] <= d;
```

```verilog
// [2] How the sixteen words of a butterfly meet
// flow graph, radix16/fft256_r16_flow_graph.v: by the wiring: 16 lines apart
for (m = 0; m < 16; m = m + 1) ...
    assign x1[m*CW +: CW] = x[16*m + b];
    assign x2[m*CW +: CW] = C[16*b + m];

// pipeline, radix16/r16_stage.v: by waiting: fifteen old words and a new one
assign x = {in, old[15], old[14], ...
    ... old[2], old[1]};

// memory-based, radix16/fft256_r16_memory.v: by addresses: one word from each bank
wire [3:0] leg = j[3:0] - b;
wire [3:0] row = !run ? n[7:4] :
                 stage ? b : leg;
```

```verilog
// [3] How many butterflies there are
// flow graph, radix16/fft256_r16_flow_graph.v: 32, all in the same clock
for (b = 0; b < 16; b = b + 1) ...
    butterfly16 #(.WL(WL)) stage_1 ( ...
    butterfly16 #(.WL(WL)) stage_2 ( ...

// pipeline, radix16/r16_stage.v: 2, each works in one of sixteen clocks
wire work = (digit == 4'hF);
assign out = work ? y[0 +: CW] : old[1];

// memory-based, radix16/fft256_r16_memory.v: 1, it works in every clock
butterfly16 #(.WL(WL)) the_only_one (
    .x(x), .y(A));
```

```verilog
// [4] Where the twiddle factor comes from
// flow graph, radix16/fft256_r16_flow_graph.v: 224 multipliers, constant exponents
localparam integer K0 = a / 16;
localparam integer N0 = a % 16;
localparam integer E  = K0 * N0;

// pipeline, radix16/fft256_r16_pipeline.v: 1 multiplier, the clock gives the exponent
wire [7:0] a  = t - 8'd240;
wire [3:0] k0 = a[7:4];
wire [3:0] n0 = a[3:0];
wire [7:0] e  = k0 * n0;

// memory-based, radix16/fft256_r16_memory.v: 15 multipliers, the butterfly number gives it
wire [3:0] k0 = m[3:0];
wire [7:0] e  = stage ? 8'd0 : b * k0;
```

```verilog
// [5] What one more register changes
// flow graph, radix16/fft256_r16_flow_graph.v: nothing else
delay #(.W(CW), .D(PIPE)) pipe ( ...
    .in(B[a]), .out(C[a]));

// pipeline, radix16/fft256_r16_pipeline.v: the clock of stage 2 runs behind
wire [7:0] t2 = t - LATE;
... .digit(t2[3:0]), .in(C), ...

// memory-based, radix16/fft256_r16_memory.v: stage 2 starts later
localparam [4:0] LAST = 5'd15 + PIPE[4:0];
... else if (c != LAST) begin
    c <= c + 5'd1;
```
</details>

### 6.2 From radix 16 to radix 2⁴

Each radix-2⁴ file is its radix-16 partner with a few lines changed.

<img src="figures/28-verilog-radix-2-4.svg" width="960" height="673" alt="Small drawings of the radix-2 to the fourth flow graph, pipeline and memory-based processor, and below them the Verilog lines that go and the lines that come when the radix-16 butterfly is opened.">

**Figure 28.** The lines that go (−) and the lines that come (+) when the butterfly is opened.

- **[3] The butterfly.** One block `butterfly16` becomes four levels. In the pipeline the test "the digit is `F`" becomes four tests of one bit each: `digit[3]`, `digit[2]`, `digit[1]` and `digit[0]`.
- **[1] The delays.** Fifteen delays of `D` words become four delays of `8*D`, `4*D`, `2*D` and `D` words. The flow graph and the memory keep their storage as it is.
- **[4] The twiddle factors** are the same. Only their order changes, because the open butterfly gives its results in the order of the reversed bits.

The smallest processor, [`fft256_r24_memory_1`](rtl/radix2_4/fft256_r24_memory_1.v), puts both ideas into one file. Its memory holds the interim results between the stages, and its butterfly is the module [`r24_stage`](rtl/radix2_4/r24_stage.v) that is also stage 2 of the pipeline.

### 6.3 Word 42 in the simulation

Follow one word through the three machines: it comes in as the sample $`x[42]`$, becomes the interim result $`A[2,10]`$ and leaves as the result $`X[162]`$. In the waveforms the three scenarios have three shapes.

<a id="figure-29"></a>

<img src="figures/29-verilog-waveforms.svg" width="960" height="1033" alt="Waveforms of the radix-16 machines. In the flow graph word 42 is a column in clock 0. In the pipeline it is a staircase from clock 250 to clock 297. In the memory-based processor it is a bar: one address holds the sample, then the interim result, then the result.">

**Figure 29.** Word 42 in the waveforms of the simulation, with `PIPE = 0`. The number in a cell is the line of the word. The round numbers are the crucial parts of section 6.1.

- **A column.** In the flow graph all signals hold the word in the same clock, from `x[42]` to `y[42]`.
- **A staircase.** In the pipeline butterfly 1 makes the interim result in clock 250. Then one register after the other holds it, until butterfly 2 takes it from `gate[11]` in clock 287.
- **A bar.** In the memory-based processor the butterfly makes it in clock 266, and row 2 of bank 12 holds it from clock 267 to clock 274. The same place holds the sample before and the result afterwards. This machine loads 256 samples first, so clock 10 of [Film 7](#film-7) is clock 266 here.

The same picture opens in a waveform viewer:

```bash
sudo apt install iverilog gtkwave
make wave                       # simulates and writes build/fft256.vcd
gtkwave tb/word-42.gtkw         # opens it with the signals of Figure 29
```

GTKWave then shows the name of every word in place of its value, and word 42 in blue. The names are the lines of the flow graph: `A[42]` is $`A[2,10]`$, and `C[42]` is the same word behind its twiddle factor. In any other viewer, clock $`t`$ ends with the rising edge at $`45+10\,t`$ ns.

### 6.4 What the synthesizer makes of them

The tool is Yosys 0.33 for a Xilinx 7-series FPGA, with 16-bit samples, 25-bit words and `PIPE = 0`. Another synthesizer gives other numbers, so compare the machines with each other. Yosys does not place and route the design, so there is no clock frequency here. A complex multiplier takes four DSP blocks. The clocks are those of the transform alone; the memory-based machines need 256 more to load the next samples, unless they get a second memory (section 3.5).

<!-- synthesis -->
| Machine | DSP blocks | Lookup tables | of these as storage | Flip-flops | Carry chains (CARRY4) | Clocks per transform |
|---|---:|---:|---:|---:|---:|---:|
| Radix 16, flow graph | 896 | 143333 | 0 | 0 | 47168 | 1 |
| Radix 2⁴, flow graph | 896 | 143322 | 0 | 0 | 47168 | 1 |
| Radix 16, pipeline R16SDF | 4 | 10475 | 750 | 767 | 2732 | 256 |
| Radix 2⁴, pipeline R2⁴SDF | 4 | 4369 | 500 | 167 | 630 | 256 |
| Radix 16, pipeline R16MDC | 60 | 14772 | 1300 | 311 | 3085 | 16 |
| Radix 16, memory-based, 16 words per clock | 60 | 14980 | 448 | 16 | 1751 | 32 |
| Radix 2⁴, memory-based, 16 words per clock | 60 | 15075 | 448 | 16 | 1751 | 32 |
| Radix 2⁴, memory-based, 1 word per clock | 4 | 2544 | 372 | 170 | 335 | 527 |
<!-- end of synthesis -->

- **The two flow graphs are the same hardware**, apart from eleven lookup tables of 143,000. Opening the butterfly saves nothing as long as nothing is folded.
- **In the pipeline it pays off.** Radix 2⁴ needs less than half of the lookup tables and less than a quarter of the carry chains of radix 16, because its adders work in half of the clocks and not in one of sixteen.
- **With sixteen words per clock** the memory-based processors are equal again. With one word per clock the open butterfly gives the smallest machine of all.
- **The price of the memory** is hidden in the lookup tables. Almost half of them are the read rotator and the write rotator, which choose one of sixteen words for each of sixteen lanes.

### 6.5 How it is tested

The testbench [`tb/tb_fft256.v`](tb/tb_fft256.v) sends the same eight transforms through all eight machines: noise, two tones, and the largest inputs that 16 bits can hold. It compares every result bit by bit with a reference written in Python integers. A second testbench writes out every register and every memory word at every clock, and the test compares them with the models of this page. The results differ from numpy's FFT by a noise that lies 76 to 79 dB below the signal. The word length inside is the word length of the samples plus 9 bits. The FFT needs 8 bits for its growth, and a word that is turned inside a butterfly can need one more.

```bash
sudo apt install iverilog       # Icarus Verilog
make sim                        # all machines, bit by bit
make sim PIPE=3 SHELF=1 GAPS=1  # with registers, with shelves as delays, with pauses in the input
```

---

<a id="part-7"></a>

## 7. Run it yourself

```bash
pip install numpy pytest
python -m pytest tests          # all machines against numpy's FFT, all tables of this page
python -m models.costs          # the table of section 5.3 for N = 256 and 4096
python -m models.traces         # writes the clock-by-clock tables in traces/

pip install fonttools brotli uharfbuzz
python -m drawing.build         # draws all figures and films again

make sim                        # the Verilog machines, needs Icarus Verilog
make lint synth                 # strict check and resources, need Verilator and Yosys
```

| Folder | Content |
|---|---|
| [`models/`](models) | the flow graphs, the pipelines (R16SDF, R16MDC, R2⁴SDF, R2⁴MDC) and the memory-based processors, simulated clock by clock; [`fixed_point.py`](models/fixed_point.py) is the bit-exact reference for the Verilog |
| [`rtl/`](rtl) | the machines in Verilog: [`radix16/`](rtl/radix16), [`radix2_4/`](rtl/radix2_4) and the [`parts/`](rtl/parts) that they share |
| [`tb/`](tb) | the testbenches, the test vectors, the signal list for GTKWave and the synthesis script with its results |
| [`traces/`](traces) | complete tables for $`N=256`$: every word, address, bank, slot and twiddle exponent at every clock, for nine machines |
| [`figures/`](figures) | the 29 figures and the 15 films; every one is an SVG file that also works on slides and web pages. A program that cannot play a film shows one clock of it |
| [`clock-by-clock.html`](clock-by-clock.html) | all films on one page, with buttons to stop and to go one clock forward or back |
| [`drawing/`](drawing) | the scripts that draw the figures and films from the models; the typeface is IBM Plex (SIL Open Font License) |
| [`tests/`](tests) | flow graphs for $`N=16`$ to 4096, pipelines for 256 to 4096, and memory-based processors for all powers of two from 16 to 4096 with 1, 2, 4, 8 and 16 words per clock; the place and the value of every word in the films and the waiting time of every interim result; the Verilog machines, if Icarus Verilog is installed |

## References

**The FFT and its hardware**

1. J. W. Cooley, J. W. Tukey, "An algorithm for the machine calculation of complex Fourier series," *Mathematics of Computation*, 1965. [doi:10.1090/S0025-5718-1965-0178586-1](https://doi.org/10.1090/S0025-5718-1965-0178586-1)
2. G. D. Bergland, "A fast Fourier transform algorithm using base 8 iterations," *Mathematics of Computation*, 1968. [doi:10.1090/S0025-5718-1968-0226899-X](https://doi.org/10.1090/S0025-5718-1968-0226899-X)
3. E. H. Wold, A. M. Despain, "Pipeline and parallel-pipeline FFT processors for VLSI implementations," *IEEE Transactions on Computers*, 1984. [doi:10.1109/TC.1984.1676458](https://doi.org/10.1109/TC.1984.1676458)
4. S. He, M. Torkelson, "A new approach to pipeline FFT processor," *International Conference on Parallel Processing (IPPS)*, 1996. [doi:10.1109/IPPS.1996.508145](https://doi.org/10.1109/IPPS.1996.508145)
5. S. He, M. Torkelson, "Designing pipeline FFT processor for OFDM (de)modulation," *URSI International Symposium on Signals, Systems, and Electronics (ISSSE)*, 1998. [doi:10.1109/ISSSE.1998.738077](https://doi.org/10.1109/ISSSE.1998.738077)
6. J.-Y. Oh, M.-S. Lim, "New radix-2 to the 4th power pipeline FFT processor," *IEICE Transactions on Electronics*, 2005. [doi:10.1093/ietele/e88-c.8.1740](https://doi.org/10.1093/ietele/e88-c.8.1740)
7. A. Cortés, I. Vélez, J. F. Sevillano, "Radix rᵏ FFTs: matricial representation and SDC/SDF pipeline implementation," *IEEE Transactions on Signal Processing*, 2009. [doi:10.1109/TSP.2009.2016276](https://doi.org/10.1109/TSP.2009.2016276)
8. M. Garrido, J. Grajal, M. A. Sánchez, O. Gustafsson, "Pipelined radix-2ᵏ feedforward FFT architectures," *IEEE Transactions on VLSI Systems*, 2013. [doi:10.1109/TVLSI.2011.2178275](https://doi.org/10.1109/TVLSI.2011.2178275)
9. M. Garrido, "A survey on pipelined FFT hardware architectures," *Journal of Signal Processing Systems*, 2022. [doi:10.1007/s11265-021-01655-1](https://doi.org/10.1007/s11265-021-01655-1)
10. M. C. Pease, "Organization of large scale Fourier processors," *Journal of the ACM*, 1969. [doi:10.1145/321526.321536](https://doi.org/10.1145/321526.321536)
11. D. Cohen, "Simplified control of FFT hardware," *IEEE Transactions on Acoustics, Speech, and Signal Processing*, 1976. [doi:10.1109/TASSP.1976.1162854](https://doi.org/10.1109/TASSP.1976.1162854)
12. L. G. Johnson, "Conflict free memory addressing for dedicated FFT hardware," *IEEE Transactions on Circuits and Systems II*, 1992. [doi:10.1109/82.142032](https://doi.org/10.1109/82.142032)
13. B. G. Jo, M. H. Sunwoo, "New continuous-flow mixed-radix (CFMR) FFT processor using novel in-place strategy," *IEEE Transactions on Circuits and Systems I*, 2005. [doi:10.1109/TCSI.2005.846667](https://doi.org/10.1109/TCSI.2005.846667)
14. S.-J. Huang, S.-G. Chen, "A high-throughput radix-16 FFT processor with parallel and normal input/output ordering for IEEE 802.15.3c systems," *IEEE Transactions on Circuits and Systems I*, 2012. [doi:10.1109/TCSI.2011.2180430](https://doi.org/10.1109/TCSI.2011.2180430)

<a id="author-papers"></a>

**Papers by the author of this page**

15. A. Khalili Sadaghiani, B. Forouzandeh, "High-performance power spectral/bispectral estimator for biomedical signal processing applications using novel memory-based FFT processor," *Integration*, 2024. [doi:10.1016/j.vlsi.2024.102241](https://doi.org/10.1016/j.vlsi.2024.102241)
16. A. Khalili Sadaghiani, S. Sheikhaei, B. Forouzandeh, "Low complexity multiplierless Welch estimator based on memory-based FFT," *Journal of Circuits, Systems and Computers*, 2022. [doi:10.1142/S0218126622200031](https://doi.org/10.1142/S0218126622200031)
17. A. Khalili Sadaghiani, S. Sheikhaei, "Hardware implementation of high speed Bartlett spectral density estimator based on R4MDC FFT," *Iranian Conference on Electrical Engineering (ICEE)*, 2019. [doi:10.1109/IranianCEE.2019.8786645](https://doi.org/10.1109/IranianCEE.2019.8786645)
18. A. Khalili Sadaghiani, B. Forouzandeh, "Novel low-power pipelined DCT processor for real-time IoT applications," *Journal of Real-Time Image Processing*, 2023. [doi:10.1007/s11554-023-01304-9](https://doi.org/10.1007/s11554-023-01304-9)
19. A. Khalili Sadaghiani, B. Forouzandeh, "Low-power hardware-efficient memory-based DCT processor," *Journal of Real-Time Image Processing*, 2022. [doi:10.1007/s11554-022-01243-x](https://doi.org/10.1007/s11554-022-01243-x)
20. A. Khalili Sadaghiani, M. Ghanbari, "An optimized hardware design for high speed 2D-DCT processor based on modified Loeffler architecture," *Iranian Conference on Electrical Engineering (ICEE)*, 2019. [doi:10.1109/IranianCEE.2019.8786608](https://doi.org/10.1109/IranianCEE.2019.8786608)
21. A. Khalili Sadaghiani, S. Sheikhaei, "Hardware-efficient Bartlett spectral density estimator based on optimized R2²FFT processor using CCSSI method," *Journal of Circuits, Systems and Computers*, 2021. [doi:10.1142/S0218126621500237](https://doi.org/10.1142/S0218126621500237)

## Author and citation

This repository is the work of Abdolvahab Khalili Sadaghiani ([ORCID 0000-0003-4870-2768](https://orcid.org/0000-0003-4870-2768)), its only author. If you use its figures, films, models or Verilog code, please cite it:

```bibtex
@misc{KhaliliSadaghiani2026MemoryBasedFFTRadix24,
  author = {Khalili Sadaghiani, Abdolvahab},
  title  = {Memory-based {FFT} in radix 2\textsuperscript{4}: from the flow graph to the processor, clock by clock},
  year   = {2026},
  url    = {https://github.com/VKHS/Memory-Based-FFT-Radix-2-to-the-Fourth}
}
```

## License

The Verilog code, figures, films, models and texts are free to use under the [MIT License](LICENSE). The typeface files in [`drawing/fonts/`](drawing/fonts) are IBM Plex and stay under their own license, the [SIL Open Font License 1.1](drawing/fonts/OFL.txt).

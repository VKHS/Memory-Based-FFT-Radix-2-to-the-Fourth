// Radix-2^4 FFT, N = 256, as a memory-based processor for one word per clock: one memory of 256 words and one stage of
// the pipeline with short delays of 8, 4, 2 and 1 words. See Figure 22 (P = 1) and Film 12.
//
// load     256 clocks with in_valid = 1: sample n goes to address n. In the same clock the result of the last transform
//          leaves this address, so the results come out in the order of the lines: X[0], X[128], X[64], ...
// run      2 stages of 256 words, one word per clock, and 15 clocks until the last word is back: 527 clocks (PIPE = 0).
//          in_ready is 0 during this time.
//
// The crucial parts [1] to [5] have the same numbers in every file, so the files can be read side by side.
`timescale 1ns / 1ps

module fft256_r24_memory_1 #(
    parameter DW   = 16,                    // word length of the samples
    parameter WL   = DW + 9,                // word length inside: 8 bits of growth and 1 for turned words
    parameter PIPE = 0                      // registers behind the twiddle multiplier, 0 to 15
) (
    input  wire            clk,
    input  wire            rst_n,
    input  wire            in_valid,
    output wire            in_ready,
    input  wire [2*DW-1:0] in,              // {re, im}
    output wire            out_valid,
    output wire [2*WL-1:0] out
);
    localparam CW = 2 * WL;                 // one complex word
    wire [CW-1:0] first;                    // the sample that comes in
    wire [CW-1:0] x;                        // the word that is recalled
    wire [CW-1:0] A;                        // the result that leaves the small pipeline
    wire [CW-1:0] B;                        // the same behind the twiddle factor
    wire [CW-1:0] C;                        // the same behind PIPE registers

    extend #(.DW(DW), .WL(WL)) sample (.in(in), .out(first));

    // ----------------------------------------------------------------------------------------------------
    // [5] WHAT A REGISTER IN THE DATAPATH CHANGES (PIPE)
    //     flow graph    nothing else     all lines get the same registers
    //     pipeline      the clock        the counter of stage 2 runs PIPE clocks behind
    //  => memory-based  the schedule     here the shortest wait is 16 clocks: up to PIPE = 15 only the end moves
    //     radix 16      the same         opening the butterfly changes nothing here
    // ----------------------------------------------------------------------------------------------------
    localparam [9:0] LATE = 10'd15 + PIPE[9:0]; // clocks from recalling a word to storing it
    localparam [9:0] LAST = 10'd511 + LATE;
    reg        run, full;                   // full: the memory holds results
    reg  [7:0] n;                           // address while loading
    reg  [9:0] c;                           // clock of the transform
    always @(posedge clk or negedge rst_n)
        if (!rst_n) begin
            run <= 1'b0;  full <= 1'b0;  n <= 8'd0;  c <= 10'd0;
        end else if (!run) begin
            if (in_valid) n <= n + 8'd1;
            if (in_valid && (n == 8'd255)) run <= 1'b1;
        end else if (c != LAST) begin
            c <= c + 10'd1;
        end else begin
            c <= 10'd0;  run <= 1'b0;  full <= 1'b1;
        end

    // ----------------------------------------------------------------------------------------------------
    // [2] HOW THE WORDS OF A BUTTERFLY MEET
    //     flow graph    by the wiring    pairs 128, 64, 32, 16 lines apart in stage 1 and 8, 4, 2, 1 in stage 2
    //     pipeline      by waiting       delays of 128, 64, 32, 16 clocks in stage 1 and of 8, 4, 2, 1 in stage 2
    //  => memory-based  by both          addresses recall the sixteen words of butterfly b, delays of 8, 4, 2, 1 join the pairs
    //     radix 16      all sixteen      sixteen words at once; here they meet in pairs, four times
    // ----------------------------------------------------------------------------------------------------
    wire       stage  = c[8];
    wire [3:0] b      = c[7:4];             // number of the butterfly
    wire [3:0] m      = c[3:0];             // its word
    wire [7:0] recall = stage ? {b, m} : {m, b};

    wire [9:0] w      = c - LATE;           // the word that is stored now was recalled LATE clocks ago
    wire [7:0] store  = w[8] ? {w[7:4], w[3:0]} : {w[3:0], w[7:4]};

    // ----------------------------------------------------------------------------------------------------
    // [1] WHERE AN INTERIM RESULT WAITS
    //     flow graph    on a wire        stage 2 takes C[a] in the same clock
    //     pipeline      in a belt        place[i] <= place[i-1]: every word moves in every clock
    //  => memory-based  at an address    between the stages; between the levels in the 15 registers of the short delays
    //     radix 16      as many places   there the pipeline has 15 belts of D, here 4 belts of 8 D, 4 D, 2 D and D words
    // ----------------------------------------------------------------------------------------------------
    bank #(.W(CW), .ROWS(256)) ram (
        .clk(clk),
        .ra(run ? recall : n), .q(x),
        .wa(run ? store : n),  .d(run ? C : first),
        .we(run ? (c >= LATE) : in_valid));

    // ----------------------------------------------------------------------------------------------------
    // [3] HOW MANY BUTTERFLIES THERE ARE
    //     flow graph    1024 small ones  one addition and one subtraction each, all in the same clock
    //     pipeline      8 small ones     one per level: it works when its bit of the clock is 1
    //  => memory-based  32 to 4          here 4: stage 2 of the pipeline, used for all stages
    //     radix 16      32, 2 and 1      closed butterflies, each as large as 32 small ones
    // ----------------------------------------------------------------------------------------------------
    r24_stage #(.WL(WL), .D(1)) the_only_one (
        .clk(clk), .rst_n(rst_n), .en(run), .digit(c[3:0]), .in(x), .out(A));

    // ----------------------------------------------------------------------------------------------------
    // [4] WHERE THE TWIDDLE FACTOR W256^(k0 n0) COMES FROM
    //     flow graph    224 multipliers  every line has its own, the exponent is a constant
    //     pipeline      1 multiplier     the exponent comes from the clock
    //  => memory-based  15 to 1          here 1: the exponent is b k0 in stage 1 and 0 in stage 2
    //     radix 16      the same         only the order: here k0 is the line number with its bits reversed
    // ----------------------------------------------------------------------------------------------------
    wire [9:0] l  = c - 10'd15;             // the word that leaves the small pipeline has waited 8 + 4 + 2 + 1 clocks
    wire [3:0] k0 = {l[0], l[1], l[2], l[3]};
    wire [7:0] e  = l[8] ? 8'd0 : l[7:4] * k0;
    twiddle256 #(.WL(WL)) rot (.z(A), .e(e), .y(B));
    delay #(.W(CW), .D(PIPE)) pipe (
        .clk(clk), .rst_n(rst_n), .en(run), .in(B), .out(C));

    // unload: the result at address n leaves while sample n comes in
    assign in_ready  = !run;
    assign out_valid = !run && in_valid && full;
    assign out       = x;
endmodule

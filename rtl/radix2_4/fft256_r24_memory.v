// Radix-2^4 FFT, N = 256, as a memory-based processor for sixteen words per clock: the open butterfly between the same
// sixteen banks. See Figure 21 and Film 11.
//
// load     256 clocks with in_valid = 1: sample n goes to address n. In the same clock the result of the last transform
//          leaves this address, so the results come out in the order of the lines: X[0], X[128], X[64], ...
// run      2 stages of 16 butterflies, one butterfly per clock: 32 clocks (PIPE = 0). in_ready is 0 during this time.
//
// Address a = 16 a1 + a0 lies in bank (a1 + a0) mod 16, row a1.
// The crucial parts [1] to [5] have the same numbers in every file, so the files can be read side by side.
`timescale 1ns / 1ps

module fft256_r24_memory #(
    parameter DW   = 16,                    // word length of the samples
    parameter WL   = DW + 9,                // word length inside: 8 bits of growth and 1 for turned words
    parameter PIPE = 0                      // registers behind the twiddle multipliers, 0 to 16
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
    wire [CW-1:0]    first;                 // the sample that comes in
    wire [CW-1:0]    q [0:15];              // the word that bank j gives out
    wire [16*CW-1:0] x;                     // the sixteen legs of the butterfly
    wire [16*CW-1:0] A;                     // its results
    wire [CW-1:0]    B [0:15];              // the same behind the twiddle factors
    wire [CW-1:0]    C [0:15];              // the same behind PIPE registers

    extend #(.DW(DW), .WL(WL)) sample (.in(in), .out(first));

    // ----------------------------------------------------------------------------------------------------
    // [5] WHAT A REGISTER IN THE DATAPATH CHANGES (PIPE)
    //     flow graph    nothing else     all lines get the same registers
    //     pipeline      the clock        the counter of stage 2 runs PIPE clocks behind
    //  => memory-based  the schedule     stage 2 starts PIPE clocks later: it needs the last result of stage 1
    //     radix 16      the same         opening the butterfly changes nothing here
    // ----------------------------------------------------------------------------------------------------
    localparam [4:0] LAST = 5'd15 + PIPE[4:0];  // last clock of a stage: now all its results are stored
    reg        run, stage, full;            // full: the memory holds results
    reg  [7:0] n;                           // address while loading
    reg  [4:0] c;                           // clock within the stage
    wire       go = run && !c[4];           // a butterfly is recalled in this clock
    wire [3:0] b  = c[3:0];                 // its number
    always @(posedge clk or negedge rst_n)
        if (!rst_n) begin
            run <= 1'b0;  stage <= 1'b0;  full <= 1'b0;  n <= 8'd0;  c <= 5'd0;
        end else if (!run) begin
            if (in_valid) n <= n + 8'd1;
            if (in_valid && (n == 8'd255)) run <= 1'b1;
        end else if (c != LAST) begin
            c <= c + 5'd1;
        end else begin
            c     <= 5'd0;
            stage <= !stage;
            if (stage) begin run <= 1'b0;  full <= 1'b1; end
        end

    // the butterfly whose results are stored in this clock: the same numbers PIPE clocks later
    wire       go_w, stage_w;
    wire [3:0] b_w;
    delay #(.W(6), .D(PIPE)) late (
        .clk(clk), .rst_n(rst_n), .en(1'b1), .in({go, stage, b}), .out({go_w, stage_w, b_w}));

    genvar j, m;
    generate
        for (j = 0; j < 16; j = j + 1) begin : memory
            // ----------------------------------------------------------------------------------------------------
            // [2] HOW THE WORDS OF A BUTTERFLY MEET
            //     flow graph    by the wiring    pairs 128, 64, 32, 16 lines apart in stage 1 and 8, 4, 2, 1 in stage 2
            //     pipeline      by waiting       delays of 128, 64, 32, 16 clocks in stage 1 and of 8, 4, 2, 1 in stage 2
            //  => memory-based  by addresses     row j - b of bank j in stage 1, row b of bank j in stage 2
            //     radix 16      all sixteen      sixteen words at once; here they meet in pairs, four times
            // ----------------------------------------------------------------------------------------------------
            wire [3:0] leg   = j[3:0] - b;                      // the leg whose word lies in bank j
            wire [3:0] row   = !run ? n[7:4] : stage ? b : leg;
            wire [3:0] leg_w = j[3:0] - b_w;                    // and the leg that goes back to bank j
            wire [3:0] row_w = !run ? n[7:4] : stage_w ? b_w : leg_w;

            // ----------------------------------------------------------------------------------------------------
            // [1] WHERE AN INTERIM RESULT WAITS
            //     flow graph    on a wire        stage 2 takes C[a] in the same clock
            //     pipeline      in a belt        place[i] <= place[i-1]: every word moves in every clock
            //  => memory-based  at an address    word[wa] <= d: the word rests until it is recalled
            //     radix 16      as many places   there the pipeline has 15 belts of D, here 4 belts of 8 D, 4 D, 2 D and D words
            // ----------------------------------------------------------------------------------------------------
            wire [3:0] digits = n[7:4] + n[3:0];                // bank of address n
            bank #(.W(CW), .ROWS(16)) ram (
                .clk(clk),
                .ra(row),   .q(q[j]),
                .wa(row_w), .d(run ? C[leg_w] : first),
                .we(run ? go_w : in_valid && (digits == j[3:0])));
        end

        for (m = 0; m < 16; m = m + 1) begin : line
            wire [3:0] from = m[3:0] + b;                       // read rotator: leg m comes from bank m + b
            assign x[m*CW +: CW] = q[from];

            // ----------------------------------------------------------------------------------------------------
            // [4] WHERE THE TWIDDLE FACTOR W256^(k0 n0) COMES FROM
            //     flow graph    224 multipliers  every line has its own, the exponent is a constant
            //     pipeline      1 multiplier     the exponent comes from the clock
            //  => memory-based  15 to 1          the exponent is b k0 in stage 1 and 0 in stage 2
            //     radix 16      the same         only the order: here k0 is the line number with its bits reversed
            // ----------------------------------------------------------------------------------------------------
            wire [3:0] k0 = {m[0], m[1], m[2], m[3]};
            wire [7:0] e  = stage ? 8'd0 : b * k0;
            if (m == 0) begin : one
                assign B[m] = A[m*CW +: CW];
            end else begin : turn
                twiddle256 #(.WL(WL)) rot (.z(A[m*CW +: CW]), .e(e), .y(B[m]));
            end
            delay #(.W(CW), .D(PIPE)) pipe (
                .clk(clk), .rst_n(rst_n), .en(1'b1), .in(B[m]), .out(C[m]));
        end
    endgenerate

    // ----------------------------------------------------------------------------------------------------
    // [3] HOW MANY BUTTERFLIES THERE ARE
    //     flow graph    1024 small ones  one addition and one subtraction each, all in the same clock
    //     pipeline      8 small ones     one per level: it works when its bit of the clock is 1
    //  => memory-based  32 to 4          four levels for all stages, for 16 words down to 1 word per clock
    //     radix 16      32, 2 and 1      closed butterflies, each as large as 32 small ones
    // ----------------------------------------------------------------------------------------------------
    wire [16*CW-1:0] u, v, w;               // new interim results between the levels
    level16 #(.WL(WL), .D(8)) level_1 (.x(x), .y(u));
    level16 #(.WL(WL), .D(4)) level_2 (.x(u), .y(v));
    level16 #(.WL(WL), .D(2)) level_3 (.x(v), .y(w));
    level16 #(.WL(WL), .D(1)) level_4 (.x(w), .y(A));

    // unload: the result at address n leaves while sample n comes in
    wire [3:0] here = n[7:4] + n[3:0];
    assign in_ready  = !run;
    assign out_valid = !run && in_valid && full;
    assign out       = q[here];
endmodule

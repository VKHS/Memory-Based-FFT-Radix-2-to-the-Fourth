// Radix-16 FFT, N = 256, as a pipeline for sixteen words per clock (R16MDC): both butterflies work in every clock.
// See Figure 8 and Film 4.
//
// Lane m takes the samples of the lines 16 m + t at the clocks t = 0 to 15. The results of the lines 16 k0 + 0 to
// 16 k0 + 15 leave together at clock 15 + k0 (PIPE = 0). A clock without new samples (in_valid = 0) stops the pipeline.
// The crucial parts [1] to [5] have the same numbers in every file, so the files can be read side by side.
`timescale 1ns / 1ps

module fft256_r16_pipeline_mdc #(
    parameter DW   = 16,                    // word length of the samples
    parameter WL   = DW + 9,                // word length inside: 8 bits of growth and 1 for turned words
    parameter PIPE = 0                      // registers behind the twiddle multipliers
) (
    input  wire               clk,
    input  wire               rst_n,
    input  wire               in_valid,
    input  wire [16*2*DW-1:0] in,           // lane m at in[m*2*DW +: 2*DW] = {re, im}
    output wire               out_valid,
    output wire [16*2*WL-1:0] out
);
    localparam CW = 2 * WL;                 // one complex word
    wire [16*CW-1:0] x;                     // samples
    wire [16*CW-1:0] A;                     // results of stage 1, lane k0
    wire [CW-1:0]    B [0:15];              // the same behind the twiddle factors
    wire [CW-1:0]    C [0:15];              // the same behind PIPE registers
    wire [CW-1:0]    p [0:15];              // in front of the switch, lane k0
    wire [16*CW-1:0] z;                     // the sixteen words for stage 2, lane n0

    reg [3:0] t;                            // the clock modulo 16 is the whole control
    always @(posedge clk or negedge rst_n)
        if (!rst_n)        t <= 4'd0;
        else if (in_valid) t <= t + 4'd1;

    // ----------------------------------------------------------------------------------------------------
    // [3] HOW MANY BUTTERFLIES THERE ARE
    //     flow graph    32               one for every comb of the graph, all in the same clock
    //  => pipeline      2                one per stage: with sixteen words per clock both work in every clock
    //     memory-based  1                one for all stages: it works in every clock
    // ----------------------------------------------------------------------------------------------------
    butterfly16 #(.WL(WL)) stage_1 (.x(x), .y(A));
    butterfly16 #(.WL(WL)) stage_2 (.x(z), .y(out));

    // ----------------------------------------------------------------------------------------------------
    // [5] WHAT A REGISTER IN THE DATAPATH CHANGES (PIPE)
    //     flow graph    nothing else     all lines get the same registers
    //  => pipeline      the clock        the switch runs PIPE clocks behind
    //     memory-based  the schedule     stage 2 starts PIPE clocks later: it needs the last result of stage 1
    // ----------------------------------------------------------------------------------------------------
    localparam [3:0] LATE = PIPE[3:0];
    wire       [3:0] t2   = t - LATE;

    genvar m;
    generate
        for (m = 0; m < 16; m = m + 1) begin : lane
            extend #(.DW(DW), .WL(WL)) sample (.in(in[m*2*DW +: 2*DW]), .out(x[m*CW +: CW]));

            // ----------------------------------------------------------------------------------------------------
            // [4] WHERE THE TWIDDLE FACTOR W256^(k0 n0) COMES FROM
            //     flow graph    224 multipliers  every line has its own, the exponent is a constant
            //  => pipeline      15 multipliers   one for each lane k0 > 0, n0 comes from the clock
            //     memory-based  15 multipliers   the exponent is b k0 in stage 1 and 0 in stage 2
            // ----------------------------------------------------------------------------------------------------
            wire [3:0] k0 = m[3:0];
            wire [7:0] e  = k0 * t;
            if (m == 0) begin : one
                assign B[m] = A[m*CW +: CW];
            end else begin : turn
                twiddle256 #(.WL(WL)) rot (.z(A[m*CW +: CW]), .e(e), .y(B[m]));
            end
            delay #(.W(CW), .D(PIPE)) pipe (
                .clk(clk), .rst_n(rst_n), .en(in_valid), .in(B[m]), .out(C[m]));

            // ----------------------------------------------------------------------------------------------------
            // [2] HOW THE SIXTEEN WORDS OF A BUTTERFLY MEET
            //     flow graph    by the wiring    lines 16 m + b in stage 1, lines 16 b + m in stage 2
            //  => pipeline      by a switch      lane m takes the word of lane t - m, another lane in every clock
            //     memory-based  by addresses     row j - b of bank j in stage 1, row b of bank j in stage 2
            // ----------------------------------------------------------------------------------------------------
            wire [3:0] from = t2 - m[3:0];

            // ----------------------------------------------------------------------------------------------------
            // [1] WHERE AN INTERIM RESULT WAITS
            //     flow graph    on a wire        stage 2 takes C[a] in the same clock
            //  => pipeline      in two belts     lane k0 waits k0 clocks, lane n0 waits 15 - n0 clocks
            //     memory-based  at an address    word[wa] <= d: the word rests until it is recalled
            // ----------------------------------------------------------------------------------------------------
            delay #(.W(CW), .D(m)) front (
                .clk(clk), .rst_n(rst_n), .en(in_valid), .in(C[m]), .out(p[m]));
            delay #(.W(CW), .D(15 - m)) behind (
                .clk(clk), .rst_n(rst_n), .en(in_valid), .in(p[from]), .out(z[m*CW +: CW]));
        end
    endgenerate

    // the first results come out together with the samples of clock 15 + PIPE
    localparam [6:0] FIRST = 7'd15 + PIPE[6:0];
    reg [6:0] seen;
    always @(posedge clk or negedge rst_n)
        if (!rst_n)                            seen <= 7'd0;
        else if (in_valid && (seen != FIRST))  seen <= seen + 7'd1;
    assign out_valid = in_valid && (seen == FIRST);
endmodule

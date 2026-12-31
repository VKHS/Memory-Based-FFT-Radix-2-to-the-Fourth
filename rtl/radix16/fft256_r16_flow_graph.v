// Radix-16 FFT, N = 256, as a flow graph: every butterfly and every twiddle factor of Figure 4 is a unit of its own.
//
// A whole transform per clock. Line a = 16 a1 + a0 takes the sample x[a] and gives the result X[a1 + 16 a0].
// The crucial parts [1] to [5] have the same numbers in every file, so the files can be read side by side.
`timescale 1ns / 1ps

module fft256_r16_flow_graph #(
    parameter DW   = 16,                    // word length of the samples
    parameter WL   = DW + 9,                // word length inside: 8 bits of growth and 1 for turned words
    parameter PIPE = 0                      // registers behind the twiddle multipliers
) (
    input  wire                clk,
    input  wire                rst_n,
    input  wire                in_valid,
    input  wire [256*2*DW-1:0] in,          // 256 samples {re, im}, line a at in[a*2*DW +: 2*DW]
    output wire                out_valid,
    output wire [256*2*WL-1:0] out          // 256 results in the order of the lines
);
    localparam CW = 2 * WL;                 // one complex word

    // ----------------------------------------------------------------------------------------------------
    // [1] WHERE AN INTERIM RESULT WAITS
    //  => flow graph    on a wire        stage 2 takes C[a] in the same clock
    //     pipeline      in a belt        place[i] <= place[i-1]: every word moves in every clock
    //     memory-based  at an address    word[wa] <= d: the word rests until it is recalled
    // ----------------------------------------------------------------------------------------------------
    wire [CW-1:0] x [0:255];                // the 256 lines: samples
    wire [CW-1:0] A [0:255];                // results of stage 1
    wire [CW-1:0] B [0:255];                // the same behind the twiddle factors
    wire [CW-1:0] C [0:255];                // the same behind PIPE registers
    wire [CW-1:0] y [0:255];                // results of stage 2

    genvar a, b, m;
    generate
        // ----------------------------------------------------------------------------------------------------
        // [3] HOW MANY BUTTERFLIES THERE ARE
        //  => flow graph    32               one for every comb of the graph, all in the same clock
        //     pipeline      2                one per stage: it works when its hexadecimal digit of the clock is F
        //     memory-based  1                one for all stages: it works in every clock
        // ----------------------------------------------------------------------------------------------------
        for (b = 0; b < 16; b = b + 1) begin : butterfly
            wire [16*CW-1:0] x1, y1, x2, y2;                    // the sixteen legs of butterfly b, before and behind it
            butterfly16 #(.WL(WL)) stage_1 (.x(x1), .y(y1));
            butterfly16 #(.WL(WL)) stage_2 (.x(x2), .y(y2));

            // ----------------------------------------------------------------------------------------------------
            // [2] HOW THE SIXTEEN WORDS OF A BUTTERFLY MEET
            //  => flow graph    by the wiring    lines 16 m + b in stage 1, lines 16 b + m in stage 2
            //     pipeline      by waiting       fifteen delays of 16 clocks in stage 1, of 1 clock in stage 2
            //     memory-based  by addresses     row j - b of bank j in stage 1, row b of bank j in stage 2
            // ----------------------------------------------------------------------------------------------------
            for (m = 0; m < 16; m = m + 1) begin : leg
                assign x1[m*CW +: CW] = x[16*m + b];
                assign A[16*m + b]    = y1[m*CW +: CW];
                assign x2[m*CW +: CW] = C[16*b + m];
                assign y[16*b + m]    = y2[m*CW +: CW];
            end
        end

        // ----------------------------------------------------------------------------------------------------
        // [4] WHERE THE TWIDDLE FACTOR W256^(k0 n0) COMES FROM
        //  => flow graph    224 multipliers  every line has its own, the exponent is a constant
        //     pipeline      1 multiplier     the exponent comes from the clock
        //     memory-based  15 multipliers   the exponent is b k0 in stage 1 and 0 in stage 2
        // ----------------------------------------------------------------------------------------------------
        for (a = 0; a < 256; a = a + 1) begin : line
            localparam integer K0 = a / 16;
            localparam integer N0 = a % 16;
            localparam integer E  = K0 * N0;
            if (E == 0) begin : one
                assign B[a] = A[a];
            end else if (E == 64) begin : minus_j                // W256^64 = -j needs no multiplier
                rot16 #(.WL(WL)) rot (.z(A[a]), .e(4'd4), .y(B[a]));
            end else begin : turn
                twiddle256 #(.WL(WL)) rot (.z(A[a]), .e(E[7:0]), .y(B[a]));
            end

            // ----------------------------------------------------------------------------------------------------
            // [5] WHAT A REGISTER IN THE DATAPATH CHANGES (PIPE)
            //  => flow graph    nothing else     all lines get the same registers
            //     pipeline      the clock        the counter of stage 2 runs PIPE clocks behind
            //     memory-based  the schedule     stage 2 starts PIPE clocks later: it needs the last result of stage 1
            // ----------------------------------------------------------------------------------------------------
            delay #(.W(CW), .D(PIPE)) pipe (
                .clk(clk), .rst_n(rst_n), .en(1'b1), .in(B[a]), .out(C[a]));

            extend #(.DW(DW), .WL(WL)) sample (.in(in[a*2*DW +: 2*DW]), .out(x[a]));
            assign out[a*CW +: CW] = y[a];
        end
    endgenerate

    delay #(.W(1), .D(PIPE)) valid (
        .clk(clk), .rst_n(rst_n), .en(1'b1), .in(in_valid), .out(out_valid));
endmodule

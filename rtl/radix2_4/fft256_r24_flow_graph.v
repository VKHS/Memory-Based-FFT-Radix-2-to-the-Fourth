// Radix-2^4 FFT, N = 256, as a flow graph: every small butterfly and every rotation of Figure 17 is a unit of its own.
//
// A whole transform per clock. Line a takes the sample x[a] and gives the result X[k], k = a with its bits reversed.
// The crucial parts [1] to [5] have the same numbers in every file, so the files can be read side by side.
`timescale 1ns / 1ps

module fft256_r24_flow_graph #(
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
    //     radix 16      as many places   there the pipeline has 15 belts of D, here 4 belts of 8 D, 4 D, 2 D and D words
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
        //  => flow graph    1024 small ones  one addition and one subtraction each, all in the same clock
        //     pipeline      8 small ones     one per level: it works when its bit of the clock is 1
        //     memory-based  32 to 4          four levels for all stages, for 16 words down to 1 word per clock
        //     radix 16      32, 2 and 1      closed butterflies, each as large as 32 small ones
        // ----------------------------------------------------------------------------------------------------
        for (b = 0; b < 16; b = b + 1) begin : butterfly
            wire [16*CW-1:0] x1, y1, x2, y2;                    // the sixteen legs of butterfly b, before and behind it
            wire [16*CW-1:0] u1, v1, w1, u2, v2, w2;            // new interim results between the levels
            level16 #(.WL(WL), .D(8)) level_1 (.x(x1), .y(u1));
            level16 #(.WL(WL), .D(4)) level_2 (.x(u1), .y(v1));
            level16 #(.WL(WL), .D(2)) level_3 (.x(v1), .y(w1));
            level16 #(.WL(WL), .D(1)) level_4 (.x(w1), .y(y1));

            level16 #(.WL(WL), .D(8)) level_5 (.x(x2), .y(u2));
            level16 #(.WL(WL), .D(4)) level_6 (.x(u2), .y(v2));
            level16 #(.WL(WL), .D(2)) level_7 (.x(v2), .y(w2));
            level16 #(.WL(WL), .D(1)) level_8 (.x(w2), .y(y2));

            // ----------------------------------------------------------------------------------------------------
            // [2] HOW THE WORDS OF A BUTTERFLY MEET
            //  => flow graph    by the wiring    pairs 128, 64, 32, 16 lines apart in stage 1 and 8, 4, 2, 1 in stage 2
            //     pipeline      by waiting       delays of 128, 64, 32, 16 clocks in stage 1 and of 8, 4, 2, 1 in stage 2
            //     memory-based  by addresses     row j - b of bank j in stage 1, row b of bank j in stage 2
            //     radix 16      all sixteen      sixteen words at once; here they meet in pairs, four times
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
        //     memory-based  15 to 1          the exponent is b k0 in stage 1 and 0 in stage 2
        //     radix 16      the same         only the order: here k0 is the line number with its bits reversed
        // ----------------------------------------------------------------------------------------------------
        for (a = 0; a < 256; a = a + 1) begin : line
            localparam integer K0 = 8*((a>>4)&1) + 4*((a>>5)&1) + 2*((a>>6)&1) + ((a>>7)&1);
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
            //     radix 16      the same         opening the butterfly changes nothing here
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

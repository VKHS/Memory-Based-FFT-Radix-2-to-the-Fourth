// One stage of the radix-2^4 pipeline: the radix-16 butterfly opened into four levels, each with its own delay.
//
// "digit" is the hexadecimal digit of the clock that belongs to this stage, as in r16_stage.v. There the butterfly
// works when the digit is F. Here every level looks at one bit of it.
`timescale 1ns / 1ps

module r24_stage #(
    parameter WL    = 25,
    parameter D     = 16,
    parameter SHELF = 0                     // 0: delays as belts, 1: delays as shelves, see delay.v
) (
    input  wire            clk,
    input  wire            rst_n,
    input  wire            en,
    input  wire [3:0]      digit,
    input  wire [2*WL-1:0] in,
    output wire [2*WL-1:0] out
);
    localparam CW = 2 * WL;
    wire [CW-1:0] u, u_turned;              // interim result of level I, before and behind the rotation
    wire [CW-1:0] v, v_turned;              // interim result of level II
    wire [CW-1:0] w, w_turned;              // interim result of level III

    // ----------------------------------------------------------------------------------------------------
    // [2] HOW THE WORDS OF A BUTTERFLY MEET
    //     flow graph    by the wiring    pairs 128, 64, 32, 16 lines apart in stage 1 and 8, 4, 2, 1 in stage 2
    //  => pipeline      by waiting       delays of 128, 64, 32, 16 clocks in stage 1 and of 8, 4, 2, 1 in stage 2
    //     memory-based  by addresses     row j - b of bank j in stage 1, row b of bank j in stage 2
    //     radix 16      all sixteen      sixteen words at once; here they meet in pairs, four times
    // ----------------------------------------------------------------------------------------------------
    // ----------------------------------------------------------------------------------------------------
    // [1] WHERE AN INTERIM RESULT WAITS
    //     flow graph    on a wire        stage 2 takes C[a] in the same clock
    //  => pipeline      in a belt        place[i] <= place[i-1]: every word moves in every clock
    //     memory-based  at an address    word[wa] <= d: the word rests until it is recalled
    //     radix 16      as many places   there the pipeline has 15 belts of D, here 4 belts of 8 D, 4 D, 2 D and D words
    // ----------------------------------------------------------------------------------------------------
    r2_level #(.WL(WL), .D(8*D), .SHELF(SHELF)) level_1 (
        .clk(clk), .rst_n(rst_n), .en(en), .work(digit[3]), .in(in), .out(u));

    // behind level I: -j. The word that leaves has waited 8 D clocks, its digit is (q1 p2 p3 p4).
    wire [3:0] l1 = digit - 4'd8;
    rot16 #(.WL(WL)) minus_j_1 (.z(u), .e({1'b0, l1[3] & l1[2], 2'b00}), .y(u_turned));

    r2_level #(.WL(WL), .D(4*D), .SHELF(SHELF)) level_2 (
        .clk(clk), .rst_n(rst_n), .en(en), .work(digit[2]), .in(u_turned), .out(v));

    // behind level II: W16^((2 p3 + p4) (q1 + 2 q2)). The word that leaves has waited 12 D clocks, its digit is (q1 q2 p3 p4).
    wire [3:0] l2 = digit - 4'd12;
    wire [3:0] e2 = l2[1:0] * {l2[2], l2[3]};
    rot16 #(.WL(WL)) power_of_w16 (.z(v), .e(e2), .y(v_turned));

    r2_level #(.WL(WL), .D(2*D), .SHELF(SHELF)) level_3 (
        .clk(clk), .rst_n(rst_n), .en(en), .work(digit[1]), .in(v_turned), .out(w));

    // behind level III: -j again. The word that leaves has waited 14 D clocks, its digit is (q1 q2 q3 p4).
    wire [3:0] l3 = digit - 4'd14;
    rot16 #(.WL(WL)) minus_j_3 (.z(w), .e({1'b0, l3[1] & l3[0], 2'b00}), .y(w_turned));

    r2_level #(.WL(WL), .D(D), .SHELF(SHELF)) level_4 (
        .clk(clk), .rst_n(rst_n), .en(en), .work(digit[0]), .in(w_turned), .out(out));
endmodule

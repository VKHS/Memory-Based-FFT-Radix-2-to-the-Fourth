// One stage of the radix-16 pipeline: one butterfly and fifteen delays of D words.
//
// "digit" is the hexadecimal digit of the clock that belongs to this stage. While it runs from 0 to E the delays fill
// and the results of the last round leave them. When it is F the butterfly works: fifteen words come out of the
// delays, the sixteenth is just coming in, and fifteen results take the places that become free.
`timescale 1ns / 1ps

module r16_stage #(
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
    wire             work = (digit == 4'hF);
    wire [CW-1:0]    old [1:16];            // the word that leaves delay j; old[16] is the word that comes in
    wire [16*CW-1:0] x, y;                  // the sixteen legs of the butterfly, before and behind it
    assign old[16] = in;

    // ----------------------------------------------------------------------------------------------------
    // [2] HOW THE SIXTEEN WORDS OF A BUTTERFLY MEET
    //     flow graph    by the wiring    lines 16 m + b in stage 1, lines 16 b + m in stage 2
    //  => pipeline      by waiting       fifteen delays of 16 clocks in stage 1, of 1 clock in stage 2
    //     memory-based  by addresses     row j - b of bank j in stage 1, row b of bank j in stage 2
    // ----------------------------------------------------------------------------------------------------
    assign x = {in, old[15], old[14], old[13], old[12], old[11], old[10], old[9], old[8], old[7], old[6], old[5],
                old[4], old[3], old[2], old[1]};
    butterfly16 #(.WL(WL)) bf (.x(x), .y(y));

    genvar j;
    generate
        // ----------------------------------------------------------------------------------------------------
        // [1] WHERE AN INTERIM RESULT WAITS
        //     flow graph    on a wire        stage 2 takes C[a] in the same clock
        //  => pipeline      in a belt        place[i] <= place[i-1]: every word moves in every clock
        //     memory-based  at an address    word[wa] <= d: the word rests until it is recalled
        // ----------------------------------------------------------------------------------------------------
        for (j = 1; j <= 15; j = j + 1) begin : gate
            delay #(.W(CW), .D(D), .SHELF(SHELF)) hold (
                .clk(clk), .rst_n(rst_n), .en(en),
                .in(work ? y[j*CW +: CW] : old[j+1]),
                .out(old[j]));
        end
    endgenerate
    assign out = work ? y[0 +: CW] : old[1];
endmodule

// The radix-16 butterfly as one closed block: a 16-point DFT, y_k = sum of x_m W16^(m k).
//
// Inside are the four levels of radix 2^4 (64 complex adders, eight constant rotators). From outside only the
// sixteen inputs and the sixteen results can be reached, so nothing between the levels can wait or be shared.
`timescale 1ns / 1ps

module butterfly16 #(
    parameter WL = 25
) (
    input  wire [16*2*WL-1:0] x,            // x_m at x[m*2*WL +: 2*WL]
    output reg  [16*2*WL-1:0] y             // y_k at y[k*2*WL +: 2*WL]
);
    localparam CW = 2 * WL;                 // one complex word
    wire [16*CW-1:0] u, v, w, r;
    level16 #(.WL(WL), .D(8)) level_1 (.x(x), .y(u));
    level16 #(.WL(WL), .D(4)) level_2 (.x(u), .y(v));
    level16 #(.WL(WL), .D(2)) level_3 (.x(v), .y(w));
    level16 #(.WL(WL), .D(1)) level_4 (.x(w), .y(r));

    integer k;
    always @* for (k = 0; k < 16; k = k + 1)                    // the bits of k reversed
        y[k*CW +: CW] = r[{k[0], k[1], k[2], k[3]}*CW +: CW];
endmodule

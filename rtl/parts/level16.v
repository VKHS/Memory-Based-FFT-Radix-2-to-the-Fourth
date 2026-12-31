// One level of the open radix-16 butterfly on sixteen lines.
//
//   D = 8  level I     pairs 8 lines apart, then -j on the lines 12 to 15
//   D = 4  level II    pairs 4 lines apart, then a power of W16 on nine lines
//   D = 2  level III   pairs 2 lines apart, then -j on the lines 3, 7, 11 and 15
//   D = 1  level IV    pairs of neighbours, no rotation
//
// Eight radix-2 butterflies, that is 16 complex adders. After level IV line m holds the result k = m with its bits reversed.
`timescale 1ns / 1ps

module level16 #(
    parameter WL = 25,
    parameter D  = 8
) (
    input  wire [16*2*WL-1:0] x,            // line m at x[m*2*WL +: 2*WL]
    output wire [16*2*WL-1:0] y
);
    localparam CW = 2 * WL;                 // one complex word
    wire [CW-1:0] r [0:15];                 // the lines behind the butterflies
    wire [CW-1:0] q [0:15];                 // and behind the rotations

    genvar m;
    generate
        for (m = 0; m < 16; m = m + 1) begin : line
            if ((m & D) == 0) begin : pair
                radix2 #(.WL(WL)) bf (
                    .a(x[m*CW +: CW]), .b(x[(m+D)*CW +: CW]),
                    .s(r[m]),          .d(r[m+D]));
            end
            // exponent of W16 behind this level, from the bits m3 m2 m1 m0 of the line
            localparam integer E = (D == 8) ? 4 * ((m >> 3) & (m >> 2) & 1) :
                                   (D == 4) ? (m & 3) * (((m >> 3) & 1) + 2 * ((m >> 2) & 1)) :
                                   (D == 2) ? 4 * ((m >> 1) & m & 1) : 0;
            if (E == 0) begin : keep
                assign q[m] = r[m];
            end else begin : turn
                rot16 #(.WL(WL)) rot (.z(r[m]), .e(E[3:0]), .y(q[m]));
            end
        end
    endgenerate
    assign y = {q[15], q[14], q[13], q[12], q[11], q[10], q[9], q[8], q[7], q[6], q[5], q[4], q[3], q[2], q[1], q[0]};
endmodule

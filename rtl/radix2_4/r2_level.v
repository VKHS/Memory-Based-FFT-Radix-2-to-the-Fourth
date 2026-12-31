// One level of the radix-2^4 pipeline: one small butterfly and one delay of D words.
//
// While "work" is 0 the delay fills and the differences of the last round leave it. While it is 1 the word from the
// delay meets the word that comes in: the sum goes on, the difference takes the place that becomes free.
`timescale 1ns / 1ps

module r2_level #(
    parameter WL    = 25,
    parameter D     = 128,
    parameter SHELF = 0
) (
    input  wire            clk,
    input  wire            rst_n,
    input  wire            en,
    input  wire            work,
    input  wire [2*WL-1:0] in,
    output wire [2*WL-1:0] out
);
    wire [2*WL-1:0] old, sum, dif;

    radix2 #(.WL(WL)) bf (.a(old), .b(in), .s(sum), .d(dif));

    delay #(.W(2*WL), .D(D), .SHELF(SHELF)) hold (
        .clk(clk), .rst_n(rst_n), .en(en),
        .in(work ? dif : in),
        .out(old));

    assign out = work ? sum : old;
endmodule

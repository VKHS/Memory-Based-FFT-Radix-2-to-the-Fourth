// The smallest butterfly: one complex addition and one complex subtraction.
//
// A complex word is {re, im}, two signed numbers of WL bits.
`timescale 1ns / 1ps

module radix2 #(
    parameter WL = 25
) (
    input  wire [2*WL-1:0] a,
    input  wire [2*WL-1:0] b,
    output wire [2*WL-1:0] s,               // a + b
    output wire [2*WL-1:0] d                // a - b
);
    assign s = {a[2*WL-1:WL] + b[2*WL-1:WL], a[WL-1:0] + b[WL-1:0]};
    assign d = {a[2*WL-1:WL] - b[2*WL-1:WL], a[WL-1:0] - b[WL-1:0]};
endmodule

// A sample of DW bits becomes a word of WL bits: both parts get copies of their sign.
`timescale 1ns / 1ps

module extend #(
    parameter DW = 16,
    parameter WL = 25
) (
    input  wire [2*DW-1:0] in,
    output wire [2*WL-1:0] out
);
    assign out = {{(WL-DW){in[2*DW-1]}}, in[2*DW-1:DW], {(WL-DW){in[DW-1]}}, in[DW-1:0]};
endmodule

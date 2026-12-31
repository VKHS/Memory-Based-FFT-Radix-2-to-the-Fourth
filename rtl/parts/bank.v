// One memory bank: ROWS words, one read port and one write port. The word that is read appears in the same clock.
`timescale 1ns / 1ps

module bank #(
    parameter W    = 50,
    parameter ROWS = 16
) (
    input  wire                    clk,
    input  wire [$clog2(ROWS)-1:0] ra,      // recall
    output wire [W-1:0]            q,
    input  wire                    we,      // store
    input  wire [$clog2(ROWS)-1:0] wa,
    input  wire [W-1:0]            d
);
    reg [W-1:0] word [0:ROWS-1];
    assign q = word[ra];
    always @(posedge clk)
        if (we) word[wa] <= d;
endmodule

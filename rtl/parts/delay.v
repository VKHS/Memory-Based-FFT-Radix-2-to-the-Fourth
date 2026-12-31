// A delay of D words: what comes in leaves again D clocks later. Only clocks with en = 1 count.
//
//   belt    (SHELF = 0)   a shift register. Every word moves on by one place in every clock: D words are written.
//   shelf   (SHELF = 1)   a memory with a moving address. The words rest: one word is written per clock.
//
// Both give out the same word in every clock. D = 0 is a wire; a shelf needs a power of two.
`timescale 1ns / 1ps

module delay #(
    parameter W     = 50,
    parameter D     = 16,
    parameter SHELF = 0
) (
    input  wire         clk,
    input  wire         rst_n,
    input  wire         en,
    input  wire [W-1:0] in,
    output wire [W-1:0] out
);
    generate
        if (D == 0) begin : none
            assign out = in;
        end else if (SHELF != 0 && D > 1) begin : shelf
            reg [W-1:0]         place [0:D-1];
            reg [$clog2(D)-1:0] a;
            always @(posedge clk or negedge rst_n)
                if (!rst_n)  a <= 0;
                else if (en) a <= a + 1'b1;             // the address moves
            always @(posedge clk)
                if (en) place[a] <= in;                 // the new word takes the place of the old one
            assign out = place[a];
        end else begin : belt
            reg [W-1:0] place [0:D-1];
            integer i;
            always @(posedge clk)
                if (en) begin
                    place[0] <= in;
                    for (i = 1; i < D; i = i + 1)
                        place[i] <= place[i-1];         // every word moves
                end
            assign out = place[D-1];
        end
    endgenerate
endmodule

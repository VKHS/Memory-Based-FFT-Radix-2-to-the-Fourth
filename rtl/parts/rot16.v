// Rotation by W16^e = exp(-j 2 pi e / 16), for the angles inside a radix-16 butterfly. It needs adders but no multiplier.
//
//   e = 0    z
//   e = 1    (c - j s) z           c = cos(pi/8) = 473 / 512,  s = sin(pi/8) = 196 / 512
//   e = 2    (1 - j) z / sqrt 2    1 / sqrt 2 = 181 / 256
//   e = 3    (s - j c) z
//   e = 4    -j z                  the parts change places and one sign turns
//   e = 6    -j times the result of e = 2
//   e = 9    minus the result of e = 1
//
// The constants take three additions or two:
//     5 a = a + 4 a,    473 a = 512 a - 8 * 5 a + a
//     3 a = a + 2 a,    196 a = 4 (16 * 3 a + a)
//   165 a = 5 a + 32 * 5 a,    181 a = 165 a + 16 a
`timescale 1ns / 1ps

module rot16 #(
    parameter WL = 25
) (
    input  wire [2*WL-1:0] z,
    input  wire [3:0]      e,
    output wire [2*WL-1:0] y
);
    localparam PW = WL + 11;                // word length of a product
    function signed [PW-1:0] by_473;
        input signed [PW-1:0] a;
        reg   signed [PW-1:0] a5;
        begin
            a5     = a + (a <<< 2);
            by_473 = (a <<< 9) - (a5 <<< 3) + a;
        end
    endfunction
    function signed [PW-1:0] by_196;
        input signed [PW-1:0] a;
        reg   signed [PW-1:0] a3;
        begin
            a3     = a + (a <<< 1);
            by_196 = ((a3 <<< 4) + a) <<< 2;
        end
    endfunction
    function signed [PW-1:0] by_181;
        input signed [PW-1:0] a;
        reg   signed [PW-1:0] a5, a165;
        begin
            a5     = a  + (a <<< 2);
            a165   = a5 + (a5 <<< 5);
            by_181 = a165 + (a <<< 4);
        end
    endfunction

    wire signed [WL-1:0] re = z[2*WL-1:WL];
    wire signed [WL-1:0] im = z[WL-1:0];
    wire signed [PW-1:0] a  = {{(PW-WL){re[WL-1]}}, re};
    wire signed [PW-1:0] b  = {{(PW-WL){im[WL-1]}}, im};
    wire signed [PW-1:0] ac = by_473(a), as = by_196(a);
    wire signed [PW-1:0] bc = by_473(b), bs = by_196(b);

    // the products of (c - j s) z, (s - j c) z and (1 - j) z / sqrt 2; + 1/2, then the fraction is cut off
    wire signed [PW-1:0] p1 = ac + bs + 256,         q1 = bc - as + 256;
    wire signed [PW-1:0] p3 = as + bc + 256,         q3 = bs - ac + 256;
    wire signed [PW-1:0] p2 = by_181(a + b) + 128,   q2 = by_181(b - a) + 128;
    wire signed [WL-1:0] r1 = p1[WL+8:9], i1 = q1[WL+8:9];
    wire signed [WL-1:0] r3 = p3[WL+8:9], i3 = q3[WL+8:9];
    wire signed [WL-1:0] r2 = p2[WL+7:8], i2 = q2[WL+7:8];

    assign y = (e == 4'd0) ? z         :
               (e == 4'd1) ? {r1, i1}  :
               (e == 4'd2) ? {r2, i2}  :
               (e == 4'd3) ? {r3, i3}  :
               (e == 4'd4) ? {im, -re} :
               (e == 4'd6) ? {i2, -r2} : {-r1, -i1};
endmodule

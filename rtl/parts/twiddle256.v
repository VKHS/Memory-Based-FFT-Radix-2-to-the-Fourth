// The full twiddle factor: y = z * W256^e with W256 = exp(-j 2 pi / 256), one complex multiplier.
//
// The table holds the first quarter of the circle, 1.0 = 2^16. The upper two bits of e turn it by 90 degrees.
// Four real multiplications of WL x 18 bits: with WL up to 25 each one fits into one DSP48 block.
`timescale 1ns / 1ps

module twiddle256 #(
    parameter WL = 25
) (
    input  wire [2*WL-1:0] z,
    input  wire [7:0]      e,
    output wire [2*WL-1:0] y
);
    reg signed [17:0] c0, s0, c, s;         // W256^e = c - j s
    always @* begin
        case (e[5:0])
            6'd0 : begin c0 = 18'sd65536; s0 = 18'sd0;     end
            6'd1 : begin c0 = 18'sd65516; s0 = 18'sd1608;  end
            6'd2 : begin c0 = 18'sd65457; s0 = 18'sd3216;  end
            6'd3 : begin c0 = 18'sd65358; s0 = 18'sd4821;  end
            6'd4 : begin c0 = 18'sd65220; s0 = 18'sd6424;  end
            6'd5 : begin c0 = 18'sd65043; s0 = 18'sd8022;  end
            6'd6 : begin c0 = 18'sd64827; s0 = 18'sd9616;  end
            6'd7 : begin c0 = 18'sd64571; s0 = 18'sd11204; end
            6'd8 : begin c0 = 18'sd64277; s0 = 18'sd12785; end
            6'd9 : begin c0 = 18'sd63944; s0 = 18'sd14359; end
            6'd10: begin c0 = 18'sd63572; s0 = 18'sd15924; end
            6'd11: begin c0 = 18'sd63162; s0 = 18'sd17479; end
            6'd12: begin c0 = 18'sd62714; s0 = 18'sd19024; end
            6'd13: begin c0 = 18'sd62228; s0 = 18'sd20557; end
            6'd14: begin c0 = 18'sd61705; s0 = 18'sd22078; end
            6'd15: begin c0 = 18'sd61145; s0 = 18'sd23586; end
            6'd16: begin c0 = 18'sd60547; s0 = 18'sd25080; end
            6'd17: begin c0 = 18'sd59914; s0 = 18'sd26558; end
            6'd18: begin c0 = 18'sd59244; s0 = 18'sd28020; end
            6'd19: begin c0 = 18'sd58538; s0 = 18'sd29466; end
            6'd20: begin c0 = 18'sd57798; s0 = 18'sd30893; end
            6'd21: begin c0 = 18'sd57022; s0 = 18'sd32303; end
            6'd22: begin c0 = 18'sd56212; s0 = 18'sd33692; end
            6'd23: begin c0 = 18'sd55368; s0 = 18'sd35062; end
            6'd24: begin c0 = 18'sd54491; s0 = 18'sd36410; end
            6'd25: begin c0 = 18'sd53581; s0 = 18'sd37736; end
            6'd26: begin c0 = 18'sd52639; s0 = 18'sd39040; end
            6'd27: begin c0 = 18'sd51665; s0 = 18'sd40320; end
            6'd28: begin c0 = 18'sd50660; s0 = 18'sd41576; end
            6'd29: begin c0 = 18'sd49624; s0 = 18'sd42806; end
            6'd30: begin c0 = 18'sd48559; s0 = 18'sd44011; end
            6'd31: begin c0 = 18'sd47464; s0 = 18'sd45190; end
            6'd32: begin c0 = 18'sd46341; s0 = 18'sd46341; end
            6'd33: begin c0 = 18'sd45190; s0 = 18'sd47464; end
            6'd34: begin c0 = 18'sd44011; s0 = 18'sd48559; end
            6'd35: begin c0 = 18'sd42806; s0 = 18'sd49624; end
            6'd36: begin c0 = 18'sd41576; s0 = 18'sd50660; end
            6'd37: begin c0 = 18'sd40320; s0 = 18'sd51665; end
            6'd38: begin c0 = 18'sd39040; s0 = 18'sd52639; end
            6'd39: begin c0 = 18'sd37736; s0 = 18'sd53581; end
            6'd40: begin c0 = 18'sd36410; s0 = 18'sd54491; end
            6'd41: begin c0 = 18'sd35062; s0 = 18'sd55368; end
            6'd42: begin c0 = 18'sd33692; s0 = 18'sd56212; end
            6'd43: begin c0 = 18'sd32303; s0 = 18'sd57022; end
            6'd44: begin c0 = 18'sd30893; s0 = 18'sd57798; end
            6'd45: begin c0 = 18'sd29466; s0 = 18'sd58538; end
            6'd46: begin c0 = 18'sd28020; s0 = 18'sd59244; end
            6'd47: begin c0 = 18'sd26558; s0 = 18'sd59914; end
            6'd48: begin c0 = 18'sd25080; s0 = 18'sd60547; end
            6'd49: begin c0 = 18'sd23586; s0 = 18'sd61145; end
            6'd50: begin c0 = 18'sd22078; s0 = 18'sd61705; end
            6'd51: begin c0 = 18'sd20557; s0 = 18'sd62228; end
            6'd52: begin c0 = 18'sd19024; s0 = 18'sd62714; end
            6'd53: begin c0 = 18'sd17479; s0 = 18'sd63162; end
            6'd54: begin c0 = 18'sd15924; s0 = 18'sd63572; end
            6'd55: begin c0 = 18'sd14359; s0 = 18'sd63944; end
            6'd56: begin c0 = 18'sd12785; s0 = 18'sd64277; end
            6'd57: begin c0 = 18'sd11204; s0 = 18'sd64571; end
            6'd58: begin c0 = 18'sd9616;  s0 = 18'sd64827; end
            6'd59: begin c0 = 18'sd8022;  s0 = 18'sd65043; end
            6'd60: begin c0 = 18'sd6424;  s0 = 18'sd65220; end
            6'd61: begin c0 = 18'sd4821;  s0 = 18'sd65358; end
            6'd62: begin c0 = 18'sd3216;  s0 = 18'sd65457; end
            6'd63: begin c0 = 18'sd1608;  s0 = 18'sd65516; end
        endcase
        case (e[7:6])
            2'd0: begin c =  c0; s =  s0; end
            2'd1: begin c = -s0; s =  c0; end
            2'd2: begin c = -c0; s = -s0; end
            2'd3: begin c =  s0; s = -c0; end
        endcase
    end

    wire signed [WL-1:0]  re = z[2*WL-1:WL];
    wire signed [WL-1:0]  im = z[WL-1:0];
    wire signed [WL+18:0] pr = re * c + im * s + 32768;       // + 1/2, then the fraction is cut off
    wire signed [WL+18:0] pi = im * c - re * s + 32768;
    assign y = {pr[WL+15:16], pi[WL+15:16]};
endmodule

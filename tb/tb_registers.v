// Writes the content of every register and every memory word of six machines at every clock, for a comparison with the
// simulated models of models/ (tests/test_rtl.py). Three transforms of tb/samples.hex, no pauses, PIPE = 0.
//
// One line per clock:   machine clock words, the first word of the list in the lowest bits
`timescale 1ns / 1ps

module tb_registers;
    localparam DW = 16, CW = 52, T = 3;       // a word of 50 bits is written as 13 hexadecimal digits
    reg clk = 1'b0, rst_n = 1'b0;
    always #5 clk = !clk;

    reg [2*DW-1:0] sample [0:8*256-1];
    integer f, t1, t16, k;
    initial begin
        $readmemh("tb/samples.hex", sample);
        f = $fopen("registers.txt", "w");
        t1 = 0;  t16 = 0;
        repeat (4) @(posedge clk);
        #1 rst_n = 1'b1;
        #((T * 783 + 80) * 10) $fclose(f);
        $finish;
    end

    // the same sample stream for all machines; the memory-based ones take it when they are ready
    reg  [2*DW-1:0]    s1, sm [0:2];
    reg  [16*2*DW-1:0] s16;
    integer            n [0:2];
    wire [2:0]         ready;
    initial begin n[0] = 0;  n[1] = 0;  n[2] = 0; end
    always @(negedge clk) begin
        s1 = sample[t1 % (T*256)];
        for (k = 0; k < 3; k = k + 1)  sm[k] = sample[n[k] % (T*256)];
        for (k = 0; k < 16; k = k + 1) s16[k*2*DW +: 2*DW] = sample[((t16 / 16) % T) * 256 + 16 * k + t16 % 16];
    end

    // every machine stops after T transforms, which keeps the simulation short
    fft256_r16_pipeline     r16 (.clk(clk), .rst_n(rst_n), .in_valid(t1 < T * 256), .in(s1), .out_valid(), .out());
    fft256_r24_pipeline     r24 (.clk(clk), .rst_n(rst_n), .in_valid(t1 < T * 256), .in(s1), .out_valid(), .out());
    fft256_r16_pipeline_mdc mdc (.clk(clk), .rst_n(rst_n), .in_valid(t16 < T * 16), .in(s16), .out_valid(), .out());
    fft256_r16_memory       m16 (.clk(clk), .rst_n(rst_n), .in_valid(n[0] < T * 256), .in_ready(ready[0]), .in(sm[0]), .out_valid(), .out());
    fft256_r24_memory       m24 (.clk(clk), .rst_n(rst_n), .in_valid(n[1] < T * 256), .in_ready(ready[1]), .in(sm[1]), .out_valid(), .out());
    fft256_r24_memory_1     m1  (.clk(clk), .rst_n(rst_n), .in_valid(n[2] < T * 256), .in_ready(ready[2]), .in(sm[2]), .out_valid(), .out());

    // ---- the registers as lists of words --------------------------------------------------------------
    wire [CW-1:0] w_r16 [0:254], w_r24 [0:254], w_mdc [0:239], w_m16 [0:255], w_m24 [0:255], w_m1 [0:255], w_e1 [0:14];
    genvar i, j;
    generate
        for (j = 1; j <= 15; j = j + 1) begin : gate                // delay 1 is next to the output, oldest word first
            for (i = 0; i < 16; i = i + 1) begin : place
                assign w_r16[(j-1)*16+i] = {2'b00, r16.stage_1.gate[j].hold.belt.place[15-i]};
            end
            assign w_r16[240+j-1] = {2'b00, r16.stage_2.gate[j].hold.belt.place[0]};
        end
        for (i = 0; i < 128; i = i + 1) begin : l1 assign w_r24[i] = {2'b00, r24.stage_1.level_1.hold.belt.place[127-i]}; end
        for (i = 0; i < 64; i = i + 1)  begin : l2 assign w_r24[128+i] = {2'b00, r24.stage_1.level_2.hold.belt.place[63-i]}; end
        for (i = 0; i < 32; i = i + 1)  begin : l3 assign w_r24[192+i] = {2'b00, r24.stage_1.level_3.hold.belt.place[31-i]}; end
        for (i = 0; i < 16; i = i + 1)  begin : l4 assign w_r24[224+i] = {2'b00, r24.stage_1.level_4.hold.belt.place[15-i]}; end
        for (i = 0; i < 8;  i = i + 1)  begin : l5 assign w_r24[240+i] = {2'b00, r24.stage_2.level_1.hold.belt.place[7-i]};  end
        for (i = 0; i < 4;  i = i + 1)  begin : l6 assign w_r24[248+i] = {2'b00, r24.stage_2.level_2.hold.belt.place[3-i]};  end
        for (i = 0; i < 2;  i = i + 1)  begin : l7 assign w_r24[252+i] = {2'b00, r24.stage_2.level_3.hold.belt.place[1-i]};  end
        assign w_r24[254] = {2'b00, r24.stage_2.level_4.hold.belt.place[0]};

        for (j = 1; j < 16; j = j + 1) begin : lane                 // lane j waits j clocks in front of the switch
            for (i = 0; i < j; i = i + 1) begin : place
                assign w_mdc[j*(j-1)/2+i] = {2'b00, mdc.lane[j].front.belt.place[j-1-i]};
            end
            for (i = 0; i < 16 - j; i = i + 1) begin : place2       // lane j - 1 waits 16 - j clocks behind it
                assign w_mdc[120+(j-1)*(32-j)/2+i] = {2'b00, mdc.lane[j-1].behind.belt.place[15-j-i]};
            end
        end

        for (j = 0; j < 16; j = j + 1) begin : bank                 // word i of bank j
            for (i = 0; i < 16; i = i + 1) begin : word
                assign w_m16[16*j+i] = {2'b00, m16.memory[j].ram.word[i]};
                assign w_m24[16*j+i] = {2'b00, m24.memory[j].ram.word[i]};
            end
        end
        for (i = 0; i < 256; i = i + 1) begin : word1 assign w_m1[i] = {2'b00, m1.ram.word[i]}; end
        for (i = 0; i < 8;  i = i + 1)  begin : e1 assign w_e1[i] = {2'b00, m1.the_only_one.level_1.hold.belt.place[7-i]}; end
        for (i = 0; i < 4;  i = i + 1)  begin : e2 assign w_e1[8+i] = {2'b00, m1.the_only_one.level_2.hold.belt.place[3-i]}; end
        for (i = 0; i < 2;  i = i + 1)  begin : e3 assign w_e1[12+i] = {2'b00, m1.the_only_one.level_3.hold.belt.place[1-i]}; end
        assign w_e1[14] = {2'b00, m1.the_only_one.level_4.hold.belt.place[0]};
    endgenerate

    always @(posedge clk) if (rst_n) begin
        if (t1 < T * 256) begin
            $fwrite(f, "r16sdf %0d ", t1);
            for (k = 254; k >= 0; k = k - 1) $fwrite(f, "%h", w_r16[k]);
            $fwrite(f, "\nr24sdf %0d ", t1);
            for (k = 254; k >= 0; k = k - 1) $fwrite(f, "%h", w_r24[k]);
            $fwrite(f, "\n");
        end
        if (t16 < T * 16) begin
            $fwrite(f, "r16mdc %0d ", t16);
            for (k = 239; k >= 0; k = k - 1) $fwrite(f, "%h", w_mdc[k]);
            $fwrite(f, "\n");
        end
        if (t1 <= T * 288) begin
            $fwrite(f, "memory16 %0d ", m16.run ? m16.stage * 16 + m16.c : -1);
            for (k = 255; k >= 0; k = k - 1) $fwrite(f, "%h", w_m16[k]);
            $fwrite(f, " %b %b %0d\nmemory24 %0d ", m16.run, m16.go, m16.n, m24.run ? m24.stage * 16 + m24.c : -1);
            for (k = 255; k >= 0; k = k - 1) $fwrite(f, "%h", w_m24[k]);
            $fwrite(f, " %b %b %0d\n", m24.run, m24.go, m24.n);
        end
        $fwrite(f, "memory1 %0d ", m1.run ? m1.c : -1);
        for (k = 255; k >= 0; k = k - 1) $fwrite(f, "%h", w_m1[k]);
        $fwrite(f, " %b ", m1.run);
        for (k = 14; k >= 0; k = k - 1) $fwrite(f, "%h", w_e1[k]);
        $fwrite(f, " %0d\n", m1.n);

        t1 = t1 + 1;  t16 = t16 + 1;
        for (k = 0; k < 3; k = k + 1) if (ready[k]) n[k] = n[k] + 1;
    end
endmodule

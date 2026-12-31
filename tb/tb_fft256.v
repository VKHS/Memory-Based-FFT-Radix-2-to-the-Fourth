// Feeds the same eight transforms into all eight machines and compares every result bit by bit with tb/results.hex.
//
//   samples.hex    8 x 256 samples  {re, im}, 16 bits each
//   results.hex    8 x 256 results  {re, im}, 25 bits each, in the order of the lines of the radix-16 graph
//
// The radix-2^4 machines must give the same bits in the order of their own lines. With GAPS = 1 the samples come
// with random pauses. Both files are written by   python -m models.fixed_point
`timescale 1ns / 1ps

module tb_fft256;
    parameter PIPE  = 0;                    // registers behind the twiddle multipliers
    parameter SHELF = 0;                    // delays of the pipelines as shift registers (0) or as memories (1)
    parameter GAPS  = 0;
    localparam DW = 16, WL = 25, T = 8;

    reg clk = 1'b0, rst_n = 1'b0;
    always #5 clk = !clk;
    initial begin
        repeat (4) @(posedge clk);
        #1 rst_n = 1'b1;
    end

    // ---- machines with one word per clock -----------------------------------------------------------
    wire [4:0] v, r, ov;                    // sample valid, machine ready, result valid
    wire [2*DW-1:0] s [0:4];
    wire [2*WL-1:0] o [0:4];
    wire [7:0] done;
    wire [7:0] good;
    assign r[1:0] = 2'b11;

    fft256_r16_pipeline  #(.DW(DW), .WL(WL), .PIPE(PIPE), .SHELF(SHELF)) r16_pipeline (.clk(clk), .rst_n(rst_n), .in_valid(v[0]), .in(s[0]), .out_valid(ov[0]), .out(o[0]));
    fft256_r24_pipeline  #(.DW(DW), .WL(WL), .PIPE(PIPE), .SHELF(SHELF)) r24_pipeline (.clk(clk), .rst_n(rst_n), .in_valid(v[1]), .in(s[1]), .out_valid(ov[1]), .out(o[1]));
    fft256_r16_memory    #(.DW(DW), .WL(WL), .PIPE(PIPE)) r16_memory   (.clk(clk), .rst_n(rst_n), .in_valid(v[2]), .in_ready(r[2]), .in(s[2]), .out_valid(ov[2]), .out(o[2]));
    fft256_r24_memory    #(.DW(DW), .WL(WL), .PIPE(PIPE)) r24_memory   (.clk(clk), .rst_n(rst_n), .in_valid(v[3]), .in_ready(r[3]), .in(s[3]), .out_valid(ov[3]), .out(o[3]));
    fft256_r24_memory_1  #(.DW(DW), .WL(WL), .PIPE(PIPE)) r24_memory_1 (.clk(clk), .rst_n(rst_n), .in_valid(v[4]), .in_ready(r[4]), .in(s[4]), .out_valid(ov[4]), .out(o[4]));

    // ---- machines with 16 and 256 words per clock ---------------------------------------------------
    wire v16, ov16, v256a, v256b, ov256a, ov256b;
    wire [16*2*DW-1:0]  s16;
    wire [16*2*WL-1:0]  o16;
    wire [256*2*DW-1:0] s256a, s256b;
    wire [256*2*WL-1:0] o256a, o256b;
    fft256_r16_pipeline_mdc #(.DW(DW), .WL(WL), .PIPE(PIPE)) r16_mdc (.clk(clk), .rst_n(rst_n), .in_valid(v16), .in(s16), .out_valid(ov16), .out(o16));
    fft256_r16_flow_graph   #(.DW(DW), .WL(WL), .PIPE(PIPE)) r16_flow (.clk(clk), .rst_n(rst_n), .in_valid(v256a), .in(s256a), .out_valid(ov256a), .out(o256a));
    fft256_r24_flow_graph   #(.DW(DW), .WL(WL), .PIPE(PIPE)) r24_flow (.clk(clk), .rst_n(rst_n), .in_valid(v256b), .in(s256b), .out_valid(ov256b), .out(o256b));

    // ---- one checker for each machine, RADIX = 2 for the line order of radix 2^4 ----------------------
    checker256 #(.NAME("radix 16   flow graph       "), .P(256), .RADIX(16), .GAPS(GAPS)) c0 (clk, rst_n, v256a, 1'b1, s256a, ov256a, o256a, done[0], good[0]);
    checker256 #(.NAME("radix 16   pipeline R16SDF  "), .P(1),   .RADIX(16), .GAPS(GAPS)) c1 (clk, rst_n, v[0], r[0], s[0], ov[0], o[0], done[1], good[1]);
    checker256 #(.NAME("radix 16   pipeline R16MDC  "), .P(16),  .RADIX(16), .GAPS(GAPS)) c2 (clk, rst_n, v16, 1'b1, s16, ov16, o16, done[2], good[2]);
    checker256 #(.NAME("radix 16   memory, 16 words "), .P(1),   .RADIX(16), .GAPS(GAPS)) c3 (clk, rst_n, v[2], r[2], s[2], ov[2], o[2], done[3], good[3]);
    checker256 #(.NAME("radix 2^4  flow graph       "), .P(256), .RADIX(2),  .GAPS(GAPS)) c4 (clk, rst_n, v256b, 1'b1, s256b, ov256b, o256b, done[4], good[4]);
    checker256 #(.NAME("radix 2^4  pipeline R2^4SDF "), .P(1),   .RADIX(2),  .GAPS(GAPS)) c5 (clk, rst_n, v[1], r[1], s[1], ov[1], o[1], done[5], good[5]);
    checker256 #(.NAME("radix 2^4  memory, 16 words "), .P(1),   .RADIX(2),  .GAPS(GAPS)) c6 (clk, rst_n, v[3], r[3], s[3], ov[3], o[3], done[6], good[6]);
    checker256 #(.NAME("radix 2^4  memory, 1 word   "), .P(1),   .RADIX(2),  .GAPS(GAPS)) c7 (clk, rst_n, v[4], r[4], s[4], ov[4], o[4], done[7], good[7]);

`ifdef WAVE
    // make wave: the radix-16 machines and all signals that hold word 42 (hexadecimal 2A), see Figure 29 of the README.
    // A word of a net array has no name of its own in the waveform file, so it gets one here.
    wire [2*WL-1:0] flow_x42 = r16_flow.x[42], flow_A42 = r16_flow.A[42], flow_B42 = r16_flow.B[42];
    wire [2*WL-1:0] flow_C42 = r16_flow.C[42], flow_y42 = r16_flow.y[42];
    wire [2*WL-1:0] pipe_y2 = r16_pipeline.stage_1.y[2*2*WL +: 2*WL], pipe_y10 = r16_pipeline.stage_2.y[10*2*WL +: 2*WL];
    wire [2*WL-1:0] memory_x2 = r16_memory.x[2*2*WL +: 2*WL], memory_C2 = r16_memory.C[2];
    wire [2*WL-1:0] memory_x10 = r16_memory.x[10*2*WL +: 2*WL], memory_C10 = r16_memory.C[10];
    integer w;
    initial begin
        $dumpfile("build/fft256.vcd");
        $dumpvars(1, r16_pipeline, r16_pipeline.stage_1, r16_pipeline.stage_2, r16_memory, r16_memory.memory[12].ram);
        $dumpvars(0, flow_x42, flow_A42, flow_B42, flow_C42, flow_y42, pipe_y2, pipe_y10);
        $dumpvars(0, memory_x2, memory_C2, memory_x10, memory_C10);
        for (w = 0; w < 16; w = w + 1) begin
            $dumpvars(0, r16_pipeline.stage_1.gate[2].hold.belt.place[w], r16_pipeline.stage_1.gate[1].hold.belt.place[w]);
            $dumpvars(0, r16_memory.memory[12].ram.word[w]);
        end
        $dumpvars(0, r16_pipeline.stage_2.gate[15].hold.belt.place[0]);
        $dumpvars(0, r16_pipeline.stage_2.gate[14].hold.belt.place[0]);
        $dumpvars(0, r16_pipeline.stage_2.gate[13].hold.belt.place[0]);
        $dumpvars(0, r16_pipeline.stage_2.gate[12].hold.belt.place[0]);
        $dumpvars(0, r16_pipeline.stage_2.gate[11].hold.belt.place[0]);
        $dumpvars(0, r16_pipeline.stage_2.gate[10].hold.belt.place[0]);
        $dumpvars(0, r16_pipeline.stage_2.gate[9].hold.belt.place[0]);
        $dumpvars(0, r16_pipeline.stage_2.gate[8].hold.belt.place[0]);
        $dumpvars(0, r16_pipeline.stage_2.gate[7].hold.belt.place[0]);
        $dumpvars(0, r16_pipeline.stage_2.gate[6].hold.belt.place[0]);
        $dumpvars(0, r16_pipeline.stage_2.gate[5].hold.belt.place[0]);
        $dumpvars(0, r16_pipeline.stage_2.gate[4].hold.belt.place[0]);
        $dumpvars(0, r16_pipeline.stage_2.gate[3].hold.belt.place[0]);
        $dumpvars(0, r16_pipeline.stage_2.gate[2].hold.belt.place[0]);
        $dumpvars(0, r16_pipeline.stage_2.gate[1].hold.belt.place[0]);
    end
`endif

    initial begin
        $display("PIPE = %0d, SHELF = %0d, GAPS = %0d", PIPE, SHELF, GAPS);
        wait (&done);
        @(posedge clk);
        if (&good) $display("ALL MACHINES GIVE THE SAME BITS");
        else       $display("ERRORS FOUND");
        $finish;
    end
    initial begin
        #1600000 $display("TIME IS OVER, done = %b", done);
        $finish;
    end
endmodule


// Sends T transforms with P words per clock and checks the results. Lane m carries the lines m*256/P + t at clock t of the
// input. At the output the lanes carry P neighbouring lines.
module checker256 #(
    parameter NAME  = "",
    parameter P     = 1,
    parameter RADIX = 16,
    parameter GAPS  = 0,
    parameter DW    = 16,
    parameter WL    = 25,
    parameter T     = 8
) (
    input  wire              clk,
    input  wire              rst_n,
    output reg               v,
    input  wire              ready,
    output reg  [P*2*DW-1:0] s,
    input  wire              ov,
    input  wire [P*2*WL-1:0] o,
    output reg               done,
    output reg               good
);
    reg [2*DW-1:0] sample [0:T*256-1];
    reg [2*WL-1:0] result [0:T*256-1];
    initial $readmemh("tb/samples.hex", sample);
    initial $readmemh("tb/results.hex", result);

    // line a of the radix-2^4 graph holds X[k], k = a with its bits reversed; this is line 16 (k mod 16) + k / 16 of the
    // radix-16 graph
    function [7:0] same_result;
        input [7:0] a;
        same_result = (RADIX == 16) ? a : {a[4], a[5], a[6], a[7], a[0], a[1], a[2], a[3]};
    endfunction

    integer sent, got, errors, clocks, start, first, period, m;
    integer seed;
    initial begin
        v = 1'b0;  s = 0;  done = 1'b0;  good = 1'b0;
        sent = 0;  got = 0;  errors = 0;  clocks = 0;  first = -1;  start = -1;  period = 0;  seed = 256 + P + RADIX;
    end

    always @(negedge clk) if (rst_n && !done) begin         // new inputs between the clock edges
        v = (GAPS == 0) || ($random(seed) & 3) != 0;
        for (m = 0; m < P; m = m + 1)
            s[m*2*DW +: 2*DW] = (sent < T*256/P) ? sample[(sent / (256/P)) * 256 + m * (256/P) + sent % (256/P)] : 0;
    end

    always @(posedge clk) if (rst_n && !done) begin
        if (v && ready) begin
            if (start < 0) start = clocks;
            sent = sent + 1;
        end
        if (ov) begin
            if (got == 0)   first  = clocks - start;
            if (got == 256) period = clocks - start - first;
            for (m = 0; m < P; m = m + 1) begin
                if (o[m*2*WL +: 2*WL] !== result[(got / 256) * 256 + same_result(got % 256)]) errors = errors + 1;
                got = got + 1;
            end
            if (got == T*256) begin
                done = 1'b1;  good = (errors == 0);
                $display("%s %4d results, %0d errors, first result at clock %0d, %0d clocks per transform",
                         NAME, got, errors, first, period);
            end
        end
        clocks = clocks + 1;
    end
endmodule

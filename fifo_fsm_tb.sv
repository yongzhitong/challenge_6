`timescale 1ns/1ns

module fifo_fsm_tb;

    localparam int CLK_PERIOD = 10;
    logic clk = 1'b0;
    logic full = 1'b0;
    logic fifo_out;
    

    fifo_fsm uut (
        .clk(clk),
        .full(full),
        .fifo_out(fifo_out)
    );

    always #(CLK_PERIOD/2) clk = ~clk;
    initial begin
        $dumpfile("fifo_fsm_tb.vcd");
        $dumpvars(0, fifo_fsm_tb);

        $display("Testing FIFO FSM  (clk period = %0d ns)", CLK_PERIOD);
        $display("Time(ns)\tclk\tfull\tfifo_out\tstate");
        $monitor("%0t\t%b\t%b\t%b\t\t%0d",
                 $time, clk, full, fifo_out, uut.c_state);

        full = 1'b0;
        #(CLK_PERIOD * 10);
        full = 1'b1;
        #(CLK_PERIOD * 10);
        full = 1'b0;
        #(CLK_PERIOD * 10);
        full = 1'b1;
        #(CLK_PERIOD * 10);
        full = 1'b0;
        #(CLK_PERIOD * 10);
        $finish;
    end

endmodule
`timescale 1ns/1ns
`include "UART_RX.v"

module UART_RX_tb;

    reg clk = 0, rst = 0, en = 0;
    wire done;
    localparam CLK_HALF = 10;
    wire [15:0] max_count;
    assign max_count = 16'd10;
    always #CLK_HALF clk = ~clk;

    counter uut(clk, rst, en, max_count, done);

    initial begin
        $display("Time\tclk rst en | count done");
        $monitor("%g\t%b %b %b | %d %b", $time, clk, rst, en, uut.count, done);
        
        rst = 0; en = 1; #1000;

        $finish;
    end

    initial begin
        $dumpfile("UART_RX.vcd");
        $dumpvars(0, UART_RX_tb);
    end

endmodule
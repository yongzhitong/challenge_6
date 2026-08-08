module counter (
    input clk,
    input rst,
    input en,
    input [15:0] max_count,
    output reg done
);

reg [15:0] count;
initial count = 16'd0;
always @(posedge clk or posedge rst) begin
    if (rst) begin
        count <= 16'd0;
        done <= 0;
    end 
    else if (count == max_count - 1) begin
        count <= 16'd0;
        done <= 1;
    end 
    else begin
        count <= count + en;
        done <= 0;
    end
end

endmodule

/*
module rx (
    input sys_clk,
    input bit_in,
    input rst,
    output reg [7:0] byte_out,
    output reg valid,
    parameter BAUD_RATE = 115200,
    parameter CLOCK_FREQ = 50000000,
);

localparam CLKPERBIT = CLOCK_FREQ / BAUD_RATE;
localparam IDLE = 2'd0;
localparam START = 2'd1;
localparam DATA = 2'd2;
localparam STOP = 2'd3;

reg [2:0] bit_count;

always @(posedge sys_clk) begin
    c_state <= n_state;
end

always @(*) begin
    case (c_state)
    IDLE: n_state = bit_in ? START : IDLE;
    endcase
end
endmodule
*/
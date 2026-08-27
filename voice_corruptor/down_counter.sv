module down_counter #(
    parameter int WIDTH = 9
)(
    input logic clk,
    input logic rst,
    input logic en,
    input logic reload, //must be pulsed!
    input logic [WIDTH-1:0] init,
    output logic [WIDTH-1:0] count
);

    logic [WIDTH-1:0] counting;
    logic decrement;
    logic down;

    pulse_gen down_pulse (
        .clk(clk),
        .flag(en),
        .pulse(down)
    );

    always_ff @(posedge clk or posedge rst) begin
        if (rst)
            decrement <= 1'b0;
        else if (down)
            decrement <= ~decrement;
    end

    always_ff @(posedge clk or posedge rst) begin
        if (rst || reload) 
            counting <= init;
        else if(counting == 0)
            counting <= 0;
        else if(en)
            counting <= counting - decrement;
    end


    assign count = counting;

endmodule
module fifo_fsm (
    input logic clk,
    input logic full,
    output logic fifo_out
);

    typedef enum {S0, S1} mystate;
    mystate n_state, c_state;

    always_ff @(posedge clk) begin
        c_state <= n_state;
    end

    always_comb begin
        case(c_state)
            S0: 
                if(full)
                    n_state = S1;
                else
                    n_state = S0;
            S1:
                if(full)
                    n_state = S1;
                else
                    n_state = S0;
        endcase
     end

     always_comb begin
        case(c_state)
            S0: fifo_out = 1'b0;
            S1: fifo_out = 1'b1;
        endcase
     end
            
endmodule
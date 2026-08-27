`timescale 1ns/1ns

module down_counter_tb;
    localparam int CLK_PERIOD = 2;
    localparam int EN_PERIOD  = 5;    // en high 1 cycle, low 4
    localparam int RELOAD_EVERY = 100; // 7 enables * 5 clocks
    localparam logic [8:0] INIT = 9'd7;

    logic clk = 1'b0;
    logic rst = 1'b1;
    logic en;
    logic reload;
    logic reload_flag;
    logic [8:0] init;
    logic [8:0] count;

    assign init = INIT;

    pulse_gen pulse_gen_inst (
        .clk (clk),
        .flag(reload_flag),
        .pulse(reload)
    );

    down_counter #(.WIDTH(9)) uut (
        .clk   (clk),
        .rst   (rst),
        .en    (en),
        .reload(reload),
        .init  (init),
        .count (count)
    );

    always #(CLK_PERIOD/2) clk = ~clk;

    // Wide enough for any RELOAD_EVERY. [5:0] only goes to 63, so a
    // period of 70 never matches (RELOAD_EVERY-1) and frame never advances.
    int tick;
    int frame;

    always_ff @(posedge clk) begin
        if (rst) begin
            tick  <= 0;
            frame <= 0;
        end else if (tick == RELOAD_EVERY - 1) begin
            tick  <= 0;
            frame <= frame + 1;
        end else begin
            tick <= tick + 1;
        end
    end

    // en is 1 on ticks 4, 9, 14, 19, 24, 29, 34  →  seven 1-cycle pulses
    // in each 35-cycle frame, then 4 lows before the next.
    assign en = (!rst && (tick % EN_PERIOD == EN_PERIOD - 1));

    // reload_flag:
    //   frame 0: none (rst already loaded init)
    //   frame 1: 1-cycle pulse at tick==0
    //   frame 2: held high for 8 cycles  ← long-flag test
    //   frame 3+: 1-cycle pulse again
    always_comb begin
        reload_flag = 1'b0;
        if (!rst && frame != 0) begin
            if (frame == 2)
                reload_flag = (tick <= 7);
            else
                reload_flag = (tick == 0);
        end
    end

    initial begin
        $dumpfile("down_counter_tb.vcd");
        $dumpvars(0, down_counter_tb);

        $display("time\trst\ten\tflag\treload\tcount\tframe\ttick");
        $display("----\t---\t--\t----\t------\t-----\t-----\t----");

        rst = 1'b1;
        repeat (4) @(posedge clk);
        @(negedge clk);
        rst = 1'b0;

        // frame 0 (count), frame 1 (1-tick reload), frame 2 (long flag)
        wait (frame == 4);
        @(posedge clk);
        $display("done.");
        $finish;
    end

    // $strobe prints AFTER nonblocking updates, so count is the new value.
    always @(posedge clk) begin
        if (rst || en || reload || reload_flag)
            $strobe("%0t\t%b\t%b\t%b\t%b\t%0d\t%0d\t%0d",
                    $time, rst, en, reload_flag, reload, count, frame, tick);
    end
endmodule

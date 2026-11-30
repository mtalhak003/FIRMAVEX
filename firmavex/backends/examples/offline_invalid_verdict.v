// SPDX-License-Identifier: MIT. Trusted demo of a missing verdict, not a pass.
module testbench;
 reg value=0;
 initial begin
  $dumpfile("waveform.vcd"); $dumpvars(0,testbench);
  #1 value=1;
  #1;
  $finish;
 end
endmodule

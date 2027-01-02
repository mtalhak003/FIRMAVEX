# Run your first test in FIRMAVEX Desktop

Try one example at a time. The two firmware examples deliberately set a failure
flag for `2, 1`. Changing the second number to `0` lets you see how a single input
changes the result. The Verilog example checks a simulated counter.

Follow the [Linux installation steps](../../README.md#install-and-launch).
Run the printed `preflight --summary` command to see which examples are ready.
Start the printed desktop command from a graphical Linux or WSLg terminal.
For a source install, use `firmavex-desktop` in the activated environment.
Use only the bundled examples and runtime tools you trust. These tests run
locally under supervision. They provide no isolation guarantee for hostile
projects, proof of firmware safety or physical board or FPGA validation.

| Choose a starting point | Tools you need |
| --- | --- |
| [ARM Cortex-M3](#arm-cortex-m3) | QEMU for ARM and an ARM-capable GDB |
| [RISC-V RV32](#risc-v-rv32) | QEMU for RV32 and an RV32-capable GDB |
| [Verilog](#verilog) | Icarus Verilog, including `iverilog` and `vvp` |

Both firmware examples include prebuilt images. You can skip the cross-compiler.
Wait for each operation and its cleanup to finish before starting another.

## Preview the steps offline

On the first setup page, select your testing method, then choose **Guide to
your first test (optional)**. Use **Next tip** and **Previous tip** to read the
four steps. Changing methods restarts the preview for the new example.
**Skip guide** and **Finish guide** both return to the setup page. Choose
**Next** to continue setup with the usual runtime checks.

The preview runs no tools and saves no settings. To replay it later, open
**Welcome → First-launch setup and runtime repair…**. If you only want to
read the guide, cancel setup afterward to leave your previous review intact.

## ARM Cortex-M3

1. In first-launch setup choose **ARM Cortex-M3**, advance to the runtime page
   and select **Check existing runtime**. After it passes, leave **Create the
   verified built-in example project** checked and select **Finish setup**.
   If you already finished setup, use **Welcome → Try built-in example (no
   compiler)** instead.
2. Wait for the project to open. In **Project & configuration**, keep the
   defaults and select **Validate firmware & tools**. Look for “Validation passed”.
3. Select **Testing & progress**. Enter `2, 1` under **Observe one exact input
   vector** and select **Observe this input once**. This uses one attempt.
4. In **Results & reproduction**, expect **configured failure observed** and
   triggering input `[2, 1]`. Check **Evidence & diagnostics** for the requested
   input and accounting. Save the run folder path shown above the outcome.
5. To repeat that observation, set **Repetitions** to `1` and select **Reproduce
   exact triggering vector**. Expect **reproduced in emulator**. This starts a
   new run and leaves the original available.
6. Return to **Testing & progress** and observe `2, 0` once. Expect **configured
   failure not observed**. There is no triggering vector to reproduce for this
   result. Use **Open run folder…** with the first path to review the trigger
   again without executing firmware.

## RISC-V RV32

1. From **Welcome** choose **RISC-V RV32 firmware workspace…**. If the first-launch
   wizard is still open, choose **RISC-V RV32**, review the prerequisites and
   select **Open selected workspace**. You can do this without ARM tools.
2. Select **Check runtime readiness**. When the tools are available, select
   **Prepare independent example**. Confirm that the ELF path is filled in and
   **Two uint32 inputs** reads `2, 1`.
3. Review the example and tools, tick the trust checkbox, then select **Run
   selected method**. Expect `triggered` in **Summary**. In **Result / evidence**,
   look for `completion_observed` and `cleanup_verified` both set to `true`.
4. Change the inputs to `2, 0`. Review the changed input, acknowledge trust again
   and run. Expect `passed` for this input. Use **Close workspace** when idle to
   return to the main window.

## Verilog

1. In **Welcome** choose **Verilog / Icarus simulation workspace…**. In the
   first-launch wizard you can instead choose **Verilog / Icarus**, review the
   prerequisites and select **Open selected workspace**.
2. Select **Check runtime readiness**, then **Prepare independent example**.
   Review the testbench path, acknowledge trust and select **Run selected method**.
3. Expect `passed` in **Summary**. The counter testbench checks that the count
   reaches three, prints `FIRMAVEX_TEST_RESULT=PASS` and saves `waveform.vcd`.
   A simulator that exits cleanly without a valid verdict can still produce
   `invalid_output`.
4. Select **Verify folder…** in the footer (or press **Alt+V**) and choose the run folder shown with the result.
   In **Verify evidence**, check that the waveform hash matches. This reads
   saved files without simulating again. A match checks consistency with the
   recorded hash and cannot establish who created the file.

## Review, repeat and export

- **Review a run.** In the RV32 or Verilog workspace, choose a row in **Saved job
  history** and select **Open selected**. This reads the saved result. To run a
  supported example again, review the saved input and tools, acknowledge trust
  and select **Reproduce saved observation**. Compare the new outcome with the
  original in history.
- **Reuse settings.** For RV32 or Verilog, open **Configurations**, enter a name
  and choose **Save named snapshot**. Later, choose **List configurations**,
  select the snapshot and choose **Open configuration**. This loads the saved
  input even if the original file changed. Check runtime readiness and review
  trust again before running.
- **Share a short summary.** For ARM, open **Results & reproduction**.
  For RV32 or Verilog, use the Backends workspace. Check the selected target
  and outcome, then choose **HTML…** or **PDF…**. ARM summaries require a
  complete real-firmware result. They distinguish single observations, bounded
  searches and replays and include the firmware hash and observation counts.
  Choose a local folder outside the run. Open the new file offline and review
  it before sending it yourself. The summary includes the recorded verdict,
  timing, system, measurement and input checksum when available. It omits
  paths, logs, source and input values. A timestamp or hash can still identify
  a run. Export neither uploads data nor repeats verification. Use **Inspect
  saved run** for ARM or **Verify folder…** in the Backends workspace to
  check saved evidence separately.
- **Keep a report.** With the intended result open, choose **Export report &
  evidence** for ARM or **Export report, logs and waveforms…** for RV32 or
  Verilog. Choose a writable parent folder outside the project and run folders.
  Wait for the confirmed destination, then open `report.md` for ARM or `REPORT.md`
  for the other methods. Review paths, inputs and logs before sharing.

## If a step stalls

- **No desktop opens.** Launch from a graphical session with the installation
  environment activated. On WSL, check that WSLg is available.
- **Runtime check fails or Run stays disabled.** Read the displayed diagnostic.
  In the backend workspace check **Operation details**, the selected method,
  input and trust checkbox. Repair missing tools using the
  [setup instructions](../../README.md#install-and-launch) and check again.
- **You need to stop.** Use **Cancel and preserve partial result** for ARM or
  **Cancel and clean up** in the backend workspace. Wait for cleanup, keep
  partial records and check the final status before starting a fresh test.
  A cancellation request or a full progress bar alone cannot establish success.

To share a reviewed example with another Linux user, follow the
[project and evidence transfer walkthrough](portable-project.md). It keeps
the examples' local firmware, private paths and project histories separate.

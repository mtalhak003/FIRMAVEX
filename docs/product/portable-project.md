# Move a trusted ARM example between Linux desktops

This walkthrough transfers one version 1 configuration. Both people need the
same trusted FIRMAVEX build and its built-in Cortex-M3 example. Each keeps a
separate project identity and history. Only the sender's reviewed settings
travel between machines. The recipient supplies the firmware locally.

Use private folders outside the application and source checkout. Keep the files
stable throughout the transfer. Do not open unknown projects, follow links,
extract arbitrary archives or run commands from a received file. A matching
checksum only establishes agreement with the bytes identified by the sender.

## Sender

1. In **Welcome**, choose **Try built-in example (no compiler)**. Wait until
   **Project & configuration** opens. Note the **New project folder** path.
2. Change only **Charged attempt budget** from 16 to 12. Choose **Save
   configuration** and wait for confirmation. No test is needed.
3. In that project folder, read `project.json` as plain text. Check that
   `schema_version` is 1, `execution_budget` is 12, `firmware` is exactly
   `firmware.elf`, and `compiler`, `gdb` and `qemu` are all `null`. Review the
   entire file for private values. Stop on any unexpected field or setting.
4. Run `sha256sum project.json firmware.elf` in this folder. Provide the two
   digests and the application revision over a trusted independent channel.
   Transfer **only** `project.json`. The desktop marker `desktop-project.json`
   includes an absolute source path. Keep it, configuration history, commands,
   logs, runs and project locks private.

## Recipient

1. Prepare the built-in example locally as in step 1 above. Copy its
   `firmware.elf` into a fresh private review folder alongside the received
   `project.json`. These should be the only two entries, both regular files.
   Leave the local example project untouched.
2. From the review folder run `sha256sum project.json firmware.elf` and compare
   **both** digests with the sender's independent values. Compare the received
   JSON with your local example's `project.json` in a text viewer. Only the
   budget should differ. Stop on any mismatch, missing field, tool override or
   unfamiliar version. The editor does not check these external digests for you.
3. Start a fresh desktop session with no project open. Choose **Backends →
   Processor and HDL workspace (save current ARM settings)…** and select
   **ARM Cortex-M3**. Use **Browse…** to select the reviewed `project.json`.
   Choose **Open ARM search configuration**. Leave trust unchecked.
4. Check that the ARM editor shows an external configuration, the local review
   copy of the ELF and budget 12. This step inspects the selection. To keep it,
   choose an unused **New project folder** and select **Import into new
   project**. Opening and importing leave the target idle.
5. Reopen the new folder with **File → Open project…**. Check the budget and
   repeat the digest comparison inside this new project. The project now owns
   its own copy of the image and a fresh saved record. Runtime checks and a
   deliberate run are separate steps in the [first test](first-test.md).

The [transfer tests](../../tests/desktop/test_portable_project.py) exercise this
route in separate local directories. They check reopening after the review
folder moves, no process dispatch, rejection of an unsupported external schema
and refusal of a changed image, unmatched settings, unknown project version or
missing history on reopen. Independent-machine acceptance remains outstanding.

## Share completed demo evidence separately

For the six fixed [Linux demo cases](batch49-offline-linux-demo.md#preflight-run-and-verify),
use the installed `firmavex-demo verify` command on a complete directory.
Review disclosure first. Evidence can expose absolute paths, tools, inputs,
logs, reports and waveforms. If these cannot be shared, keep the archive
private. Editing or removing files invalidates the inventory.

1. Verify the original directory. Record the SHA-256 of `inventory.json`
   independently. Transfer a stable copy of the **whole** completed directory,
   including empty directories, to a new destination. Keep the original.
2. Compare the received inventory digest with the independently recorded one.
   With the matching installation, run `firmavex-demo verify "$DEMO_COPY"`
   where `DEMO_COPY` is the absolute path of the copied directory.
3. Require exit 0, `schema_version` 1, `status` of `verified`, `completed_cases`
   of 6 and `firmware_dispatched` of `false`. Preserve and investigate any
   discrepancy. Verification checks the saved inventory, fixed plan, samples
   and receipt consistency. It cannot authenticate execution or establish
   hardware qualification. It never starts the archived targets.

A desktop project, individual run or loose report has a different format.
See the [demo relocation tests](../../tests/product/test_offline_demo_integration.py)
for the read-only evidence checks.
